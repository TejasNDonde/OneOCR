"""
pdf_utils.py
Downloads a PDF from an Azure Blob SAS URL and returns raw bytes.
"""

import aiohttp
import logging

logger = logging.getLogger(__name__)

MAX_PDF_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB


async def download_pdf(pdf_url: str) -> bytes:
    """
    Downloads a PDF from a SAS URL.
    Raises ValueError for bad URLs or oversized files.
    Raises ConnectionError for network failures.
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(pdf_url, timeout=aiohttp.ClientTimeout(total=60)) as response:

                if response.status == 403:
                    raise ValueError("Access denied. The SAS URL may have expired or is invalid.")

                if response.status == 404:
                    raise ValueError("PDF not found at the provided URL.")

                if response.status != 200:
                    raise ValueError(f"Failed to download PDF. HTTP status: {response.status}.")

                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > MAX_PDF_SIZE_BYTES:
                    raise ValueError(f"PDF exceeds the maximum allowed size of 50MB.")

                pdf_bytes = await response.read()

                if len(pdf_bytes) > MAX_PDF_SIZE_BYTES:
                    raise ValueError(f"PDF exceeds the maximum allowed size of 50MB.")

                if len(pdf_bytes) == 0:
                    raise ValueError("Downloaded file is empty.")

                # Basic check: PDF magic bytes
                if not pdf_bytes.startswith(b"%PDF"):
                    raise ValueError("The file at the provided URL does not appear to be a valid PDF.")

                logger.info(f"Downloaded PDF: {len(pdf_bytes) / 1024:.1f} KB")
                return pdf_bytes

    except ValueError:
        raise
    except aiohttp.ClientError as e:
        raise ValueError(f"Could not reach the provided URL: {str(e)}")
    except Exception as e:
        raise ValueError(f"Unexpected error while downloading PDF: {str(e)}")
