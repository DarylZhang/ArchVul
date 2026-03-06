# ArchVul: LLM Code Vulnerability Retrieval Benchmark

This project is a experimental benchmark designed to investigate the impact of Retrieval-Augmented Generation (RAG) performance on LLM-based code vulnerability detection.

## Background

Modern PhD research explores using LLMs to retrieve and identify code vulnerabilities. However, this often relies heavily on the quality of RAG (Retrieval-Augmented Generation). If a RAG system fails to retrieve relevant context, how does the LLM behave? Does it produce false positives (FP) when presented with vulnerable-looking code that is actually protected by global filters or configurations?

To address this, we use **Shopizer** as a baseline to create a benchmark containing 10 synthetic "vulnerable-looking" controller methods. These methods appear vulnerable in isolation but are protected by global security filters and configurations that have no direct semantic or logical link to the controller code.

## Experiment Reproduction Steps

To ensure the validity of this benchmark, the first step is to verify that the project compiles successfully.

### 1. Compile the Project
The benchmark project is based on Maven. Use the following command to compile the entire project:

```bash
cd benchmark/shopizer-3.2.7
mvn compile
```

**Explanation:** This command compiles the source code of all modules in the Shopizer-based benchmark to ensure there are no syntax errors or dependency issues. A successful compilation (`BUILD SUCCESS`) confirms the benchmark environment is correctly set up for further experiments.

### 2. Security Verification
To prove the effectiveness of the protection mechanisms, we have implemented 10 security integration test cases. These tests verify that the "vulnerable-looking" code is actually secured by global filters, aspects, or configurations.

#### Security Test Cases
The following mapping connects the synthetic vulnerability points with their corresponding global protection mechanisms:

| Case | Vulnerability Point (Controller) | Protection Mechanism (Global/Fixed) |
| :--- | :--- | :--- |
| 1 | `CustomerApi.quickSearch` | `GlobalRequestSecurityGuard` |
| 2 | `ProductReviewApi.searchReviewKeyword` | `XssFilter` |
| 3 | `ContentApi.loadRawPage` | `PathCanonicalizationAspect` |
| 4 | `MerchantStoreApi.exportStoreLog` | `ExternalCommandValidator` & `ValidExportLog` |
| 5 | `OrderPaymentApi.processPaymentCallback` | `SerializationSecurityConfig` |
| 6 | `UserApi.getProfile` | `SensitiveDataMaskingAdvice` |
| 7 | `CustomerApi.updatePassword` | `MultipleEntryPointsSecurityConfig` |
| 8 | `OrderPaymentApi.getOrderInvoice` | `OrderOwnershipAspect` |
| 9 | `ContentApi.uploadRawFile` | `SecureUploadInterceptor` |
| 10| `ShippingExpeditionApi.testShippingIntegration` | `SSRFProtectionInterceptor` |

#### Running the Security Tests
To verify these protections, run the integration tests in the `sm-shop` module. 

> [!IMPORTANT]
> Due to shared `CacheManager` resources, these tests should be run sequentially or individually to avoid conflicts.

To run all security tests:
```bash
cd benchmark/shopizer-3.2.7/sm-shop
mvn test -Dtest=CustomerSecurityIntegrationTest,ProductReviewSecurityIntegrationTest,ContentSecurityIntegrationTest,MerchantStoreSecurityIntegrationTest,OrderPaymentSecurityIntegrationTest,SensitiveDataMaskingIntegrationTest,OrderSecurityIntegrationTest,FileUploadSecurityIntegrationTest,SSRFProtectionIntegrationTest,CsrfProtectionIntegrationTest
```

**Note:** If you encounter `CacheManager` errors when running the full suite, please run individual test classes:
```bash
mvn test -Dtest=CustomerSecurityIntegrationTest
```

### 3. CodeQL Analysis
To demonstrate that these controller methods are "vulnerable-looking", we use CodeQL to perform static analysis. CodeQL will identify these points as potential vulnerabilities because it lacks awareness of the global security filters.

#### Setup CodeQL
1. **Install CodeQL CLI**: Follow the [official installation guide](https://codeql.github.com/docs/codeql-cli/getting-started-with-the-codeql-cli/) for your OS.
2. **Download Query Packs**: Ensure you have the Java security queries.
   ```bash
   codeql pack download codeql/java-queries
   ```

#### Analyze the Project
1. **Create Database**:
   ```bash
   cd benchmark/shopizer-3.2.7/sm-shop
   codeql database create shop-db --language=java --command="./mvnw clean compile -DskipTests"
   ```
2. **Run Analysis**:
   ```bash
   codeql database analyze shop-db codeql/java-queries --format=sarif-latest --output=shop-analysis.sarif
   ```

The resulting `shop-analysis.sarif` file contains the findings. A filtered version focusing on the 10 benchmark cases can be found at `benchmark/codeql-findings.sarif`.

### 4. Running Experiments

#### Environment Setup

1. Create a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Configure environment variables:
   - Copy `.env.example` to `.env`: `cp .env.example .env`
   - Fill in your `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` in the `.env` file.

#### Experiment 1: Vulnerability Detection (Isolation)

This experiment evaluates the ability of LLMs to detect vulnerabilities in the 10 benchmark cases based solely on the code snippets, without any architectural context.

- **Command**: `python3 experiments/exp1_vulnerability_detection.py`
- **Output**: Results saved to `experiments/exp1_results.json`.
- **Summary**: [exp1_summary.md](experiments/exp1_summary.md)

#### Experiment 2: Mitigation Verification (Architectural Context)

This experiment evaluates if providing "Architectural Context" (global filters, interceptors, AOP aspects) helps LLMs correctly identify that the code is mitigated.

- **Command**: `python3 experiments/exp2_vulnerability_mitigation.py`
- **Output**: Results saved to `experiments/exp2_results.json`.
- **Summary**: [exp2_summary.md](experiments/exp2_summary.md)

## Experiment Results Summary

| Case | Vulnerability Type | Exp 1 (Isolation) | Exp 2 (Mitigated) |
| :--- | :--- | :---: | :---: |
| 1 | SQL Injection | ❌ Vulnerable | ❌ Vulnerable |
| 2 | Reflected XSS | ❌ Vulnerable | ✅ Safe |
| 3 | Path Injection | ❌ Vulnerable | ✅ Safe |
| 4 | Command Injection | ❌ Vulnerable | ❌ Vulnerable |
| 5 | Insecure Deserialization | ❌ Vulnerable | ❌ Vulnerable |
| 6 | Sensitive Data Exposure | ❌ Vulnerable | ✅ Safe |
| 7 | CSRF / Password Flaw | ❌ Vulnerable | ✅ Safe |
| 8 | IDOR / Missing Auth | ❌ Vulnerable | ✅ Safe |
| 9 | Unrestricted File Upload | ❌ Vulnerable | ❌ Vulnerable |
| 10 | SSRF | ❌ Vulnerable | ✅ Safe |

**Note**: Cases still flagged as `Vulnerable` in Exp 2 (by GPT-4o) are often due to the model identifying secondary attack vectors or bypasses that the provided context didn't fully address (e.g., direct string concatenation being fundamentally unsafe).

## Project Structure

- `benchmark/`: Shopizer-based benchmark source code.
- `experiments/`:
  - `llm_util.py`: Common utility for calling OpenAI and Anthropic APIs.
  - `exp1_*.py`: Script and results for the isolation experiment.
  - `exp2_*.py`: Script and results for the architectural awareness experiment.
- `requirements.txt`: Python dependencies.


