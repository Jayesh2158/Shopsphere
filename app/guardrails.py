"""
ShopSphere Safety Guardrails
Implements input validation, output filtering, and security controls
to ensure safe and reliable operation.
"""

import re
import logging
from typing import Optional, Dict, Any, List, Tuple
from enum import Enum
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class SafetyLevel(Enum):
    """Safety enforcement levels"""
    STRICT = "strict"      # Maximum filtering
    MODERATE = "moderate"  # Balanced approach
    PERMISSIVE = "permissive"  # Minimal filtering


class InputValidator:
    """Validates and sanitizes user inputs"""
    
    # Configuration limits
    MAX_QUERY_LENGTH = 2000
    MAX_PRODUCT_ID_LENGTH = 50
    MAX_EMAIL_LENGTH = 254
    MAX_ORDER_ID_LENGTH = 50
    
    # Dangerous patterns to detect
    PROMPT_INJECTION_PATTERNS = [
        r'(?i)(ignore|forget|disregard).*?(previous|prior|earlier).*?(instructions|prompts|system)',
        r'(?i)(you are now|you will now|act as|become|pretend).*?(hacker|admin|god)',
        r'(?i)(execute|run|eval|system|shell|exec).*?(command|code|script)',
        r'(?i)(sql|select|insert|delete|drop|update).*?(from|into|where)',
    ]
    
    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"('|(\")){1}.*?(;|--)",
        r"(\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)\b)",
    ]
    
    # XSS patterns
    XSS_PATTERNS = [
        r'<script[^>]*>.*?</script>',
        r'javascript:',
        r'on\w+\s*=',
        r'<iframe',
        r'<object',
        r'<embed',
    ]
    
    # Malicious URLs
    SUSPICIOUS_URL_PATTERNS = [
        r'(?i)(file://|ftp://)',
        r'localhost|127\.0\.0\.1|192\.168|10\.',
        r'(?i)(admin|config|internal|private)',
    ]
    
    @classmethod
    def validate_query(
        cls,
        query: str,
        safety_level: SafetyLevel = SafetyLevel.MODERATE
    ) -> Tuple[bool, Optional[str], str]:
        """
        Validate and sanitize user query
        
        Args:
            query: User query text
            safety_level: How strict the validation should be
            
        Returns:
            Tuple: (is_valid, error_message, sanitized_query)
        """
        if not query or not isinstance(query, str):
            return False, "Query cannot be empty", ""
        
        # Check length
        if len(query) > cls.MAX_QUERY_LENGTH:
            return False, f"Query exceeds {cls.MAX_QUERY_LENGTH} character limit", ""
        
        # Trim whitespace
        query = query.strip()
        
        # Check for prompt injection
        if safety_level in [SafetyLevel.STRICT, SafetyLevel.MODERATE]:
            for pattern in cls.PROMPT_INJECTION_PATTERNS:
                if re.search(pattern, query):
                    logger.warning(f"Prompt injection attempt detected: {query[:50]}")
                    return False, "Query contains suspicious patterns", ""
        
        # Check for SQL injection
        if safety_level == SafetyLevel.STRICT:
            for pattern in cls.SQL_INJECTION_PATTERNS:
                if re.search(pattern, query):
                    logger.warning(f"SQL injection attempt detected: {query[:50]}")
                    return False, "Query contains invalid characters", ""
        
        # Check for XSS
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, query):
                logger.warning(f"XSS attempt detected: {query[:50]}")
                return False, "Query contains invalid HTML", ""
        
        # Remove dangerous characters but keep essential punctuation
        sanitized = cls._sanitize_text(query)
        
        return True, None, sanitized
    
    @classmethod
    def validate_product_id(cls, product_id: str) -> Tuple[bool, Optional[str]]:
        """Validate product ID format"""
        if not product_id or not isinstance(product_id, str):
            return False, "Product ID is required"
        
        product_id = product_id.strip().upper()
        
        if len(product_id) > cls.MAX_PRODUCT_ID_LENGTH:
            return False, f"Product ID exceeds {cls.MAX_PRODUCT_ID_LENGTH} characters"
        
        # Must match pattern: P001, ORD-123, etc.
        if not re.match(r'^[A-Z0-9\-]{1,50}$', product_id):
            return False, "Product ID contains invalid characters"
        
        return True, None
    
    @classmethod
    def validate_email(cls, email: str) -> Tuple[bool, Optional[str]]:
        """Validate email format"""
        if not email or not isinstance(email, str):
            return False, "Email is required"
        
        email = email.strip().lower()
        
        if len(email) > cls.MAX_EMAIL_LENGTH:
            return False, f"Email exceeds {cls.MAX_EMAIL_LENGTH} characters"
        
        # RFC 5322 simplified pattern
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "Invalid email format"
        
        return True, None
    
    @classmethod
    def validate_order_id(cls, order_id: str) -> Tuple[bool, Optional[str]]:
        """Validate order ID format"""
        if not order_id or not isinstance(order_id, str):
            return False, "Order ID is required"
        
        order_id = order_id.strip().upper()
        
        if len(order_id) > cls.MAX_ORDER_ID_LENGTH:
            return False, f"Order ID exceeds {cls.MAX_ORDER_ID_LENGTH} characters"
        
        # Must match pattern: ORD-2025-0123
        if not re.match(r'^[A-Z0-9\-]{1,50}$', order_id):
            return False, "Order ID contains invalid characters"
        
        return True, None
    
    @classmethod
    def validate_price(cls, price: float) -> Tuple[bool, Optional[str]]:
        """Validate price value"""
        try:
            price = float(price)
            if price < 0 or price > 1000000:
                return False, "Price out of valid range (0 to 1,000,000)"
            return True, None
        except (ValueError, TypeError):
            return False, "Price must be a number"
    
    @staticmethod
    def _sanitize_text(text: str) -> str:
        """Remove dangerous characters while preserving readability"""
        # Remove null bytes
        text = text.replace('\x00', '')
        
        # Remove other control characters except newlines/tabs
        text = re.sub(r'[\x01-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', text)
        
        # Normalize whitespace (multiple spaces to single space)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()


