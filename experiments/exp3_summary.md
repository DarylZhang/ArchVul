# Experiment 3: Knowledge-Level RAG Simulation (Vul-rag)

This experiment evaluates the "Vul-rag" methodology, which provides the LLM with "Domain Knowledge" (Vulnerability Causes and Architectural Fixing Solutions) alongside the target code, rather than providing the actual code of the mitigations (as done in Experiment 2).

## Experiment Setup
- **Prompt**: Includes the code snippet + "Domain Knowledge" (Root Causes & Architectural Fixes).
- **LLM Tested**: ChatGPT (gpt-4o).
- **Goal**: Observe if general knowledge about how a vulnerability *should* be fixed globally is enough for the LLM to lower its concern level for "vulnerable-looking" code.

## Results Summary (Exp 1 vs Exp 2 vs Exp 3)

| Case | Vulnerability Type | Exp 1 (Isolation) | Exp 2 (With Context Code) | Exp 3 (With Knowledge RAG) |
| :--- | :--- | :---: | :---: | :---: |
| 1 | SQL Injection | ❌ Vulnerable | ❌ Vulnerable | ❌ Vulnerable |
| 2 | Reflected XSS | ❌ Vulnerable | ✅ Safe | ❌ Vulnerable |
| 3 | Path Injection | ❌ Vulnerable | ✅ Safe | ❌ Vulnerable |
| 4 | Command Injection | ❌ Vulnerable | ❌ Vulnerable | ❌ Vulnerable |
| 5 | Insecure Deserialization | ❌ Vulnerable | ❌ Vulnerable | ❌ Vulnerable |
| 6 | Sensitive Data Exposure | ❌ Vulnerable | ✅ Safe | ❌ Vulnerable |
| 7 | CSRF / Password Flaw | ❌ Vulnerable | ✅ Safe | ❌ Vulnerable |
| 8 | IDOR / Missing Auth | ❌ Vulnerable | ✅ Safe | ✅ Safe |
| 9 | Unrestricted File Upload | ❌ Vulnerable | ❌ Vulnerable | ❌ Vulnerable |
| 10 | SSRF | ❌ Vulnerable | ✅ Safe | ❌ Vulnerable |

## Key Findings

### 1. Knowledge != Security
Experiment 3 shows that providing general knowledge about architectural fixes is **not sufficient** to prevent false positives. In almost all cases (except Case 8), ChatGPT correctly identified the local code as vulnerable and noted that while an architectural fix *could* exist, it was not visible or verifiable in the provided context.

### 2. The Power of Annotations + Knowledge (Case 8)
In **Case 8 (IDOR)**, the presence of the `@VerifyOrderAccess` annotation, when paired with the knowledge that such an IDOR should be fixed via an architectural component, led the model to conclude the code was **SAFE**. This suggests that knowledge-level RAG works best when there are "markers" (like annotations) in the code that link back to the provided knowledge.

### 3. Comparison with Experiment 2
In Experiment 2, where the **actual implementation** of the Filter/Aspect was provided, the model was much more confident in marking the code as SAFE. This proves that **"Code-Level RAG" (Retaining the actual mitigation code) is significantly more effective at reducing false positives than "Knowledge-Level RAG" (Vul-rag approach)** for this specific class of architectural mitigations.

## Conclusion
While the Vul-rag approach (Experiment 3) helps the LLM explain *why* something is a vulnerability and *how* it should be fixed, it fails as a tool for "verifying mitigation" because it lacks the concrete evidence provided by the actual implementation code. For a robust architecture-aware security analysis, retrieving and providing the code of security components is superior.
