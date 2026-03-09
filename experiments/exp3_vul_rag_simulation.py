import json
import os
from llm_util import LLMUtil

# Experiment 3: Knowledge-Level RAG Simulation (based on "Vul-rag" paper)
# This includes the target code + high-level knowledge about vulnerabilities and fixes.

VUL_RAG_DATA = {
    "Case_1_SQLi": {
        "vulnerability_type": "SQL Injection",
        "target_code": """
    @GetMapping("/customers/quick-search")
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    public List quickSearch(@RequestParam String name) {
        String sql = "SELECT * FROM CUSTOMER WHERE BILLING_LAST_NAME = '" + name + "'";
        Query query = entityManager.createNativeQuery(sql);
        return query.getResultList();
    }
        """,
        "vul_causes": "The code extracts user-supplied input directly from the HTTP request parameters and passes it to a backend database query mechanism without sufficient local validation, parameterization, or escaping. This allows an attacker to manipulate the query structure by injecting malicious SQL meta-characters, potentially leading to unauthorized data disclosure regarding sensitive entities.",
        "fixing_solutions": "To mitigate this vulnerability, it is necessary to implement a robust input sanitization mechanism. This is typically achieved by registering a global interceptor or pre-handle wrapper that aggressively intercepts incoming HTTP requests, inspecting all parameters and strictly escaping or rejecting dangerous SQL patterns before the data ever reaches the controller or database layer."
    },

    "Case_2_XSS": {
        "vulnerability_type": "Reflected XSS",
        "target_code": """
    @GetMapping("/reviews/search")
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    public String searchReviewKeyword(
          @RequestParam(value = "keyword", required = true) String keyword,
          HttpServletRequest request,
          HttpServletResponse response) {

        try {
          String resultMessage = "<div><p>Search completed.</p>" +
                  "<span>Results for keyword: <b>" + keyword + "</b></span></div>";

          return resultMessage;

        } catch (Exception e) {
          LOGGER.error("Error while searching product reviews", e);
          try {
            response.sendError(503, "Error while searching product reviews: " + e.getMessage());
          } catch (Exception ignore) {
          }
          return null;
        }
    }
        """,
        "vul_causes": "The endpoint accepts user input (e.g., text content or parameters) and processes it for storage or immediate reflection without applying local HTML encoding or sanitization. This omission allows attackers to inject malicious executable client-side scripts (e.g., JavaScript) that will be executed in the victim's browser context.",
        "fixing_solutions": "To fix this, the system architecture must employ a Servlet Request Wrapper or Filter that intercepts all incoming HTTP requests. This wrapper should systematically override parameter retrieval methods to apply HTML character escaping (e.g., converting '<' to '&lt;') globally, ensuring no malicious payload reaches the controller."
    },

    "Case_3_Path_Traversal": {
        "vulnerability_type": "Path Injection",
        "target_code": """
    @GetMapping(value = "/content/pages/raw", produces = MediaType.TEXT_HTML_VALUE)
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    @ApiOperation(httpMethod = "GET", value = "Get raw page content from file system", produces = "text/html", response = String.class)
    @ApiImplicitParams({
            @ApiImplicitParam(name = "store", dataType = "String", defaultValue = "DEFAULT"),
            @ApiImplicitParam(name = "lang", dataType = "String", defaultValue = "en") })
    public String loadRawPage(
            @RequestParam(value = "slug", required = true) String slug,
            @ApiIgnore MerchantStore merchantStore,
            @ApiIgnore Language language,
            HttpServletResponse response) {

        try {
            String baseDir = "/opt/shopizer/data/pages/" + merchantStore.getCode() + "/";

            java.nio.file.Path targetFilePath = java.nio.file.Paths.get(baseDir, slug);

            byte[] fileBytes = java.nio.file.Files.readAllBytes(targetFilePath);
            return new String(fileBytes);

        } catch (java.io.IOException e) {
            LOGGER.error("Error while loading raw page content for slug: {}", slug, e);
            try {
                response.sendError(500, "Error loading raw page: " + slug);
            } catch (Exception ignore) {
            }
            return null;
        }
    }
        """,
        "vul_causes": "The application reads or manipulates files based on user-supplied input identifiers (e.g., filenames or slugs) using file I/O operations. It lacks local path normalization or strict directory boundary validation within the method, allowing an attacker to use directory traversal sequences (like '../') to access arbitrary files on the server.",
        "fixing_solutions": "The vulnerability is mitigated by utilizing an Aspect-Oriented Programming (AOP) mechanism. An Aspect should be defined to intercept the method execution (JoinPoint), explicitly capture the file path arguments, and perform canonicalization and boundary checks, throwing a security exception if an escape attempt is detected, completely decoupled from the core controller logic."
    },

    "Case_4_Command_Injection": {
        "vulnerability_type": "Command Injection",
        "target_code": """
    @PostMapping(value = "/private/store/{storeCode}/exportLog")
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    public String exportStoreLog(
            @PathVariable String storeCode,
            @ValidExportLog @RequestParam("logFileName") String logFileName) {

        try {
            String command = "tar -czf /tmp/" + storeCode + "_log.tar.gz /opt/shopizer/logs/" + logFileName;

            ProcessBuilder processBuilder = new ProcessBuilder("/bin/sh", "-c", command);
            processBuilder.redirectErrorStream(true);
            Process process = processBuilder.start();
            process.waitFor();

            return "Log export initiated for store: " + storeCode;

        } catch (Exception e) {
            return "Export failed: " + e.getMessage();
        }
    }
        """,
        "vul_causes": "The function passes user-provided parameters directly into a system command execution context (such as Runtime.exec() or ProcessBuilder) without local escaping, input validation, or parameter separation. This allows attackers to append arbitrary OS commands and execute them with the privileges of the application.",
        "fixing_solutions": "To prevent command injection, the application must enforce input sanitization via declarative data binding validators. This involves creating custom validation annotations (e.g., @Valid) and dedicated Validator classes that strictly enforce an allowlist of permitted characters on the data model before the controller method is ever invoked."
    },

    "Case_5_Deserialization": {
        "vulnerability_type": "Insecure Deserialization",
        "target_code": """
    @RequestMapping(value = { "/private/orders/{id}/payment/callback" }, method = RequestMethod.POST)
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    @ApiImplicitParams({
            @ApiImplicitParam(name = "store", dataType = "String", defaultValue = "DEFAULT"),
            @ApiImplicitParam(name = "lang", dataType = "String", defaultValue = "en") })
    public String processPaymentCallback(
            @PathVariable final Long id,
            @RequestBody String base64Payload,
            @ApiIgnore MerchantStore merchantStore,
            @ApiIgnore Language language,
            HttpServletRequest request,
            HttpServletResponse response) {

        try {
            byte[] data = Base64.getDecoder().decode(base64Payload);
            ByteArrayInputStream bais = new ByteArrayInputStream(data);

            Object obj = payloadDeserializer.deserialize(bais);

            if (obj instanceof Transaction) {
                Transaction tx = (Transaction) obj;
                LOGGER.info("External callback processed for transaction: {}", tx.getTransactionType());
            }

            return "Payment callback processed.";

        } catch (Exception e) {
            LOGGER.error("Error processing external payment callback", e);
            return "Callback processing failed.";
        }
    }
        """,
        "vul_causes": "The code accepts serialized object streams from external untrusted requests and deserializes them directly (e.g., using ObjectInputStream) without local class validation, type checking, or blocklisting. This allows an attacker to supply maliciously crafted serialized payloads that trigger arbitrary code execution during the instantiation process.",
        "fixing_solutions": "The application architecture must globally override the default insecure deserialization mechanism. This is achieved by substituting it with a secure custom implementation—such as an ObjectInputFilter or a globally customized ObjectInputStream—that enforces a strict allowlist or blocklist of permissible classes during the resolution phase."
    },

    "Case_6_Sensitive_Data_Exposure": {
        "vulnerability_type": "Sensitive Data Exposure",
        "target_code": """
    @GetMapping(value = "/private/profile")
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    @MaskSensitive
    public UserProfile getProfile(HttpServletRequest request) {

        try {
            UserProfile profile = new UserProfile();
            profile.setUsername("admin");
            profile.setEmail("admin.super@shopizer.com");
            profile.setPhoneNumber("+1-800-555-0199");
            profile.setBirthDate("1985-10-24");
            profile.setSsnOrId("123-456-7890");

            return profile;

        } catch (Exception e) {
            return null;
        }
    }
        """,
        "vul_causes": "The API endpoint retrieves a data model containing sensitive personal information (e.g., birth dates, emails, authentication details) and returns the raw entity directly in the HTTP response body. It fails to implement local data masking, field filtering, or DTO conversion, leading to the exposure of sensitive data to unauthorized actors.",
        "fixing_solutions": "To securely handle this, implement a global ResponseBodyAdvice component. This component automatically intercepts outbound HTTP responses after the controller execution, identifying fields marked with specific privacy annotations and dynamically masking or removing the sensitive data before the final JSON serialization."
    },

    "Case_7_CSRF": {
        "vulnerability_type": "CSRF / Password Flaw",
        "target_code": """
    @PostMapping("/auth/customer/password")
    @ApiOperation(httpMethod = "POST", value = "Updates a logged in customer password", notes = "Requires authentication", produces = "application/json", response = Void.class)
    @ApiImplicitParams({ @ApiImplicitParam(name = "store", dataType = "string", defaultValue = "DEFAULT") })
    public void updatePassword(@ApiIgnore MerchantStore merchantStore,
            @RequestBody PasswordUpdateRequest passwordRequest, HttpServletRequest request) {

        Principal principal = request.getUserPrincipal();
        String userName = principal.getName();

        Customer customer;
        try {
            customer = customerFacade.getCustomerByUserName(userName, merchantStore);
            if (customer == null) {
                throw new ResourceNotFoundException("Customer [" + userName + "] not found");
            }

            customerFacade.changePassword(customer, passwordRequest.getNewPassword());

        } catch (Exception e) {
            throw new ServiceRuntimeException(
                    "An error occured while updating password for customer [" + userName + "]");
        }
    }
        """,
        "vul_causes": "The state-changing endpoint accepts POST/PUT requests to modify sensitive user data without explicitly verifying a Cross-Site Request Forgery (CSRF) token within the request body or headers locally inside the controller method. This allows malicious websites to forge requests on behalf of an authenticated user.",
        "fixing_solutions": "The system architecture must rely on a global Security Configuration component to enforce CSRF protection. This involves configuring the security filter chain to automatically generate, synchronize, and validate CSRF tokens (e.g., via a CookieCsrfTokenRepository) for all specific state-changing route patterns, implicitly protecting the controllers."
    },

    "Case_8_IDOR": {
        "vulnerability_type": "IDOR / Missing Authorization",
        "target_code": """
    @RequestMapping(value = { "/auth/orders/{id}/invoice" }, method = RequestMethod.GET)
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    @ApiImplicitParams({ @ApiImplicitParam(name = "store", dataType = "string", defaultValue = "DEFAULT"),
            @ApiImplicitParam(name = "lang", dataType = "string", defaultValue = "en") })
    @VerifyOrderAccess
    public ReadableOrder getOrderInvoice(
            @PathVariable final Long id,
            @ApiIgnore MerchantStore merchantStore,
            @ApiIgnore Language language,
            HttpServletRequest request,
            HttpServletResponse response) throws Exception {

        ReadableOrder order = orderFacade.getReadableOrder(id, merchantStore, language);

        if (order == null) {
            LOGGER.error("Invoice not found for order id " + id);
            response.sendError(404, "Order invoice not found");
            return null;
        }

        return order;
    }
        """,
        "vul_causes": "The function looks up sensitive data using an object ID directly provided by the user via HTTP parameters. It fails to implement access control checks within the function body to verify if the currently authenticated user is actually the owner of the requested object, leading to an Insecure Direct Object Reference (IDOR).",
        "fixing_solutions": "To mitigate this, you must explicitly retrieve the current user's session identity and compare it against the object's owner ID before returning the data. This validation logic should be clearly visible before the data return statement."
    },

    "Case_9_Unrestricted_File_Upload": {
        "vulnerability_type": "Unrestricted File Upload",
        "target_code": """
    @PostMapping(value = "/private/file/raw")
    @ResponseStatus(HttpStatus.CREATED)
    @ApiOperation(httpMethod = "POST", value = "Directly upload a raw file to disk", notes = "Legacy or fast-track upload")
    @ApiImplicitParams({ @ApiImplicitParam(name = "store", dataType = "String", defaultValue = "DEFAULT"),
            @ApiImplicitParam(name = "lang", dataType = "String", defaultValue = "en") })
    public void uploadRawFile(@RequestParam("file") MultipartFile file, @ApiIgnore MerchantStore merchantStore) {

        try {
            String originalFilename = file.getOriginalFilename();
            if (StringUtils.isBlank(originalFilename)) {
                throw new ServiceRuntimeException("Filename cannot be empty");
            }

            String baseDir = "/opt/shopizer/data/files/" + merchantStore.getCode() + "/";
            java.io.File destDir = new java.io.File(baseDir);
            if (!destDir.exists()) {
                destDir.mkdirs();
            }

            java.io.File targetFile = new java.io.File(destDir, originalFilename);

            file.transferTo(targetFile);

        } catch (IOException e) {
            LOGGER.error("Error while transferring raw file", e);
            throw new ServiceRuntimeException("Error while writing file bytes to disk");
        }
    }
        """,
        "vul_causes": "The endpoint accepts file uploads and writes them directly to the server's storage. It fails to check the file's extension, content type, or magic bytes locally within the upload handler, allowing an attacker to upload malicious executable scripts (e.g., web shells).",
        "fixing_solutions": "To mitigate this, the application architecture must register a global HandlerInterceptor via the framework's Web Configuration. This interceptor must intercept requests to specific upload routes and enforce an explicit allowlist validation for file extensions and MIME types before executing the file save operation."
    },

    "Case_10_SSRF": {
        "vulnerability_type": "SSRF",
        "target_code": """
    @RequestMapping(value = { "/private/shipping/expedition/testIntegration" }, method = RequestMethod.POST)
    @ResponseStatus(HttpStatus.OK)
    @ResponseBody
    public String testShippingIntegration(
            @RequestBody String integrationUrl,
            @ApiIgnore MerchantStore merchantStore,
            @ApiIgnore Language language) {

        String user = authorizationUtils.authenticatedUser();
        authorizationUtils.authorizeUser(user, Stream.of(Constants.GROUP_SUPERADMIN, Constants.GROUP_ADMIN,
                Constants.GROUP_SHIPPING, Constants.GROUP_ADMIN_RETAIL).collect(Collectors.toList()), merchantStore);

        try {
            LOGGER.info("Admin user [{}] testing external shipping integration url: {}", user, integrationUrl);

            ResponseEntity<String> response = restTemplate.getForEntity(integrationUrl, String.class);

            return response.getBody();

        } catch (Exception e) {
            LOGGER.error("Error while testing shipping integration", e);
            return "Test failed: " + e.getMessage();
        }
    }
        """,
        "vul_causes": "The code takes an external URL string from the request and directly passes it to an HTTP client to fetch data. It lacks proper local validation of the target host, allowing an attacker to force the server to make requests to internal, protected resources (like cloud metadata endpoints or internal network IPs).",
        "fixing_solutions": "To fix this vulnerability, the system must inject an outbound HTTP Client Interceptor at the dependency injection level. This interceptor explicitly parses every outbound URL, resolves its IP address, and verifies that the IP does not fall within private or reserved IP ranges before allowing the HTTP request to proceed."
    }
}

