import multiprocessing
from flask import Flask, request, jsonify

from regex_matcher import match_with_timeout, RegexTimeoutError
from redis_client import get_redis_client
from regex_degrader import degrade_regex
from threshold_manager import get_threshold_manager

app = Flask(__name__)
redis_client = get_redis_client()
threshold_manager = get_threshold_manager()

DEGRADED_TIMEOUT_MS = 100


@app.route('/match', methods=['POST'])
def match():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400
    
    regex = data.get('regex')
    text = data.get('text')
    
    if not regex or not text:
        return jsonify({'error': 'Both "regex" and "text" fields are required'}), 400
    
    current_threshold = threshold_manager.get_current_threshold()
    
    try:
        result, elapsed_ms = match_with_timeout(regex, text, timeout_ms=current_threshold)
        threshold_manager.record_match_time(elapsed_ms)
        return jsonify({
            'match': result,
            'matched': result is not None,
            'elapsed_ms': round(elapsed_ms, 4),
            'degraded': False,
            'original_regex': regex,
            'degraded_regex': None,
            'timeout_threshold_ms': round(current_threshold, 4)
        }), 200
    except RegexTimeoutError:
        try:
            redis_client.record_timeout_regex(regex)
        except Exception:
            pass
        
        degraded_regex, was_degraded = degrade_regex(regex)
        
        if was_degraded and degraded_regex != regex:
            try:
                result, elapsed_ms = match_with_timeout(
                    degraded_regex, text, timeout_ms=DEGRADED_TIMEOUT_MS
                )
                threshold_manager.record_match_time(elapsed_ms)
                return jsonify({
                    'match': result,
                    'matched': result is not None,
                    'elapsed_ms': round(elapsed_ms, 4),
                    'degraded': True,
                    'original_regex': regex,
                    'degraded_regex': degraded_regex,
                    'warning': 'Original regex timed out, using degraded version',
                    'timeout_threshold_ms': round(current_threshold, 4)
                }), 200
            except Exception as e:
                return jsonify({
                    'error': 'Regex matching timed out even after degradation',
                    'timeout_ms': round(current_threshold, 4),
                    'degraded': True,
                    'original_regex': regex,
                    'degraded_regex': degraded_regex,
                    'timeout_threshold_ms': round(current_threshold, 4)
                }), 408
        
        return jsonify({
            'error': 'Regex matching timed out',
            'timeout_ms': round(current_threshold, 4),
            'degraded': False,
            'original_regex': regex,
            'degraded_regex': None,
            'timeout_threshold_ms': round(current_threshold, 4)
        }), 408
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


@app.route('/hot-regex', methods=['GET'])
def hot_regex():
    try:
        top_n = request.args.get('limit', 10, type=int)
        top_n = min(max(top_n, 1), 100)
        results = redis_client.get_hot_regex(top_n=top_n)
        return jsonify({
            'hot_regex': results,
            'count': len(results)
        }), 200
    except Exception as e:
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200


@app.route('/threshold-stats', methods=['GET'])
def threshold_stats():
    try:
        stats = threshold_manager.get_stats()
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


if __name__ == '__main__':
    multiprocessing.freeze_support()
    app.run(host='0.0.0.0', port=5000, debug=False)
