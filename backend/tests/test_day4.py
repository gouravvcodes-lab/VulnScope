import unittest
import uuid
from datetime import datetime, timezone, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from main import app
from database import engine
from models import Target, UserSession
from security import hash_password, verify_password, hash_session_token


class Day4Tests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.password = uuid.uuid4().hex
        cls.email_a = f"test-a-{uuid.uuid4().hex}@example.com"
        cls.email_b = f"test-b-{uuid.uuid4().hex}@example.com"

        for email in [cls.email_a, cls.email_b]:
            response = cls.client.post("/auth/register", json={
                "name": "Day 4 Test User",
                "email": email,
                "password": cls.password
            })

            assert response.status_code == 201
            assert "password_hash" not in response.json()

        cls.headers_a = cls.login_headers(cls.email_a)
        cls.headers_b = cls.login_headers(cls.email_b)

        target = cls.client.post("/targets/", headers=cls.headers_a, json={
            "name": "Day 4 Test Target",
            "url": "https://example.invalid/",
            "authorisation_confirmed": True,
            "scope": "/"
        })

        assert target.status_code in (200, 201)
        cls.target_id = target.json()["id"]

        scan = cls.client.post("/scans/", headers=cls.headers_a, json={
            "target_id": cls.target_id,
            "profile": "needs_review"
        })

        assert scan.status_code in (200, 201)
        cls.scan_id = scan.json()["id"]

    @classmethod
    def login_headers(cls, email):
        response = cls.client.post("/auth/login", json={
            "email": email,
            "password": cls.password
        })

        assert response.status_code == 200

        return {
            "Authorization": "Bearer " + response.json()["access_token"]
        }

    def test_password_hashing(self):
        first = hash_password(self.password)
        second = hash_password(self.password)

        self.assertNotEqual(first, second)
        self.assertTrue(verify_password(self.password, first))
        self.assertFalse(verify_password("incorrect", first))
        self.assertFalse(verify_password(self.password, "!disabled"))

    def test_duplicate_registration(self):
        response = self.client.post("/auth/register", json={
            "name": "Duplicate",
            "email": self.email_a,
            "password": self.password
        })

        self.assertEqual(response.status_code, 409)

    def test_password_validation_redaction(self):
        password = "short-secret"

        response = self.client.post("/auth/register", json={
            "name": "Test",
            "email": self.email_a,
            "password": password
        })

        self.assertEqual(response.status_code, 422)
        self.assertNotIn(password, response.text)

    def test_invalid_login(self):
        response = self.client.post("/auth/login", json={
            "email": self.email_a,
            "password": "incorrect"
        })

        self.assertEqual(response.status_code, 401)
        self.assertNotIn("access_token", response.json())

    def test_unauthenticated_access(self):
        for path in ["/dashboard", "/targets/", "/findings/", "/reports/", "/auth/me"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)

    def test_cross_user_isolation(self):
        for path in [
            f"/targets/{self.target_id}",
            f"/scans/{self.scan_id}"
        ]:
            with self.subTest(path=path):
                self.assertEqual(
                    self.client.get(path, headers=self.headers_a).status_code,
                    200
                )

                self.assertIn(
                    self.client.get(path, headers=self.headers_b).status_code,
                    (403, 404)
                )

        findings = self.client.get(
            f"/findings/?scan_id={self.scan_id}",
            headers=self.headers_a
        )

        self.assertEqual(findings.status_code, 200)
        self.assertTrue(findings.json())

        finding_id = findings.json()[0]["id"]

        response = self.client.get(
            f"/findings/{finding_id}",
            headers=self.headers_b
        )

        self.assertIn(response.status_code, (403, 404))

    def test_database_target_uniqueness(self):
        with Session(engine) as db:
            original = db.get(Target, self.target_id)
            duplicate = Target(
                user_id=original.user_id,
                url=original.url,
                name="Duplicate target",
                authorisation_confirmed=True,
                scope="/",
                status="active"
            )
            db.add(duplicate)

            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()

    def test_pdf_reporting(self):
        path = f"/reports/scans/{self.scan_id}/pdf"

        forbidden = self.client.post(path, headers=self.headers_b)
        self.assertIn(forbidden.status_code, (403, 404))

        response = self.client.post(path, headers=self.headers_a)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.content.startswith(b"%PDF-"))

        saved = self.client.get("/reports/", headers=self.headers_a).json()
        report = next(item for item in saved if item["scan_id"] == self.scan_id)

        path = f"/reports/{report['id']}/pdf"

        downloaded = self.client.get(path, headers=self.headers_a)
        self.assertEqual(downloaded.status_code, 200)
        self.assertEqual(downloaded.content, response.content)

        forbidden = self.client.get(path, headers=self.headers_b)
        self.assertIn(forbidden.status_code, (403, 404))

    def test_session_expiry(self):
        headers = self.login_headers(self.email_a)
        token = headers["Authorization"].split(" ", 1)[1]

        with Session(engine) as db:
            db.execute(
                update(UserSession)
                .where(UserSession.token_hash == hash_session_token(token))
                .values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
            )
            db.commit()

        response = self.client.get("/auth/me", headers=headers)
        self.assertEqual(response.status_code, 401)

    def test_logout(self):
        headers = self.login_headers(self.email_a)

        response = self.client.post("/auth/logout", headers=headers)
        self.assertEqual(response.status_code, 204)

        response = self.client.get("/auth/me", headers=headers)
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
