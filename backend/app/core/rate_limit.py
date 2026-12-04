from collections import defaultdict, deque
from time import time
from fastapi import Request, HTTPException
from app.core.config import settings

_hits: dict[str, deque[float]] = defaultdict(deque)

def rate_limit(request: Request):
    key = f"{request.client.host if request.client else 'unknown'}:{request.url.path}"
    now = time()
    bucket = _hits[key]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_per_minute:
        raise HTTPException(status_code=429, detail="Too many requests. Please try again shortly.")
    bucket.append(now)
