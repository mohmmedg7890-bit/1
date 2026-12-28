"""Browser agent entry point (local desktop app).

Modes:
  --diagnose <url|file.html>   read-only diagnostics (default when given)
  --serve                      start the loopback bridge for the web UI
"""
from __future__ import annotations
import argparse
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Abu Ali local browser agent")
    parser.add_argument("--diagnose", metavar="TARGET", help="URL or local HTML file to diagnose (read-only)")
    parser.add_argument("--serve", action="store_true", help="Serve the local bridge")
    parser.add_argument("--allow-host", action="append", default=[], help="Extra allowed navigable host")
    args = parser.parse_args(argv)

    try:
        from .page_diagnostics import diagnose_html, diagnose_url_is_blocked
    except ImportError:
        from page_diagnostics import diagnose_html, diagnose_url_is_blocked
    try:
        from .navigation import NavigationPolicy
    except ImportError:
        from navigation import NavigationPolicy

    policy = NavigationPolicy(allowed_hosts=set(args.allow_host))
    if args.serve:
        try:
            from .local_bridge import serve_forever
        except ImportError:
            from local_bridge import serve_forever
        serve_forever(policy=policy)
        return 0
    if args.diagnose:
        target = args.diagnose
        if target.startswith(("http://", "https://")):
            blocked = diagnose_url_is_blocked(target, policy)
            if blocked:
                print(f"BLOCKED by navigation policy: {target}")
                return 2
            print("Live browsing requires selenium+geckodriver; run --serve and use the UI, or diagnose a saved HTML file.")
            return 0
        with open(target, "r", encoding="utf-8", errors="replace") as fh:
            html = fh.read()
        report = diagnose_html(html)
        print(report.to_dict())
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
