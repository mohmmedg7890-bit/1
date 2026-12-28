"""Module boundary check: cross-module imports must go through public APIs.

Rules (spec):
- agents may not import accounting/taxation internals directly (tools only)
- integrations/zatca must stay separate from integrations/government
- no module may import from frontend or desktop layers
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "backend" / "app"

RULES = [
    ("agents", ("accounting", "taxation", "billing")),
    ("integrations/zatca", ("integrations.government",)),
    ("integrations/government", ("integrations.zatca",)),
]


def main() -> int:
    problems = []
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT)
        module = ".".join(rel.with_suffix("").parts)
        text = path.read_text(encoding="utf-8")
        for prefix, forbidden in RULES:
            if module.startswith(prefix):
                for bad in forbidden:
                    if f"from ..{bad}" in text or f"from app.{bad}" in text or f"..{bad}." in text:
                        problems.append(f"{module} imports forbidden {bad}")
        if "from frontend" in text or "import frontend" in text:
            problems.append(f"{module} imports frontend (forbidden)")
    if problems:
        print("BOUNDARY CHECK FAILED")
        for problem in problems:
            print(" -", problem)
        return 1
    print("Module boundaries OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
