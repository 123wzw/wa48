from threshold_manager import DynamicThresholdManager
from collections import deque
import threading


def create_manager():
    manager = object.__new__(DynamicThresholdManager)
    manager.lock = threading.Lock()
    manager.recent_times = deque(maxlen=100)
    manager.default_threshold = 10.0
    manager.min_threshold = 5.0
    manager.max_threshold = 50.0
    manager.multiplier = 10.0
    return manager


def test_default_threshold():
    manager = create_manager()
    threshold = manager.get_current_threshold()
    print(f'Default threshold: {threshold}ms')
    assert threshold == 10.0
    print('  ✓ PASSED')


def test_min_threshold():
    manager = create_manager()
    for _ in range(100):
        manager.record_match_time(0.1)
    
    threshold = manager.get_current_threshold()
    print(f'Threshold with very fast matches: {threshold}ms')
    assert threshold == 5.0
    print('  ✓ PASSED (min 5ms enforced)')


def test_max_threshold():
    manager = create_manager()
    for _ in range(100):
        manager.record_match_time(100.0)
    
    threshold = manager.get_current_threshold()
    print(f'Threshold with very slow matches: {threshold}ms')
    assert threshold == 50.0
    print('  ✓ PASSED (max 50ms enforced)')


def test_adaptive_threshold():
    manager = create_manager()
    for _ in range(100):
        manager.record_match_time(2.0)
    
    threshold = manager.get_current_threshold()
    avg = 2.0
    expected = min(50.0, max(5.0, avg * 10))
    print(f'Avg: {avg}ms, Expected threshold: {expected}ms, Actual: {threshold}ms')
    assert abs(threshold - expected) < 0.001
    print('  ✓ PASSED')


def test_stats():
    manager = create_manager()
    for i in range(50):
        manager.record_match_time(float(i))
    
    stats = manager.get_stats()
    print(f'Stats: {stats}')
    assert stats['sample_count'] == 50
    assert stats['min_threshold_ms'] == 5.0
    assert stats['max_threshold_ms'] == 50.0
    assert stats['multiplier'] == 10.0
    print('  ✓ PASSED')


def test_rolling_window():
    manager = create_manager()
    for i in range(150):
        manager.record_match_time(1.0)
    
    stats = manager.get_stats()
    print(f'Sample count after 150 records: {stats["sample_count"]}')
    assert stats['sample_count'] == 100
    print('  ✓ PASSED (rolling window of 100)')


if __name__ == '__main__':
    print('=== Testing Dynamic Threshold Manager ===\n')
    
    tests = [
        test_default_threshold,
        test_min_threshold,
        test_max_threshold,
        test_adaptive_threshold,
        test_stats,
        test_rolling_window,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        print(f'\n--- {test.__name__} ---')
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f'  ✗ FAILED: {e}')
            failed += 1
        except Exception as e:
            print(f'  ✗ ERROR: {e}')
            failed += 1
    
    print(f'\n=== Results: {passed} passed, {failed} failed ===')
