import azure.functions as func
import json
import logging
import traceback

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

logger = logging.getLogger(__name__)


@app.route(route="extract", methods=["POST"])
async def extract(req: func.HttpRequest) -> func.HttpResponse:

    # Lazy imports
    from shared.validators import validate_request
    from shared.pdf_utils import download_pdf
    from extractors.simple import extract_simple
    from extractors.docling import extract_docling
    from extractors.vision import extract_vision
    from services.gpt import call_gpt

    logger.info("Received request to /api/extract")

    # ── 1. Parse body ────────────────────────────────────────────────────────
    try:
        body = req.get_json()
    except ValueError:
        return _error(400, "INVALID_REQUEST", "Request body must be valid JSON.")

    # ── 2. Validate ──────────────────────────────────────────────────────────
    validation_error = validate_request(body)
    if validation_error:
        return _error(400, "INVALID_REQUEST", validation_error)

    pdf_url         = body["pdf_url"]
    extraction_type = int(body["extraction_type"])
    schema          = body["schema"]

    # ── 3. Download PDF ──────────────────────────────────────────────────────
    try:
        pdf_bytes = await download_pdf(pdf_url)
    except ValueError as e:
        return _error(400, "PDF_UNREACHABLE", str(e))
    except Exception as e:
        return _error(500, "PDF_DOWNLOAD_ERROR", traceback.format_exc())

    # ── 4. Extract ───────────────────────────────────────────────────────────
    try:
        if extraction_type == 1:
            extracted = await extract_simple(pdf_bytes)
        elif extraction_type == 2:
            extracted = await extract_docling(pdf_url)
        elif extraction_type == 3:
            result = await extract_vision(pdf_bytes, schema)
            return _success(extraction_type, result)
    except ConnectionError as e:
        return _error(502, "DOCLING_UNREACHABLE", str(e))
    except Exception as e:
        return _error(500, "EXTRACTION_ERROR", traceback.format_exc())

    # ── 5. GPT-4o ────────────────────────────────────────────────────────────
    try:
        result = await call_gpt(extracted_text=extracted, schema=schema)
    except Exception as e:
        return _error(500, "GPT_ERROR", traceback.format_exc())

    return _success(extraction_type, result)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _success(extraction_type: int, data: dict) -> func.HttpResponse:
    return func.HttpResponse(
        body=json.dumps({"status": "success", "extraction_type": extraction_type, "data": data}),
        status_code=200,
        mimetype="application/json"
    )


def _error(status: int, code: str, message: str) -> func.HttpResponse:
    return func.HttpResponse(
        body=json.dumps({"status": "error", "code": code, "message": message}),
        status_code=status,
        mimetype="application/json"
    )