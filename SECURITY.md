# Security Policy

**Maintainer:** Christian Tosta ([@christiantosta](https://github.com/christiantosta) at GitHub)

---

## 1. Supported Versions

Security updates and patches are provided only for the latest release and the active development branch (`devel`). Older versions are not maintained and upgrades are strongly recommended.

---

## 2. Reporting a Vulnerability

**Please do NOT report security vulnerabilities through public GitHub issues, discussions, or pull requests.**

To report a vulnerability privately:
1. Navigate to the [**Security**](https://github.com/ekaaty/kuatiar-py/security) tab of this repository.
2. Click **"Report a vulnerability"** to open a private GitHub Security Advisory.
3. Include the following details to help reproduce and fix the issue quickly:
   - Affected component, file, or CLI flag;
   - Version/commit hash and target OS/architecture;
   - Step-by-step reproduction instructions or proof-of-concept (PoC);
   - Potential security impact (e.g., privilege escalation, command injection, arbitrary file read/write).

> **Fallback Contact:** If GitHub Private Vulnerability Reporting is unavailable, open a minimal public issue asking for a private contact channel **without disclosing any technical details of the flaw**.

---

## 3. Disclosure & Response Timeline
- **Initial Acknowledgment:** Within **5 business days** of receiving the report.
- **Triage & Fix:** Validated vulnerabilities are patched on a private branch, tested against regression suites, and released alongside a coordinated advisory.
- **Coordinated Disclosure:** We follow responsible disclosure practices and ask reporters to allow reasonable time for a patch and downstream distribution updates (e.g., RPM/COPR, PyPI, crates.io) before public disclosure.

---

## 4. Security Architecture & Data Protection
- This project follows a **fail-closed** security posture, strict privilege separation (`UID 0` vs. unprivileged user paths), and bounded resource consumption.
- If a security incident or vulnerability involves personal data exposure, handling and notification procedures adhere to applicable data protection laws (including **LGPD** and **GDPR**).
