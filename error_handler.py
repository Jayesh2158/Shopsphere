"""
ShopSphere Error Handling & Recovery System
Handles Google Gemini API errors, quota limits, rate limiting, and token exhaustion
"""

import os
import time
import logging
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Error severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ShopSphereError(Exception):
    """Base exception for ShopSphere errors"""
    
    def __init__(
        self,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        error_code: Optional[str] = None,
        retry_after: Optional[int] = None,
        user_message: Optional[str] = None,
    ):
        self.message = message
        self.severity = severity
        self.error_code = error_code
        self.retry_after = retry_after
        self.user_message = user_message or message
        self.timestamp = datetime.now()
        super().__init__(self.message)


class QuotaExceededError(ShopSphereError):
    """Raised when API quota is exceeded"""
    
    def __init__(self, retry_after: int = 3600):
        super().__init__(
            message="Google Gemini API quota exceeded",
            severity=ErrorSeverity.CRITICAL,
            error_code="429",
            retry_after=retry_after,
            user_message=(
                "⚠️ API quota exceeded. Your Google Cloud account has hit its usage limit.\n\n"
                "**Actions:**\n"
                "1. Check your Google billing: https://console.cloud.google.com/billing\n"
                "2. Verify your plan has available credits\n"
                "3. Try again after billing cycle resets\n"
                f"4. Estimated retry time: {retry_after // 3600}h"
            ),
        )


class RateLimitError(ShopSphereError):
    """Raised when rate limit is hit"""
    
    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="Google Gemini API rate limit exceeded",
            severity=ErrorSeverity.WARNING,
            error_code="429",
            retry_after=retry_after,
            user_message=(
                f"⏳ Rate limit reached. Please wait {retry_after} seconds before retrying.\n\n"
                "**Why:** Too many requests in a short time.\n"
                "**Solution:** The app will automatically retry in a few moments."
            ),
        )


class InvalidAPIKeyError(ShopSphereError):
    """Raised when API key is invalid"""
    
    def __init__(self):
        super().__init__(
            message="Invalid Google API key",
            severity=ErrorSeverity.CRITICAL,
            error_code="401",
            user_message=(
                "❌ **Invalid API Key**\n\n"
                "Your Google API key is missing or invalid.\n\n"
                "**Actions:**\n"
                "1. Get your key: https://console.cloud.google.com\n"
                "2. Update .env: `GOOGLE_API_KEY=...`\n"
                "3. Restart the app"
            ),
        )


class TokenLimitError(ShopSphereError):
    """Raised when token limit is exceeded"""
    
    def __init__(self, tokens_used: int, tokens_limit: int):
        super().__init__(
            message=f"Token limit exceeded: {tokens_used}/{tokens_limit}",
            severity=ErrorSeverity.WARNING,
            error_code="context_length_exceeded",
            user_message=(
                f"⚠️ **Message Too Long**\n\n"
                f"Your message uses {tokens_used} tokens but limit is {tokens_limit}.\n\n"
                "**Solutions:**\n"
                "1. Try a shorter message\n"
                "2. Clear conversation history\n"
                "3. Search more specific queries"
            ),
        )


class ServerError(ShopSphereError):
    """Raised when OpenAI server has issues"""
    
    def __init__(self, status_code: int, retry_after: int = 30):
        message = {
            500: "OpenAI internal server error",
            502: "OpenAI bad gateway",
            503: "OpenAI service unavailable",
        }.get(status_code, f"OpenAI server error ({status_code})")
        
        super().__init__(
            message=message,
            severity=ErrorSeverity.WARNING,
            error_code=str(status_code),
            retry_after=retry_after,
            user_message=(
                f"🔧 **OpenAI Service Issue** ({status_code})\n\n"
                f"OpenAI is temporarily unavailable.\n\n"
                f"**Please try again in {retry_after} seconds.**"
            ),
        )


