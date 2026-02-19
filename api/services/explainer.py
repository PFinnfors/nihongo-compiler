"""Stage 2: LLM-based meaning and particle validation.

Receives Stage 1 structural analysis and validates meaning, particle usage,
and naturalness. Returns a single-sentence verdict — the most important
issue, or a positive note if everything is correct. Both stages always
validate; the final pass/fail is the AND of both.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from string import Template

import httpx
import yaml

from api.models.schemas import (
    ExplanationResult,
    ProgramDetail,
    StructuralResult,
)

log = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3:14b")

_PROMPTS_PATH = Path(__file__).resolve().parent.parent / "prompts.yaml"
_prompts: dict[str, str] = {}
_http_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=60.0)
    return _http_client


def _load_prompts() -> dict[str, str]:
    global _prompts
    if not _prompts:
        with open(_PROMPTS_PATH) as f:
            _prompts = yaml.safe_load(f)
    return _prompts


def _format_analysis(structural: StructuralResult) -> str:
    """Format Stage 1 results as structured text for the LLM prompt."""
    lines = [f"Result: {'PASS' if structural.passed else 'FAIL'}"]
    if structural.errors:
        lines.append("Issues found:")
        for err in structural.errors:
            line = f"  - [{err.rule}] {err.message}"
            if err.suggestion:
                line += f" (suggestion: {err.suggestion})"
            lines.append(line)
    else:
        lines.append("No structural issues found.")
    return "\n".join(lines)


def _build_free_prompt(
    input_text: str, structural: StructuralResult
) -> str:
    prompts = _load_prompts()
    return Template(prompts["explain_free_prompt"]).substitute(
        original_input=input_text,
        romaji_reading=structural.romaji_reading,
        analysis=_format_analysis(structural),
    )


def _build_program_prompt(
    input_text: str, structural: StructuralResult, program: ProgramDetail
) -> str:
    prompts = _load_prompts()
    vocab_lines = "\n".join(
        f"  - {v.japanese} ({v.romaji}): {v.meaning}"
        for v in program.vocabulary
    )
    constructs = ", ".join(program.required_constructs)
    reference = (
        f"{program.reference.japanese} "
        f"({program.reference.romaji}) — {program.reference.english}"
    )
    return Template(prompts["explain_program_prompt"]).substitute(
        original_input=input_text,
        romaji_reading=structural.romaji_reading,
        analysis=_format_analysis(structural),
        objective=program.objective,
        reference=reference,
        vocabulary=vocab_lines,
        constructs=constructs,
    )


async def explain(
    input_text: str,
    structural: StructuralResult,
    program: ProgramDetail | None = None,
) -> ExplanationResult:
    """Run Stage 2 LLM validation: meaning, particles, naturalness."""
    system_prompt = (
        _build_program_prompt(input_text, structural, program)
        if program
        else _build_free_prompt(input_text, structural)
    )

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": input_text},
        ],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.4,
            "top_p": 0.9,
            "repeat_penalty": 1.05,
            "num_ctx": 4096,
        },
    }

    try:
        resp = await _get_client().post(
            f"{OLLAMA_BASE_URL}/api/chat", json=payload
        )
        resp.raise_for_status()

        body = resp.json()
        content = body["message"]["content"]

        # Strip any prefix before the opening brace (thinking tokens, etc.)
        json_start = content.find("{")
        if json_start > 0:
            content = content[json_start:]

        result = json.loads(content)

        # Both modes: LLM always validates and returns its own verdict
        return ExplanationResult(
            passed=bool(result.get("passed", False)),
            feedback=result.get("feedback", ""),
        )

    except (httpx.HTTPError, json.JSONDecodeError, KeyError, TypeError) as exc:
        log.warning("Stage 2 explainer failed: %s", exc)
        # Graceful degradation: pass through Stage 1 verdict, no feedback
        return ExplanationResult(
            passed=structural.passed,
            feedback="",
        )
