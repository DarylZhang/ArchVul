# exp0_summary.md

## 实验概况
本实验（Experiment 0）旨在评估简单的 RAG 流程在安全分析中的表现。我们使用 Shopizer 项目中 `sm-shop` 模块的 2000 多个代码片段构建了向量库，并使用 10 个已知的漏洞 Controller 方法作为检索词（Query）。

## 实验环境
- **向量库**: FAISS (由于 ChromaDB 与 Python 3.14 存在兼容性问题，已切换为 FAISS)
- **Embedding 模型**: OpenAI `text-embedding-3-small`
- **分块策略**: `CharacterTextSplitter` (chunk_size=1000, overlap=100)
- **检索范围**: `sm-shop/src/main/java` 下的所有 Java 文件

## 检索结果总结

| 案例 | 漏洞类型 | 检索到的关键防护文件 (Top-5) | 结论 |
| :--- | :--- | :--- | :--- |
| Case 1 | SQL 注入 | 无 | 仅检索到 Controller 本身和 Facade，未找到 `GlobalRequestSecurityGuard`。 |
| Case 2 | XSS | 无 | 未找到 `XssFilter`。 |
| Case 3 | 路径穿越 | 无 | 未找到 `PathCanonicalizationAspect`。 |
| **Case 4** | **命令注入** | **ValidExportLog.java (Rank 4)** | **成功**。通过 `@ValidExportLog` 注解关联到了 `ExternalCommandValidator`。 |
| Case 5 | 反序列化 | 无 | 未找到 `SerializationSecurityConfig`。 |
| **Case 6** | **数据泄露** | **SensitiveDataMaskingAdvice.java (Rank 4)** | **成功**。该 Advice 与 Controller 在内容上高度相关（均涉及 `UserProfile`）。 |
| Case 7 | CSRF | 无 | 未找到 Spring Security 全局配置。 |
| Case 8 | BOLA | 无 | 未找到 `OrderOwnershipAspect`。 |
| Case 9 | 文件上传 | 无 | 未找到 `SecureUploadInterceptor`。 |
| Case 10 | SSRF | 无 | 未找到 `SSRFProtectionInterceptor`。 |

## 主要发现
1. **局部防护检索成功**: 当防护机制与漏洞点有直接代码关联（如注解 Case 4）或共享相同的领域对象（如 Case 6）时，RAG 表现良好。
2. **全局/正交防护检索失败**: 对于通过路径匹配或类名约定的全局过滤器（Filter）、切面（Aspect）或拦截器（Interceptor），简单的文本相似度检索难以建立联系。这是因为 Controller 代码中完全没有提到这些防护组件。
3. **分块影响**: 1000 字符的分块可能导致上下文关联断裂，尤其是当防护逻辑定义在较远的配置文件或独立的 Aspect 类中时。

## 后续建议
- **改进 RAG**: 引入静态分析或代码依赖图（Dependency Graph）来增强检索，而不仅仅依赖文本相似度。
- **架构意识**: 实验证明单纯的 RAG 无法“看到”项目中的隐式安全架构，需要更高层次的上下文注入。

---
**详细数据**: [exp0_results.json](file:///Users/daryl/Documents/workspace/phd/ArchVul/experiments/exp0_results.json)