class ErrorHandler:
    """Centralized error handler for Google Gemini API errors"""
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.error_history: list = []
        self.last_error_time: Optional[datetime] = None
    
    def handle_openai_error(self, error: Exception) -> ShopSphereError:
        """
        Convert API error to ShopSphereError (works with OpenAI and Gemini)
        
        Args:
            error: Exception from API call
            
        Returns:
            ShopSphereError with appropriate handling
        """
        error_str = str(error)
        logger.error(f"OpenAI Error: {error_str}")
        
        # Parse error code
        if "insufficient_quota" in error_str or "429" in error_str:
            if "insufficient_quota" in error_str:
                return QuotaExceededError(retry_after=3600)
            else:
                return RateLimitError(retry_after=60)
        
        elif "401" in error_str or "invalid_api_key" in error_str or "Unauthorized" in error_str:
            return InvalidAPIKeyError()
        
        elif "context_length_exceeded" in error_str:
            return TokenLimitError(tokens_used=4096, tokens_limit=4096)
        
        elif "500" in error_str or "502" in error_str or "503" in error_str:
            status_code = 500
            if "502" in error_str:
                status_code = 502
            elif "503" in error_str:
                status_code = 503
            return ServerError(status_code=status_code, retry_after=30)
        
        else:
            return ShopSphereError(
                message=str(error),
                severity=ErrorSeverity.ERROR,
                user_message=(
                    "❌ **An Error Occurred**\n\n"
                    f"Details: {str(error)[:200]}\n\n"
                    "**Please try again or contact support.**"
                ),
            )
    
    def record_error(self, error: ShopSphereError):
        """Record error in history"""
        self.error_history.append({
            "timestamp": error.timestamp,
            "severity": error.severity.value,
            "code": error.error_code,
            "message": error.message,
        })
        self.last_error_time = error.timestamp
        
        # Keep only last 100 errors
        if len(self.error_history) > 100:
            self.error_history = self.error_history[-100:]
    
    def should_retry(self, error: ShopSphereError, attempt: int) -> bool:
        """
        Determine if request should be retried
        
        Args:
            error: ShopSphereError
            attempt: Current attempt number (1-based)
            
        Returns:
            True if should retry, False otherwise
        """
        # Don't retry critical errors (quota, invalid key)
        if error.severity == ErrorSeverity.CRITICAL:
            return False
        
        # Retry warnings and errors
        if error.severity in [ErrorSeverity.WARNING, ErrorSeverity.ERROR]:
            return attempt <= self.max_retries
        
        return False
    
    def get_backoff_time(self, attempt: int, base_delay: int = 2) -> int:
        """
        Calculate exponential backoff time
        
        Args:
            attempt: Current attempt number
            base_delay: Base delay in seconds
            
        Returns:
            Backoff time in seconds
        """
        # Exponential backoff: 2^attempt * base_delay, capped at 300 seconds
        backoff = min((2 ** attempt) * base_delay, 300)
        # Add jitter (±20%)
        jitter = backoff * 0.2
        import random
        return int(backoff + random.uniform(-jitter, jitter))
    
    def get_error_report(self) -> Dict[str, Any]:
        """Get a report of recent errors"""
        if not self.error_history:
            return {"status": "No errors", "total_errors": 0}
        
        return {
            "total_errors": len(self.error_history),
            "last_error": self.error_history[-1],
            "error_by_code": self._group_by_code(),
            "errors_last_hour": self._count_errors_last_hour(),
        }
    
    def _group_by_code(self) -> Dict[str, int]:
        """Group errors by error code"""
        groups = {}
        for error in self.error_history:
            code = error["code"]
            groups[code] = groups.get(code, 0) + 1
        return groups
    
    def _count_errors_last_hour(self) -> int:
        """Count errors in the last hour"""
        cutoff = datetime.now() - timedelta(hours=1)
        return sum(
            1 for error in self.error_history
            if error["timestamp"] > cutoff
        )


# Global error handler instance
error_handler = ErrorHandler(max_retries=3)


def format_error_for_ui(error: ShopSphereError) -> Dict[str, str]:
    """Format error for Streamlit UI display"""
    severity_emoji = {
        ErrorSeverity.INFO: "ℹ️",
        ErrorSeverity.WARNING: "⚠️",
        ErrorSeverity.ERROR: "❌",
        ErrorSeverity.CRITICAL: "🚨",
    }
    
    return {
        "emoji": severity_emoji.get(error.severity, "❌"),
        "title": error.error_code or "Error",
        "message": error.user_message,
        "severity": error.severity.value,
        "retry_after": error.retry_after,
    }
