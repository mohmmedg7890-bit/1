# Abu Ali Browser Agent (local desktop)

A **local, diagnostics-first** Firefox agent. It runs on the operator's own
machine, reads pages, captures evidence, and prepares actions for a human
to approve. It never bypasses MFA, CAPTCHA, or bot checks — when it meets
an authentication wall it stops and hands control back to the human.

## Safety defaults
- **Read-only by default**: navigation/inspection only. Any state-changing
  action needs (1) a preview the human reviews, (2) policy allowance, and
  (3) explicit confirmation.
- **Host allowlist**: navigation is confined to configured hosts.
- **Local only**: the bridge binds to 127.0.0.1 with a per-run token.
- **Evidence**: screenshots/DOM snapshots are hashed and archived locally.

## Run
```
python3 -m desktop.browser_agent.main   # from repo root, or:
python3 main.py --diagnose https://example.com
```
Selenium + geckodriver are required for live browsing; without them the
agent still provides DOM diagnostics on saved HTML (tests/offline mode).

See `docs/ADR/003_local_browser.md`.
