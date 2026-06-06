import threading
from collections import deque


class DynamicThresholdManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self):
        self.lock = threading.Lock()
        self.recent_times = deque(maxlen=100)
        self.default_threshold = 10.0
        self.min_threshold = 5.0
        self.max_threshold = 50.0
        self.multiplier = 10.0
    
    def record_match_time(self, elapsed_ms):
        with self.lock:
            self.recent_times.append(elapsed_ms)
    
    def _calculate_threshold_unlocked(self):
        if len(self.recent_times) == 0:
            return self.default_threshold
        
        avg = sum(self.recent_times) / len(self.recent_times)
        threshold = avg * self.multiplier
        
        threshold = max(threshold, self.min_threshold)
        threshold = min(threshold, self.max_threshold)
        
        return threshold
    
    def get_current_threshold(self):
        with self.lock:
            return self._calculate_threshold_unlocked()
    
    def get_stats(self):
        with self.lock:
            count = len(self.recent_times)
            if count == 0:
                avg = 0.0
            else:
                avg = sum(self.recent_times) / count
            
            current_threshold = self._calculate_threshold_unlocked()
            
            return {
                'sample_count': count,
                'average_ms': round(avg, 4),
                'current_threshold_ms': round(current_threshold, 4),
                'min_threshold_ms': self.min_threshold,
                'max_threshold_ms': self.max_threshold,
                'multiplier': self.multiplier
            }


def get_threshold_manager():
    return DynamicThresholdManager()
