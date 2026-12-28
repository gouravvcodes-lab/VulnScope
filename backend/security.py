import hashlib
import hmac
import secrets

ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS
    )

    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, rounds, salt, digest = stored.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        rounds = int(rounds)

        if not 600_000 <= rounds <= 2_000_000:
            return False

        salt_bytes = bytes.fromhex(salt)
        expected = bytes.fromhex(digest)

        if len(salt_bytes) != 16 or len(expected) != 32:
            return False

        computed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt_bytes,
            rounds
        )

        return hmac.compare_digest(computed, expected)

    except (ValueError, TypeError, AttributeError):
        return False


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
