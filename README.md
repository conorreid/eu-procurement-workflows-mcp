# EU Procurement & Court Appraisal Workflows + MCP Server

[![M8ven Score](https://m8ven.ai/badge/mcp/conorreid-eu-procurement-workflows-mcp-qa7ns2?v=c7f9e4d589b508b7b0b29750b102d96d)](https://m8ven.ai/mcp/conorreid-eu-procurement-workflows-mcp-qa7ns2?s=readme)

Ready-to-import **n8n workflows**, **Make.com blueprints**, and **Model Context Protocol (MCP)** configs for turning European Union / EEA / Switzerland public tender dossiers and Italian judicial auction court appraisals (*perizie CTU*) into **quote-verified, page-cited structured JSON**.

Powered by the live Apify Actors:
- **Document Extractor:** [`conorreid/eu-document-extractor`](https://apify.com/conorreid/eu-document-extractor) ($0.15/document, pay-per-event, no BYOK required)
- **TED Discovery:** [`conorreid/eu-public-tenders-ted-scraper`](https://apify.com/conorreid/eu-public-tenders-ted-scraper) ($0.003/notice, 32 EU/EEA/CH jurisdictions)
- **Italian Auction Discovery:** [`conorreid/italian-bankruptcy-auctions-scraper`](https://apify.com/conorreid/italian-bankruptcy-auctions-scraper)

---

## Why Quote Verification Matters

Every extracted field carries a verbatim `quote` and `page` number that is **mechanically re-verified** against the source PDF text layer (with multilingual Tesseract OCR fallback for scans in IT/DE/FR/ES/PL). If a quote does not exist verbatim on the claimed page, the field is pushed to `needs_review` instead of silently hallucinated.

```json
{
  "doc_id": "177-23 Perizia_Privacy.pdf",
  "schema": "auction",
  "fields_extracted": 17,
  "verified_ratio": 1.0,
  "needs_review": [],
  "fields": {
    "price_base": { "value": 89000.0, "quote": "€. 89.000,00", "page": 15, "verified": true },
    "occupancy_status": { "value": "occupied_owner", "quote": "occupato dal debitore", "page": 2, "verified": true },
    "condo_arrears": { "value": 1160.0, "quote": "€. 1.160,00", "page": 4, "verified": true }
  }
}
```

Measured on hand-labelled corpora: **0.964 weighted F1** on EU/CH tenders (DE/ES/CH) and **0.895 weighted F1** on Italian court perizie across 7 courts (1.00 F1 on `price_base`, `occupancy_status`, `condo_arrears`, `court`, `address`), with **100% quote verification**.

---

## 1. Remote MCP Server (Claude Desktop, Cursor, Windsurf, OpenAI Agents)

No local install required — hosted directly on Apify's Streamable HTTP MCP server. Add to `claude_desktop_config.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "regesto-eu-procurement": {
      "url": "https://mcp.apify.com/?actors=conorreid/eu-document-extractor,conorreid/eu-public-tenders-ted-scraper,conorreid/italian-bankruptcy-auctions-scraper",
      "headers": {
        "Authorization": "Bearer YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

### Exposed MCP Tools
- `conorreid--eu-public-tenders-ted-scraper` — search active EU/EEA + Switzerland tenders by country (ISO3), CPV code, or keyword.
- `conorreid--eu-document-extractor` — extract 24 quote-verified, page-cited fields from any EU tender PDF (`arena: "tender"`) or Italian court perizia (`arena: "auction"`), with automatic TED v3 fallback, `lotLabel` multi-lot targeting, and closed-set SOA/CPV validation.
- `conorreid--italian-bankruptcy-auctions-scraper` — search FallcoAste & Industrial Discount lots with exact all-in landed cost.

Example agent prompt:
> *"Find active German and Italian construction tenders (CPV 45000000) published this week on TED, extract the selection criteria, deadlines, and SOA/qualification requirements with page citations, and flag any requiring > €2M turnover."*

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
