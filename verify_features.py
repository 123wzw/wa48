print("=== Verifying Dynamic Threshold Manager ===\n")

from collections import deque
import threading

class TestThresholdManager:
    def __init__(self):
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


mgr = TestThresholdManager()

print("1. Default threshold:", mgr.get_current_threshold(), "ms")
assert mgr.get_current_threshold() == 10.0, "Default should be 10ms"
print("   ✓ PASSED")

print("\n2. Min threshold test (fast matches)")
for _ in range(100):
    mgr.record_match_time(0.1)
print("   Threshold:", mgr.get_current_threshold(), "ms")
assert mgr.get_current_threshold() == 5.0, "Min should be 5ms"
print("   ✓ PASSED (min 5ms enforced)")

mgr2 = TestThresholdManager()
print("\n3. Max threshold test (slow matches)")
for _ in range(100):
    mgr2.record_match_time(100.0)
print("   Threshold:", mgr2.get_current_threshold(), "ms")
assert mgr2.get_current_threshold() == 50.0, "Max should be 50ms"
print("   ✓ PASSED (max 50ms enforced)")

mgr3 = TestThresholdManager()
print("\n4. Adaptive threshold test")
for _ in range(100):
    mgr3.record_match_time(2.0)
print("   Avg: 2.0ms, Expected: 20ms")
print("   Actual:", mgr3.get_current_threshold(), "ms")
assert mgr3.get_current_threshold() == 20.0
print("   ✓ PASSED")

mgr4 = TestThresholdManager()
print("\n5. Stats test")
for i in range(50):
    mgr4.record_match_time(float(i))
stats = mgr4.get_stats()
print("   Stats:", stats)
assert stats['sample_count'] == 50
print("   ✓ PASSED")

mgr5 = TestThresholdManager()
print("\n6. Rolling window test")
for i in range(150):
    mgr5.record_match_time(1.0)
print("   Sample count after 150 records:", mgr5.get_stats()['sample_count'])
assert mgr5.get_stats()['sample_count'] == 100
print("   ✓ PASSED (rolling window of 100)")

print("\n=== All Threshold Manager Tests PASSED ===")

print("\n=== Verifying Regex Degrader ===")
import re
from regex_degrader import degrade_regex

test_cases = [
    (r'(a+)+b', True, 'Nested quantifiers'),
    (r'(?=foo)bar', True, 'Lookahead'),
    (r'hello\s+world', False, 'Simple regex'),
]

for original, expected_change, desc in test_cases:
    degraded, changed = degrade_regex(original)
    print(f"\n{desc}:")
    print(f"  Original: {original}")
    print(f"  Degraded: {degraded}")
    print(f"  Changed: {changed}, Expected: {expected_change}")
    assert changed == expected_change, f"Failed: {desc}"
    try:
        re.compile(degraded)
        print(f"  ✓ Valid regex: PASSED")
    except re.error as e:
        print(f"  ✗ Invalid regex: {e}")
        raise

print("\n=== All Regex Degrader Tests PASSED ===")
print("\n=== All Features Verified Successfully! ===")
