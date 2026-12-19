"""Minimal zero-dependency Python client for Regesto's quote-verified PDF extraction API.

Usage:
    python examples/python_client.py https://ted.europa.eu/en/notice/-/detail/370729-2026
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("REGESTO_BASE_URL", "https://regesto.feraldaemon.com").rstrip("/")


def _post_json(path: str, payload: dict, token: str = "") -> tuple[int, dict]:
    headers = {"Content-Type": "application/json", "User-Agent": "regesto-python-example/0.2"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(body)
        except json.JSONDecodeError:
            return exc.code, {"error": body}


def mint_free_key(label: str = "python-example") -> str:
    """Mint a free 10-extraction API key (no signup required)."""
    status, data = _post_json("/api/v1/keys", {"label": label})
    if status not in (200, 201) or "api_key" not in data:
        raise RuntimeError(f"failed to mint key ({status}): {data}")
    return data["api_key"]


def extract_verified(
    pdf_url: str,
    *,
    schema: dict | None = None,
    arena: str = "custom",
    locale: str = "en",
    api_key: str = "",
) -> dict:
    token = api_key or os.environ.get("REGESTO_API_KEY") or mint_free_key()
    body: dict = {"pdf_url": pdf_url, "arena": "custom" if schema else arena, "locale": locale}
    if schema:
        body["schema"] = schema
    status, data = _post_json("/api/v1/extract", body, token=token)
    if status == 402:
        detail = data.get("detail") if isinstance(data.get("detail"), dict) else data
        raise RuntimeError(
            f"Credits exhausted. Top up via Stripe: {detail.get('checkout_url') or detail.get('topup_endpoint')}"
        )
    if status != 200:
        raise RuntimeError(f"HTTP {status}: {data}")
    return data


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "https://ted.europa.eu/en/notice/-/detail/370729-2026"
    out = extract_verified(
        url,
        locale="it",
        schema={
            "buyer_name": {"type": "str", "description": "Contracting authority name"},
            "estimated_value": {"type": "money", "description": "Estimated contract value excluding VAT"},
            "submission_deadline": {"type": "date", "description": "Bid submission deadline"},
        },
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
