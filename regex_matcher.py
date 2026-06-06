import re
import multiprocessing
import time


class RegexTimeoutError(Exception):
    pass


def _match_worker(regex_pattern, text, queue):
    try:
        start_time = time.perf_counter()
        result = re.search(regex_pattern, text)
        elapsed = (time.perf_counter() - start_time) * 1000
        queue.put(('success', result.group(0) if result else None, elapsed))
    except Exception as e:
        queue.put(('error', str(e), 0))


def match_with_timeout(regex_pattern, text, timeout_ms=10):
    queue = multiprocessing.Queue()
    process = multiprocessing.Process(
        target=_match_worker,
        args=(regex_pattern, text, queue)
    )
    
    process.start()
    process.join(timeout=timeout_ms / 1000.0)
    
    if process.is_alive():
        process.terminate()
        process.join()
        raise RegexTimeoutError(f"Regex matching exceeded {timeout_ms}ms timeout")
    
    if not queue.empty():
        status, result, elapsed = queue.get()
        if status == 'error':
            raise ValueError(f"Regex error: {result}")
        return result, elapsed
    
    raise RuntimeError("Unexpected error: no result from worker process")
