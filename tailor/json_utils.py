"""
json_utils.py — Defensive JSON helpers for Groq model outputs.

LLMs can occasionally return almost-correct JSON with a stray bracket, trailing
comma, markdown fence, or a small amount of surrounding text. These helpers keep
that from breaking the Streamlit app.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional


JSON_PARSE_ERROR_LIMIT = 3000


def strip_markdown_fences(raw: str) -> str:
    """Remove ```json fences while preserving the actual JSON body."""
    text = (raw or "").strip()
    if not text.startswith("```"):
        return text

    # Handles both ```json\n{...}\n``` and ```\n{...}\n```.
    match = re.search(r"```(?:json|JSON)?\s*(.*?)\s*```", text, flags=re.DOTALL)
    if match:
        return match.group(1).strip()

    # Last-resort fallback for incomplete fences.
    parts = text.split("```")
    text = parts[1] if len(parts) > 1 else text
    if text.lower().startswith("json"):
        text = text[4:]
    return text.strip()


def extract_json_object(raw: str) -> str:
    """Extract the first top-level JSON object from mixed text."""
    text = strip_markdown_fences(raw)
    start = text.find("{")
    if start == -1:
        return text

    in_string = False
    escaped = False
    depth = 0

    for idx in range(start, len(text)):
        ch = text[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue

        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:idx + 1].strip()

    # If the model forgot the final closing brace, return from the first brace.
    return text[start:].strip()


def _remove_trailing_commas(text: str) -> str:
    return re.sub(r",\s*([}\]])", r"\1", text)


def _repair_common_json_typos(text: str) -> str:
    """Fix common small JSON mistakes without adding any new dependency."""
    fixed = text.strip()
    fixed = fixed.replace("\ufeff", "")
    fixed = fixed.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    fixed = _remove_trailing_commas(fixed)

    # Common LLM typo observed in this project:
    # {"note": "sentence"] }  ->  {"note": "sentence"}
    fixed = re.sub(r'(:\s*"(?:\\.|[^"\\])*")\s*\]\s*(?=})', r"\1", fixed)

    # Sometimes a stray comma appears right after an opening array/object.
    fixed = re.sub(r"([\[{])\s*,", r"\1", fixed)
    return fixed.strip()


def _balanced_object_candidates(raw: str) -> List[str]:
    base = extract_json_object(raw)
    candidates = [base]
    repaired = _repair_common_json_typos(base)
    if repaired != base:
        candidates.append(repaired)

    # Try adding missing final braces/brackets for truncated model output.
    for candidate in list(candidates):
        open_curly = candidate.count("{") - candidate.count("}")
        open_square = candidate.count("[") - candidate.count("]")
        if open_square > 0 or open_curly > 0:
            balanced = candidate + ("]" * max(0, open_square)) + ("}" * max(0, open_curly))
            balanced = _repair_common_json_typos(balanced)
            if balanced not in candidates:
                candidates.append(balanced)
    return candidates


def parse_json_object(raw: str, context: str = "model response") -> Dict[str, Any]:
    """Parse a model response into a JSON object with defensive repair passes."""
    errors: List[str] = []
    for candidate in _balanced_object_candidates(raw):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
            raise ValueError("Top-level JSON value was not an object")
        except (json.JSONDecodeError, ValueError) as exc:
            errors.append(str(exc))

    cleaned = extract_json_object(raw)
    shown = cleaned[:JSON_PARSE_ERROR_LIMIT]
    if len(cleaned) > JSON_PARSE_ERROR_LIMIT:
        shown += "\n... [truncated]"
    joined_errors = " | ".join(errors[-3:])
    raise ValueError(f"Model returned invalid JSON for {context}. Parser errors: {joined_errors}\n\nRaw:\n{shown}")


def chat_completion_text(
    client: Any,
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    temperature: float = 0.1,
    json_mode: bool = False,
) -> str:
    """
    Call Groq and return text. Uses JSON mode when supported, but gracefully
    falls back for older models/endpoints that reject response_format.
    """
    kwargs = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    if json_mode:
        try:
            resp = client.chat.completions.create(
                **kwargs,
                response_format={"type": "json_object"},
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as exc:
            msg = str(exc).lower()
            unsupported = any(
                token in msg
                for token in ("response_format", "json_object", "json mode", "not support", "unsupported")
            )
            if not unsupported:
                raise

    resp = client.chat.completions.create(**kwargs)
    return (resp.choices[0].message.content or "").strip()


def repair_json_with_model(
    raw: str,
    client: Any,
    model: str,
    schema_hint: str,
    context: str,
    max_tokens: int = 2200,
) -> Dict[str, Any]:
    """Ask the model once to repair malformed JSON, then parse defensively."""
    prompt = f"""Repair the malformed JSON below.
Return ONLY one valid JSON object. Do not add markdown. Do not add explanation.
Keep the same meaning and use this schema:
{schema_hint}

MALFORMED JSON:
{raw[:6000]}"""

    repaired = chat_completion_text(
        client=client,
        model=model,
        messages=[
            {"role": "system", "content": "You repair malformed JSON and return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=max_tokens,
        temperature=0.0,
        json_mode=True,
    )
    return parse_json_object(repaired, f"repaired {context}")


def listify(value: Any) -> List[Any]:
    """Normalize model output to a list without splitting strings into letters."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, str):
        cleaned = value.strip()
        return [cleaned] if cleaned else []
    return [value]
