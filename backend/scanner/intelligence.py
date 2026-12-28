from dataclasses import replace

OWASP = "https://cheatsheetseries.owasp.org/cheatsheets/"
MDN = "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/"

REFERENCES = {
    "Missing Content Security Policy":
        OWASP + "Content_Security_Policy_Cheat_Sheet.html",

    "Missing Content Type Protection":
        MDN + "X-Content-Type-Options",

    "Missing Referrer Policy":
        MDN + "Referrer-Policy",

    "Session Cookie Configuration":
        OWASP + "Session_Management_Cheat_Sheet.html",

    "HTTPS Unavailable":
        OWASP + "Transport_Layer_Security_Cheat_Sheet.html",

    "Missing HTTPS Redirect":
        OWASP + "Transport_Layer_Security_Cheat_Sheet.html",

    "Invalid TLS Certificate":
        OWASP + "Transport_Layer_Security_Cheat_Sheet.html",

    "Missing HSTS Header":
        MDN + "Strict-Transport-Security",

    "Server Version Disclosure":
        MDN + "Server",

    "Mixed Content":
        "https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Mixed_content",

    "Directory Listing Observed":
        "https://cwe.mitre.org/data/definitions/548.html"
}

POTENTIAL_RISKS = {
    "Mixed Content",
    "Directory Listing Observed"
}


def enrich_finding(finding):
    return replace(
        finding,
        reference=REFERENCES.get(finding.title, finding.reference),
        classification=(
            "potential_risk"
            if finding.title in POTENTIAL_RISKS
            else finding.classification
        )
    )
