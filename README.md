# Regesto: Quote-Verified PDF Extraction MCP Server, API & Workflows

[![M8ven Score](https://m8ven.ai/badge/mcp/conorreid-eu-procurement-workflows-mcp-qa7ns2?v=c7f9e4d589b508b7b0b29750b102d96d)](https://m8ven.ai/mcp/conorreid-eu-procurement-workflows-mcp-qa7ns2?s=readme)

Zero-hallucination, verbatim-quote and bounding-box verified PDF extraction for AI agents — works on **any custom JSON schema** plus built-in schemas for EU/EEA public tender dossiers (`tender`) and Italian/German court appraisals (`auction`).

- **Hosted Streamable HTTP MCP:** `https://regesto.feraldaemon.com/mcp` (10 free verified extractions, no signup)
- **Official MCP Registry:** `com.feraldaemon.regesto/verified-pdf-extract` & `com.feraldaemon.regesto/eu-tender-guarantees`
- **Direct HTTP API & OpenAPI:** `https://regesto.feraldaemon.com/api/v1/extract` ([OpenAPI JSON](https://regesto.feraldaemon.com/api/openapi.json) · [Docs](https://regesto.feraldaemon.com/agents/))
- **Instant Free API Key:** `POST https://regesto.feraldaemon.com/api/v1/keys` (10 free docs, automatic Stripe credit packs on HTTP 402: `$19`/200, `$79`/1,200, `$249`/5,000)

---

## Why Quote + Bounding-Box Verification Matters

Every extracted field carries a verbatim `quote`, `page` number, and PDF bounding box (`bbox: [x0, y0, x1, y1]`) that is **mechanically re-verified** against the source PDF text layer (with multilingual Tesseract OCR fallback for scans in EN/IT/DE/FR/ES/PL/NL/PT). If a quote does not exist verbatim on the claimed page or a parsed number/date disagrees with the quote, the field is flagged in `needs_review` instead of silently passing a hallucination downstream.

```json
{
  "doc_id": "177-23 Perizia_Privacy.pdf",
  "schema": "auction",
  "fields_extracted": 17,
  "verified_ratio": 1.0,
  "needs_review": [],
  "omission_audit": { "pages_total": 34, "pages_routed": 14, "unverified_fields": [] },
  "fields": {
    "price_base": {
      "value": 89000.0,
      "quote": "€. 89.000,00",
      "page": 15,
      "bbox": [72.0, 412.4, 158.6, 426.1],
      "verified": true
    },
    "occupancy_status": { "value": "occupied_owner", "quote": "occupato dal debitore", "page": 2, "verified": true },
    "condo_arrears": { "value": 1160.0, "quote": "€. 1.160,00", "page": 4, "verified": true }
  }
}
```

Measured on hand-labelled corpora: **0.964 weighted F1** on EU/CH tenders (DE/ES/CH) and **0.895 weighted F1** on Italian court perizie across 7 courts (1.00 F1 on `price_base`, `occupancy_status`, `condo_arrears`, `court`, `address`), with **100% quote verification**.

---

## 1. Hosted Remote MCP Server (Claude Code, Claude Desktop, Cursor, VS Code)

No local install and no API key required for the first 10 verified extractions (and free unlimited read-only EU tender guarantee/deadline tools):

**Claude Code:**
```bash
claude mcp add --transport http regesto https://regesto.feraldaemon.com/mcp
```

**Cursor / Claude Desktop (`.cursor/mcp.json`):**
```json
{
  "mcpServers": {
    "regesto": {
      "url": "https://regesto.feraldaemon.com/mcp"
    }
  }
}
```

### Exposed MCP Tools
- `extract_verified` — download any public PDF (or TED notice URL) and extract structured fields with verbatim-quote verification, page numbers, and PDF bounding boxes (`bbox`). Pass any custom `schema` (`{field: {type: "money|date|str|text|num|int|bool|list|enum", description: "..."}}`) or use built-in `arena: "tender"` / `"auction"`. Includes 10 free calls; returns a Stripe top-up link when credits run out.
- `search_guarantee_tenders` / `guarantee_tally` / `guarantee_for_notice` — free nightly EU/EEA bid-bond & guarantee dataset from TED.
- `freight_customs_tenders` — free nightly EU/EEA freight, customs, and port procurement board.

---

## 2. Drop-In Code Snippets & Benchmark

- **Zero-dependency Python client:** [`examples/python_client.py`](examples/python_client.py) — mints a free 10-doc key automatically and runs custom-schema verified extraction.
- **Vercel AI SDK tool:** [`examples/vercel_ai_tool.ts`](examples/vercel_ai_tool.ts) — drop-in `tool()` wrapper with automatic 402 Stripe top-up handoff.
- **Reproducible verification benchmark:** [`benchmark/run_benchmark.py`](benchmark/run_benchmark.py) — run against any public PDF URL to measure `verified_ratio`, `bbox_grounded`, `flagged_for_review`, and `omission_audit`.

```bash
python3 benchmark/run_benchmark.py --pdf-url https://example.org/contract.pdf --locale en
```

*(Legacy Apify MCP & Actors also live: [`conorreid/eu-document-extractor`](https://apify.com/conorreid/eu-document-extractor), [`conorreid/eu-public-tenders-ted-scraper`](https://apify.com/conorreid/eu-public-tenders-ted-scraper), [`conorreid/italian-bankruptcy-auctions-scraper`](https://apify.com/conorreid/italian-bankruptcy-auctions-scraper).)*

---

## 2. Free n8n Templates (Import JSON Directly)

In n8n: **Workflows → Import from File**, set `APIFY_TOKEN` in your n8n environment, and run.

| Workflow | File | What it does |
|---|---|---|
| **EU TED Tender → Eligibility Sheet** | [`n8n/01-ted-tender-eligibility-sheet.json`](n8n/01-ted-tender-eligibility-sheet.json) | Runs weekdays at 07:00 → scrapes active TED tenders by country/CPV → runs quote-verified extraction → joins against your company profile (turnover + SOA categories) → appends `PASS_INITIAL` / `CHECK_MANUALLY` / `FAIL_HARD_REQ` rows with page citations to Google Sheets. |
| **Italian Court Perizia → Deal-Breaker Digest** | [`n8n/02-italian-perizia-red-flag-digest.json`](n8n/02-italian-perizia-red-flag-digest.json) | Webhook `POST /webhook/perizia-check` with `{"pdfUrl": "...", "lotLabel": "Lotto 1"}` → extracts 24 appraisal fields (native or scanned OCR) → computes discount vs. appraisal + red flags (`OCCUPANCY`, `ABUSI EDILIZI`, `DIFFORMITA CATASTALI`, `CONDO COSTS`). |
| **Poland e-Zamówienia SWZ → Bid Sheet** | [`n8n/03-poland-ezamowienia-swz-extractor.json`](n8n/03-poland-ezamowienia-swz-extractor.json) | Polls Poland's official free `ezamowienia.gov.pl` API → fetches primary multi-page SWZ specification PDFs (filtering Q&A addenda) → extracts bid bond (*wadium*), deadlines, CPVs, and penalty clauses with page quotes. |

---

## 3. Make.com Blueprint

Import [`make/ted-tender-eligibility-blueprint.json`](make/ted-tender-eligibility-blueprint.json) into Make.com (**Scenarios → Create a new scenario → More → Import Blueprint**), replace `{{YOUR_APIFY_TOKEN}}` and `YOUR_GOOGLE_SHEET_ID`, and schedule.

---

## Quick `curl` Smoke Test

```bash
curl -X POST "https://api.apify.com/v2/acts/conorreid~eu-document-extractor/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "pdfUrls": ["https://ted.europa.eu/de/notice/10-2026/pdf"],
    "arena": "tender",
    "locale": "de"
  }'
```

## License

Workflow templates & MCP configs: MIT.
