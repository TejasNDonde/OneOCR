import json
import logging
import os
from openai import AsyncAzureOpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a data extraction assistant. Extract the requested fields from the provided "
    "document text and return ONLY a valid JSON object that strictly follows the given schema. "
    "Do not include explanation, markdown, or any text outside the JSON object."
)


def _get_client():
    """Creates AzureOpenAI client at call time, not at import time."""
    return AsyncAzureOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
    )


async def call_gpt(extracted_text: str, schema: dict) -> dict:
    client = _get_client()
    deployment = os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"]
    schema_str = json.dumps(schema, indent=2)

    user_prompt = (
        f"Schema:\n{schema_str}\n\n"
        f"Document Text:\n{extracted_text}\n\n"
        f"Return a JSON object with exactly the keys defined in the schema, "
        f"using the correct data types. If a field cannot be found, return null for that field."
    )

    logger.info(f"Calling GPT-4o | schema keys: {list(schema.keys())} | text length: {len(extracted_text)}")

    response = await client.chat.completions.create(
        model=deployment,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_prompt},
        ],
        temperature=0,
        max_tokens=2000,
    )

    raw = response.choices[0].message.content.strip()
    logger.info(f"GPT-4o raw response (first 200 chars): {raw[:200]}")

    try:
        return _parse_json(raw)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse GPT-4o response as JSON: {raw}")
        raise ValueError(f"GPT-4o returned an invalid JSON response: {str(e)}")


def _parse_json(raw: str) -> dict:
    cleaned = raw
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
    return json.loads(cleaned.strip())