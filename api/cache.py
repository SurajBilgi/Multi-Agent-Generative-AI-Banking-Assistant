"""
High-Performance Redis Cache Manager

Features:
- Async Redis operations
- Intelligent caching strategies
- Cache invalidation patterns
- Performance monitoring
- Serialization handling
"""

import asyncio
import json
import pickle
import logging
from typing import Any, Optional, Dict, List, Union
from datetime import datetime, timedelta

import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool

logger = logging.getLogger(__name__)


class CacheManager:
    """High-performance Redis cache manager with intelligent caching strategies"""

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        max_connections: int = 50,
        retry_on_timeout: bool = True,
    ):
        self.redis_url = redis_url
        self.max_connections = max_connections
        self.retry_on_timeout = retry_on_timeout
        self.redis_client = None
        self.connection_pool = None
        self._health_status = {"connected": False, "error": None}

        # Cache statistics
        self.stats = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0, "errors": 0}

    async def initialize(self):
        """Initialize Redis connection pool"""
        try:
            # Create connection pool
            self.connection_pool = ConnectionPool.from_url(
                self.redis_url,
                max_connections=self.max_connections,
                retry_on_timeout=self.retry_on_timeout,
                decode_responses=False,  # We'll handle encoding ourselves
            )

            # Create Redis client
            self.redis_client = redis.Redis(
                connection_pool=self.connection_pool, decode_responses=False
            )

            # Test connection
            await self._test_connection()

            self._health_status = {"connected": True, "error": None}
            logger.info("✅ Cache manager initialized successfully")

        except Exception as e:
            self._health_status = {"connected": False, "error": str(e)}
            logger.error(f"❌ Cache initialization failed: {str(e)}")
            raise

    async def _test_connection(self):
        """Test Redis connection"""
        await self.redis_client.ping()

    def _serialize_value(self, value: Any) -> bytes:
        """Serialize value for storage"""
        try:
            if isinstance(value, (str, int, float, bool)):
                return json.dumps(value).encode("utf-8")
            else:
                # Use pickle for complex objects
                return pickle.dumps(value)
        except Exception as e:
            logger.error(f"Serialization error: {str(e)}")
            raise

    def _deserialize_value(self, value: bytes) -> Any:
        """Deserialize value from storage"""
        try:
            # Try JSON first (more efficient)
            try:
                return json.loads(value.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                # Fall back to pickle
                return pickle.loads(value)
        except Exception as e:
            logger.error(f"Deserialization error: {str(e)}")
            return None

    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        try:
            if not self.redis_client:
                return None

            value = await self.redis_client.get(key)

            if value is not None:
                self.stats["hits"] += 1
                return self._deserialize_value(value)
            else:
                self.stats["misses"] += 1
                return None

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache get error for key '{key}': {str(e)}")
            return None

    async def set(
        self, key: str, value: Any, expire: Optional[int] = None, nx: bool = False
    ) -> bool:
        """
        Set value in cache

        Args:
            key: Cache key
            value: Value to cache
            expire: Expiration time in seconds
            nx: Only set if key doesn't exist

        Returns:
            True if set successfully, False otherwise
        """
        try:
            if not self.redis_client:
                return False

            serialized_value = self._serialize_value(value)

            result = await self.redis_client.set(
                key, serialized_value, ex=expire, nx=nx
            )

            if result:
                self.stats["sets"] += 1
                return True
            return False

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache set error for key '{key}': {str(e)}")
            return False

    async def delete(self, key: str) -> bool:
        """
        Delete key from cache

        Args:
            key: Cache key to delete

        Returns:
            True if deleted, False otherwise
        """
        try:
            if not self.redis_client:
                return False

            result = await self.redis_client.delete(key)

            if result > 0:
                self.stats["deletes"] += 1
                return True
            return False

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache delete error for key '{key}': {str(e)}")
            return False

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            if not self.redis_client:
                return False

            result = await self.redis_client.exists(key)
            return result > 0

        except Exception as e:
            logger.error(f"Cache exists error for key '{key}': {str(e)}")
            return False

    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration time for a key"""
        try:
            if not self.redis_client:
                return False

            result = await self.redis_client.expire(key, seconds)
            return result

        except Exception as e:
            logger.error(f"Cache expire error for key '{key}': {str(e)}")
            return False

    async def ttl(self, key: str) -> int:
        """Get time to live for a key"""
        try:
            if not self.redis_client:
                return -1

            return await self.redis_client.ttl(key)

        except Exception as e:
            logger.error(f"Cache TTL error for key '{key}': {str(e)}")
            return -1

    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching a pattern

        Args:
            pattern: Redis pattern (e.g., "user:*", "*query*")

        Returns:
            Number of keys deleted
        """
        try:
            if not self.redis_client:
                return 0

            keys = await self.redis_client.keys(pattern)

            if keys:
                deleted = await self.redis_client.delete(*keys)
                self.stats["deletes"] += deleted
                return deleted

            return 0

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache invalidate pattern error for '{pattern}': {str(e)}")
            return 0

    async def mget(self, keys: List[str]) -> Dict[str, Any]:
        """
        Get multiple values at once

        Args:
            keys: List of cache keys

        Returns:
            Dictionary mapping keys to values
        """
        try:
            if not self.redis_client or not keys:
                return {}

            values = await self.redis_client.mget(keys)
            result = {}

            for key, value in zip(keys, values):
                if value is not None:
                    result[key] = self._deserialize_value(value)
                    self.stats["hits"] += 1
                else:
                    self.stats["misses"] += 1

            return result

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache mget error: {str(e)}")
            return {}

    async def mset(self, mapping: Dict[str, Any], expire: Optional[int] = None) -> bool:
        """
        Set multiple values at once

        Args:
            mapping: Dictionary of key-value pairs
            expire: Expiration time in seconds

        Returns:
            True if all set successfully
        """
        try:
            if not self.redis_client or not mapping:
                return False

            # Serialize all values
            serialized_mapping = {}
            for key, value in mapping.items():
                serialized_mapping[key] = self._serialize_value(value)

            # Set all values
            result = await self.redis_client.mset(serialized_mapping)

            # Set expiration if specified
            if result and expire:
                pipeline = self.redis_client.pipeline()
                for key in mapping.keys():
                    pipeline.expire(key, expire)
                await pipeline.execute()

            if result:
                self.stats["sets"] += len(mapping)
                return True

            return False

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache mset error: {str(e)}")
            return False

    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment a numeric value"""
        try:
            if not self.redis_client:
                return None

            result = await self.redis_client.incrby(key, amount)
            return result

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Cache increment error for key '{key}': {str(e)}")
            return None

    async def get_or_set(
        self, key: str, default_func, expire: Optional[int] = None
    ) -> Any:
        """
        Get value from cache, or set it using default_func if not found

        Args:
            key: Cache key
            default_func: Function to call if key not found (can be async)
            expire: Expiration time in seconds

        Returns:
            Cached or computed value
        """
        try:
            # Try to get from cache first
            value = await self.get(key)

            if value is not None:
                return value

            # Compute value
            if asyncio.iscoroutinefunction(default_func):
                computed_value = await default_func()
            else:
                computed_value = default_func()

            # Cache the computed value
            await self.set(key, computed_value, expire)

            return computed_value

        except Exception as e:
            logger.error(f"Cache get_or_set error for key '{key}': {str(e)}")
            # Return computed value even if caching fails
            if asyncio.iscoroutinefunction(default_func):
                return await default_func()
            else:
                return default_func()

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        try:
            if not self.redis_client:
                return {"connected": False, "error": "Redis client not initialized"}

            start_time = asyncio.get_event_loop().time()

            # Test basic operations
            test_key = "health_check_test"
            test_value = {"timestamp": datetime.now().isoformat()}

            # Set test value
            await self.set(test_key, test_value, expire=60)

            # Get test value
            retrieved_value = await self.get(test_key)

            # Clean up
            await self.delete(test_key)

            response_time = asyncio.get_event_loop().time() - start_time

            # Get Redis info
            info = await self.redis_client.info()

            return {
                "connected": retrieved_value is not None,
                "response_time": response_time,
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "total_commands_processed": info.get("total_commands_processed"),
                "stats": self.stats,
                "error": None,
            }

        except Exception as e:
            logger.error(f"Cache health check failed: {str(e)}")
            return {"connected": False, "response_time": None, "error": str(e)}

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        try:
            total_requests = self.stats["hits"] + self.stats["misses"]
            hit_rate = (
                (self.stats["hits"] / total_requests * 100) if total_requests > 0 else 0
            )

            # Get Redis memory info
            info = await self.redis_client.info("memory") if self.redis_client else {}

            return {
                "hits": self.stats["hits"],
                "misses": self.stats["misses"],
                "hit_rate": round(hit_rate, 2),
                "sets": self.stats["sets"],
                "deletes": self.stats["deletes"],
                "errors": self.stats["errors"],
                "memory_usage": info.get("used_memory_human", "N/A"),
                "peak_memory": info.get("used_memory_peak_human", "N/A"),
            }

        except Exception as e:
            logger.error(f"Error getting cache stats: {str(e)}")
            return {"error": str(e)}

    async def flush_all(self) -> bool:
        """Flush all cached data (use with caution)"""
        try:
            if not self.redis_client:
                return False

            await self.redis_client.flushall()

            # Reset stats
            self.stats = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0, "errors": 0}

            return True

        except Exception as e:
            logger.error(f"Cache flush error: {str(e)}")
            return False

    async def cleanup(self):
        """Clean up Redis connections"""
        try:
            if self.connection_pool:
                await self.connection_pool.disconnect()
                logger.info("Redis connections closed")
        except Exception as e:
            logger.error(f"Error during cache cleanup: {str(e)}")


class CacheKeyBuilder:
    """Helper class for building consistent cache keys"""

    @staticmethod
    def query_key(query: str, user_email: Optional[str] = None) -> str:
        """Build cache key for queries"""
        base = f"query:{hash(query)}"
        if user_email:
            base += f":{hash(user_email)}"
        return base

    @staticmethod
    def user_key(email: str) -> str:
        """Build cache key for user data"""
        return f"user:{hash(email)}"

    @staticmethod
    def eligibility_key(email: str) -> str:
        """Build cache key for eligibility data"""
        return f"eligibility:{hash(email)}"

    @staticmethod
    def rag_key(query: str) -> str:
        """Build cache key for RAG queries"""
        return f"rag:{hash(query)}"

    @staticmethod
    def card_info_key(card_type: str) -> str:
        """Build cache key for card information"""
        return f"card_info:{card_type.lower()}"

    @staticmethod
    def db_query_key(query: str, params: Optional[Dict] = None) -> str:
        """Build cache key for database queries"""
        base = f"db_query:{hash(query)}"
        if params:
            base += f":{hash(str(sorted(params.items())))}"
        return base


# Decorators for caching
def cache_result(expire: int = 300, key_func=None):
    """
    Decorator to cache function results

    Args:
        expire: Expiration time in seconds
        key_func: Function to generate cache key
    """

    def decorator(func):
        async def wrapper(*args, **kwargs):
            # This would need to be implemented with access to cache manager
            # For now, just call the function
            return await func(*args, **kwargs)

        return wrapper

    return decorator
