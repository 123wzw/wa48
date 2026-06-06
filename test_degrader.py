from regex_degrader import degrade_regex


def test_nested_quantifiers():
    original = r'(a+)+b'
    degraded, changed = degrade_regex(original)
    print(f'Nested quantifiers: {original} -> {degraded} (changed: {changed})')
    assert changed == True
    assert '+)+' not in degraded
    print('  ✓ PASSED')


def test_remove_lookarounds():
    original = r'(?=foo)bar(?<=baz)'
    degraded, changed = degrade_regex(original)
    print(f'Lookarounds: {original} -> {degraded} (changed: {changed})')
    assert changed == True
    assert '(?=' not in degraded
    assert '(?<=' not in degraded
    print('  ✓ PASSED')


def test_simple_regex_unchanged():
    original = r'hello\s+world'
    degraded, changed = degrade_regex(original)
    print(f'Simple regex: {original} -> {degraded} (changed: {changed})')
    assert changed == False
    assert degraded == original
    print('  ✓ PASSED')


def test_deeply_nested():
    original = r'((a+)+)+'
    degraded, changed = degrade_regex(original)
    print(f'Deeply nested: {original} -> {degraded} (changed: {changed})')
    assert changed == True
    print('  ✓ PASSED')


if __name__ == '__main__':
    print('=== Testing Regex Degrader ===\n')
    
    tests = [
        test_nested_quantifiers,
        test_remove_lookarounds,
        test_simple_regex_unchanged,
        test_deeply_nested,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f'  ✗ FAILED: {e}')
            failed += 1
        except Exception as e:
            print(f'  ✗ ERROR: {e}')
            failed += 1
        print()
    
    print(f'=== Results: {passed} passed, {failed} failed ===')
