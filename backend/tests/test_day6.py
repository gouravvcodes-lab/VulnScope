"""Run locally against the migrated development database, never a cloud DB."""
from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

import settings
from database import engine
from demo import DEMO_SECONDS, MAX_SCANS, purge_expired
from main import app
from models import User, UserSession, Report
from rate_limit import RateLimiter

KEY = "day6-test-only-" + "x" * 40
PROXY = {"X-VulnScope-Proxy-Key": KEY}


@unittest.skipIf(settings.DATABASE_URL or settings.DEMO_MODE, "Local database only")
class Day6Tests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.ids = []
        self.addCleanup(self.remove_test_guests)
        for target, value in [
            ("settings.DEMO_MODE", True),
            ("settings.PROXY_KEY", KEY),
            ("rate_limit.limiter", RateLimiter()),
        ]:
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def remove_test_guests(self):
        with Session(engine) as db:
            now = datetime.now(timezone.utc)
            db.execute(update(User).where(User.id.in_(self.ids), User.is_demo.is_(True))
                       .values(created_at=now - timedelta(seconds=DEMO_SECONDS + 1)))
            purge_expired(db, now)
            db.commit()

    def guest(self):
        response = self.client.post("/auth/demo", headers=PROXY)
        self.assertEqual(response.status_code, 201, response.text)
        token = response.json()
        self.assertEqual(token["expires_in"], DEMO_SECONDS)
        headers = {**PROXY, "Authorization": "Bearer " + token["access_token"]}
        me = self.client.get("/auth/me", headers=headers)
        self.assertEqual(me.status_code, 200, me.text)
        self.ids.append(me.json()["id"])
        return headers, me.json()["id"]

    def test_proxy_and_registration_disabled(self):
        self.assertEqual(self.client.post("/auth/demo").status_code, 403)
        self.assertEqual(self.client.get("/health").status_code, 200)
        payload = {"email": "demo@example.com", "password": "test-only-password-long"}
        self.assertEqual(self.client.post("/auth/register", headers=PROXY,
                         json={**payload, "name": "Test"}).status_code, 403)
        self.assertEqual(self.client.post("/auth/login", headers=PROXY, json=payload).status_code, 403)
        with patch("settings.DEMO_MODE", False):
            self.assertEqual(self.client.post("/auth/demo").status_code, 404)

    def test_seed_and_cross_guest_isolation(self):
        a, _ = self.guest()
        b, _ = self.guest()
        targets = self.client.get("/targets/", headers=a).json()
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0]["url"], "https://example.invalid/")
        scans = self.client.get("/scans/", headers=a).json()
        self.assertEqual(len(scans), 1)
        self.assertEqual(scans[0]["total_findings"], 10)
        self.assertEqual(self.client.get(f"/scans/{scans[0]['id']}", headers=b).status_code, 404)
        self.assertEqual(self.client.get(f"/targets/{targets[0]['id']}", headers=b).status_code, 404)
        with patch("settings.DEMO_MODE", False):
            self.assertEqual(self.client.get("/auth/me", headers=a).status_code, 401)

    def test_demo_write_limits(self):
        headers, _ = self.guest()
        target = self.client.get("/targets/", headers=headers).json()[0]
        self.assertEqual(self.client.delete(f"/targets/{target['id']}", headers=headers).status_code, 403)
        self.assertEqual(self.client.post("/targets/", headers=headers, json={
            "name": "Another target", "url": "https://example.org/",
            "authorisation_confirmed": True, "scope": "/"
        }).status_code, 403)
        finding = self.client.get("/findings/", headers=headers).json()[0]
        path = f"/findings/{finding['id']}/status"
        self.assertEqual(self.client.patch(path, headers=headers, json={
            "status": "resolved", "notes": "Free text is disabled"
        }).status_code, 400)
        self.assertEqual(self.client.patch(path, headers=headers, json={
            "status": "resolved"
        }).status_code, 200)
        with patch("findings.MAX_UPDATES", 1):
            self.assertEqual(self.client.patch(path, headers=headers, json={
                "status": "open"
            }).status_code, 429)
        for _ in range(MAX_SCANS - 1):
            response = self.client.post("/scans/", headers=headers, json={
                "target_id": target["id"], "profile": "hardened"
            })
            self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(self.client.post("/scans/", headers=headers, json={
            "target_id": target["id"], "profile": "hardened"
        }).status_code, 429)

    def test_durable_pdf_and_report_isolation(self):
        headers, _ = self.guest()
        scan = self.client.get("/scans/", headers=headers).json()[0]
        path = f"/reports/scans/{scan['id']}/pdf"
        response = self.client.post(path, headers=headers)
        self.assertEqual(response.status_code, 201, response.text[:200])
        self.assertTrue(response.content.startswith(b"%PDF"))
        report = self.client.get("/reports/", headers=headers).json()[0]
        with Session(engine) as db:
            self.assertEqual(db.get(Report, report["id"]).pdf_data, response.content)
        download = f"/reports/{report['id']}/pdf"
        self.assertEqual(self.client.get(download, headers=headers).content, response.content)
        other, _ = self.guest()
        self.assertEqual(self.client.get(download, headers=other).status_code, 404)
        with patch("reports.MAX_REPORTS", 1):
            self.assertEqual(self.client.post(path, headers=headers).status_code, 429)

    def test_guest_expiry_and_cleanup(self):
        headers, user_id = self.guest()
        now = datetime.now(timezone.utc)
        with Session(engine) as db:
            db.execute(update(User).where(User.id == user_id)
                       .values(created_at=now - timedelta(seconds=DEMO_SECONDS + 1)))
            db.execute(update(UserSession).where(UserSession.user_id == user_id)
                       .values(expires_at=now - timedelta(seconds=1)))
            db.commit()
        self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 401)
        self.guest()  # Guest creation triggers expiry cleanup.
        with Session(engine) as db:
            self.assertIsNone(db.scalar(select(User).where(User.id == user_id)))
