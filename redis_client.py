import redis
import os
import time
import uuid


class RedisClient:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_client()
        return cls._instance
    
    def _init_client(self):
        host = os.environ.get('REDIS_HOST', 'localhost')
        port = int(os.environ.get('REDIS_PORT', 6379))
        db = int(os.environ.get('REDIS_DB', 0))
        password = os.environ.get('REDIS_PASSWORD', None)
        
        self.client = redis.Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=True
        )
    
    def record_timeout_regex(self, regex_pattern):
        key_total = 'hot_regex_timeout'
        self.client.zincrby(key_total, 1, regex_pattern)
        
        key_recent = f'regex_timeout_events:{regex_pattern}'
        timestamp = time.time()
        event_id = f'{timestamp}:{uuid.uuid4().hex}'
        self.client.zadd(key_recent, {event_id: timestamp})
        self.client.expire(key_recent, 7200)
    
    def _get_recent_count(self, regex_pattern, window_seconds=3600):
        key_recent = f'regex_timeout_events:{regex_pattern}'
        cutoff = time.time() - window_seconds
        try:
            count = self.client.zcount(key_recent, cutoff, '+inf')
            return count
        except Exception:
            return 0
    
    def _cleanup_old_events(self, regex_pattern, window_seconds=3600):
        key_recent = f'regex_timeout_events:{regex_pattern}'
        cutoff = time.time() - window_seconds
        try:
            self.client.zremrangebyscore(key_recent, '-inf', cutoff)
        except Exception:
            pass
    
    def get_hot_regex(self, top_n=10, recent_window_seconds=3600):
        key_total = 'hot_regex_timeout'
        results = self.client.zrevrange(key_total, 0, top_n - 1, withscores=True)
        
        hot_list = []
        for regex, score in results:
            self._cleanup_old_events(regex, recent_window_seconds)
            recent_count = self._get_recent_count(regex, recent_window_seconds)
            hot_list.append({
                'regex': regex,
                'timeout_count': int(score),
                'recent_occurences': recent_count
            })
        
        return hot_list


def get_redis_client():
    return RedisClient()
