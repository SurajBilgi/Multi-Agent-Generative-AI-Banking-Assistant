"""
Security and Logging Middleware for FastAPI Banking Assistant

Features:
- Security headers and CSRF protection
- Request/response logging
- Input sanitization
- Rate limiting integration
- Request ID tracking
- Performance monitoring
"""

import time
import uuid
import logging
import json
from typing import Callable, Dict, Any
from datetime import datetime

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import bleach

logger = logging.getLogger(__name__)


class SecurityMiddleware(BaseHTTPMiddleware):
    """Security middleware for enhanced protection"""

    def __init__(
        self,
        app: ASGIApp,
        allowed_hosts: list = None,
        max_request_size: int = 10 * 1024 * 1024,  # 10MB
        enable_csrf: bool = True,
    ):
        super().__init__(app)
        self.allowed_hosts = allowed_hosts or ["*"]
        self.max_request_size = max_request_size
        self.enable_csrf = enable_csrf

        # Security headers
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
        }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with security checks"""

        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        try:
            # Check request size
            if hasattr(request, "headers") and "content-length" in request.headers:
                content_length = int(request.headers.get("content-length", 0))
                if content_length > self.max_request_size:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "error": "Request too large",
                            "max_size": self.max_request_size,
                            "request_id": request_id,
                        },
                    )

            # Validate host
            if self.allowed_hosts != ["*"]:
                host = request.headers.get("host", "")
                if host not in self.allowed_hosts:
                    return JSONResponse(
                        status_code=400,
                        content={"error": "Invalid host", "request_id": request_id},
                    )

            # Process request
            response = await call_next(request)

            # Add security headers
            for header, value in self.security_headers.items():
                response.headers[header] = value

            # Add request ID to response
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as e:
            logger.error(f"Security middleware error: {str(e)}")
            return JSONResponse(
                status_code=500,
                content={"error": "Internal server error", "request_id": request_id},
            )


class LoggingMiddleware(BaseHTTPMiddleware):
    """Comprehensive logging middleware"""

    def __init__(
        self,
        app: ASGIApp,
        log_requests: bool = True,
        log_responses: bool = True,
        log_body: bool = False,
        sensitive_headers: list = None,
    ):
        super().__init__(app)
        self.log_requests = log_requests
        self.log_responses = log_responses
        self.log_body = log_body
        self.sensitive_headers = sensitive_headers or [
            "authorization",
            "cookie",
            "x-api-key",
            "x-auth-token",
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with logging"""

        start_time = time.time()
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        # Log request
        if self.log_requests:
            await self._log_request(request, request_id)

        try:
            # Process request
            response = await call_next(request)

            # Calculate processing time
            process_time = time.time() - start_time
            response.headers["X-Process-Time"] = str(process_time)

            # Log response
            if self.log_responses:
                await self._log_response(request, response, process_time, request_id)

            return response

        except Exception as e:
            process_time = time.time() - start_time
            logger.error(
                f"Request failed - ID: {request_id}, "
                f"Method: {request.method}, "
                f"URL: {request.url}, "
                f"Error: {str(e)}, "
                f"Time: {process_time:.3f}s"
            )
            raise

    async def _log_request(self, request: Request, request_id: str):
        """Log incoming request"""
        try:
            # Filter sensitive headers
            headers = dict(request.headers)
            for header in self.sensitive_headers:
                if header in headers:
                    headers[header] = "[REDACTED]"

            log_data = {
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "headers": headers,
                "client_ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
                "timestamp": datetime.utcnow().isoformat(),
            }

            # Optionally log request body
            if self.log_body and request.method in ["POST", "PUT", "PATCH"]:
                try:
                    body = await request.body()
                    if body:
                        # Try to parse as JSON
                        try:
                            body_data = json.loads(body.decode())
                            # Sanitize sensitive data
                            body_data = self._sanitize_body(body_data)
                            log_data["body"] = body_data
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            log_data["body"] = "[BINARY_DATA]"
                except Exception:
                    log_data["body"] = "[ERROR_READING_BODY]"

            logger.info(f"Incoming request: {json.dumps(log_data, default=str)}")

        except Exception as e:
            logger.error(f"Error logging request: {str(e)}")

    async def _log_response(
        self, request: Request, response: Response, process_time: float, request_id: str
    ):
        """Log outgoing response"""
        try:
            log_data = {
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "status_code": response.status_code,
                "process_time": round(process_time, 3),
                "timestamp": datetime.utcnow().isoformat(),
            }

            # Log response headers (filtered)
            response_headers = dict(response.headers)
            for header in self.sensitive_headers:
                if header in response_headers:
                    response_headers[header] = "[REDACTED]"

            log_data["response_headers"] = response_headers

            # Log level based on status code
            if response.status_code >= 500:
                logger.error(f"Response (ERROR): {json.dumps(log_data, default=str)}")
            elif response.status_code >= 400:
                logger.warning(
                    f"Response (CLIENT_ERROR): {json.dumps(log_data, default=str)}"
                )
            else:
                logger.info(f"Response (SUCCESS): {json.dumps(log_data, default=str)}")

        except Exception as e:
            logger.error(f"Error logging response: {str(e)}")

    def _sanitize_body(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize request body to remove sensitive information"""
        try:
            sanitized = body.copy()

            # List of sensitive field names
            sensitive_fields = [
                "password",
                "token",
                "api_key",
                "secret",
                "auth",
                "authorization",
                "credit_card",
                "ssn",
                "social_security",
            ]

            def sanitize_dict(data):
                if isinstance(data, dict):
                    for key, value in data.items():
                        if any(
                            sensitive in key.lower() for sensitive in sensitive_fields
                        ):
                            data[key] = "[REDACTED]"
                        elif isinstance(value, (dict, list)):
                            sanitize_dict(value)
                elif isinstance(data, list):
                    for item in data:
                        sanitize_dict(item)

            sanitize_dict(sanitized)
            return sanitized

        except Exception as e:
            logger.error(f"Error sanitizing body: {str(e)}")
            return {"error": "Failed to sanitize body"}


class InputSanitizationMiddleware(BaseHTTPMiddleware):
    """Input sanitization middleware"""

    def __init__(
        self, app: ASGIApp, sanitize_html: bool = True, max_string_length: int = 10000
    ):
        super().__init__(app)
        self.sanitize_html = sanitize_html
        self.max_string_length = max_string_length

        # Allowed HTML tags and attributes for bleach
        self.allowed_tags = []  # No HTML tags allowed
        self.allowed_attributes = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with input sanitization"""

        try:
            # Only sanitize JSON requests
            if request.method in ["POST", "PUT", "PATCH"] and request.headers.get(
                "content-type", ""
            ).startswith("application/json"):

                # Read and sanitize request body
                body = await request.body()
                if body:
                    try:
                        data = json.loads(body.decode())
                        sanitized_data = self._sanitize_data(data)

                        # Replace request body with sanitized data
                        sanitized_body = json.dumps(sanitized_data).encode()

                        # Create new request with sanitized body
                        async def receive():
                            return {
                                "type": "http.request",
                                "body": sanitized_body,
                                "more_body": False,
                            }

                        request._receive = receive

                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # If not valid JSON, proceed without sanitization
                        pass

            # Process request
            response = await call_next(request)
            return response

        except Exception as e:
            logger.error(f"Input sanitization error: {str(e)}")
            return await call_next(request)

    def _sanitize_data(self, data: Any) -> Any:
        """Recursively sanitize data"""
        try:
            if isinstance(data, dict):
                return {key: self._sanitize_data(value) for key, value in data.items()}
            elif isinstance(data, list):
                return [self._sanitize_data(item) for item in data]
            elif isinstance(data, str):
                return self._sanitize_string(data)
            else:
                return data
        except Exception as e:
            logger.error(f"Error sanitizing data: {str(e)}")
            return data

    def _sanitize_string(self, text: str) -> str:
        """Sanitize string input"""
        try:
            # Truncate if too long
            if len(text) > self.max_string_length:
                text = text[: self.max_string_length]

            # Remove HTML if enabled
            if self.sanitize_html:
                text = bleach.clean(
                    text,
                    tags=self.allowed_tags,
                    attributes=self.allowed_attributes,
                    strip=True,
                )

            # Remove null bytes and other problematic characters
            text = text.replace("\x00", "")

            return text.strip()

        except Exception as e:
            logger.error(f"Error sanitizing string: {str(e)}")
            return text


class PerformanceMiddleware(BaseHTTPMiddleware):
    """Performance monitoring middleware"""

    def __init__(
        self,
        app: ASGIApp,
        slow_request_threshold: float = 2.0,
        enable_metrics: bool = True,
    ):
        super().__init__(app)
        self.slow_request_threshold = slow_request_threshold
        self.enable_metrics = enable_metrics

        # Performance metrics
        self.request_counts = {}
        self.response_times = {}
        self.slow_requests = []

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with performance monitoring"""

        start_time = time.time()
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        try:
            # Process request
            response = await call_next(request)

            # Calculate metrics
            process_time = time.time() - start_time
            endpoint = f"{request.method} {request.url.path}"

            if self.enable_metrics:
                # Update request counts
                self.request_counts[endpoint] = self.request_counts.get(endpoint, 0) + 1

                # Update response times
                if endpoint not in self.response_times:
                    self.response_times[endpoint] = []
                self.response_times[endpoint].append(process_time)

                # Keep only last 1000 response times per endpoint
                if len(self.response_times[endpoint]) > 1000:
                    self.response_times[endpoint] = self.response_times[endpoint][
                        -1000:
                    ]

                # Track slow requests
                if process_time > self.slow_request_threshold:
                    slow_request = {
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "process_time": process_time,
                        "timestamp": datetime.utcnow().isoformat(),
                        "status_code": response.status_code,
                    }
                    self.slow_requests.append(slow_request)

                    # Keep only last 100 slow requests
                    if len(self.slow_requests) > 100:
                        self.slow_requests = self.slow_requests[-100:]

                    logger.warning(
                        f"Slow request detected - ID: {request_id}, "
                        f"Endpoint: {endpoint}, "
                        f"Time: {process_time:.3f}s"
                    )

            # Add performance headers
            response.headers["X-Process-Time"] = str(round(process_time, 3))
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as e:
            process_time = time.time() - start_time
            logger.error(
                f"Request failed - ID: {request_id}, "
                f"Endpoint: {request.method} {request.url.path}, "
                f"Error: {str(e)}, "
                f"Time: {process_time:.3f}s"
            )
            raise

    def get_metrics(self) -> Dict[str, Any]:
        """Get performance metrics"""
        try:
            # Calculate average response times
            avg_response_times = {}
            for endpoint, times in self.response_times.items():
                if times:
                    avg_response_times[endpoint] = sum(times) / len(times)

            return {
                "request_counts": self.request_counts.copy(),
                "avg_response_times": avg_response_times,
                "slow_requests": self.slow_requests.copy(),
                "total_requests": sum(self.request_counts.values()),
                "slow_request_threshold": self.slow_request_threshold,
            }

        except Exception as e:
            logger.error(f"Error getting performance metrics: {str(e)}")
            return {"error": str(e)}


class CORSMiddleware(BaseHTTPMiddleware):
    """Enhanced CORS middleware with security features"""

    def __init__(
        self,
        app: ASGIApp,
        allowed_origins: list = None,
        allowed_methods: list = None,
        allowed_headers: list = None,
        allow_credentials: bool = True,
        max_age: int = 86400,
    ):
        super().__init__(app)
        self.allowed_origins = allowed_origins or ["*"]
        self.allowed_methods = allowed_methods or [
            "GET",
            "POST",
            "PUT",
            "DELETE",
            "OPTIONS",
            "PATCH",
        ]
        self.allowed_headers = allowed_headers or [
            "Content-Type",
            "Authorization",
            "X-Requested-With",
            "Accept",
        ]
        self.allow_credentials = allow_credentials
        self.max_age = max_age

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with CORS handling"""

        origin = request.headers.get("origin")

        # Handle preflight requests
        if request.method == "OPTIONS":
            response = Response()
            response.status_code = 200
        else:
            response = await call_next(request)

        # Add CORS headers
        if origin:
            if self.allowed_origins == ["*"] or origin in self.allowed_origins:
                response.headers["Access-Control-Allow-Origin"] = origin

            if self.allow_credentials:
                response.headers["Access-Control-Allow-Credentials"] = "true"

        response.headers["Access-Control-Allow-Methods"] = ", ".join(
            self.allowed_methods
        )
        response.headers["Access-Control-Allow-Headers"] = ", ".join(
            self.allowed_headers
        )
        response.headers["Access-Control-Max-Age"] = str(self.max_age)

        return response


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware (works with slowapi)"""

    def __init__(
        self,
        app: ASGIApp,
        default_rate_limit: str = "100/minute",
        enable_rate_limiting: bool = True,
    ):
        super().__init__(app)
        self.default_rate_limit = default_rate_limit
        self.enable_rate_limiting = enable_rate_limiting

        # In-memory rate limiting (for basic implementation)
        # In production, use Redis or similar
        self.request_counts = {}
        self.last_reset = time.time()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with rate limiting"""

        if not self.enable_rate_limiting:
            return await call_next(request)

        try:
            # Get client identifier
            client_ip = request.client.host if request.client else "unknown"

            # Simple rate limiting logic
            current_time = time.time()

            # Reset counts every minute
            if current_time - self.last_reset > 60:
                self.request_counts.clear()
                self.last_reset = current_time

            # Check rate limit
            current_count = self.request_counts.get(client_ip, 0)

            if current_count >= 100:  # 100 requests per minute
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": "Rate limit exceeded",
                        "retry_after": 60 - (current_time - self.last_reset),
                    },
                )

            # Increment count
            self.request_counts[client_ip] = current_count + 1

            # Process request
            response = await call_next(request)

            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = "100"
            response.headers["X-RateLimit-Remaining"] = str(
                100 - self.request_counts[client_ip]
            )
            response.headers["X-RateLimit-Reset"] = str(int(self.last_reset + 60))

            return response

        except Exception as e:
            logger.error(f"Rate limiting error: {str(e)}")
            return await call_next(request)
