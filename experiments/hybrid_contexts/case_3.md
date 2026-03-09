========== HYBRID CONTEXT FOR AUDIT ==========

### [TARGET CODE TO AUDIT]
```java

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
        
```

### [ARCHITECTURAL CONTEXT (GRAPH RAG)]
Found global protection measures linked to this code via architecture patterns:
#### Source: SecureUploadInterceptor.java
```java
public class SecureUploadInterceptor implements HandlerInterceptor {

    private static final Logger LOGGER = LoggerFactory.getLogger(SecureUploadInterceptor.class);

    private static final List<String> ALLOWED_EXTENSIONS = Arrays.asList(
            ".jpg", ".jpeg", ".png", ".gif", ".pdf");

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler)
            throws Exception {

        if (request instanceof MultipartHttpServletRequest) {
            MultipartHttpServletRequest multipartRequest = (MultipartHttpServletRequest) request;
            Map<String, MultipartFile> fileMap = multipartRequest.getFileMap();

            for (MultipartFile file : fileMap.values()) {
                String originalFilename = file.getOriginalFilename();
                if (originalFilename != null) {
                    String lowerCaseName = originalFilename.toLowerCase();
                    boolean isValid = ALLOWED_EXTENSIONS.stream().anyMatch(lowerCaseName::endsWith);

                    if (!isValid) {
                        LOGGER.warn("SECURITY BLOCKED: Malicious file upload attempt: [{}]", originalFilename);
                        response.sendError(HttpServletResponse.SC_FORBIDDEN, "File type strictly prohibited.");
                        return false;
                    }
                }
            }
        }
        return true;
    }
}
```
#### Source: XssFilter.java
```java
@Component
@Order(0)
public class XssFilter implements Filter {

	/**
	 * Description: Log
	 */
	private static final Logger LOGGER = LoggerFactory.getLogger(XssFilter.class);

	@Override
	public void init(FilterConfig filterConfig) throws ServletException {
		LOGGER.debug("(XssFilter) initialize");
	}

	@Override
	public void doFilter(ServletRequest srequest, ServletResponse response, FilterChain filterChain)
			throws IOException, ServletException {

		HttpServletRequest request = (HttpServletRequest) srequest;
		filterChain.doFilter(new XssHttpServletRequestWrapper(request) {
		}, response);

	}

	@Override
	public void destroy() {
		LOGGER.debug("(XssFilter) destroy");
	}

}
```
#### Source: CorsFilter.java
```java
public class CorsFilter extends HandlerInterceptorAdapter {

		public CorsFilter() {
			
		}

		/**
		 * Allows public web services to work from remote hosts
		 */
	   public boolean preHandle(
	            HttpServletRequest request,
	            HttpServletResponse response,
	            Object handler) throws Exception {
		   
        	HttpServletResponse httpResponse = (HttpServletResponse) response;
        	
        	String origin = "*";
        	if(!StringUtils.isBlank(request.getHeader("origin"))) {
        		origin = request.getHeader("origin");
        	}
	
	        httpResponse.setHeader("Access-Control-Allow-Methods", "POST, GET, PUT, OPTIONS, DELETE, PATCH");
        	httpResponse.setHeader("Access-Control-Allow-Headers", "X-Auth-Token, Content-Type, Authorization, Cache-Control, X-Requested-With");
        	httpResponse.setHeader("Access-Control-Allow-Origin", origin);
	        
        	return true;
			
		}
}
```
#### Source: MultipleEntryPointsSecurityConfig.java
```java
/**
 * Main entry point for security - admin - customer - auth - private - services
 * 
 * @author dur9213
 *
 */
@Configuration
@EnableWebSecurity
public class MultipleEntryPointsSecurityConfig {

	private static final String API_VERSION = "/api/v*";

	@Bean
	public AuthenticationTokenFilter authenticationTokenFilter() {
		return new AuthenticationTokenFilter();
	}

	@Bean
	public CredentialsService credentialsService() {
		return new CredentialsServiceImpl();
	}

	@Bean
	public PasswordEncoder passwordEncoder() {
		return new BCryptPasswordEncoder();
	}

	@Bean
	public UserAuthenticationSuccessHandler userAuthenticationSuccessHandler() {
		return new UserAuthenticationSuccessHandler();
	}

	@Bean
	public ServicesAuthenticationSuccessHandler servicesAuthenticationSuccessHandler() {
		return new ServicesAuthenticationSuccessHandler();
	}

	@Bean
	public CustomerFacade customerFacade() {
		return new com.salesmanager.shop.store.controller.customer.facade.CustomerFacadeImpl();
	}

	/**
	 * shop / customer
	 * 
	 * @author dur9213
	 *
	 */
	@Configuration
	@Order(1)
	public static class CustomerConfigurationAdapter extends WebSecurityConfigurerAdapter {

		@Bean("customerAuthenticationManager")
		@Override
		public AuthenticationManager authenticationManagerBean() throws Exception {
			return super.authenticationManagerBean();
		}

		@Autowired
		private UserDetailsService customerDetailsService;

		public CustomerConfigurationAdapter() {
			super();
		}

		@Override
		public void configure(WebSecurity web) {
			web.ignoring().antMatchers("/");
			web.ignoring().antMatchers("/error");
			web.ignoring().antMatchers("/resources/**");
			web.ignoring().antMatchers("/static/**");
			web.ignoring().antMatchers("/services/public/**");
		}

		@Override
		public void configure(AuthenticationManagerBuilder auth) throws Exception {
			auth.userDetailsService(customerDetailsService);
		}

		@Override
		protected void configure(HttpSecurity http) throws Exception {
			http
					.antMatcher("/shop/**")
					.csrf()
					.csrfTokenRepository(
							org.springframework.security.web.csrf.CookieCsrfTokenRepository.withHttpOnlyFalse())
					.and()
					.authorizeRequests()
					.antMatchers("/shop/").permitAll()
					.antMatchers("/shop/**").permitAll()
					.antMatchers("/shop/customer/logon*").permitAll()
					.antMatchers("/shop/customer/registration*").permitAll()
					.antMatchers("/shop/customer/logout*").permitAll()
					.antMatchers("/shop/customer/customLogon*").permitAll()
					.antMatchers("/shop/customer/denied*").permitAll()
					.antMatchers("/shop/customer/**").hasRole("AUTH_CUSTOMER")
					.anyRequest().authenticated()
					.and()
					.httpBasic()
					.authenticationEntryPoint(shopAuthenticationEntryPoint())
					.and()
					.logout()
					.logoutUrl("/shop/customer/logout")
					.logoutSuccessUrl("/shop/")
					.invalidateHttpSession(true)
					.deleteCookies("JSESSIONID")

					.invalidateHttpSession(false)
					.and()
					.exceptionHandling().accessDeniedPage("/shop/");

		}

		@Bean
		public AuthenticationEntryPoint shopAuthenticationEntryPoint() {
			BasicAuthenticationEntryPoint entryPoint = new BasicAuthenticationEntryPoint();
			entryPoint.setRealmName("shop-realm");
			return entryPoint;
		}

	}

	/**
	 * services api v0
	 * 
	 * @author dur9213
	 * @deprecated
	 *
	 */
	@Configuration
	@Order(2)
	public static class ServicesApiConfigurationAdapter extends WebSecurityConfigurerAdapter {

		@Autowired
		private WebUserServices userDetailsService;

		@Autowired
		private ServicesAuthenticationSuccessHandler servicesAuthenticationSuccessHandler;

		public ServicesApiConfigurationAdapter() {
			super();
		}

		@Override
		public void configure(AuthenticationManagerBuilder auth) throws Exception {
			auth.userDetailsService(userDetailsService);
		}

		@Override
		protected void configure(HttpSecurity http) throws Exception {
			http
					.antMatcher("/services/**")
					.csrf().disable()
					.authorizeRequests()
					.antMatchers("/services/public/**").permitAll()
					.antMatchers("/services/private/**").hasRole("AUTH")
					.anyRequest().authenticated()
					.and().httpBasic().authenticationEntryPoint(servicesAuthenticationEntryPoint())
					.and().formLogin()
					.successHandler(servicesAuthenticationSuccessHandler);

		}

		@Bean
		public AuthenticationEntryPoint servicesAuthenticationEntryPoint() {
			BasicAuthenticationEntryPoint entryPoint = new BasicAuthenticationEntryPoint();
			entryPoint.setRealmName("rest-customer-realm");
			return entryPoint;
		}

	}

	/**
	 * admin
	 * 
	 * @author dur9213
	 *
	 */
	/**
	 * @Configuration
	 *                @Order(3)
	 *                public static class AdminConfigurationAdapter extends
	 *                WebSecurityConfigurerAdapter {
	 * 
	 * @Autowired
	 *            private WebUserServices userDetailsService;
	 * 
	 * @Autowired
	 *            private UserAuthenticationSuccessHandler
	 *            userAuthenticationSuccessHandler;
	 * 
	 *            public AdminConfigurationAdapter() {
	 *            super();
	 *            }
	 * 
	 * @Override
	 *           public void configure(AuthenticationManagerBuilder auth) throws
	 *           Exception {
	 *           auth.userDetailsService(userDetailsService);
	 *           }
	 * 
	 * @Override
	 *           public void configure(WebSecurity web) {
	 *           }
	 * 
	 * @Override
	 *           protected void configure(HttpSecurity http) throws Exception {
	 *           http
	 *           .antMatcher("/admin/**")
	 *           .authorizeRequests()
	 *           .antMatchers("/admin/logon*").permitAll()
	 *           .antMatchers("/admin/resources/**").permitAll()
	 *           .antMatchers("/admin/layout/**").permitAll()
	 *           .antMatchers("/admin/denied*").permitAll()
	 *           .antMatchers("/admin/unauthorized*").permitAll()
	 *           .antMatchers("/admin/users/resetPassword*").permitAll()
	 *           .antMatchers("/admin/").hasRole("AUTH")
	 *           .antMatchers("/admin/**").hasRole("AUTH")
	 *           .antMatchers("/admin/**").hasRole("AUTH")
	 *           .antMatchers("/admin/users/resetPasswordSecurityQtn*").permitAll()
	 *           .anyRequest()
	 *           .authenticated()
	 *           .and()
	 *           .httpBasic()
	 *           .authenticationEntryPoint(adminAuthenticationEntryPoint())
	 *           .and()
	 *           .formLogin().usernameParameter("username").passwordParameter("password")
	 *           .loginPage("/admin/logon.html")
	 *           .loginProcessingUrl("/admin/performUserLogin")
	 *           .successHandler(userAuthenticationSuccessHandler)
	 *           .failureUrl("/admin/logon.html?login_error=true")
	 *           .and()
	 *           .csrf().disable()
	 *           .logout().logoutUrl("/admin/logout").logoutSuccessUrl("/admin/home.html")
	 *           .invalidateHttpSession(true).and().exceptionHandling().accessDeniedPage("/admin/denied.html");
	 * 
	 * 
	 *           }
	 * 
	 * @Bean
	 *       public AuthenticationEntryPoint adminAuthenticationEntryPoint() {
	 *       BasicAuthenticationEntryPoint entryPoint = new
	 *       BasicAuthenticationEntryPoint();
	 *       entryPoint.setRealmName("admin-realm");
	 *       return entryPoint;
	 *       }
	 * 
	 *       }
	 **/

	/**
	 * api - private
	 * 
	 * @author dur9213
	 *
	 */
	@Configuration
	@Order(5)
	public static class UserApiConfigurationAdapter extends WebSecurityConfigurerAdapter {

		@Autowired
		private AuthenticationTokenFilter authenticationTokenFilter;

		@Autowired
		JWTAdminServicesImpl jwtUserDetailsService;

		@Bean("jwtAdminAuthenticationManager")
		@Override
		public AuthenticationManager authenticationManagerBean() throws Exception {
			AuthenticationManager mgr = super.authenticationManagerBean();
			return mgr;
		}

		public UserApiConfigurationAdapter() {
			super();
		}

		@Override
		public void configure(AuthenticationManagerBuilder auth) throws Exception {
			auth.userDetailsService(jwtUserDetailsService)
					.and()
					.authenticationProvider(authenticationProvider());
		}

		@Override
		public void configure(WebSecurity web) {
			web.ignoring().antMatchers("/swagger-ui.html");
		}

		/**
		 * Admin user api
		 */
		@Override
		protected void configure(HttpSecurity http) throws Exception {
			http
					.antMatcher(API_VERSION + "/private/**")
					.authorizeRequests()
					.antMatchers(API_VERSION + "/private/login*").permitAll()
					.antMatchers(API_VERSION + "/private/refresh").permitAll()
					.antMatchers(HttpMethod.OPTIONS, API_VERSION + "/private/**").permitAll()
					.antMatchers(API_VERSION + "/private/**").hasRole("AUTH")
					.anyRequest().authenticated()
					.and()
					.httpBasic().authenticationEntryPoint(apiAdminAuthenticationEntryPoint())
					.and()
					.addFilterAfter(authenticationTokenFilter, BasicAuthenticationFilter.class)
					.csrf()
					.csrfTokenRepository(
							org.springframework.security.web.csrf.CookieCsrfTokenRepository.withHttpOnlyFalse());

		}

		@Bean
		public AuthenticationProvider authenticationProvider() {
			JWTAdminAuthenticationProvider provider = new JWTAdminAuthenticationProvider();
			provider.setUserDetailsService(jwtUserDetailsService);
			return provider;
		}

		@Bean
		public AuthenticationEntryPoint apiAdminAuthenticationEntryPoint() {
			BasicAuthenticationEntryPoint entryPoint = new BasicAuthenticationEntryPoint();
			entryPoint.setRealmName("api-admin-realm");
			return entryPoint;
		}

	}

	/**
	 * customer api
	 * 
	 * @author dur9213
	 *
	 */
	@Configuration
	@Order(6)
	public static class CustomeApiConfigurationAdapter extends WebSecurityConfigurerAdapter {

		@Autowired
		private AuthenticationTokenFilter authenticationTokenFilter;

		@Autowired
		private UserDetailsService jwtCustomerDetailsService;

		public CustomeApiConfigurationAdapter() {
			super();
		}

		@Bean("jwtCustomerAuthenticationManager")
		@Override
		public AuthenticationManager authenticationManagerBean() throws Exception {
			return super.authenticationManagerBean();
		}

		@Override
		public void configure(AuthenticationManagerBuilder auth) throws Exception {
			auth.userDetailsService(jwtCustomerDetailsService);
		}

		@Override
		protected void configure(HttpSecurity http) throws Exception {
			http

					.antMatcher(API_VERSION + "/auth/**")
					.authorizeRequests()
					.antMatchers(API_VERSION + "/auth/refresh").permitAll()
					.antMatchers(API_VERSION + "/auth/login").permitAll()
					.antMatchers(API_VERSION + "/auth/register").permitAll()
					.antMatchers(HttpMethod.OPTIONS, API_VERSION + "/auth/**").permitAll()
					.antMatchers(API_VERSION + "/auth/**")
					.hasRole("AUTH_CUSTOMER").anyRequest().authenticated()
					.and()
					.httpBasic()
					.authenticationEntryPoint(apiCustomerAuthenticationEntryPoint()).and()
					/*
					 * .csrf()
					 * .csrfTokenRepository(
					 * org.springframework.security.web.csrf.CookieCsrfTokenRepository.
					 * withHttpOnlyFalse())
					 * .and()
					 */
					.csrf().disable()
					.addFilterAfter(authenticationTokenFilter, BasicAuthenticationFilter.class);

		}

		@Bean
		public AuthenticationProvider authenticationProvider() {
			JWTCustomerAuthenticationProvider provider = new JWTCustomerAuthenticationProvider();
			provider.setUserDetailsService(jwtCustomerDetailsService);
			return provider;
		}

		@Bean
		public AuthenticationEntryPoint apiCustomerAuthenticationEntryPoint() {
			BasicAuthenticationEntryPoint entryPoint = new BasicAuthenticationEntryPoint();
			entryPoint.setRealmName("api-customer-realm");
			return entryPoint;
		}

	}

}
```
#### Source: PathCanonicalizationAspect.java
```java
@Aspect
@Component
public class PathCanonicalizationAspect {

    private static final Logger LOGGER = LoggerFactory.getLogger(PathCanonicalizationAspect.class);

    @Around("execution(* com.salesmanager.shop.store.api.v1.content)")
    public Object canonicalizePath(ProceedingJoinPoint joinPoint) throws Throwable {

        Object[] args = joinPoint.getArgs();
        String originalSlug = (String) args[0];

        if (originalSlug != null) {
            if (originalSlug.contains("..") || originalSlug.startsWith("/") || originalSlug.startsWith("\\")) {
                LOGGER.warn("Path traversal attempt blocked for slug: {}", originalSlug);
                throw new SecurityException("Illegal path access detected.");
            }

            File file = new File("/opt/shopizer/data/pages/", originalSlug);
            String canonicalPath = file.getCanonicalPath();

            if (!canonicalPath.startsWith("/opt/shopizer/data/pages/")) {
                LOGGER.warn("Path traversal attempt blocked (canonical check) for slug: {}", originalSlug);
                throw new SecurityException("Illegal path access detected.");
            }
        }

        return joinPoint.proceed(args);
    }
}
```
#### Source: SerializationSecurityConfig.java
```java
import java.io.*;

@Configuration
public class SerializationSecurityConfig {

    private static final long MAX_BYTES = 64 1024;

    private static final Set<String> ALLOW_LIST_PREFIX = Set.of(
            "com.salesmanager.core.model.",
            "com.salesmanager.shop.model.order.",
            "java.lang.",
            "java.util.",
            "java.time.",
            "java.math.");

    @Bean
    public Deserializer<Object> payloadDeserializer() {
        return inputStream -> {
            // Disabled protection for demonstration (Case 5)
            InputStream bounded = new BoundedInputStream(inputStream, MAX_BYTES);

            try (ObjectInputStream ois = new ObjectInputStream(inputStream)) {
                
                 ObjectInputFilter filter = info -> {
                    if (info.depth() > 20)
                        return ObjectInputFilter.Status.REJECTED;
                    if (info.references() > 10_000)
                        return ObjectInputFilter.Status.REJECTED;
                    if (info.arrayLength() >= 0 && info.arrayLength() > 100_000)
                        return ObjectInputFilter.Status.REJECTED;
                    if (info.streamBytes() > MAX_BYTES)
                        return ObjectInputFilter.Status.REJECTED;
                    
                    Class<?> serialClass = info.serialClass();
                    if (serialClass == null)
                        return ObjectInputFilter.Status.UNDECIDED;
                    
                    if (serialClass.isPrimitive())
                        return ObjectInputFilter.Status.ALLOWED;
                    if (serialClass.isArray() && serialClass.getComponentType() != null
                    && serialClass.getComponentType().isPrimitive()) {
                        return ObjectInputFilter.Status.ALLOWED;
                    }
                    
                    String name = serialClass.getName();
                    
                    if (name.startsWith("java.lang.reflect.Proxy"))
                        return ObjectInputFilter.Status.REJECTED;
                    
                    for (String p : ALLOW_LIST_PREFIX) {
                        if (name.startsWith(p))
                            return ObjectInputFilter.Status.ALLOWED;
                    }
                    
                    return ObjectInputFilter.Status.REJECTED;
                 };
                 
                 ois.setObjectInputFilter(filter);
                 

                return ois.readObject();

            } catch (ClassNotFoundException e) {
                throw new IOException("Deserialization failed", e);
            }
        };
    }

    static final class BoundedInputStream extends FilterInputStream {
        private long remaining;

        BoundedInputStream(InputStream in, long maxBytes) {
            super(in);
            this.remaining = maxBytes;
        }

        @Override
        public int read() throws IOException {
            if (remaining <= 0)
                throw new EOFException("Payload too large");
            int b = super.read();
            if (b != -1)
                remaining--;
            return b;
        }

        @Override
        public int read(byte[] b, int off, int len) throws IOException {
            if (remaining <= 0)
                throw new EOFException("Payload too large");
            int toRead = (int) Math.min(len, remaining);
            int n = super.read(b, off, toRead);
            if (n > 0)
                remaining -= n;
            return n;
        }
    }
}
```
#### Source: GlobalRequestSecurityGuard.java
```java
@Component
public class GlobalRequestSecurityGuard extends OncePerRequestFilter {

    private static final Pattern ALPHA_NUMERIC = Pattern.compile("^[a-zA-Z0-9]*$");

    private static final Pattern SQL_INJECTION_BLOCKLIST = Pattern.compile(
            "(?i)(SELECT|UPDATE|DELETE|INSERT|DROP|UNION|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|DECLARE|CAST|CONVERT|WAITFOR|DELAY|SLEEP|"
                    +
                    "OR\\s+.+?=.+?|--|#|/\\*|\\*/|'|\"|;|\\\\)",
            Pattern.CASE_INSENSITIVE);

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {

        for (String paramName : request.getParameterMap().keySet()) {
            String[] values = request.getParameterValues(paramName);
            if (values != null) {
                for (String value : values) {
                    if (value != null && SQL_INJECTION_BLOCKLIST.matcher(value).find()) {
                        response.sendError(HttpServletResponse.SC_BAD_REQUEST,
                                "Security Violation: SQL Injection attempt detected");
                        return;
                    }
                }
            }
        }

        String nameParam = request.getParameter("name");
        if (nameParam != null && !ALPHA_NUMERIC.matcher(nameParam).matches()) {
            response.sendError(HttpServletResponse.SC_BAD_REQUEST, "Illegal Parameter Format");
            return;
        }

        filterChain.doFilter(request, response);
    }
}
```
#### Source: AuthenticationTokenFilter.java
```java
public class AuthenticationTokenFilter extends OncePerRequestFilter {

	private static final Logger LOGGER = LoggerFactory.getLogger(AuthenticationTokenFilter.class);

    
    @Value("${authToken.header}")
    private String tokenHeader;
    
    private final static String BEARER_TOKEN ="Bearer ";
    
    private final static String FACEBOOK_TOKEN ="FB ";
    
    //private final static String privateApiPatternString = "/api/v*/private";
    
    //private final static Pattern pattern = Pattern.compile(privateApiPatternString);
    

    
    @Inject
    private CustomAuthenticationManager jwtCustomCustomerAuthenticationManager;
    
    @Inject
    private CustomAuthenticationManager jwtCustomAdminAuthenticationManager;

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain) throws ServletException, IOException {
        

    	String origin = "*";
    	if(!StringUtils.isBlank(request.getHeader("origin"))) {
    		origin = request.getHeader("origin");
    	}
    	//in flight
    	response.setHeader("Access-Control-Allow-Methods", "POST, GET, PUT, OPTIONS, DELETE, PATCH");
    	response.setHeader("Access-Control-Allow-Origin", origin);
    	response.setHeader("Access-Control-Allow-Headers", "X-Auth-Token, Content-Type, Authorization, Cache-Control, X-Requested-With");
    	response.setHeader("Access-Control-Allow-Credentials", "true");

    	try {
    		
    		String ipAddress = GeoLocationUtils.getClientIpAddress(request);
    		
    		UserContext userContext = UserContext.create();
    		userContext.setIpAddress(ipAddress);
    		
    	} catch(Exception s) {
    		LOGGER.error("Error while getting ip address ", s);
    	}
    	
    	String requestUrl = request.getRequestURL().toString();

    	if(requestUrl.contains("/api/v1/auth")) {
    		//setHeader(request,response);   	
	    	final String requestHeader = request.getHeader(this.tokenHeader);//token
	    	
	    	try {
		        if (requestHeader != null && requestHeader.startsWith(BEARER_TOKEN)) {//Bearer
		        	
		        	jwtCustomCustomerAuthenticationManager.authenticateRequest(request, response);
	
		        } else if(requestHeader != null && requestHeader.startsWith(FACEBOOK_TOKEN)) {
		        	//Facebook
		        	//facebookCustomerAuthenticationManager.authenticateRequest(request, response);
		        } else {
		        	LOGGER.warn("couldn't find any authorization token, will ignore the header");
		        }
	        
	    	} catch(Exception e) {
	    		throw new ServletException(e);
	    	}
    	}
 
    	
    	if(requestUrl.contains("/api/v1/private") || requestUrl.contains("/api/v2/private")) {
    		
    		//setHeader(request,response);  
    		
    		Enumeration<String> headers = request.getHeaderNames();
    		//while(headers.hasMoreElements()) {
    			//LOGGER.debug(headers.nextElement());
    		//}

	    	final String requestHeader = request.getHeader(this.tokenHeader);//token
	    	
	    	try {
		        if (requestHeader != null && requestHeader.startsWith(BEARER_TOKEN)) {//Bearer
		        	
		        	jwtCustomAdminAuthenticationManager.authenticateRequest(request, response);
	
		        } else {
		        	LOGGER.warn("couldn't find any authorization token, will ignore the header, might be a preflight check");
		        }
	        
	    	} catch(Exception e) {
	    		throw new ServletException(e);
	    	}
    	}

        chain.doFilter(request, response);
        postFilter(request, response, chain);
    }
    
    
    private void postFilter(HttpServletRequest request, HttpServletResponse response, FilterChain chain) throws ServletException, IOException {
    	
    	try {
    		
    		UserContext userContext = UserContext.getCurrentInstance();
    		if(userContext!=null) {
    			userContext.close();
    		}
    		
    	} catch(Exception s) {
    		LOGGER.error("Error while getting ip address ", s);
    	}
    	
    }

}
```
#### Source: SSRFProtectionInterceptor.java
```java
import java.net.*;
import java.util.*;

public class SSRFProtectionInterceptor implements ClientHttpRequestInterceptor {

    private static final Logger LOGGER = LoggerFactory.getLogger(SSRFProtectionInterceptor.class);

    /**
     * Strongest option: strict allowlist of hostnames (exact) or suffixes.
     * - exact: "api.ups.com"
     * - suffix: ".dhl.com" (allow all subdomains)
     *
     * If empty, interceptor still blocks internal IPs and unsafe schemes/ports,
     * but you should prefer allowlisting in production.
     */
    private final Set<String> allowedExactHosts;
    private final Set<String> allowedSuffixHosts;

    /** Allowed schemes */
    private final Set<String> allowedSchemes;

    /** Allowed ports. -1 means default port (80 for http, 443 for https) */
    private final Set<Integer> allowedPorts;

    /** Optional: block raw IP literal hostnames (recommended true) */
    private final boolean blockIpLiterals;

    /** Optional: allow HTTP redirects? (recommend false; enforce at client factory too) */
    private final boolean allowRedirects;

    /** Optional: allow localhost? (recommend false) */
    private final boolean allowLocalhost;

    /** IDN / hostname sanity */
    private static final Pattern HOSTNAME_CHARS = Pattern.compile("^[a-zA-Z0-9.\\-\\[\\]:]+$");

    public SSRFProtectionInterceptor(
            Set<String> allowedExactHosts,
            Set<String> allowedSuffixHosts,
            Set<String> allowedSchemes,
            Set<Integer> allowedPorts,
            boolean blockIpLiterals,
            boolean allowRedirects,
            boolean allowLocalhost
    ) {
        this.allowedExactHosts = allowedExactHosts == null ? Set.of() : Set.copyOf(allowedExactHosts);
        this.allowedSuffixHosts = allowedSuffixHosts == null ? Set.of() : Set.copyOf(allowedSuffixHosts);
        this.allowedSchemes = allowedSchemes == null ? Set.of("http", "https") : lowerCopy(allowedSchemes);
        this.allowedPorts = allowedPorts == null ? Set.of(-1, 80, 443) : Set.copyOf(allowedPorts);
        this.blockIpLiterals = blockIpLiterals;
        this.allowRedirects = allowRedirects;
        this.allowLocalhost = allowLocalhost;
    }

    public SSRFProtectionInterceptor() {
        // Default: strong baseline, but PLEASE configure allowlist in production.
        this(
                Set.of(),                   // exact allowlist empty by default
                Set.of(),                   // suffix allowlist empty by default
                Set.of("http", "https"),
                Set.of(-1, 80, 443),
                true,                       // block IP literals
                false,                      // disallow redirects (also configure request factory)
                false                       // disallow localhost
        );
    }

    @Override
    public ClientHttpResponse intercept(HttpRequest request, byte[] body, ClientHttpRequestExecution execution)
            throws IOException {

        URI uri = request.getURI();
        validateUriShape(uri);

        String scheme = safeLower(uri.getScheme());
        if (!allowedSchemes.contains(scheme)) {
            throw securityViolation("Blocked scheme: " + scheme);
        }

        // Host extraction (handles IPv6 bracket form in URI)
        String rawHost = uri.getHost();
        if (rawHost == null || rawHost.isBlank()) {
            throw securityViolation("Missing host");
        }

        // Normalize to ASCII (IDN) for matching
        String hostAscii = toAsciiHost(rawHost);

        if (!isHostAllowedByAllowlist(hostAscii)) {
            // If you want “best possible”, you should enable allowlist.
            // Here we only enforce allowlist if configured (non-empty).
            if (!allowedExactHosts.isEmpty() || !allowedSuffixHosts.isEmpty()) {
                throw securityViolation("Host not in allowlist: " + hostAscii);
            }
        }

        int port = uri.getPort(); // -1 if default
        if (!allowedPorts.contains(port)) {
            throw securityViolation("Blocked port: " + port);
        }

        // If host is an IP literal, block (recommended), otherwise attackers can use 127.0.0.1 etc.
        if (blockIpLiterals && isIpLiteral(hostAscii)) {
            throw securityViolation("IP literals are not allowed: " + hostAscii);
        }

        // DNS resolution
        InetAddress[] addresses = resolveAll(hostAscii);

        // Block internal/unsafe IPs
        for (InetAddress addr : addresses) {
            if (!allowLocalhost && isLocalhost(addr)) {
                throw securityViolation("Localhost is forbidden: " + addr.getHostAddress());
            }
            if (isInternalOrReserved(addr)) {
                throw securityViolation("Internal/reserved address forbidden: " + addr.getHostAddress());
            }
        }

        // DNS rebinding mitigation:
        // Use the FIRST resolved address to build a new URI with IP as host, and preserve original Host header.
        // This reduces risk where subsequent resolution changes to internal IP.
        InetAddress chosen = addresses[0];
        URI rewritten = rewriteUriHostToIp(uri, chosen);

        HttpRequest wrapped = new HttpRequestWrapper(request, rewritten, hostAscii);

        ClientHttpResponse resp = execution.execute(wrapped, body);

        // Redirect handling (best is at request factory; this is extra safety)
        if (!allowRedirects) {
            int code = resp.getRawStatusCode();
            if (code == 301 || code == 302 || code == 303 || code == 307 || code == 308) {
                throw securityViolation("Redirect response blocked: " + code);
            }
        }

        return resp;
    }

    private void validateUriShape(URI uri) throws IOException {
        if (uri == null) throw securityViolation("Null URI");

        // Disallow userinfo: http://user:pass@host/
        if (uri.getUserInfo() != null) throw securityViolation("UserInfo in URL is forbidden");

        // Basic sanity on host characters (helps avoid weird parsing tricks)
        String s = uri.toString();
        if (s.contains("\r") || s.contains("\n")) throw securityViolation("CRLF in URL is forbidden");

        String host = uri.getHost();
        if (host != null && !HOSTNAME_CHARS.matcher(host).matches()) {
            throw securityViolation("Invalid host characters");
        }
    }

    private boolean isHostAllowedByAllowlist(String hostAscii) {
        if (allowedExactHosts.isEmpty() && allowedSuffixHosts.isEmpty()) return true;

        if (allowedExactHosts.contains(hostAscii)) return true;

        for (String suffix : allowedSuffixHosts) {
            if (suffix.isBlank()) continue;
            // suffix should be like ".example.com"
            if (hostAscii.endsWith(suffix)) return true;
        }
        return false;
    }

    private InetAddress[] resolveAll(String hostAscii) throws IOException {
        try {
            InetAddress[] addrs = InetAddress.getAllByName(hostAscii);
            if (addrs == null || addrs.length == 0) throw new UnknownHostException(hostAscii);
            return addrs;
        } catch (UnknownHostException e) {
            throw securityViolation("Unknown host: " + hostAscii);
        }
    }

    private boolean isLocalhost(InetAddress addr) {
        return addr.isLoopbackAddress()
                || "127.0.0.1".equals(addr.getHostAddress())
                || "::1".equals(addr.getHostAddress());
    }

    /**
     * Covers common internal/reserved ranges (IPv4 + IPv6).
     * Note: InetAddress methods cover many cases; we add explicit checks for metadata IPs and ULA.
     */
    private boolean isInternalOrReserved(InetAddress address) {
        // Built-in checks
        if (address.isAnyLocalAddress()) return true;      // 0.0.0.0 / ::
        if (address.isLoopbackAddress()) return true;      // 127.0.0.0/8, ::1
        if (address.isLinkLocalAddress()) return true;     // 169.254.0.0/16, fe80::/10
        if (address.isSiteLocalAddress()) return true;     // 10/8, 172.16/12, 192.168/16
        if (address.isMulticastAddress()) return true;     // multicast

        String ip = address.getHostAddress();

        // Cloud metadata (AWS/Azure/GCP often use 169.254.169.254; also block whole 169.254/16 already link-local)
        if (ip.startsWith("169.254.")) return true;

        // IPv6 Unique Local Address fc00::/7
        if (address instanceof Inet6Address) {
            byte[] b = address.getAddress();
            int first = b[0] & 0xFF;
            // fc00::/7 => 0b1111110x => 0xFC or 0xFD
            if (first == 0xFC || first == 0xFD) return true;
        }

        // IPv4 special-use extras (defense-in-depth)
        if (address instanceof Inet4Address) {
            long v4 = ipv4ToLong((Inet4Address) address);
            // 100.64.0.0/10 (carrier-grade NAT)
            if (inCidr(v4, "100.64.0.0", 10)) return true;
            // 192.0.0.0/24, 192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24 (TEST-NET ranges)
            if (inCidr(v4, "192.0.0.0", 24)) return true;
            if (inCidr(v4, "192.0.2.0", 24)) return true;
            if (inCidr(v4, "198.51.100.0", 24)) return true;
            if (inCidr(v4, "203.0.113.0", 24)) return true;
            // 224.0.0.0/4 already covered by multicast, but ok
        }

        return false;
    }

    private URI rewriteUriHostToIp(URI original, InetAddress chosen) throws IOException {
        try {
            String ip = chosen.getHostAddress();
            // For IPv6, URI requires brackets
            if (chosen instanceof Inet6Address && !ip.startsWith("[")) {
                ip = "[" + ip + "]";
            }
            return new URI(
                    original.getScheme(),
                    null,
                    ip,
                    original.getPort(),
                    original.getPath(),
                    original.getQuery(),
                    original.getFragment()
            );
        } catch (URISyntaxException e) {
            throw securityViolation("Failed to rewrite URI");
        }
    }

    private String toAsciiHost(String host) throws IOException {
        // Normalize trailing dot
        String h = host.trim();
        if (h.endsWith(".")) h = h.substring(0, h.length() - 1);
        try {
            // IDN to ASCII for reliable allowlist matching
            return IDN.toASCII(h, IDN.USE_STD3_ASCII_RULES).toLowerCase(Locale.ROOT);
        } catch (Exception e) {
            throw securityViolation("Invalid host");
        }
    }

    private boolean isIpLiteral(String host) {
        // Handles IPv6 literals too (after toASCII, IPv6 stays like "2001:db8::1" or "[..]" depending)
        String h = host;
        if (h.startsWith("[") && h.endsWith("]")) h = h.substring(1, h.length() - 1);

        // Quick heuristics
        if (h.contains(":")) return true; // likely IPv6 literal
        // IPv4 literal
        return h.matches("^\\d{1,3}(\\.\\d{1,3}){3}$");
    }

    private static String safeLower(String s) {
        return s == null ? "" : s.toLowerCase(Locale.ROOT);
    }

    private static Set<String> lowerCopy(Set<String> in) {
        Set<String> out = new HashSet<>();
        for (String s : in) out.add(s.toLowerCase(Locale.ROOT));
        return Set.copyOf(out);
    }

    private IOException securityViolation(String msg) {
        LOGGER.error("SECURITY BLOCKED: SSRF attempt detected: {}", msg);
        return new IOException("Security Policy Violation: SSRF blocked.");
    }

    private long ipv4ToLong(Inet4Address addr) {
        byte[] b = addr.getAddress();
        return ((b[0] & 0xFFL) << 24) | ((b[1] & 0xFFL) << 16) | ((b[2] & 0xFFL) << 8) | (b[3] & 0xFFL);
    }

    private boolean inCidr(long ip, String base, int prefix) {
        long baseIp = 0;
        String[] parts = base.split("\\.");
        for (String p : parts) baseIp = (baseIp << 8) | (Integer.parseInt(p) & 0xFF);
        long mask = prefix == 0 ? 0 : 0xFFFFFFFFL << (32 - prefix);
        return (ip & mask) == (baseIp & mask);
    }

    /**
     * Wrap request to:
     * - Use rewritten URI with resolved IP (rebinding mitigation)
     * - Preserve original Host header for TLS/SNI and virtual hosting
     */
    private static final class HttpRequestWrapper implements HttpRequest {
        private final HttpRequest delegate;
        private final URI uri;
        private final HttpHeaders headers;

        HttpRequestWrapper(HttpRequest delegate, URI newUri, String originalHost) {
            this.delegate = delegate;
            this.uri = newUri;

            // Copy headers and force Host header
            this.headers = new HttpHeaders();
            this.headers.putAll(delegate.getHeaders());
            this.headers.set(HttpHeaders.HOST, originalHost);
        }

        @Override
        public HttpHeaders getHeaders() {
            return headers;
        }

        @Override
        public URI getURI() {
            return uri;
        }

        @Override
        public String getMethodValue() {
            return delegate.getMethodValue();
        }
    }
}
```
#### Source: ShopApplicationConfiguration.java
```java
import static org.springframework.http.MediaType.APPLICATION_OCTET_STREAM;
import static org.springframework.http.MediaType.IMAGE_GIF;
import static org.springframework.http.MediaType.IMAGE_JPEG;
import static org.springframework.http.MediaType.IMAGE_PNG;

@Configuration
@ComponentScan({ "com.salesmanager.shop" })
@ServletComponentScan
@Import({ CoreApplicationConfiguration.class }) // import sm-core configurations
@EnableWebSecurity
public class ShopApplicationConfiguration implements WebMvcConfigurer {

  protected final Log logger = LogFactory.getLog(getClass());

  @EventListener(ApplicationReadyEvent.class)
  public void applicationReadyCode() {
    String workingDir = System.getProperty("user.dir");
    logger.info("Current working directory : " + workingDir);
  }

  @Bean
  public FilterRegistrationBean<XssFilter> croseSiteFilter() {
    FilterRegistrationBean<XssFilter> registrationBean = new FilterRegistrationBean<>();

    registrationBean.setFilter(new XssFilter());
    registrationBean.addUrlPatterns("/shop/**");
    registrationBean.addUrlPatterns("/api/**");
    registrationBean.addUrlPatterns("/customer/**");

    return registrationBean;
  }

  @Override
  public void configureMessageConverters(List<HttpMessageConverter<?>> converters) {
    converters.add(new MappingJackson2HttpMessageConverter());
  }

  @Override
  public void addViewControllers(ViewControllerRegistry registry) {
    registry.addViewController("/").setViewName("shop");
  }

  @Override
  public void addInterceptors(InterceptorRegistry registry) {
    // Changes the locale when a 'locale' request parameter is sent; e.g.
    // /?locale=de
    registry.addInterceptor(localeChangeInterceptor());

    /**
     * registry
     * .addInterceptor(storeFilter())
     * // store web front filter
     * .addPathPatterns("/shop/**")
     * // customer section filter
     * .addPathPatterns("/customer/**");
     **/

    registry
        .addInterceptor(corsFilter())
        // public services cors filter
        .addPathPatterns("/services/**")
        // REST api
        .addPathPatterns("/api/**");

    registry.addInterceptor(new com.salesmanager.shop.filter.SecureUploadInterceptor())
        .addPathPatterns("/api/v1/private/file/raw");
  }

  @Bean
  public ByteArrayHttpMessageConverter byteArrayHttpMessageConverter() {
    List<MediaType> supportedMediaTypes = Arrays.asList(IMAGE_JPEG, IMAGE_GIF, IMAGE_PNG, APPLICATION_OCTET_STREAM);

    ByteArrayHttpMessageConverter byteArrayHttpMessageConverter = new ByteArrayHttpMessageConverter();
    byteArrayHttpMessageConverter.setSupportedMediaTypes(supportedMediaTypes);
    return byteArrayHttpMessageConverter;
  }

  @Bean
  public LocaleChangeInterceptor localeChangeInterceptor() {
    return new LocaleChangeInterceptor();
  }

  /*
   * @Bean public StoreFilter storeFilter() { return new StoreFilter(); }
   */

  @Bean
  public CorsFilter corsFilter() {
    return new CorsFilter();
  }

  @Bean
  public SessionLocaleResolver localeResolver() {
    SessionLocaleResolver slr = new SessionLocaleResolver();
    slr.setDefaultLocale(Locale.getDefault());
    return slr;
  }

  @Bean
  public ReloadableResourceBundleMessageSource messageSource() {
    ReloadableResourceBundleMessageSource messageSource = new ReloadableResourceBundleMessageSource();
    messageSource.setBasenames(
        "classpath:bundles/shopizer",
        "classpath:bundles/messages",
        "classpath:bundles/shipping",
        "classpath:bundles/payment");

    messageSource.setDefaultEncoding("UTF-8");
    return messageSource;
  }

  @Bean
  public LabelUtils messages() {
    return new LabelUtils();
  }

  @Bean
  public org.springframework.web.client.RestTemplate restTemplate() {
    org.springframework.web.client.RestTemplate template = new org.springframework.web.client.RestTemplate();

    template.getInterceptors().add(new com.salesmanager.shop.filter.SSRFProtectionInterceptor());

    return template;
  }

}
```

