"""Safety scan + PII candidate detection (lists only — user decides what to crop)."""

import json
import re


def _parse_json_block(raw: str) -> dict:
    cleaned = raw.strip()
    if "```" in cleaned:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if match:
            cleaned = match.group(1).strip()
    return json.loads(cleaned)


def scan_document_for_pii(raw_text: str, groq_client) -> dict:
    """
    Returns:
        safe (bool): False if document should not be ingested as-is.
        reason (str): Why blocked or what was found.
        names, phones, addresses (list[str]): candidates for manual redaction.
    """
    preview = raw_text[:12000]
    prompt = f"""
You are a document security and privacy scanner for Medical Assist AI.

Analyze this document excerpt. Return JSON ONLY (no markdown):

{{
  "safe": true or false,
  "reason": "short explanation",
  "names": ["possible person names — list ALL candidates, do NOT redact"],
  "phones": ["possible phone numbers"],
  "addresses": ["possible street/mailing addresses"]
}}

Rules:
- Set safe=false only for malicious content (malware instructions, credential dumps, active secrets).
- PII (names, phones, addresses) does NOT make safe=false — list them in the arrays instead.
- Do NOT remove or redact anything yourself. Only list candidates the human will review.
- Use empty arrays when none found.

Document:
\"\"\"
{preview}
\"\"\"
"""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=2048,
        )
        data = _parse_json_block(response.choices[0].message.content)
        return {
            "safe": bool(data.get("safe", True)),
            "reason": str(data.get("reason", "")),
            "names": _dedupe_strings(data.get("names", [])),
            "phones": _dedupe_strings(data.get("phones", [])),
            "addresses": _dedupe_strings(data.get("addresses", [])),
        }
    except Exception as e:
        return {
            "safe": True,
            "reason": f"Scanner fallback (parse error: {e}). Review PII manually.",
            "names": [],
            "phones": [],
            "addresses": [],
        }


def _dedupe_strings(items) -> list[str]:
    seen = set()
    out = []
    for item in items or []:
        text = str(item).strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            out.append(text)
    return out
