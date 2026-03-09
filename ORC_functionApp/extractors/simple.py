"""
simple.py  —  Extraction Type 1
Uses PyMuPDF (fitz) to extract raw text from a PDF.
"""

import fitz  # PyMuPDF
import logging

logger = logging.getLogger(__name__)


async def extract_simple(pdf_bytes: bytes) -> str:
    """
    Extracts raw text from all pages of a PDF using PyMuPDF.
    Returns a single string with all page text concatenated.
    """
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                pages_text.append(f"--- Page {page_num + 1} ---\n{text.strip()}")

        doc.close()

        if not pages_text:
            raise ValueError("No readable text found in the PDF. Try extraction type 3 (vision) for scanned documents.")

        full_text = "\n\n".join(pages_text)
        logger.info(f"Simple extraction: {len(pages_text)} pages, {len(full_text)} characters")
        return full_text

    except fitz.FileDataError:
        raise ValueError("The file could not be opened as a valid PDF.")
    except Exception as e:
        logger.exception("Simple extraction failed")
        raise
