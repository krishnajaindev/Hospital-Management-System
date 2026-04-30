import json

import redis


def get_redis_client(redis_url):
    try:
        return redis.Redis.from_url(redis_url, decode_responses=True)
    except redis.RedisError:
        return None


def get_cached_json(redis_url, key):
    client = get_redis_client(redis_url)
    if client is None:
        return None

    try:
        value = client.get(key)
        return json.loads(value) if value else None
    except (redis.RedisError, json.JSONDecodeError):
        return None


def set_cached_json(redis_url, key, value, timeout):
    client = get_redis_client(redis_url)
    if client is None:
        return

    try:
        client.setex(key, timeout, json.dumps(value))
    except (TypeError, redis.RedisError):
        pass


def invalidate_prefix(redis_url, prefix):
    client = get_redis_client(redis_url)
    if client is None:
        return

    try:
        keys = list(client.scan_iter(f"{prefix}*"))
        if keys:
            client.delete(*keys)
    except redis.RedisError:
        pass

