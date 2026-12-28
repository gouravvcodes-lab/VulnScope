from scanner.base import FindingDraft


def check_transport(observations):
    findings = []

    if not observations["https_available"]:
        findings.append(FindingDraft(
            title="HTTPS Unavailable",
            category="Transport Security",
            severity="high",
            description="HTTPS is unavailable in the supplied observations.",
            evidence="HTTPS availability: False",
            impact="Data may be transmitted without transport encryption.",
            remediation="Configure HTTPS with a valid certificate."
        ))

        return findings

    if not observations["https_redirect"]:
        findings.append(FindingDraft(
            title="Missing HTTPS Redirect",
            category="Transport Security",
            severity="medium",
            description="HTTP is not redirected to HTTPS.",
            evidence="HTTPS redirect: False",
            impact="Users may access an unencrypted connection.",
            remediation="Review and configure HTTP-to-HTTPS redirection."
        ))

    if observations["tls_valid"] is False:
        findings.append(FindingDraft(
            title="Invalid TLS Certificate",
            category="TLS",
            severity="high",
            description="The supplied observation indicates certificate validation failure.",
            evidence="TLS certificate valid: False",
            impact="Clients may be unable to establish a trusted connection.",
            remediation="Review certificate validity, hostname and certificate chain."
        ))

    if "strict-transport-security" not in observations["headers"]:
        findings.append(FindingDraft(
            title="Missing HSTS Header",
            category="Security Headers",
            severity="medium",
            description="The supplied HTTPS configuration lacks HSTS.",
            evidence="Header absent: strict-transport-security",
            impact="The browser may not be instructed to enforce HTTPS.",
            remediation="Review HTTPS coverage before configuring HSTS."
        ))

    return findings
