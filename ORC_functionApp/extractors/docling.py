"""
docling.py  —  Extraction Type 2
Sends the PDF SAS URL to the external Docling Container App.
Returns the enriched extracted text (markdown/plain text) from Docling.
"""

import aiohttp
import logging
import os

logger = logging.getLogger(__name__)

DOCLING_CONTAINER_URL = os.environ.get("DOCLING_CONTAINER_URL", "").rstrip("/")
DOCLING_API_KEY        = os.environ.get("DOCLING_API_KEY", "")
DOCLING_TIMEOUT_SEC    = int(os.environ.get("DOCLING_TIMEOUT_SEC", "120"))


async def extract_docling(pdf_url: str) -> str:
    """
    Calls the Docling Container App with the PDF SAS URL.
    Returns the extracted text content from the Docling response.
    Raises ConnectionError if the container is unreachable.
    Raises ValueError if the response is unexpected.
    """
    if not DOCLING_CONTAINER_URL:
        raise EnvironmentError("DOCLING_CONTAINER_URL is not configured in application settings.")

    endpoint = f"{DOCLING_CONTAINER_URL}/extract"  # ← adjust path if needed

    headers = {"Content-Type": "application/json"}
    if DOCLING_API_KEY:
        headers["x-api-key"] = DOCLING_API_KEY   # ← adjust header name if needed

    payload = {"pdf_url": pdf_url}

    logger.info(f"Calling Docling container at: {endpoint}")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                endpoint,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=DOCLING_TIMEOUT_SEC)
            ) as response:

                if response.status == 503 or response.status == 502:
                    raise ConnectionError("The Docling Container App is currently unavailable (502/503).")

                if response.status == 401 or response.status == 403:
                    raise ConnectionError("Authentication failed when calling the Docling Container App. Check DOCLING_API_KEY.")

                if response.status != 200:
                    body = await response.text()
                    raise ConnectionError(
                        f"Docling Container App returned an unexpected status {response.status}: {body[:200]}"
                    )

                data = await response.json()

                # ── Extract the text field from Docling response ──────────────
                # Adjust the key below to match your Docling container's response shape
                extracted_text = (
                    data.get("text")
                    or data.get("content")
                    or data.get("markdown")
                    or data.get("output")
                )

                if not extracted_text or not extracted_text.strip():
                    raise ValueError("Docling returned an empty or unreadable response.")

                logger.info(f"Docling extraction complete: {len(extracted_text)} characters")
                return extracted_text.strip()

    except ConnectionError:
        raise
    except aiohttp.ClientConnectorError as e:
        raise ConnectionError(f"Could not connect to the Docling Container App: {str(e)}")
    except aiohttp.ServerTimeoutError:
        raise ConnectionError(f"Docling Container App timed out after {DOCLING_TIMEOUT_SEC} seconds.")
    except Exception as e:
        logger.exception("Unexpected error calling Docling")
        raise ConnectionError(f"Unexpected error communicating with Docling: {str(e)}")
