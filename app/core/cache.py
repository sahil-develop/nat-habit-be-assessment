import hashlib
import json

from redis.asyncio import Redis, from_url

from app.core.config import settings

CACHE_TTL_SECONDS = 300

_redis: Redis | None = None


def get_redis() -> Redis:
    global _redis
    if _redis is None:
        _redis = from_url(settings.redis_url, decode_responses=True)
    return _redis


def _user_keys_set(user_id: int) -> str:
    return f"tasks:{user_id}:keys"


def build_task_list_cache_key(user_id: int, filters: dict) -> str:
    canonical = json.dumps(filters, sort_keys=True, default=str)
    digest = hashlib.sha1(canonical.encode()).hexdigest()
    return f"tasks:{user_id}:{digest}"


async def get_cached_task_list(user_id: int, filters: dict) -> str | None:
    redis = get_redis()
    key = build_task_list_cache_key(user_id, filters)
    return await redis.get(key)


async def set_cached_task_list(user_id: int, filters: dict, payload_json: str) -> None:
    redis = get_redis()
    key = build_task_list_cache_key(user_id, filters)
    async with redis.pipeline() as pipe:
        pipe.set(key, payload_json, ex=CACHE_TTL_SECONDS)
        pipe.sadd(_user_keys_set(user_id), key)
        pipe.expire(_user_keys_set(user_id), CACHE_TTL_SECONDS)
        await pipe.execute()


async def invalidate_task_list_cache(user_id: int) -> None:
    # keys are tracked in a set instead of SCANned by pattern, so this stays O(keys) and reliable
    redis = get_redis()
    keys_set = _user_keys_set(user_id)
    keys = await redis.smembers(keys_set)
    if keys:
        await redis.delete(*keys)
    await redis.delete(keys_set)
