import unittest
import uuid

from scanner.engine import run_assessment
from test_day2 import request


class TestFindingIntelligence(unittest.TestCase):

    def test_references(self):
        findings = run_assessment("needs_review")

        self.assertEqual(len(findings), 10)

        for finding in findings:
            self.assertTrue(finding.reference.startswith("https://"))

    def test_classification(self):
        findings = run_assessment("needs_review")

        risks = [
            f.title for f in findings
            if f.classification == "potential_risk"
        ]

        self.assertIn("Mixed Content", risks)
        self.assertIn("Directory Listing Observed", risks)


class TestDay3API(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        status, targets = request("GET", "/targets/")

        if status != 200:
            raise RuntimeError("Target API unavailable")

        target = next(
            t for t in targets
            if t["status"] == "active"
            and t["authorisation_confirmed"]
        )

        status, scan = request("POST", "/scans/", {
            "target_id": target["id"],
            "profile": "needs_review"
        })

        if status != 201:
            raise RuntimeError("Test assessment creation failed")

        cls.scan_id = scan["id"]
        cls.finding_id = scan["findings"][0]["id"]

    def test_severity_filter(self):
        status, findings = request(
            "GET",
            f"/findings/?scan_id={self.scan_id}&severity=high"
        )

        self.assertEqual(status, 200)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["severity"], "high")

    def test_finding_details(self):
        status, finding = request(
            "GET", f"/findings/{self.finding_id}"
        )

        self.assertEqual(status, 200)
        self.assertTrue(finding["evidence"])
        self.assertTrue(finding["remediation"])
        self.assertTrue(finding["reference"])

    def test_remediation_history(self):
        status, finding = request(
            "PATCH",
            f"/findings/{self.finding_id}/status",
            {
                "status": "in_progress",
                "notes": "Automated remediation test"
            }
        )

        self.assertEqual(status, 200)
        self.assertEqual(finding["status"], "in_progress")

        status, stored = request(
            "GET", f"/findings/{self.finding_id}"
        )

        self.assertEqual(status, 200)

        notes = [
            record["notes"]
            for record in stored["remediation_history"]
        ]

        self.assertIn("Automated remediation test", notes)

    def test_invalid_remediation_status(self):
        status, _ = request(
            "PATCH",
            f"/findings/{self.finding_id}/status",
            {"status": "invalid"}
        )

        self.assertEqual(status, 422)

    def test_missing_finding(self):
        status, _ = request(
            "GET", "/findings/2147483647"
        )

        self.assertEqual(status, 404)

    def test_dashboard_counts(self):
        status, data = request(
            "GET", f"/dashboard?scan_id={self.scan_id}"
        )

        self.assertEqual(status, 200)
        self.assertEqual(data["summary"]["findings"], 10)
        self.assertEqual(sum(data["severity_counts"].values()), 10)
        self.assertEqual(sum(data["status_counts"].values()), 10)

    def test_archived_target(self):
        status, target = request("POST", "/targets/", {
            "name": "Archive Test Target",
            "url": f"https://archive-{uuid.uuid4().hex}.invalid",
            "authorisation_confirmed": True
        })

        self.assertEqual(status, 201)

        status, _ = request(
            "DELETE", f"/targets/{target['id']}"
        )

        self.assertEqual(status, 200)

        status, _ = request("POST", "/scans/", {
            "target_id": target["id"],
            "profile": "needs_review"
        })

        self.assertEqual(status, 409)


if __name__ == "__main__":
    unittest.main()
