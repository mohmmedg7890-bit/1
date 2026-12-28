"""Allow ``python -m abu_ali_tax ...`` (delegates to the CLI)."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
