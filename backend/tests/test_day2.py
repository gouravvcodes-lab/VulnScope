import json
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from scanner.engine import run_assessment
from scanner.checks.transport import check_transport



import uuid as _test_uuid
from functools import lru_cache as _test_cache


def _raw_test_request(method, path, body=None, token=None):
    payload = json.dumps(body).encode() if body is not None else None

    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = "Bearer " + token

    req = Request(
        "http://127.0.0.1:8000" + path,
        data=payload,
        method=method,
        headers=headers
    )

    try:
        with urlopen(req, timeout=15) as response:
            data = response.read()
            return response.status, json.loads(data) if data else None

    except HTTPError as error:
        data = error.read()
        return error.code, json.loads(data) if data else None


@_test_cache(maxsize=1)
def _test_session_token():
    email = f"regression-{_test_uuid.uuid4().hex}@example.com"
    password = _test_uuid.uuid4().hex

    status, _ = _raw_test_request("POST", "/auth/register", {
        "name": "Regression Test User",
        "email": email,
        "password": password
    })

    if status != 201:
        raise RuntimeError("Unable to register regression test user")

    status, result = _raw_test_request("POST", "/auth/login", {
        "email": email,
        "password": password
    })

    if status != 200:
        raise RuntimeError("Unable to authenticate regression test user")

    token = result["access_token"]

    status, _ = _raw_test_request("POST", "/targets/", {
        "name": "Demo Application",
        "url": "https://example.invalid/",
        "authorisation_confirmed": True,
        "scope": "/"
    }, token=token)

    if status not in (200, 201):
        raise RuntimeError("Unable to create regression test target")

    return token


def request(method, path, body=None):
    return _raw_test_request(
        method,
        path,
        body,
        token=_test_session_token()
    )



class TestAssessmentEngine(unittest.TestCase):

    def test_needs_review(self):
        results = run_assessment("needs_review")
        self.assertEqual(len(results), 10)

    def test_hardened(self):
        self.assertEqual(len(run_assessment("hardened")), 0)

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            run_assessment("unknown")

    def test_https_unavailable(self):
        results = check_transport({"https_available": False})
        self.assertEqual(results[0].title, "HTTPS Unavailable")


class TestAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        status, targets = request("GET", "/targets/")
        if status != 200:
            raise RuntimeError("Target API unavailable")

        cls.target = next(
            t for t in targets
            if t["url"] == "https://example.invalid/"
            and t["status"] == "active"
        )

    def test_authorisation_required(self):
        status, _ = request("POST", "/targets/", {
            "name": "Validation Test",
            "url": "https://validation-test.invalid",
            "authorisation_confirmed": False
        })
        self.assertEqual(status, 400)

    def test_duplicate_target(self):
        status, _ = request("POST", "/targets/", {
            "name": self.target["name"],
            "url": self.target["url"],
            "authorisation_confirmed": True
        })
        self.assertEqual(status, 409)

    def test_invalid_url(self):
        status, _ = request("POST", "/targets/", {
            "name": "Invalid URL",
            "url": "not-a-url",
            "authorisation_confirmed": True
        })
        self.assertEqual(status, 422)

    def test_invalid_assessment_profile(self):
        status, _ = request("POST", "/scans/", {
            "target_id": self.target["id"],
            "profile": "unknown"
        })
        self.assertEqual(status, 422)

    def test_missing_target(self):
        status, _ = request("POST", "/scans/", {
            "target_id": 2147483647,
            "profile": "needs_review"
        })
        self.assertEqual(status, 404)

    def test_assessment_persistence(self):
        for profile, expected in [
            ("needs_review", 10),
            ("hardened", 0)
        ]:
            status, scan = request("POST", "/scans/", {
                "target_id": self.target["id"],
                "profile": profile
            })

            self.assertEqual(status, 201)
            self.assertEqual(scan["status"], "completed")
            self.assertEqual(scan["total_findings"], expected)

            status, stored = request("GET", f"/scans/{scan['id']}")
            self.assertEqual(status, 200)
            self.assertEqual(len(stored["findings"]), expected)


if __name__ == "__main__":
    unittest.main()

