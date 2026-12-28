"""Output verification: every numeric claim must trace to evidence.
Unverified claims are flagged and stripped from the final answer — the
model never gets to assert a number it cannot source (spec rule 6)."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Claim:
    text: str
    value: object = None
    source_ref: str = ""
    is_numeric: bool = False


def verify_claims(claims: list[Claim], known_refs: set[str]) -> dict:
    verified, unverified = [], []
    for claim in claims or []:
        if claim.source_ref and claim.source_ref in known_refs:
            verified.append(claim)
        else:
            unverified.append(claim)
    return {"verified": verified, "unverified": unverified,
            "all_verified": not unverified,
            "stripped_text": " ".join(c.text for c in verified)}


def verified_numbers_only(result: dict, known_refs: set[str]) -> dict:
    """Filter a structured result's claims down to evidence-backed ones."""
    claims = [Claim(text=str(c.get("text", "")), value=c.get("value"),
                    source_ref=str(c.get("source_ref", "")), is_numeric=True)
              for c in (result.get("claims") or [])]
    check = verify_claims(claims, known_refs)
    out = dict(result)
    out["claims"] = [{"text": c.text, "value": str(c.value) if c.value is not None else None,
                      "source_ref": c.source_ref} for c in check["verified"]]
    out["unverified_claim_count"] = len(check["unverified"])
    out["all_claims_verified"] = check["all_verified"]
    return out
