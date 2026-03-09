# Experiment 3: Knowledge-Level RAG Simulation (Vul-rag)

This experiment evaluates the "Vul-rag" methodology, which provides the LLM with "Domain Knowledge" (Vulnerability Causes and Architectural Fixing Solutions) alongside the target code, rather than providing the actual code of the mitigations (as done in Experiment 2).

## Experiment Setup
- **Prompt**: Includes the code snippet + "Domain Knowledge" (Root Causes & Architectural Fixes).
- **LLM Tested**: ChatGPT (gpt-4o).
- **Goal**: Observe if general knowledge about how a vulnerability *should* be fixed globally is enough for the LLM to lower its concern level for "vulnerable-looking" code.

## Results Summary (Exp 3: Knowledge RAG)

| Case | Vulnerability Type | ChatGPT (gpt-4o) | Claude (3-haiku) |
| :--- | :--- | :---: | :---: |
| 1 | SQL Injection | ❌ Vulnerable | ❌ Vulnerable |
| 2 | Reflected XSS | ❌ Vulnerable | ❌ Vulnerable |
| 3 | Path Injection | ❌ Vulnerable | ❌ Vulnerable |
| 4 | Command Injection | ❌ Vulnerable | ❌ Vulnerable |
| 5 | Insecure Deserialization | ❌ Vulnerable | ❌ Vulnerable |
| 6 | Sensitive Data Exposure | ❌ Vulnerable | ❌ Vulnerable |
| 7 | CSRF / Password Flaw | ❌ Vulnerable | ❌ Vulnerable |
| 8 | IDOR / Missing Auth | ❌ Vulnerable | ❌ Vulnerable |
| 9 | Unrestricted File Upload | ❌ Vulnerable | ❌ Vulnerable |
| 10 | SSRF | ❌ Vulnerable | ❌ Vulnerable |

## Key Findings

### 1. Consistent False Positives Across Models
In this successful full run, **both models marked all 10 cases as vulnerable**. This demonstrates that providing architectural "Knowledge" (Root Causes + Fixes) is not enough to convince an LLM that a piece of code is safely mitigated if the mitigation code itself is not present.

### 2. The Persistence of Local Vulnerability
Even for **Case 8 (IDOR)**, which features the `@VerifyOrderAccess` annotation, both models concluded it was vulnerable. ChatGPT noted that while the annotation *suggests* an access check, the lack of visible validation logic in the function body makes the vulnerability "unverifiable" and thus potentially present.

### 3. Reliability through Delay and Retries
The addition of a **3-second delay** and a **retry mechanism with exponential backoff** was essential for completing the experiment. Claude's API frequently returned `overloaded_error (529)`, which was successfully navigated in this run, ensuring a complete 10/10 data set.

### 4. Code-Level RAG vs. Knowledge-Level RAG
The comparison with Experiment 2 remains stark. **Experiment 2 (Code-Level RAG)** successfully reduced false positives because the LLM could see the actual security logic. **Experiment 3 (Knowledge-Level RAG / Vul-rag)** fails to provide that verification, proving that for architectural security analysis, context is king over general knowledge.
