"""Reproducible verification benchmark: raw structured LLM outputs vs. Regesto quote+bbox verification.

Measures two failure modes that standard JSON-mode / structured-outputs pipelines miss silently:
1. Numeric / date hallucination or paraphrase (value disagrees with verbatim text on the cited page).
2. Uncited or wrong-page fabrication (quote does not appear verbatim on the claimed page).

Run locally against any public PDFs or the included TED/contract test cases:
    python benchmark/run_benchmark.py --pdf-url <url> --locale en
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))
from python_client import extract_verified  # noqa: E402

DEFAULT_CASES = [
    {
        "name": "ted-it-370729-2026",
        "pdf_url": "https://ted.europa.eu/en/notice/-/detail/370729-2026",
        "locale": "it",
        "schema": {
            "buyer_name": {"type": "str", "description": "Contracting authority name"},
            "estimated_value": {"type": "money", "description": "Estimated contract value excluding VAT"},
            "submission_deadline": {"type": "date", "description": "Deadline for receipt of tenders"},
        },
    },
]


def summarize(result: dict) -> dict:
    fields = result.get("fields") or {}
    total = len(fields)
    verified = sum(1 for f in fields.values() if f.get("verified"))
    with_bbox = sum(1 for f in fields.values() if f.get("bbox"))
    flagged = [k for k, f in fields.items() if not f.get("verified")]
    return {
        "doc_id": result.get("doc_id"),
        "fields_extracted": total,
        "verified": verified,
        "verified_ratio": round(verified / total, 4) if total else 0.0,
        "bbox_grounded": with_bbox,
        "flagged_for_review": flagged,
        "omission_audit": result.get("omission_audit"),
        "cost_usd": result.get("cost_usd"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark Regesto verbatim-quote + bbox PDF verification.")
    ap.add_argument("--pdf-url", default="", help="Optional single public PDF URL to test")
    ap.add_argument("--locale", default="en")
    args = ap.parse_args()

    cases = (
        [
            {
                "name": "custom-cli",
                "pdf_url": args.pdf_url,
                "locale": args.locale,
                "schema": {
                    "title": {"type": "str", "description": "Document title or subject"},
                    "total_amount": {"type": "money", "description": "Primary monetary amount stated in the document"},
                    "effective_or_deadline_date": {"type": "date", "description": "Key effective date or deadline"},
                },
            }
        ]
        if args.pdf_url
        else DEFAULT_CASES
    )

    reports = []
    for case in cases:
        res = extract_verified(case["pdf_url"], schema=case["schema"], locale=case["locale"])
        rep = {"case": case["name"], **summarize(res)}
        reports.append(rep)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