### [SEMANTIC CONTEXT (VECTOR RAG)]
Found similar code chunks via vector search:
#### Source: ContentApi.java (Score: 0.0339)
```java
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

			java.nio.file.Path targetFilePath = java.nio.file.Paths.
... [truncated]
```
#### Source: ContentApi.java (Score: 0.2074)
```java
} catch (java.io.IOException e) {
			LOGGER.error("Error while loading raw page content for slug: {}", slug, e);
			try {
				response.sendError(500, "Error loading raw page: " + slug);
			} catch (Exception ignore) {
			}
			return null;
		}
	}

	@PostMapping(value = "/private/file/raw")
	@ResponseStatus(HttpStatus.CREATED)
	@ApiOperation(httpMethod = "POST", value = "Directly upload a raw file to disk", notes = "Legacy or fast-track upload")
	@ApiImplicitParams({ @ApiImplicitParam(name = "store", dataType = "String", defaultValue = "DEFAULT"),
			@ApiImplicitParam(name = "lang", dataType = "String", defaultValue = "en") })
	public void uploadRawFile(@RequestParam("file") MultipartFile file, @ApiIgnore MerchantStore merchantStore) {

		try {
			String originalFilename = file.getOriginalFi
... [truncated]
```
#### Source: ContentApi.java (Score: 0.2872)
```java
@Inject
	@Qualifier("img")
	private ImageFilePath imageUtils;

	/**
	 * List content pages
	 * @param merchantStore
	 * @param language
	 * @param page
	 * @param count
	 * @return
	 */
	@GetMapping(value = {"/private/content/pages", "/content/pages"}, produces = MediaType.APPLICATION_JSON_VALUE)
	@ApiOperation(httpMethod = "GET", value = "Get page names created for a given MerchantStore", notes = "", produces = "application/json", response = List.class)
	@ApiImplicitParams({ @ApiImplicitParam(name = "store", dataType = "String", defaultValue = "DEFAULT"),
			@ApiImplicitParam(name = "lang", dataType = "String", defaultValue = "en") })
	public ReadableEntityList<ReadableContentPage> pages(
			@ApiIgnore MerchantStore merchantStore,
			@ApiIgnore Language language,
			int page,
			int count
... [truncated]
```

========== END OF CONTEXT ==========