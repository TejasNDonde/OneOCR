"""
Docling Container App — FastAPI
Accepts a PDF SAS URL, processes it with Docling, returns extracted text.

Endpoint: POST /extract
"""

import logging
import os
import tempfile

import aiohttp
from docling.document_converter import DocumentConverter
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Docling Extraction Service", version="1.0.0")

# Optional API key auth — set DOCLING_API_KEY env var to enable
DOCLING_API_KEY = os.environ.get("DOCLING_API_KEY", "")


# ── Request / Response models ─────────────────────────────────────────────────

class ExtractRequest(BaseModel):
    pdf_url: str


class ExtractResponse(BaseModel):
    status: str
    text: str
    pages: int


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    """Health check — used by Azure Container App probes."""
    return {"status": "ok"}


@app.post("/extract", response_model=ExtractResponse)
async def extract(request: ExtractRequest, x_api_key: str | None = None):

    # ── Auth check (if key is configured) ────────────────────────────────────
    if DOCLING_API_KEY and x_api_key != DOCLING_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing x-api-key header.")

    pdf_url = request.pdf_url
    logger.info(f"Received extraction request for URL: {pdf_url[:80]}...")

    # ── Download PDF from SAS URL ─────────────────────────────────────────────
    try:
        pdf_bytes = await _download_pdf(pdf_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # ── Run Docling extraction ────────────────────────────────────────────────
    try:
        text, pages = _run_docling(pdf_bytes)
    except Exception as e:
        logger.exception("Docling processing failed")
        raise HTTPException(status_code=500, detail=f"Docling processing failed: {str(e)}")

    logger.info(f"Extraction complete: {pages} pages, {len(text)} characters")

    return ExtractResponse(status="success", text=text, pages=pages)


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _download_pdf(url: str) -> bytes:
    """Downloads PDF from SAS URL and returns raw bytes."""
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=60)) as resp:
            if resp.status == 403:
                raise ValueError("Access denied. The SAS URL may have expired.")
            if resp.status == 404:
                raise ValueError("PDF not found at the provided URL.")
            if resp.status != 200:
                raise ValueError(f"Failed to download PDF. HTTP {resp.status}.")

            data = await resp.read()

            if not data.startswith(b"%PDF"):
                raise ValueError("The URL does not point to a valid PDF file.")

            return data


def _run_docling(pdf_bytes: bytes) -> tuple[str, int]:
    """
    Writes PDF bytes to a temp file, runs Docling, returns (text, page_count).
    Docling works with file paths, so we use a temp file.
    """
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name

    try:
        converter = DocumentConverter()
        result = converter.convert(tmp_path)
        doc = result.document

        # Export as markdown — preserves structure (tables, headings, etc.)
        markdown_text = doc.export_to_markdown()

        page_count = len(doc.pages) if hasattr(doc, "pages") else 0

        return markdown_text, page_count

    finally:
        # Always clean up the temp file
        os.unlink(tmp_path)
