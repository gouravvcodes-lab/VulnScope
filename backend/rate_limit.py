import math
import time
import hashlib
from threading import Lock
from fastapi import HTTPException


class RateLimiter:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = Lock()
        self.windows = {}

    def check(self, rules):
        now = self.clock()

        with self.lock:
            for key in list(self.windows):
                if self.windows[key][1] <= now:
                    del self.windows[key]

            retry_after = 0

            for key, limit, seconds in rules:
                count, expires = self.windows.get(
                    key, (0, now + seconds)
                )

                if count >= limit:
                    retry_after = max(
                        retry_after,
                        math.ceil(expires - now)
                    )

            if retry_after:
                return retry_after

            for key, limit, seconds in rules:
                count, expires = self.windows.get(
                    key, (0, now + seconds)
                )

                self.windows[key] = (count + 1, expires)

            return 0


limiter = RateLimiter()


def enforce_limit(rules):
    retry = limiter.check(rules)

    if retry:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry)}
        )


def enforce_login_limit(email):
    account = hashlib.sha256(email.lower().encode()).hexdigest()

    enforce_limit([
        ("login-global", 120, 60),
        (f"login-account:{account}", 5, 60)
    ])


def enforce_registration_limit():
    enforce_limit([("register-global", 30, 60)])