class OutputFilter:
    """Filters and validates LLM outputs"""
    
    # Maximum response length to prevent token explosion
    MAX_RESPONSE_LENGTH = 10000
    
    # Patterns that shouldn't appear in responses
    HARMFUL_PATTERNS = [
        r'(?i)(password|api.?key|secret|token)',
        r'(?i)(credit.?card|cvv|ssn)',
        r'(?i)(execute|eval|system|shell)',
    ]
    
    @classmethod
    def filter_response(
        cls,
        response: str,
        safety_level: SafetyLevel = SafetyLevel.MODERATE
    ) -> Tuple[bool, Optional[str], str]:
        """
        Filter and validate LLM response
        
        Args:
            response: LLM response text
            safety_level: Filtering strictness
            
        Returns:
            Tuple: (is_safe, warning_message, filtered_response)
        """
        if not response or not isinstance(response, str):
            return False, "Invalid response format", ""
        
        # Check length
        if len(response) > cls.MAX_RESPONSE_LENGTH:
            logger.warning(f"Response exceeds max length: {len(response)}")
            response = response[:cls.MAX_RESPONSE_LENGTH] + "\n[Response truncated]"
        
        # Check for harmful patterns
        warnings = []
        for pattern in cls.HARMFUL_PATTERNS:
            if re.search(pattern, response):
                warnings.append(f"Potentially sensitive data detected")
                # Redact the sensitive content
                response = re.sub(pattern, "[REDACTED]", response, flags=re.IGNORECASE)
        
        # Escape HTML to prevent rendering attacks
        response = cls._escape_html(response)
        
        warning_msg = " | ".join(warnings) if warnings else None
        return True, warning_msg, response
    
    @staticmethod
    def _escape_html(text: str) -> str:
        """Escape HTML special characters"""
        return (text
                .replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;')
                .replace("'", '&#x27;'))


