import unittest
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app
from rate_limit import RateLimiter


class Day5SecurityTests(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_rate_limit_window(self):
        now = [100.0]
        limiter = RateLimiter(clock=lambda: now[0])
        rules = [("account", 2, 60)]

        self.assertEqual(limiter.check(rules), 0)
        self.assertEqual(limiter.check(rules), 0)
        self.assertEqual(limiter.check(rules), 60)

        now[0] += 61

        self.assertEqual(limiter.check(rules), 0)

    def test_combined_rate_limits(self):
        limiter = RateLimiter(clock=lambda: 100.0)

        self.assertEqual(
            limiter.check([("global", 2, 60), ("a", 1, 60)]),
            0
        )

        self.assertEqual(
            limiter.check([("global", 2, 60), ("a", 1, 60)]),
            60
        )

        self.assertEqual(
            limiter.check([("global", 2, 60), ("b", 1, 60)]),
            0
        )

        self.assertEqual(
            limiter.check([("global", 2, 60), ("c", 1, 60)]),
            60
        )

    def test_login_rate_limit(self):
        email = f"limit-{uuid.uuid4().hex}@example.com"

        with patch("rate_limit.limiter", RateLimiter()):
            for _ in range(5):
                response = self.client.post("/auth/login", json={
                    "email": email,
                    "password": "invalid-test-password"
                })

                self.assertEqual(response.status_code, 401)

            response = self.client.post("/auth/login", json={
                "email": email,
                "password": "invalid-test-password"
            })

            self.assertEqual(response.status_code, 429)
            self.assertGreater(
                int(response.headers["Retry-After"]), 0
            )

    def test_registration_rate_limit(self):
        limiter = RateLimiter()

        for _ in range(30):
            limiter.check([("register-global", 30, 60)])

        with patch("rate_limit.limiter", limiter):
            response = self.client.post("/auth/register", json={
                "name": "Rate Limit Test",
                "email": f"test-{uuid.uuid4().hex}@example.com",
                "password": uuid.uuid4().hex
            })

            self.assertEqual(response.status_code, 429)

    def test_database_readiness(self):
        with patch("main.check_database", return_value=True):
            response = self.client.get("/ready")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["database"], "connected")

        with patch("main.check_database", return_value=False):
            response = self.client.get("/ready")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["database"], "unavailable")

    def test_security_headers(self):
        for path in ["/health", "/dashboard"]:
            with self.subTest(path=path):
                response = self.client.get(path)

                self.assertEqual(
                    response.headers["X-Content-Type-Options"],
                    "nosniff"
                )

                self.assertEqual(
                    response.headers["X-Frame-Options"],
                    "DENY"
                )

                self.assertEqual(
                    response.headers["Cache-Control"],
                    "no-store"
                )

                self.assertEqual(
                    response.headers["Referrer-Policy"],
                    "strict-origin-when-cross-origin"
                )


if __name__ == "__main__":
    unittest.main()
