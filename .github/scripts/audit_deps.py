"""
Blocking check on `pip-audit -f json` output (stdin).

Fails on every known vulnerability, except those listed below AND still without
a fixed release: as soon as a fix is published the exception stops working.
"""
import json
import sys

ACCEPTED_WHILE_UNFIXED = {
    "CVE-2026-137940": "pillow: crash in ImageMath division on a crafted TIFF. ImageMath is not used and no "
                       "image from users is ever opened (reportlab draws our own logo in the PDFs).",
}

failed = False
for dep in json.load(sys.stdin)["dependencies"]:
    for vuln in dep.get("vulns", []):
        accepted = vuln["id"] in ACCEPTED_WHILE_UNFIXED and not vuln["fix_versions"]
        failed |= not accepted
        print(f"{'accepted' if accepted else 'FAIL'}: {dep['name']} {dep['version']} {vuln['id']} fix={vuln['fix_versions'] or 'none'}")
        if accepted:
            print(f"  {ACCEPTED_WHILE_UNFIXED[vuln['id']]}")
print("Vulnerabilities to fix" if failed else "No unaccepted vulnerabilities")
sys.exit(failed)
