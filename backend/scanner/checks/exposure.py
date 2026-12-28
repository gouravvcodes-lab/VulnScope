from scanner.base import FindingDraft


def check_exposure(observations):
    findings = []

    if observations["server_version_disclosed"]:
        findings.append(FindingDraft(
            title="Server Version Disclosure",
            category="Information Disclosure",
            severity="informational",
            description="Server version information appears in the supplied data.",
            evidence=observations["headers"].get("server", "Version disclosed"),
            impact="Technology details may be exposed unnecessarily.",
            remediation="Review whether detailed server version information is required."
        ))

    if observations["mixed_content_count"] > 0:
        findings.append(FindingDraft(
            title="Mixed Content",
            category="Content Security",
            severity="medium",
            description="The supplied HTTPS page observations include HTTP resources.",
            evidence=f"HTTP resources: {observations['mixed_content_count']}",
            impact="Unencrypted resources may affect page security.",
            remediation="Review resource URLs and serve required resources via HTTPS."
        ))

    if observations["directory_listing_observed"]:
        findings.append(FindingDraft(
            title="Directory Listing Observed",
            category="Information Disclosure",
            severity="medium",
            description="The supplied observations indicate directory listing.",
            evidence="Directory listing observed: True",
            impact="Files or directory structures may be exposed.",
            remediation="Review directory access and disable unnecessary listing."
        ))

    return findings
