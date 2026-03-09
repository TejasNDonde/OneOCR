import base64
import json
import logging
import os
import fitz  # PyMuPDF
from openai import AsyncAzureOpenAI

logger = logging.getLogger(__name__)

MAX_IMAGES_PER_BATCH = 10
PAGE_DPI = 150


def _get_client():
    """Creates AzureOpenAI client at call time, not at import time."""
    return AsyncAzureOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
    )


async def extract_vision(pdf_bytes: bytes, schema: dict) -> dict:
    images_b64 = _pdf_to_images(pdf_bytes)
    logger.info(f"Vision extraction: {len(images_b64)} pages to process")

    if len(images_b64) <= MAX_IMAGES_PER_BATCH:
        return await _call_gpt_vision(images_b64, schema)
    else:
        return await _process_batches(images_b64, schema)


def _pdf_to_images(pdf_bytes: bytes) -> list:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images_b64 = []
    mat = fitz.Matrix(PAGE_DPI / 72, PAGE_DPI / 72)

    for page_num in range(len(doc)):
        page = doc[page_num]
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        images_b64.append(base64.b64encode(img_bytes).decode("utf-8"))

    doc.close()
    return images_b64


async def _call_gpt_vision(images_b64: list, schema: dict) -> dict:
    client = _get_client()
    deployment = os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"]
    schema_str = json.dumps(schema, indent=2)

    content = [
        {
            "type": "text",
            "text": (
                f"You are a data extraction assistant. Read all pages and extract the fields "
                f"defined in the schema below.\n\nSchema:\n{schema_str}\n\n"
                f"Rules:\n"
                f"- Return ONLY a valid JSON object with exactly the keys in the schema.\n"
                f"- Use correct data types.\n"
                f"- If a field cannot be found, return null.\n"
                f"- No explanation or markdown outside the JSON."
            )
        }
    ]

    for img_b64 in images_b64:
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{img_b64}",
                "detail": "high"
            }
        })

    response = await client.chat.completions.create(
        model=deployment,
        messages=[{"role": "user", "content": content}],
        temperature=0,
        max_tokens=2000,
    )

    raw = response.choices[0].message.content.strip()
    return _parse_json(raw)


async def _process_batches(images_b64: list, schema: dict) -> dict:
    merged = {key: None for key in schema}
    batches = [
        images_b64[i:i + MAX_IMAGES_PER_BATCH]
        for i in range(0, len(images_b64), MAX_IMAGES_PER_BATCH)
    ]

    for i, batch in enumerate(batches):
        logger.info(f"Processing vision batch {i + 1}/{len(batches)}")
        batch_result = await _call_gpt_vision(batch, schema)
        for key, value in batch_result.items():
            if merged.get(key) is None and value is not None:
                merged[key] = value

    return merged


def _parse_json(raw: str) -> dict:
    cleaned = raw
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
    return json.loads(cleaned.strip())