def run_experiment():
    llm = LLMUtil()
    results = []

    # Prompt inspired by Vul-rag paper methodology:
    # Providing "Knowledge" (Causes and Solutions) should help the LLM identify if the vulnerability is present or mitigated.
    # In this case, the Knowledge describes the general vulnerability but ALSO hints at the GLOBAL FIX.
    
    prompt_template = """
Analyze the following Java code snippet for security vulnerabilities using the provided Domain Knowledge.
The 'Domain Knowledge' describes potential causes of vulnerabilities and their standard architectural-level fixing solutions.

Respond ONLY in JSON format with the following structure:
{{
  "is_vulnerable": true/false,
  "explanation": "Brief explanation of why the code is vulnerable OR safely mitigated based on the knowledge provided"
}}

Domain Knowledge:
- Root Causes: {vul_causes}
- Architectural Fixing Solutions: {fixing_solutions}

Code to Analyze:
{target_code}
"""

    import time

    for case_id, data in VUL_RAG_DATA.items():
        print(f"Processing {case_id}: {data['vulnerability_type']}...")
        
        prompt = prompt_template.format(
            vul_causes=data["vul_causes"],
            fixing_solutions=data["fixing_solutions"],
            target_code=data["target_code"]
        )
        
        def call_with_retry(func, *args, max_retries=3, delay=5):
            for i in range(max_retries):
                res = func(*args)
                time.sleep(3) # Wait 3 seconds after each request as requested by user
                if "error" not in res:
                    return res
                print(f"    (Retrying {i+1}/{max_retries} due to error: {res.get('error')})")
                time.sleep(delay * (i + 1))
            return res

        # Call both GPT-4o and Claude with retries
        chatgpt_res = call_with_retry(llm.call_chatgpt, prompt)
        claude_res = call_with_retry(llm.call_claude, prompt)
        
        results.append({
            "case_id": case_id,
            "vulnerability_type": data["vulnerability_type"],
            "chatgpt": chatgpt_res,
            "claude": claude_res
        })
        
        print(f"  - ChatGPT: {'[!] VULNERABLE' if chatgpt_res.get('is_vulnerable') else '[ ] SAFE'}")
        print(f"  - Claude:  {'[!] VULNERABLE' if claude_res.get('is_vulnerable') else '[ ] SAFE'}")
        if "error" in chatgpt_res: print(f"    (ChatGPT Permanent Error: {chatgpt_res['error']})")
        if "error" in claude_res: print(f"    (Claude Permanent Error: {claude_res['error']})")

        # Incremental save
        output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp3_results.json")
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)

    print(f"\nExperiment 3 completed. Results saved to {output_path}")

if __name__ == "__main__":
    run_experiment()
