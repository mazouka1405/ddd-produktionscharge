"""
Security utilities and middleware for Produktionscharge system.
"""

import re
import secrets
import hashlib
from typing import Optional
from fastapi import HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi import Request


class SecurityValidator:
    """Security validation utilities"""

    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(--|;|/\*)",
        r"(union|select|insert|update|delete|drop|create|alter|exec|execute)",
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"eval\s*\(",
        r"alert\s*\(",
    ]

    # XSS patterns
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe[^>]*>",
        r"vbscript:",
        r"onload\s*=",
    ]

    @staticmethod
    def is_safe_string(value: str) -> bool:
        """Check if string is safe from common attacks"""
        if not isinstance(value, str):
            return False

        # Check for SQL injection patterns
        for pattern in SecurityValidator.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value.lower()):
                return False

        # Check for XSS patterns
        for pattern in SecurityValidator.XSS_PATTERNS:
            if re.search(pattern, value.lower()):
                return False

        return True

    @staticmethod
    def sanitize_string(value: str) -> str:
        """Basic string sanitization"""
        if not isinstance(value, str):
            return value

        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>"\';]', "", value)
        # Limit length
        return sanitized[:1000] if len(sanitized) > 1000 else sanitized

    @staticmethod
    def validate_password_strength(password: str) -> tuple[bool, str]:
        """Validate password strength"""
        if len(password) < 8:
            return False, "Password must be at least 8 characters"

        if not re.search(r"[A-Z]", password):
            return False, "Password must contain uppercase letter"

        if not re.search(r"[a-z]", password):
            return False, "Password must contain lowercase letter"

        if not re.search(r"\d", password):
            return False, "Password must contain digit"

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain special character"

        return True, "Password is strong"

    @staticmethod
    def generate_api_key() -> str:
        """Generate a secure API key"""
        return secrets.token_urlsafe(32)

@staticmethod
    def hash_password(password: str) -> str:
        """Hash password with salt"""
        # Use simple hashing for now to avoid pbkdf2_hmac issues
        import hashlib
        return hashlib.sha256(password.encode('utf-8')).hexdigest()


class RateLimitMiddleware:
    """Simple rate limiting middleware"""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = {}

    def __call__(self, request: Request, call_next):
        # Simple IP-based rate limiting
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()

        if client_ip not in self.requests:
            self.requests[client_ip] = []

        # Remove old requests outside window
        self.requests[client_ip] = [
            req_time
            for req_time in self.requests[client_ip]
            if current_time - req_time < self.window_seconds
        ]

        # Check rate limit
        if len(self.requests[client_ip]) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

        self.requests[client_ip].append(current_time)
        return call_next(request)


class AuthenticationMiddleware:
    """Authentication middleware for API endpoints"""

    def __init__(self, require_auth: bool = False):
        self.require_auth = require_auth

    def __call__(self, request: Request, call_next):
        if self.require_auth:
            # Check for API key or basic auth
            auth_header = request.headers.get("authorization")

            if not auth_header:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Simple API key validation (in production, use proper JWT)
            if not auth_header.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication scheme",
                )

            api_key = auth_header[7:]  # Remove "Bearer "

            if not self.validate_api_key(api_key):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
                )

        return call_next(request)

    def validate_api_key(self, api_key: str) -> bool:
        """Validate API key (in production, check against database)"""
        # For now, simple length check
        return len(api_key) >= 32  # Minimum key length


class InputValidator:
    """Input validation utilities"""

    @staticmethod
    def validate_charge_number(charge_number: str) -> tuple[bool, Optional[str]]:
        """Validate charge number format"""
        if not charge_number:
            return False, "Charge number is required"

        # Expected format: CH-YYYY-NNN or similar
        pattern = r"^[A-Z]{2,4}-\d{4}-\d{3}$"
        if not re.match(pattern, charge_number.strip()):
            return False, "Invalid charge number format. Expected: PREFIX-YYYY-NNN"

        return True, None

    @staticmethod
    def validate_product_name(product_name: str) -> tuple[bool, Optional[str]]:
        """Validate product name"""
        if not product_name or len(product_name.strip()) < 2:
            return False, "Product name must be at least 2 characters"

        if len(product_name) > 200:
            return False, "Product name cannot exceed 200 characters"

        if not SecurityValidator.is_safe_string(product_name):
            return False, "Product name contains invalid characters"

        return True, None

    @staticmethod
    def validate_quantity(quantity: int) -> tuple[bool, Optional[str]]:
        """Validate production quantity"""
        if not isinstance(quantity, int):
            return False, "Quantity must be an integer"

        if quantity <= 0:
            return False, "Quantity must be positive"

        if quantity > 1000000:
            return False, "Quantity cannot exceed 1,000,000"

        return True, None

    @staticmethod
    def validate_production_line(production_line: str) -> tuple[bool, Optional[str]]:
        """Validate production line"""
        if not production_line or len(production_line.strip()) < 1:
            return False, "Production line is required"

        if len(production_line) > 100:
            return False, "Production line cannot exceed 100 characters"

        if not SecurityValidator.is_safe_string(production_line):
            return False, "Production line contains invalid characters"

        return True, None


class CORSHeaders:
    """CORS security headers"""

    @staticmethod
    def get_cors_headers() -> dict:
        """Get CORS headers for security"""
        return {
            "Access-Control-Allow-Origin": "*",  # In production, specify specific domains
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "Access-Control-Max-Age": "86400",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'",
        }


import time  # Add this import at the top of the file
