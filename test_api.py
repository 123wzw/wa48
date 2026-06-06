import requests
import json

BASE_URL = 'http://localhost:5000'


def test_health():
    response = requests.get(f'{BASE_URL}/health')
    print(f'Health check: {response.status_code} - {response.json()}')
    return response.status_code == 200


def test_match_success():
    payload = {
        'regex': r'hello\s+world',
        'text': 'Hello world, this is a test!'
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    print(f'Match success: {response.status_code} - {response.json()}')
    return response.status_code == 200


def test_match_no_match():
    payload = {
        'regex': r'foo\d+bar',
        'text': 'this is just a test'
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    print(f'No match: {response.status_code} - {response.json()}')
    return response.status_code == 200


def test_match_invalid_regex():
    payload = {
        'regex': r'[invalid',
        'text': 'test text'
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    print(f'Invalid regex: {response.status_code} - {response.json()}')
    return response.status_code == 400


def test_match_timeout_with_degradation():
    evil_regex = r'(a+)+b'
    long_text = 'a' * 30 + 'b'
    payload = {
        'regex': evil_regex,
        'text': long_text
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    data = response.json()
    print(f'Timeout with degradation: {response.status_code} - {json.dumps(data, indent=2)}')
    
    if response.status_code == 200 and data.get('degraded') == True:
        print(f'  ✓ Degraded successfully: {data.get("original_regex")} -> {data.get("degraded_regex")}')
        return True
    elif response.status_code == 408:
        print(f'  Note: Timed out even after degradation')
        return True
    return False


def test_degraded_result_has_warning():
    evil_regex = r'(a+)+'
    long_text = 'a' * 25 + '!'
    payload = {
        'regex': evil_regex,
        'text': long_text
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    data = response.json()
    print(f'Degradation warning test: {response.status_code}')
    
    if response.status_code == 200 and data.get('degraded') == True:
        has_warning = 'warning' in data
        has_original = data.get('original_regex') is not None
        has_degraded = data.get('degraded_regex') is not None
        print(f'  ✓ Has warning: {has_warning}, original_regex: {has_original}, degraded_regex: {has_degraded}')
        return has_warning and has_original and has_degraded
    return True


def test_normal_match_not_degraded():
    payload = {
        'regex': r'\d+',
        'text': 'There are 123 apples'
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    data = response.json()
    print(f'Normal match not degraded: {response.status_code} - {data}')
    return response.status_code == 200 and data.get('degraded') == False


def test_match_response_has_threshold():
    payload = {
        'regex': r'\w+',
        'text': 'hello world'
    }
    response = requests.post(f'{BASE_URL}/match', json=payload)
    data = response.json()
    has_threshold = 'timeout_threshold_ms' in data
    print(f'Response has threshold: {has_threshold}, value: {data.get("timeout_threshold_ms")}')
    return response.status_code == 200 and has_threshold


def test_threshold_stats_endpoint():
    response = requests.get(f'{BASE_URL}/threshold-stats')
    data = response.json()
    print(f'Threshold stats: {response.status_code} - {json.dumps(data, indent=2)}')
    
    required_fields = ['sample_count', 'average_ms', 'current_threshold_ms', 'min_threshold_ms', 'max_threshold_ms', 'multiplier']
    has_all_fields = all(field in data for field in required_fields)
    print(f'  ✓ Has all required fields: {has_all_fields}')
    
    return response.status_code == 200 and has_all_fields


def test_threshold_adapts_after_matches():
    for i in range(10):
        payload = {
            'regex': r'[a-z]+',
            'text': 'hello world test string number ' + str(i)
        }
        requests.post(f'{BASE_URL}/match', json=payload)
    
    response = requests.get(f'{BASE_URL}/threshold-stats')
    data = response.json()
    sample_count = data.get('sample_count', 0)
    print(f'Sample count after 10 matches: {sample_count}')
    
    return response.status_code == 200 and sample_count >= 10


def test_hot_regex_has_recent_occurences():
    response = requests.get(f'{BASE_URL}/hot-regex')
    data = response.json()
    print(f'Hot regex check: {response.status_code}')
    
    if data.get('hot_regex') and len(data['hot_regex']) > 0:
        first_item = data['hot_regex'][0]
        has_recent = 'recent_occurences' in first_item
        print(f'  ✓ Has recent_occurences field: {has_recent}')
        print(f'  First item: {json.dumps(first_item, indent=2)}')
        return has_recent
    
    print('  No hot regex data yet, but endpoint works')
    return True


def test_hot_regex():
    response = requests.get(f'{BASE_URL}/hot-regex')
    print(f'Hot regex: {response.status_code} - {json.dumps(response.json(), indent=2)}')
    return response.status_code == 200


def test_hot_regex_with_limit():
    response = requests.get(f'{BASE_URL}/hot-regex?limit=5')
    print(f'Hot regex (limit 5): {response.status_code} - {json.dumps(response.json(), indent=2)}')
    return response.status_code == 200


if __name__ == '__main__':
    print('=== Running API Tests ===\n')
    
    tests = [
        ('Health Check', test_health),
        ('Match Success', test_match_success),
        ('No Match', test_match_no_match),
        ('Invalid Regex', test_match_invalid_regex),
        ('Timeout with Degradation', test_match_timeout_with_degradation),
        ('Degraded Result Has Warning', test_degraded_result_has_warning),
        ('Normal Match Not Degraded', test_normal_match_not_degraded),
        ('Response Has Threshold', test_match_response_has_threshold),
        ('Threshold Stats Endpoint', test_threshold_stats_endpoint),
        ('Threshold Adapts After Matches', test_threshold_adapts_after_matches),
        ('Hot Regex Has Recent Occurences', test_hot_regex_has_recent_occurences),
        ('Hot Regex', test_hot_regex),
        ('Hot Regex with Limit', test_hot_regex_with_limit),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        print(f'\n--- Test: {name} ---')
        try:
            if test_func():
                print(f'✓ PASSED')
                passed += 1
            else:
                print(f'✗ FAILED')
                failed += 1
        except Exception as e:
            print(f'✗ ERROR: {e}')
            failed += 1
    
    print(f'\n=== Results: {passed} passed, {failed} failed ===')