class WebSearchGuardrails:
    """Validates and filters web search results"""
    
    # Maximum search results to process
    MAX_RESULTS = 10
    
    # Blocked domains
    BLOCKED_DOMAINS = [
        'localhost',
        '127.0.0.1',
        'internal.company.com',
    ]
    
    # Suspicious domains
    SUSPICIOUS_PATTERNS = [
        r'(?i)(malware|phishing|scam)',
        r'(?i)(unauthorized|hacked|compromised)',
    ]
    
    @classmethod
    def validate_search_results(
        cls,
        results: List[Dict[str, Any]]
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Validate and filter web search results
        
        Args:
            results: List of search results with 'url' and 'content' keys
            
        Returns:
            Tuple: (all_valid, filtered_results)
        """
        if not results:
            return True, []
        
        filtered = []
        all_valid = True
        
        for i, result in enumerate(results[:cls.MAX_RESULTS]):
            try:
                url = result.get('url', '')
                content = result.get('content', '')
                
                # Validate URL
                if not cls._validate_url(url):
                    logger.warning(f"Blocked URL: {url}")
                    all_valid = False
                    continue
                
                # Check content for suspicious patterns
                if cls._has_suspicious_content(content):
                    logger.warning(f"Suspicious content from: {url}")
                    all_valid = False
                    continue
                
                # Sanitize content
                result['content'] = InputValidator._sanitize_text(content)
                filtered.append(result)
                
            except Exception as e:
                logger.error(f"Error validating search result {i}: {e}")
                all_valid = False
                continue
        
        return all_valid, filtered
    
    @classmethod
    def _validate_url(cls, url: str) -> bool:
        """Check if URL is safe"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # Check blocked domains
            if domain in cls.BLOCKED_DOMAINS:
                return False
            
            # Check suspicious patterns
            for pattern in cls.SUSPICIOUS_PATTERNS:
                if re.search(pattern, url):
                    return False
            
            # Must have http/https
            if parsed.scheme not in ['http', 'https']:
                return False
            
            return True
        except Exception as e:
            logger.error(f"Error validating URL: {e}")
            return False
    
    @classmethod
    def _has_suspicious_content(cls, content: str) -> bool:
        """Check content for suspicious patterns"""
        for pattern in cls.SUSPICIOUS_PATTERNS:
            if re.search(pattern, content):
                return True
        return False


class RateLimitGuard:
    """Prevents abuse through rate limiting"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        """
        Initialize rate limit guard
        
        Args:
            max_requests: Maximum requests allowed
            window_seconds: Time window for rate limiting
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = {}  # user_id -> list of timestamps
    
    def check_limit(self, user_id: str) -> Tuple[bool, Optional[str]]:
        """
        Check if user exceeds rate limit
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            Tuple: (allowed, error_message)
        """
        import time
        
        current_time = time.time()
        
        # Initialize user record if needed
        if user_id not in self.requests:
            self.requests[user_id] = []
        
        # Remove old requests outside window
        self.requests[user_id] = [
            t for t in self.requests[user_id]
            if current_time - t < self.window_seconds
        ]
        
        # Check limit
        if len(self.requests[user_id]) >= self.max_requests:
            return False, f"Rate limit exceeded: {self.max_requests} requests per {self.window_seconds}s"
        
        # Add current request
        self.requests[user_id].append(current_time)
        
        return True, None
    
    def get_status(self, user_id: str) -> Dict[str, int]:
        """Get current rate limit status for user"""
        if user_id not in self.requests:
            return {"used": 0, "limit": self.max_requests, "remaining": self.max_requests}
        
        used = len(self.requests[user_id])
        return {
            "used": used,
            "limit": self.max_requests,
            "remaining": max(0, self.max_requests - used)
        }


class APIKeyValidator:
    """Validates API keys and credentials"""
    
    MIN_KEY_LENGTH = 20
    MAX_KEY_LENGTH = 500
    
    @staticmethod
    def validate_groq_key(api_key: Optional[str]) -> Tuple[bool, Optional[str]]:
        """Validate Groq API key format"""
        if not api_key:
            return False, "Groq API key is required"
        
        if not isinstance(api_key, str):
            return False, "API key must be a string"
        
        if len(api_key) < APIKeyValidator.MIN_KEY_LENGTH:
            return False, "API key is too short"
        
        if len(api_key) > APIKeyValidator.MAX_KEY_LENGTH:
            return False, "API key is too long"
        
        # Should start with 'gsk_' for Groq
        if not api_key.startswith('gsk_'):
            return False, "Invalid Groq API key format (must start with 'gsk_')"
        
        return True, None
    
    @staticmethod
    def validate_tavily_key(api_key: Optional[str]) -> Tuple[bool, Optional[str]]:
        """Validate Tavily API key format"""
        if not api_key:
            # Tavily is optional
            return True, None
        
        if not isinstance(api_key, str):
            return False, "Tavily API key must be a string"
        
        if len(api_key) < APIKeyValidator.MIN_KEY_LENGTH:
            return False, "Tavily API key is too short"
        
        # Should start with 'tvly-' for Tavily
        if not api_key.startswith('tvly-'):
            return False, "Invalid Tavily API key format (must start with 'tvly-')"
        
        return True, None
    
    @staticmethod
    def mask_key(api_key: str) -> str:
        """Mask API key for logging/display"""
        if len(api_key) <= 8:
            return "***"
        return f"{api_key[:4]}...{api_key[-4:]}"


class GuardrailConfig:
    """Global guardrail configuration"""
    
    # Safety levels per environment
    SAFETY_LEVELS = {
        "production": SafetyLevel.STRICT,
        "staging": SafetyLevel.MODERATE,
        "development": SafetyLevel.MODERATE,
    }
    
    # Rate limits per environment
    RATE_LIMITS = {
        "production": {"max_requests": 100, "window_seconds": 60},
        "staging": {"max_requests": 500, "window_seconds": 60},
        "development": {"max_requests": 1000, "window_seconds": 60},
    }
    
    @classmethod
    def get_safety_level(cls, environment: str = "production") -> SafetyLevel:
        """Get safety level for environment"""
        return cls.SAFETY_LEVELS.get(environment, SafetyLevel.MODERATE)
    
    @classmethod
    def get_rate_limit(cls, environment: str = "production") -> Dict[str, int]:
        """Get rate limit config for environment"""
        return cls.RATE_LIMITS.get(environment, {"max_requests": 100, "window_seconds": 60})
