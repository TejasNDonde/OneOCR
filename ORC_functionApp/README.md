# PDF Extraction API — Azure Function App

A single-endpoint REST API that extracts structured JSON from PDF documents using three configurable extraction methods, all powered by Azure OpenAI GPT-4o.

---

## Endpoint

```
POST /api/extract
```

### Request Body

```json
{
  "pdf_url": "https://<storage>.blob.core.windows.net/<container>/<file>.pdf?<SAS>",
  "extraction_type": 1,
  "schema": {
    "invoice_number": "string",
    "invoice_date": "string",
    "total_amount": "number"
  }
}
```

| Field | Type | Values |
|---|---|---|
| `pdf_url` | string | Valid Azure Blob SAS URL |
| `extraction_type` | integer | `1` = Simple, `2` = Docling, `3` = Vision |
| `schema` | object | Keys = field names, Values = `string` / `number` / `boolean` / `array` / `object` |

---

## Extraction Types

| Type | Method | Where it runs |
|---|---|---|
| `1` | PyMuPDF text extraction → GPT-4o | Inside Function App |
| `2` | Docling Container App → GPT-4o | External Container App + Function App |
| `3` | PDF → images → GPT-4o Vision | Inside Function App |

---

## Local Development

1. Install [Azure Functions Core Tools](https://learn.microsoft.com/azure/azure-functions/functions-run-local)
2. Fill in `local.settings.json` with your real values
3. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

4. Run locally:

```bash
func start
```

---

## Environment Variables (Azure App Settings)

| Variable | Description |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | Your Azure OpenAI resource endpoint |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key |
| `AZURE_OPENAI_API_VERSION` | API version (default: `2024-08-01-preview`) |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Your GPT-4o deployment name |
| `DOCLING_CONTAINER_URL` | Base URL of the Docling Container App |
| `DOCLING_API_KEY` | Auth key for Docling Container App (if applicable) |
| `DOCLING_TIMEOUT_SEC` | Timeout in seconds for Docling calls (default: `120`) |

---

## Project Structure

```
pdf-extraction-api/
├── function_app.py          # HTTP trigger — entry point, routing, responses
├── extractors/
│   ├── simple.py            # Type 1: PyMuPDF text extraction
│   ├── docling.py           # Type 2: Docling Container App client
│   └── vision.py            # Type 3: PDF → images → GPT-4o Vision
├── services/
│   └── gpt.py               # Shared GPT-4o call (Types 1 & 2)
├── shared/
│   ├── validators.py        # Request validation
│   └── pdf_utils.py         # PDF download from SAS URL
├── requirements.txt
├── host.json
├── local.settings.json      # Local dev only — never commit
└── .gitignore
```
