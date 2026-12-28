from scanner.base import FindingDraft


def check_cookies(observations):
    findings = []

    for cookie in observations["cookies"]:
        missing = []

        if not cookie["secure"]:
            missing.append("Secure")

        if not cookie["httponly"]:
            missing.append("HttpOnly")

        if missing:
            findings.append(
                FindingDraft(
                    title="Session Cookie Configuration",
                    category="Cookies",
                    severity="medium",
                    description="Cookie protection attributes are absent.",
                    evidence=f"Missing attributes: {', '.join(missing)}",
                    impact="Session information may receive reduced protection.",
                    remediation="Review and configure appropriate cookie attributes."
                )
            )

    return findings
