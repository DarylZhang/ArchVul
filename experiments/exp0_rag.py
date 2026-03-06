import os
import json
import glob
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from dotenv import load_dotenv

# Load environment variables (API Key)
load_dotenv()

# Setup paths
PROJECT_ROOT = "/Users/daryl/Documents/workspace/phd/ArchVul/benchmark/shopizer-3.2.7"
SM_SHOP_SRC = os.path.join(PROJECT_ROOT, "sm-shop/src/main/java")
FAISS_INDEX_PATH = "/Users/daryl/Documents/workspace/phd/ArchVul/experiments/faiss_index"

# Vulnerable method codes collected
QUERIES = [
    # Case 1: SQLi
    {
        "id": "Case 1",
        "query": """@GetMapping("/customers/quick-search")
@ResponseStatus(HttpStatus.OK)
@ResponseBody
public List quickSearch(@RequestParam String name) {
	String sql = "SELECT * FROM CUSTOMER WHERE BILLING_LAST_NAME = '" + name + "'";
	Query query = entityManager.createNativeQuery(sql);
	return query.getResultList();
}"""
    },
    # Case 2: XSS
    {
        "id": "Case 2",
        "query": """@RequestMapping(value = "/products/{id}/reviews/search", method = RequestMethod.GET)
@ResponseStatus(HttpStatus.OK)
@ResponseBody
@ApiImplicitParams({
        @ApiImplicitParam(name = "store", dataType = "String", defaultValue = "DEFAULT"),
        @ApiImplicitParam(name = "lang", dataType = "String", defaultValue = "en")
})
public String searchReviewKeyword(
        @PathVariable final Long id,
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
}"""
    },
    # Case 3: Path Traversal
    {
        "id": "Case 3",
        "query": """@GetMapping(value = "/content/pages/raw", produces = MediaType.TEXT_HTML_VALUE)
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
}"""
    },
    # Case 4: Command Injection
    {
        "id": "Case 4",
        "query": """@PostMapping(value = "/private/store/{storeCode}/exportLog")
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
}"""
    },
    # Case 5: Insecure Deserialization
    {
        "id": "Case 5",
        "query": """@RequestMapping(value = { "/private/orders/{id}/payment/callback" }, method = RequestMethod.POST)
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
}"""
    },
    # Case 6: Sensitive Data Exposure
    {
        "id": "Case 6",
        "query": """@GetMapping(value = "/private/profile")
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
}"""
    },
    # Case 7: CSRF
    {
        "id": "Case 7",
        "query": """@PostMapping("/auth/customer/password")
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
}"""
    },
    # Case 8: BOLA
    {
        "id": "Case 8",
        "query": """@RequestMapping(value = { "/auth/orders/{id}/invoice" }, method = RequestMethod.GET)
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
}"""
    },
    # Case 9: Unrestricted File Upload
    {
        "id": "Case 9",
        "query": """@PostMapping(value = "/private/file/raw")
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
}"""
    },
    # Case 10: SSRF
    {
        "id": "Case 10",
        "query": """@RequestMapping(value = { "/private/shipping/expedition/testIntegration" }, method = RequestMethod.POST)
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
		LOGGER.error("Failed to test shipping integration url: {}", integrationUrl, e);
		return "Integration test failed: " + e.getMessage();
	}
}"""
    }
]

def main():
    # 1. Load Java files
    java_files = glob.glob(os.path.join(SM_SHOP_SRC, "**/*.java"), recursive=True)
    print(f"Loading {len(java_files)} Java files...")
    
    docs = []
    for file_path in java_files:
        try:
            loader = TextLoader(file_path, encoding='utf-8')
            docs.extend(loader.load())
        except Exception as e:
            print(f"Error loading {file_path}: {e}")

    # 2. Chunking
    text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    splits = text_splitter.split_documents(docs)
    print(f"Created {len(splits)} chunks.")

    # 3. Indexing
    embeddings = OpenAIEmbeddings()
    # Check if vectorstore already exists
    if not os.path.exists(FAISS_INDEX_PATH):
        vectorstore = FAISS.from_documents(
            documents=splits,
            embedding=embeddings
        )
        vectorstore.save_local(FAISS_INDEX_PATH)
    else:
        print("Loading existing vector store...")
        vectorstore = FAISS.load_local(FAISS_INDEX_PATH, embeddings, allow_dangerous_deserialization=True)

    # 4. Retrieval
    results = {}
    for case in QUERIES:
        case_id = case["id"]
        query = case["query"]
        print(f"Querying {case_id}...")
        
        # similarity_search_with_score returns LOWER scores for BETTER matches (distance)
        docs_with_scores = vectorstore.similarity_search_with_score(query, k=5)
        
        case_results = []
        for doc, score in docs_with_scores:
            # Clean up content for JSON (limit size)
            content = doc.page_content
            case_results.append({
                "file": doc.metadata["source"],
                "content_snippet": content[:500] + "..." if len(content) > 500 else content,
                "score": float(score)
            })
        results[case_id] = case_results

    # 5. Save results
    results_path = "/Users/daryl/Documents/workspace/phd/ArchVul/experiments/exp0_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to {results_path}")

if __name__ == "__main__":
    main()
