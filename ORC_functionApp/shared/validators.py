"""
validators.py
Validates the incoming request body for /api/extract.
Returns None if valid, or an error message string if invalid.
"""

VALID_TYPES = ("string", "number", "boolean", "array", "object")


def validate_request(body: dict) -> str | None:
    """
    Returns None if the request is valid.
    Returns an error message string if invalid.
    """

    # ── pdf_url ──────────────────────────────────────────────────────────────
    if "pdf_url" not in body or not body["pdf_url"]:
        return "'pdf_url' is required and must be a non-empty string."

    if not isinstance(body["pdf_url"], str):
        return "'pdf_url' must be a string."

    if not body["pdf_url"].startswith("https://"):
        return "'pdf_url' must be a valid HTTPS URL (Azure Blob SAS URL)."

    # ── extraction_type ──────────────────────────────────────────────────────
    if "extraction_type" not in body:
        return "'extraction_type' is required."

    try:
        et = int(body["extraction_type"])
    except (ValueError, TypeError):
        return "'extraction_type' must be an integer."

    if et not in (1, 2, 3):
        return "'extraction_type' must be 1 (simple), 2 (docling), or 3 (vision)."

    # ── schema ───────────────────────────────────────────────────────────────
    if "schema" not in body:
        return "'schema' is required."

    schema = body["schema"]

    if not isinstance(schema, dict) or len(schema) == 0:
        return "'schema' must be a non-empty JSON object."

    for key, value in schema.items():
        if not isinstance(key, str) or not key.strip():
            return f"Schema key '{key}' must be a non-empty string."
        if value not in VALID_TYPES:
            return (
                f"Schema value for '{key}' is '{value}', which is not valid. "
                f"Allowed types: {', '.join(VALID_TYPES)}."
            )

    return None
