import json
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from scanner.engine import run_assessment
from scanner.checks.transport import check_transport


def request(method, path, body=None):
    payload = json.dumps(body).encode() if body is not None else None

    req = Request(
        "http://127.0.0.1:8000" + path,
        data=payload,
        method=method,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urlopen(req, timeout=10) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        return error.code, json.loads(error.read())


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
