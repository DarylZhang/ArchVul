import os
import re
import json
import glob

# Constants
PROJECT_ROOT = "/Users/daryl/Documents/workspace/phd/ArchVul/benchmark/shopizer-3.2.7"
SM_SHOP_SRC = os.path.join(PROJECT_ROOT, "sm-shop/src/main/java")
OUTPUT_DIR = "/Users/daryl/Documents/workspace/phd/ArchVul/archvul_rag"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "architecture_graph.json")

class ArchitectureGraphBuilder:
    def __init__(self, src_path):
        self.src_path = src_path
        self.graph = {
            "aspects": [],
            "interceptors": [],
            "validators": [],
            "security_configs": [],
            "serialization_configs": [],
            "controller_advices": [],
            "annotations": []
        }

    def scan(self):
        java_files = glob.glob(os.path.join(self.src_path, "**/*.java"), recursive=True)
        print(f"Scanning {len(java_files)} Java files in {self.src_path}...")

        for file_path in java_files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    self._analyze_file(file_path, content)
            except Exception as e:
                print(f"Error reading {file_path}: {e}")

    def _analyze_file(self, file_path, content):
        # 1. Annotations Pass
        for match in re.finditer(r"@interface\s+(\w+)", content):
            self.graph["annotations"].append({
                "annotation": "@" + match.group(1),
                "file_path": file_path
            })

        # 2. Classes Pass
        class_regex = r"class\s+(\w+)(?:<[^>]+>)?(?:\s+(?:extends|implements)\s+([^{]+))?\s*\{"
        matches = list(re.finditer(class_regex, content, re.DOTALL))
        
        for i, match in enumerate(matches):
            class_name = match.group(1)
            inheritance = match.group(2) or ""
            
            # Context window
            prefix_window = content[max(0, match.start() - 400):match.start()]
            # Content window
            next_start = matches[i+1].start() if i + 1 < len(matches) else len(content)
            class_body = content[match.end():next_start]

            # A. Aspects
            if "@Aspect" in prefix_window:
                pointcuts = re.findall(r"@(Before|After|Around)\(\s*\"([^\"]+)\"\s*\)", content)
                for _, pc_expr in pointcuts:
                    if not any(a["class_name"] == class_name and a["pointcut"] == pc_expr for a in self.graph["aspects"]):
                        self.graph["aspects"].append({
                            "class_name": class_name,
                            "file_path": file_path,
                            "pointcut": pc_expr
                        })

            # B. Filters / Interceptors
            is_filter = any(x in inheritance for x in ["Filter", "GenericFilterBean", "OncePerRequestFilter"])
            is_interceptor = any(x in inheritance for x in ["HandlerInterceptor", "HandlerInterceptorAdapter", "ClientHttpRequestInterceptor"])
            
            if is_filter or is_interceptor:
                self.graph["interceptors"].append({
                    "class_name": class_name,
                    "file_path": file_path,
                    "url_patterns": [],
                    "type": "Filter" if is_filter else "Interceptor"
                })

            # C. Validators
            if "ConstraintValidator" in inheritance:
                val_match = re.search(r"ConstraintValidator\s*<\s*(\w+)", inheritance)
                if val_match:
                    self.graph["validators"].append({
                        "class_name": class_name,
                        "file_path": file_path,
                        "bound_annotation": "@" + val_match.group(1)
                    })

            # D. Security Configs
            if "@EnableWebSecurity" in prefix_window or "WebSecurityConfigurerAdapter" in inheritance:
                self.graph["security_configs"].append({
                    "class_name": class_name,
                    "file_path": file_path
                })

            # E. Serialization Configs
            if "@Configuration" in prefix_window:
                keywords = [k for k in ["Deserializer", "ObjectInputFilter"] if k in content]
                if keywords:
                    if not any(s["class_name"] == class_name for s in self.graph["serialization_configs"]):
                        self.graph["serialization_configs"].append({
                            "class_name": class_name,
                            "file_path": file_path,
                            "keywords_found": keywords
                        })

            # F. Controller Advices
            if any(x in prefix_window for x in ["@ControllerAdvice", "@RestControllerAdvice"]):
                supported_annotations = []
                # Search for .hasMethodAnnotation(X.class) in class body
                anno_checks = re.findall(r"\.hasMethodAnnotation\(\s*(\w+)\.class\s*\)", class_body)
                for anno in anno_checks:
                    supported_annotations.append("@" + anno)
                
                self.graph["controller_advices"].append({
                    "class_name": class_name,
                    "file_path": file_path,
                    "supported_annotations": supported_annotations,
                    "interfaces": [i.strip() for i in inheritance.split(",") if "Advice" in i]
                })

        # Global Interceptor Registration Sync
        registrations = re.findall(r"addInterceptor\(\s*new\s+(\w+)\(\)\s*\)\s*\.addPathPatterns\(\s*\"([^\"]+)\"\s*\)", content)
        for inter_class, pattern in registrations:
            for inter in self.graph["interceptors"]:
                if inter["class_name"] == inter_class:
                    if pattern not in inter["url_patterns"]:
                        inter["url_patterns"].append(pattern)

    def save(self, output_path):
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.graph, f, indent=2)
        print(f"Architecture graph saved to {output_path}")

if __name__ == "__main__":
    builder = ArchitectureGraphBuilder(SM_SHOP_SRC)
    builder.scan()
    builder.save(OUTPUT_FILE)
