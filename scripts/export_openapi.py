"""Export the FastAPI OpenAPI schema to docs/openapi.json (if FastAPI present)."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "backend"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))


def main() -> int:
    try:
        from app.main import app
    except Exception as exc:  # pragma: no cover
        print(f"FastAPI app unavailable in this environment: {exc}")
        return 0
    if app is None:
        print("FastAPI is not installed; OpenAPI export skipped (install the [backend] extra).")
        return 0
    out = pathlib.Path(__file__).resolve().parent.parent / "docs" / "openapi.json"
    out.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
