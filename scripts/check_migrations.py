"""Check migration chain integrity: single head, sequential revisions 001..012."""
import pathlib
import re
import sys

VERSIONS = pathlib.Path(__file__).resolve().parent.parent / "backend" / "migrations" / "versions"


def main() -> int:
    files = sorted(VERSIONS.glob("*.py"))
    revisions = {}
    problems = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        rev = re.search(r'revision = "([0-9]+)"', text)
        down = re.search(r"down_revision = (None|'[0-9]+')", text)
        if not rev:
            problems.append(f"{path.name}: missing revision")
            continue
        revisions[rev.group(1)] = down.group(1) if down else "?"
    expected = [f"{i:03d}" for i in range(1, 13)]
    for rev in expected:
        if rev not in revisions:
            problems.append(f"missing revision {rev}")
    heads = [r for r in revisions if list(revisions.values()).count(f"'{r}'") == 0]
    if len(heads) != 1:
        problems.append(f"expected exactly one head, got {heads}")
    if problems:
        print("MIGRATION CHECK FAILED")
        for problem in problems:
            print(" -", problem)
        return 1
    print(f"Migration chain OK: {len(revisions)} revisions, head={heads[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
