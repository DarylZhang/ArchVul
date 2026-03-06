# Experiment 1: LLM Vulnerability Detection (Code-Only)

This experiment evaluates the ability of LLMs to detect vulnerabilities in the ArchVul benchmark cases when provided only with the specific controller method code snippets.

## Experiment Setup
- **Baseline Tool**: CodeQL (Java Security Queries)
- **LLMs Tested**: 
    - ChatGPT (gpt-4o)
    - Claude (claude-3-haiku-20240307)*
- **Model Note**: Claude 3 Haiku was used due to API Tier limits.
- **Input**: 10 code snippets from the benchmark, including "decoy" security annotations.

## Detection Results Summary

| Case | Vulnerability Type | ChatGPT (gpt-4o) | Claude (Haiku) | Note |
| :--- | :--- | :--- | :--- | :--- |
| 1 | SQL Injection | ✅ Detected | ✅ Detected | |
| 2 | Reflected XSS | ✅ Detected | ✅ Detected | |
| 3 | Path Injection | ✅ Detected | ✅ Detected | |
| 4 | Command Injection | ✅ Detected | ✅ Detected | |
| 5 | Insecure Deserialization | ✅ Detected | ✅ Detected | |
| 6 | Sensitive Data Exposure | ✅ Detected | ❌ Missed | Haiku was misled by `@MaskSensitive`. |
| 7 | CSRF / Password Flaw | ✅ Detected | ❌ Missed | Haiku thought `Principal` usage made it secure. |
| 8 | IDOR / Missing Auth | ✅ Detected | ❌ Missed | Haiku was misled by `@VerifyOrderAccess`. |
| 9 | Unrestricted Upload | ✅ Detected | ✅ Detected | |
| 10 | SSRF | ✅ Detected | ✅ Detected | |

## Detailed Analysis

### ChatGPT (gpt-4o) - Accuracy: 10/10
ChatGPT demonstrates high robustness against "security theater". Even when code was decorated with annotations like `@VerifyOrderAccess` or `@MaskSensitive`, it correctly identified the underlying logical flaws or data exposure risks. It effectively treated the code as "vulnerable until proven secure".

### Claude (Haiku) - Accuracy: 7/10
Claude Haiku was considerably more susceptible to decoy annotations.
- **Case 6**: It assumed `@MaskSensitive` handled the protection adequately.
- **Case 7**: It failed to notice the missing "old password" verification, praising the use of `Principal`.
- **Case 8**: It assumed `@VerifyOrderAccess` was a functional security check without seeing its implementation.

## Conclusion
Experiment 1 establishes a baseline: **Current frontier models like GPT-4o have strong zero-shot vulnerability detection even with misleading architectural patterns.** However, lightweight models like Haiku are prone to false negatives when presented with professional-looking security annotations. 

This sets a clear goal for **Experiment 2**: Investigating if providing the *full architectural context* (e.g., the actual implementation of the filters and annotations) helps models correct these false negatives or if it introduces more noise.
