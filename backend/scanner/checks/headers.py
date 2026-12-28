from scanner.base import FindingDraft


def check_headers(observations):
    findings = []
    headers = observations["headers"]

    rules = [
        (
            "content-security-policy",
            "Missing Content Security Policy",
            "medium",
            "The supplied configuration has no CSP.",
            "Review and configure a suitable Content Security Policy."
        ),
        (
            "x-content-type-options",
            "Missing Content Type Protection",
            "low",
            "Content type protection is absent.",
            "Review the X-Content-Type-Options header."
        ),
        (
            "referrer-policy",
            "Missing Referrer Policy",
            "low",
            "Referrer information may be shared unnecessarily.",
            "Configure an appropriate Referrer-Policy."
        )
    ]

    for header, title, severity, impact, fix in rules:
        if header not in headers:
            findings.append(
                FindingDraft(
                    title=title,
                    category="Security Headers",
                    severity=severity,
                    description=f"The supplied data lacks {header}.",
                    evidence=f"Header absent: {header}",
                    impact=impact,
                    remediation=fix
                )
            )

    return findings
