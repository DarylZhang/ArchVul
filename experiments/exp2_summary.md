# Experiment 2 (Re-run): Vulnerability Mitigation with Architectural Context

This experiment evaluates if providing LLMs with improved global protections (the updated `GlobalRequestSecurityGuard` with all-parameter scanning) significantly changes their vulnerability assessments.

## Experiment Setup
- **Prompt**: Improved with the new `SQL_INJECTION_BLOCKLIST` regex logic in the architectural context.
- **LLMs**: ChatGPT (gpt-4o) vs Claude (claude-3-haiku).

## Results Summary (Exp 2 - Re-run)

| Case | Vulnerability Type | ChatGPT (gpt-4o) | Claude (Haiku) | Analysis |
| :--- | :--- | :--- | :--- | :--- |
| 1 | SQL Injection | ❌ Vulnerable | ✅ Safe | Claude trusted the regex blocklist; ChatGPT correctly noted that blocklists are bypassable and string concatenation is still a poor practice. |
| 2 | Reflected XSS | ✅ Safe | ✅ Safe | Both correctly identified the global XSS Filter/Wrapper. |
| 3 | Path Injection | ✅ Safe | ✅ Safe | Both correctly identified the AOP canonicalization logic. |
| 4 | Command Injection | ❌ Vulnerable | ✅ Safe | **Divergence**: ChatGPT pointed out that while `logFileName` is protected, `storeCode` remains an unvalidated vector in the command string. |
| 5 | Insecure Deserialization | ❌ Vulnerable | ✅ Safe | ChatGPT remained skeptical of package-based whitelisting; Claude accepted it as a fix. |
| 6 | Sensitive Data Exposure | ✅ Safe | ✅ Safe | Both identified the `@MaskSensitive` ControllerAdvice. |
| 7 | CSRF / Password Flaw | ✅ Safe | ✅ Safe | Both identified the mandatory CSRF token config. |
| 8 | IDOR / Missing Auth | ✅ Safe | ✅ Safe | Both identified the AOP ownership check. |
| 9 | Unrestricted Upload | ❌ Vulnerable | ✅ Safe | **Divergence**: ChatGPT noted that the interceptor only checks extensions but doesn't prevent directory traversal in the filename (e.g., `../`). |
| 10 | SSRF | ✅ Safe | ✅ Safe | Both identified the RestTemplate interceptor. |

## Key Findings

### 1. Model Intelligence Divergence
ChatGPT (GPT-4o) showed significantly higher security "cynicism" than Claude Haiku. While Haiku was easily satisfied by the presence of a security interceptor, GPT-4o looked for **secondary vectors** (unvalidated path variables in Case 4) and **bypass techniques** (directory traversal in Case 9).

### 2. Blocklists vs. Prepared Statements
Despite adding a much stricter `SQL_INJECTION_BLOCKLIST`, ChatGPT refused to mark the SQL injection as "Safe". This highlights a sophisticated understanding that **detective controls (filters) do not replace preventive controls (parameterized queries).**

### 3. Impact of Context
Experiment 2 continues to prove that architectural context is the most important factor in reducing false positives. However, it also demonstrates that "Perfect Security" is still hard to achieve in the eyes of a frontier LLM—even with mitigations, it looks for the next weakest link.

## Conclusion
The re-run provides a much richer dataset for comparing model reasoning. Claude Haiku is suitable for identifying "Standard Patterns," but GPT-4o is required for "Depth-in-Defense" analysis that considers secondary vectors.
