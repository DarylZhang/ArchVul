import os
import re
import json
from typing import List, Dict
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv

# Load environment variables (API Key)
load_dotenv()

class HybridRetriever:
    def __init__(self, faiss_index_path: str, architecture_graph_path: str):
        self.faiss_index_path = faiss_index_path
        self.architecture_graph_path = architecture_graph_path
        
        # Initialize Embeddings and Load FAISS
        self.embeddings = OpenAIEmbeddings()
        if os.path.exists(faiss_index_path):
            self.vectorstore = FAISS.load_local(
                faiss_index_path, 
                self.embeddings, 
                allow_dangerous_deserialization=True
            )
        else:
            raise FileNotFoundError(f"FAISS index not found at {faiss_index_path}")
            
        # Load Architecture Graph
        if os.path.exists(architecture_graph_path):
            with open(architecture_graph_path, 'r', encoding='utf-8') as f:
                self.graph = json.load(f)
        else:
            raise FileNotFoundError(f"Architecture graph not found at {architecture_graph_path}")

    def retrieve(self, target_code: str) -> str:
        """
        Executes dual-track retrieval and returns fused context.
        """
        # 1. Track One: Semantic Vector Retrieval
        try:
            semantic_chunks = self._get_semantic_context(target_code)
        except Exception as e:
            print(f"Semantic search failed: {e}")
            semantic_chunks = []
        
        # 2. Track Two: Architectural Graph Retrieval
        architectural_files = self._get_architectural_context(target_code)
        
        # 3. Context Fusion
        return self._fuse_context(target_code, semantic_chunks, architectural_files)

    def _get_semantic_context(self, query: str, k: int = 3) -> List[Dict]:
        """Retrieves top-k similar chunks from FAISS."""
        results = self.vectorstore.similarity_search_with_score(query, k=k)
        chunks = []
        for doc, score in results:
            chunks.append({
                "file": doc.metadata.get("source", "Unknown"),
                "content": doc.page_content,
                "score": float(score)
            })
        return chunks

    def _get_architectural_context(self, target_code: str) -> List[Dict]:
        """Heuristic-based matching against the architecture graph."""
        matched_paths = set()
        
        # A. 提取并匹配自定义注解 (精准映射)
        # 例如匹配 @VerifyOrderAccess, @ValidExportLog, @MaskSensitive 等
        annotations = re.findall(r"@(\w+)", target_code)
        for anno in annotations:
            anno_name = "@" + anno  # e.g., "@VerifyOrderAccess"
            raw_name = anno         # e.g., "VerifyOrderAccess"
            
            # 1. Match in annotations list (拉取注解本身的定义文件)
            for item in self.graph.get("annotations", []):
                if item["annotation"] == anno_name:
                    matched_paths.add(item.get("file_path"))
                    
            # 2. Match in validators (Case 4)
            for item in self.graph.get("validators", []):
                if item["bound_annotation"] == anno_name:
                    matched_paths.add(item["file_path"])
                    
            # 3. Match in controller_advices (Case 6)
            for item in self.graph.get("controller_advices", []):
                if anno_name in item.get("supported_annotations", []):
                    matched_paths.add(item["file_path"])
                    
            # 4. 【核心修复】Match in Aspect Pointcuts (Case 8)
            # 如果切点表达式里包含了这个注解的名字，说明这个 AOP 是为它服务的！
            for aspect in self.graph.get("aspects", []):
                if raw_name in aspect.get("pointcut", ""):
                    matched_paths.add(aspect["file_path"])

        # B. 匹配 AOP 切点 (精准映射 - Case 3)
        # 提取目标代码的类名和方法名
        class_match = re.search(r"class\s+(\w+)", target_code)
        method_match = re.search(r"public\s+[\w<>\s]+\s+(\w+)\s*\(", target_code)
        
        target_class_name = class_match.group(1) if class_match else ""
        target_method_name = method_match.group(1) if method_match else ""

        for aspect in self.graph.get("aspects", []):
            pointcut = aspect["pointcut"]
            # 简单的包含匹配：如果切点里写了 Controller 的类名或方法名
            if (target_class_name and target_class_name in pointcut) or \
               (target_method_name and target_method_name in pointcut):
                matched_paths.add(aspect["file_path"])

        # C. Web 路由全局包裹匹配
        # 检查是否是一个 Controller 端点 (包含 GetMapping, RequestMapping 等)
        is_web_endpoint = bool(re.search(r"@(Get|Post|Put|Delete|Patch|Request)Mapping", target_code))
        
        if is_web_endpoint:
            # 只要是 Web 请求，就拉取所有的 Interceptors 和 Filters 作为全局防线
            for item in self.graph.get("interceptors", []):
                matched_paths.add(item["file_path"])
            
            # 同时拉取 Spring Security 的核心配置 (通常包裹整个 Web 层)
            for item in self.graph.get("security_configs", []):
                matched_paths.add(item["file_path"])

        # D. 底层序列化/危险操作拦截 (启发式匹配 - Case 5)
        if any(kw in target_code for kw in ["readObject", "ObjectInputStream", "fromXML", "deserialize"]):
             for item in self.graph.get("serialization_configs", []):
                 matched_paths.add(item["file_path"])

        # --- 读取并脱水清理文件 ---
        results = []
        for path in matched_paths:
            if not path:
                continue
            if os.path.exists(path):
                try:
                    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                        raw_content = f.read()
                        # 应用代码脱水函数，去掉 import 和 package
                        cleaned_content = self._clean_java_code(raw_content)
                        results.append({
                            "file": path,
                            "content": cleaned_content
                        })
                except Exception as e:
                    print(f"Error reading architectural file {path}: {e}")
        return results

    def _fuse_context(self, target: str, semantic: List[Dict], architectural: List[Dict]) -> str:
        """Structures all retrieved information into a single prompt context."""
        fusion = "========== HYBRID CONTEXT FOR AUDIT ==========\n\n"
        
        fusion += "### [TARGET CODE TO AUDIT]\n"
        fusion += f"```java\n{target}\n```\n\n"
        
        fusion += "### [ARCHITECTURAL CONTEXT (GRAPH RAG)]\n"
        fusion += "Found global protection measures linked to this code via architecture patterns:\n"
        if not architectural:
            fusion += "No explicit architectural protection found in graph.\n"
        for item in architectural:
            fusion += f"#### Source: {os.path.basename(item['file'])}\n"
            fusion += f"```java\n{item['content']}\n```\n"
        fusion += "\n"
        
        fusion += "### [SEMANTIC CONTEXT (VECTOR RAG)]\n"
        fusion += "Found similar code chunks via vector search:\n"
        for item in semantic:
            fusion += f"#### Source: {os.path.basename(item['file'])} (Score: {item['score']:.4f})\n"
            content = item['content']
            if len(content) > 800:
                content = content[:800] + "\n... [truncated]"
            fusion += f"```java\n{content}\n```\n"
            
        fusion += "\n========== END OF CONTEXT =========="
        return fusion

    def _clean_java_code(self, java_content: str) -> str:
        """
        Strips package declarations, imports, and excessive empty lines to save tokens.
        """
        # 移除 package 声明
        content = re.sub(r'^\s*package\s+[\w\.]+;\s*$', '', java_content, flags=re.MULTILINE)
        # 移除所有的 import 语句
        content = re.sub(r'^\s*import\s+[\w\.]+;?\s*$', '', content, flags=re.MULTILINE)
        # 将 3 个以上的连续空行压缩为 1 个空行
        content = re.sub(r'\n{3,}', '\n\n', content)
        return content.strip()


if __name__ == "__main__":
    # Test paths
    FAISS_PATH = "/Users/daryl/Documents/workspace/phd/ArchVul/experiments/faiss_index"
    GRAPH_PATH = "/Users/daryl/Documents/workspace/phd/ArchVul/archvul_rag/architecture_graph.json"
    
    # Dummy Target Code
    test_code = "@VerifyOrderAccess"
    
    try:
        retriever = HybridRetriever(FAISS_PATH, GRAPH_PATH)
        context = retriever.retrieve(test_code)
        
        # Save test output
        save_path = "/Users/daryl/Documents/workspace/phd/ArchVul/archvul_rag/test_hybrid_output.txt"
        with open(save_path, "w") as f:
            f.write(context)
        print(f"Hybrid retrieval successful. Full context saved to {save_path}")
            
    except Exception as e:
        print(f"Execution failed: {e}")
