from scanner.intelligence import enrich_finding
from scanner.checks.headers import check_headers
from scanner.checks.cookies import check_cookies
from scanner.checks.transport import check_transport
from scanner.checks.exposure import check_exposure


FIXTURES = {
    "needs_review": {
        "https_available": True,
        "https_redirect": False,
        "tls_valid": False,
        "server_version_disclosed": True,
        "mixed_content_count": 2,
        "directory_listing_observed": True,
        "headers": {
            "server": "demo-server/1.0"
        },
        "cookies": [
            {
                "name": "session",
                "secure": False,
                "httponly": False
            }
        ]
    },

    "hardened": {
        "https_available": True,
        "https_redirect": True,
        "tls_valid": True,
        "server_version_disclosed": False,
        "mixed_content_count": 0,
        "directory_listing_observed": False,
        "headers": {
            "content-security-policy": "configured",
            "x-content-type-options": "nosniff",
            "referrer-policy": "no-referrer",
            "strict-transport-security": "configured"
        },
        "cookies": [
            {
                "name": "session",
                "secure": True,
                "httponly": True
            }
        ]
    }
}


def run_assessment(profile):
    if profile not in FIXTURES:
        raise ValueError("Unknown assessment profile")

    observations = FIXTURES[profile]
    findings = []

    checkers = (
        check_headers,
        check_cookies,
        check_transport,
        check_exposure
    )

    for checker in checkers:
        findings.extend(checker(observations))

    return [enrich_finding(f) for f in findings]

