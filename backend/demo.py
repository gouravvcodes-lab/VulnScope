"""Bounded, isolated sessions for the public fixture-only demo."""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import secrets

from fastapi import HTTPException
from sqlalchemy import delete, func, select, text

from models import User, Target, Scan, Finding, Report, Remediation, UserSession
from rate_limit import enforce_limit
from scanner.engine import run_assessment
from security import hash_session_token

DEMO_SECONDS = 30 * 60
MAX_GUESTS = 40
MAX_SCANS = 8
MAX_REPORTS = 8
MAX_UPDATES = 40


def purge_expired(db, now):
    # Only explicitly marked guests can be removed. User row locks protect
    # active requests; the global advisory lock serializes guest creation.
    ids = list(db.scalars(
        select(User.id).where(
            User.is_demo.is_(True),
            User.created_at <= now - timedelta(seconds=DEMO_SECONDS),
        ).with_for_update()
    ))
    if not ids:
        return
    scans = select(Scan.id).where(Scan.user_id.in_(ids))
    findings = select(Finding.id).where(Finding.scan_id.in_(scans))
    db.execute(delete(Report).where(Report.scan_id.in_(scans)))
    db.execute(delete(Remediation).where(Remediation.finding_id.in_(findings)))
    db.execute(delete(Finding).where(Finding.scan_id.in_(scans)))
    db.execute(delete(Scan).where(Scan.user_id.in_(ids)))
    db.execute(delete(Target).where(Target.user_id.in_(ids)))
    db.execute(delete(UserSession).where(UserSession.user_id.in_(ids)))
    db.execute(delete(User).where(User.id.in_(ids)))


def create_guest(db):
    enforce_limit([("demo-global", 10, 60)])
    # PostgreSQL transaction-scoped lock: cap remains valid across workers.
    db.execute(text("SELECT pg_advisory_xact_lock(73614621)"))
    now = datetime.now(timezone.utc)
    purge_expired(db, now)
    count = db.scalar(select(func.count()).select_from(User).where(User.is_demo.is_(True)))
    if count >= MAX_GUESTS:
        raise HTTPException(429, "Demo is at capacity. Please try again later.")

    user = User(
        name="Demo Visitor",
        email=f"guest-{secrets.token_hex(16)}@example.com",
        password_hash="!disabled",
        is_demo=True,
        created_at=now,
    )
    db.add(user)
    db.flush()

    target = Target(user_id=user.id, name="Demo Application",
                    url="https://example.invalid/", scope="/",
                    authorisation_confirmed=True, status="active")
    db.add(target)
    db.flush()

    results = run_assessment("needs_review")
    scan = Scan(target_id=target.id, user_id=user.id, status="completed",
                assessment_mode="fixture:needs_review", started_at=now,
                completed_at=now, total_findings=len(results))
    db.add(scan)
    db.flush()
    db.add_all([Finding(scan_id=scan.id, **asdict(result)) for result in results])

    token = secrets.token_urlsafe(32)
    db.add(UserSession(user_id=user.id, token_hash=hash_session_token(token),
                       expires_at=now + timedelta(seconds=DEMO_SECONDS)))
    db.commit()
    return token


def enforce_quota(db, user, model, condition, limit):
    # get_current_user holds a guest row lock until the write commits.
    if user.is_demo:
        count = db.scalar(select(func.count()).select_from(model).where(condition))
        if count >= limit:
            raise HTTPException(429, "Demo session limit reached. Start a new session later.")
