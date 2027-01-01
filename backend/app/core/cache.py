import hashlib
import json
import logging
import time
from threading import Lock
from typing import Any, Optional

from app.core.config import settings

logger = logging.getLogger("campusassist.cache")


class CacheService:
    """
    Redis-backed cache with graceful in-memory TTL fallback.
    Supports campus-scoped FAQ answer caching and document-level invalidation.
    """

    def __init__(self) -> None:
        self._redis = None
        self._redis_available = False
        self._memory: dict[str, tuple[float, str]] = {}
        self._doc_index: dict[str, set[str]] = {}
        self._lock = Lock()
        self._connect_redis()

    def _connect_redis(self) -> None:
        try:
            import redis  # type: ignore

            client = redis.Redis.from_url(
                settings.REDIS_URL,
                socket_connect_timeout=1.0,
                socket_timeout=1.0,
                decode_responses=True,
            )
            client.ping()
            self._redis = client
            self._redis_available = True
            logger.info("Connected to Redis cache at %s", settings.REDIS_URL)
        except Exception as exc:
            self._redis = None
            self._redis_available = False
            logger.warning("Redis unavailable (%s). Using in-memory TTL cache fallback.", exc)

    @property
    def backend_name(self) -> str:
        return "redis" if self._redis_available else "memory"

    def make_query_key(self, campus_id: str, query: str) -> str:
        normalized = " ".join(query.lower().strip().split())
        digest = hashlib.sha256(f"{campus_id}:{normalized}".encode("utf-8")).hexdigest()[:32]
        return f"faq:{campus_id}:{digest}"

    def get(self, key: str) -> Optional[Any]:
        if self._redis_available and self._redis is not None:
            try:
                raw = self._redis.get(key)
                return json.loads(raw) if raw else None
            except Exception as exc:
                logger.warning("Redis GET failed (%s); falling back to memory.", exc)
        with self._lock:
            entry = self._memory.get(key)
            if not entry:
                return None
            expires_at, raw = entry
            if expires_at < time.time():
                self._memory.pop(key, None)
                return None
            return json.loads(raw)

    def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: Optional[int] = None,
        campus_id: Optional[str] = None,
        document_ids: Optional[list[str]] = None,
    ) -> None:
        ttl = ttl_seconds or settings.CACHE_TTL_SECONDS
        raw = json.dumps(value, default=str)
        if self._redis_available and self._redis is not None:
            try:
                self._redis.setex(key, ttl, raw)
                if campus_id:
                    self._redis.sadd(f"campus_keys:{campus_id}", key)
                if document_ids:
                    for doc_id in document_ids:
                        self._redis.sadd(f"doc_keys:{doc_id}", key)
                return
            except Exception as exc:
                logger.warning("Redis SET failed (%s); storing in memory.", exc)
        with self._lock:
            self._memory[key] = (time.time() + ttl, raw)
            if campus_id:
                self._doc_index.setdefault(f"campus:{campus_id}", set()).add(key)
            if document_ids:
                for doc_id in document_ids:
                    self._doc_index.setdefault(f"doc:{doc_id}", set()).add(key)

    def invalidate_campus(self, campus_id: str) -> int:
        removed = 0
        if self._redis_available and self._redis is not None:
            try:
                set_key = f"campus_keys:{campus_id}"
                keys = self._redis.smembers(set_key)
                if keys:
                    removed = self._redis.delete(*keys)
                self._redis.delete(set_key)
                return int(removed)
            except Exception as exc:
                logger.warning("Redis invalidate_campus failed: %s", exc)
        with self._lock:
            keys = self._doc_index.pop(f"campus:{campus_id}", set())
            for k in keys:
                if self._memory.pop(k, None) is not None:
                    removed += 1
        return removed

    def invalidate_document(self, document_id: str, campus_id: Optional[str] = None) -> int:
        removed = 0
        if self._redis_available and self._redis is not None:
            try:
                set_key = f"doc_keys:{document_id}"
                keys = self._redis.smembers(set_key)
                if keys:
                    removed = self._redis.delete(*keys)
                self._redis.delete(set_key)
                if campus_id:
                    removed += self.invalidate_campus(campus_id)
                return int(removed)
            except Exception as exc:
                logger.warning("Redis invalidate_document failed: %s", exc)
        with self._lock:
            keys = self._doc_index.pop(f"doc:{document_id}", set())
            for k in keys:
                if self._memory.pop(k, None) is not None:
                    removed += 1
        if campus_id:
            removed += self.invalidate_campus(campus_id)
        return removed


cache_service = CacheService()
