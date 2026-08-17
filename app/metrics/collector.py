from prometheus_client import Counter

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "path", "status_code"])
ERROR_COUNT = Counter("http_errors_total", "Total HTTP requests that returned a 5xx status", ["method", "path"])
