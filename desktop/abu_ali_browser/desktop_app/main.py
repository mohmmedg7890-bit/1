"""Desktop app entry point.

Modes:
  --diagnose-file PATH     Offline read-only diagnosis of a saved HTML file
  --check-url URL          Navigation-policy verdict for a URL (no browsing)
  --serve                  Start the loopback operator bridge
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script run from inside the folder
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from desktop.abu_ali_browser.diagnostic_mode.diagnostics import diagnose_html
    from desktop.abu_ali_browser.security.policy import NavigationPolicy
else:
    from ..diagnostic_mode.diagnostics import diagnose_html
    from ..security.policy import NavigationPolicy


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Abu Ali Browser (local Chromium agent)")
    parser.add_argument("--diagnose-file", metavar="PATH", help="HTML file to diagnose offline (read-only)")
    parser.add_argument("--check-url", metavar="URL", help="Check navigation policy for a URL")
    parser.add_argument("--serve", action="store_true", help="Serve the loopback bridge")
    parser.add_argument("--allow-host", action="append", default=[], help="Extra allowlisted host")
    args = parser.parse_args(argv)

    policy = NavigationPolicy(allowed_hosts=set(args.allow_host))
    if args.serve:
        if __package__ in (None, ""):
            from desktop.abu_ali_browser.desktop_app.bridge import serve
            from desktop.abu_ali_browser.desktop_app.config import AppConfig
        else:
            from ..desktop_app.bridge import serve
            from ..desktop_app.config import AppConfig
        config = AppConfig.from_env()
        config.policy = policy
        serve(config)
        return 0
    if args.check_url:
        verdict = {"url": args.check_url, "allowed": policy.allows(args.check_url)}
        print(json.dumps(verdict, ensure_ascii=False))
        return 0 if verdict["allowed"] else 2
    if args.diagnose_file:
        html = Path(args.diagnose_file).read_text(encoding="utf-8", errors="replace")
        report = diagnose_html(html, policy=policy)
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
