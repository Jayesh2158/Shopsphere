"""
ShopSphere Token Counting & Rate Limiting
Manages token usage, prevents exhaustion, and implements rate limiting
"""

import os
import time
import logging
from typing import Optional, Dict, List
from datetime import datetime, timedelta
from collections import deque

try:
    import tiktoken
except ImportError:
    tiktoken = None

logger = logging.getLogger(__name__)


class TokenCounter:
    """Count tokens before sending requests to OpenAI"""
    
    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
        self.encoding = None
        self.total_tokens_used = 0
        self.messages_count = 0
        
        # Load tokenizer
        try:
            if tiktoken:
                self.encoding = tiktoken.encoding_for_model(model)
            else:
                # Fallback: rough estimation (4 chars ≈ 1 token)
                logger.warning("tiktoken not available, using token estimation")
        except Exception as e:
            logger.warning(f"Could not load tokenizer for {model}: {e}")
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Number of tokens (estimated if tiktoken unavailable)
        """
        if not text:
            return 0
        
        if self.encoding:
            try:
                return len(self.encoding.encode(text))
            except Exception as e:
                logger.warning(f"Error counting tokens: {e}")
        
        # Fallback: rough estimation
        return len(text) // 4
    
    def count_messages_tokens(self, messages: List[Dict[str, str]]) -> int:
        """
        Count tokens for a list of messages
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            
        Returns:
            Total tokens for all messages
        """
        if not messages:
            return 0
        
        total = 0
        for msg in messages:
            # Add tokens for content
            if "content" in msg:
                total += self.count_tokens(msg["content"])
            
            # Add tokens for role (rough estimate: 4 tokens per role marker)
            total += 4
        
        # Add buffer for system message and formatting
        total += 20
        
        return total
    
    def will_exceed_limit(self, new_text: str, current_tokens: int, limit: int = 4096) -> bool:
        """
        Check if adding new text will exceed token limit
        
        Args:
            new_text: New text to add
            current_tokens: Current token count
            limit: Token limit (default 4096 for GPT-4o-mini context)
            
        Returns:
            True if would exceed limit
        """
        new_tokens = self.count_tokens(new_text)
        return current_tokens + new_tokens > limit
    
    def get_token_estimate(self) -> Dict[str, int]:
        """Get token usage estimate"""
        return {
            "total_used": self.total_tokens_used,
            "messages": self.messages_count,
            "avg_per_message": (
                self.total_tokens_used // self.messages_count
                if self.messages_count > 0
                else 0
            ),
        }


class RateLimiter:
    """Implement rate limiting to prevent quota exhaustion"""
    
    def __init__(
        self,
        requests_per_minute: int = 30,
        requests_per_hour: int = 500,
        tokens_per_minute: int = 90000,
    ):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.tokens_per_minute = tokens_per_minute
        
        # Tracking
        self.request_times: deque = deque(maxlen=100)  # Last 100 requests
        self.token_usage_times: deque = deque(maxlen=100)  # Last 100 token counts
        self.last_reset = datetime.now()
    
    def can_make_request(self, tokens: int = 500) -> Dict[str, any]:
        """
        Check if a request can be made without violating rate limits
        
        Args:
            tokens: Estimated tokens for the request
            
        Returns:
            Dict with 'allowed' boolean and wait time if not allowed
        """
        now = datetime.now()
        
        # Check requests per minute
        minute_ago = now - timedelta(minutes=1)
        requests_last_minute = sum(
            1 for t in self.request_times if t > minute_ago
        )
        
        if requests_last_minute >= self.requests_per_minute:
            oldest_request = min(self.request_times) if self.request_times else now
            wait_time = 60 - (now - oldest_request).total_seconds()
            return {
                "allowed": False,
                "reason": "minute_limit",
                "wait_seconds": max(1, int(wait_time)),
                "current": requests_last_minute,
                "limit": self.requests_per_minute,
            }
        
        # Check requests per hour
        hour_ago = now - timedelta(hours=1)
        requests_last_hour = sum(
            1 for t in self.request_times if t > hour_ago
        )
        
        if requests_last_hour >= self.requests_per_hour:
            oldest_request = min(self.request_times) if self.request_times else now
            wait_time = 3600 - (now - oldest_request).total_seconds()
            return {
                "allowed": False,
                "reason": "hour_limit",
                "wait_seconds": max(1, int(wait_time)),
                "current": requests_last_hour,
                "limit": self.requests_per_hour,
            }
        
        # Check tokens per minute
        tokens_last_minute = sum(
            t for t in self.token_usage_times
            if t["time"] > minute_ago
        )
        total_tokens = sum(t["tokens"] for t in [{"tokens": tokens}])
        
        if tokens_last_minute + total_tokens > self.tokens_per_minute:
            return {
                "allowed": False,
                "reason": "token_limit",
                "wait_seconds": 60,
                "current_tokens": tokens_last_minute,
                "limit_tokens": self.tokens_per_minute,
            }
        
        return {"allowed": True}
    
    def record_request(self, tokens: int = 0):
        """Record a request"""
        self.request_times.append(datetime.now())
        if tokens > 0:
            self.token_usage_times.append({
                "time": datetime.now(),
                "tokens": tokens,
            })
    
    def get_usage_stats(self) -> Dict[str, any]:
        """Get current usage statistics"""
        now = datetime.now()
        minute_ago = now - timedelta(minutes=1)
        hour_ago = now - timedelta(hours=1)
        
        requests_last_minute = sum(
            1 for t in self.request_times if t > minute_ago
        )
        requests_last_hour = sum(
            1 for t in self.request_times if t > hour_ago
        )
        tokens_last_minute = sum(
            t["tokens"] for t in self.token_usage_times if t["time"] > minute_ago
        )
        
        return {
            "requests_last_minute": {
                "current": requests_last_minute,
                "limit": self.requests_per_minute,
                "percentage": (requests_last_minute / self.requests_per_minute) * 100,
            },
            "requests_last_hour": {
                "current": requests_last_hour,
                "limit": self.requests_per_hour,
                "percentage": (requests_last_hour / self.requests_per_hour) * 100,
            },
            "tokens_last_minute": {
                "current": tokens_last_minute,
                "limit": self.tokens_per_minute,
                "percentage": (tokens_last_minute / self.tokens_per_minute) * 100,
            },
        }


class TokenBudget:
    """Manage token budget and warn about exhaustion"""
    
    def __init__(
        self,
        daily_limit: Optional[int] = None,
        monthly_limit: Optional[int] = None,
    ):
        # Load from env or use defaults
        self.daily_limit = daily_limit or int(os.getenv("TOKEN_DAILY_LIMIT", "100000"))
        self.monthly_limit = monthly_limit or int(os.getenv("TOKEN_MONTHLY_LIMIT", "2000000"))
        
        self.daily_used = 0
        self.monthly_used = 0
        self.last_reset_day = datetime.now().date()
        self.last_reset_month = datetime.now().month
    
    def add_tokens(self, count: int):
        """Add tokens to usage"""
        # Reset daily if new day
        if datetime.now().date() != self.last_reset_day:
            self.daily_used = 0
            self.last_reset_day = datetime.now().date()
        
        # Reset monthly if new month
        if datetime.now().month != self.last_reset_month:
            self.monthly_used = 0
            self.last_reset_month = datetime.now().month
        
        self.daily_used += count
        self.monthly_used += count
    
    def get_daily_percentage(self) -> float:
        """Get daily usage percentage"""
        if self.daily_limit <= 0:
            return 0
        return (self.daily_used / self.daily_limit) * 100
    
    def get_monthly_percentage(self) -> float:
        """Get monthly usage percentage"""
        if self.monthly_limit <= 0:
            return 0
        return (self.monthly_used / self.monthly_limit) * 100
    
    def is_daily_limit_exceeded(self) -> bool:
        """Check if daily limit exceeded"""
        return self.daily_used > self.daily_limit
    
    def is_monthly_limit_exceeded(self) -> bool:
        """Check if monthly limit exceeded"""
        return self.monthly_used > self.monthly_limit
    
    def get_warning_level(self) -> str:
        """Get warning level for display"""
        daily_pct = self.get_daily_percentage()
        
        if daily_pct >= 95:
            return "critical"  # 🚨
        elif daily_pct >= 80:
            return "warning"  # ⚠️
        elif daily_pct >= 60:
            return "info"  # ℹ️
        else:
            return "ok"  # ✅
    
    def get_budget_status(self) -> Dict[str, any]:
        """Get detailed budget status"""
        return {
            "daily": {
                "used": self.daily_used,
                "limit": self.daily_limit,
                "percentage": self.get_daily_percentage(),
                "remaining": max(0, self.daily_limit - self.daily_used),
                "exceeded": self.is_daily_limit_exceeded(),
            },
            "monthly": {
                "used": self.monthly_used,
                "limit": self.monthly_limit,
                "percentage": self.get_monthly_percentage(),
                "remaining": max(0, self.monthly_limit - self.monthly_used),
                "exceeded": self.is_monthly_limit_exceeded(),
            },
            "warning_level": self.get_warning_level(),
        }


# Global instances
token_counter = TokenCounter()
rate_limiter = RateLimiter()
token_budget = TokenBudget()
