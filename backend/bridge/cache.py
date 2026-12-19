import logging
from django.core.cache import cache
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


def statistics(loader):
    try:
        data = cache.get("bridge:stats")
        if data is not None:
            logger.debug("stats hit")
            return data
        logger.debug("stats miss")
    except RedisError:
        logger.warning("stats unavailable")
        return loader()
    data = loader()
    try:
        cache.set("bridge:stats", data, 30)
    except RedisError:
        logger.warning("stats write failed")
    return data
