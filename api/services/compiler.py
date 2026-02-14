import json
import logging
import os
from pathlib import Path
from string import Template

import httpx
import yaml

from api.models.schemas import CompilerError, ProgramDetail, ValidateResponse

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


def _build_program_prompt(program: ProgramDetail) -> str:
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

    return Template(prompts["program_prompt"]).substitute(
        objective=program.objective,
        reference=reference,
        vocabulary=vocab_lines,
        constructs=constructs,
    )


def _build_free_prompt() -> str:
    prompts = _load_prompts()
    return prompts["free_prompt"]


async def validate(
    input_text: str, program: ProgramDetail | None = None
) -> ValidateResponse:
    """Validate Japanese text by sending it to a local LLM via Ollama."""
    system_prompt = (
        _build_program_prompt(program) if program else _build_free_prompt()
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

        # Diagnostic output — raw response and token stats.
        print(f"[compiler] RAW RESPONSE:\n{content}\n---END---", flush=True)
        thinking = content[: content.find("{")] if "{" in content else content
        if thinking.strip():
            print(f"[compiler] THINKING LEAKED ({len(thinking)} chars): {thinking[:200]}", flush=True)
        eval_duration_ms = body.get("eval_duration", 0) / 1_000_000
        eval_count = body.get("eval_count", 0)
        prompt_eval_count = body.get("prompt_eval_count", 0)
        prompt_eval_ms = body.get("prompt_eval_duration", 0) / 1_000_000
        load_ms = body.get("load_duration", 0) / 1_000_000
        total_ms = body.get("total_duration", 0) / 1_000_000
        overhead_ms = total_ms - prompt_eval_ms - eval_duration_ms - load_ms
        print(
            f"[compiler] total: {total_ms:.0f}ms | "
            f"load: {load_ms:.0f}ms | "
            f"prompt: {prompt_eval_count} tok/{prompt_eval_ms:.0f}ms | "
            f"eval: {eval_count} tok/{eval_duration_ms:.0f}ms | "
            f"overhead: {overhead_ms:.0f}ms",
            flush=True,
        )

        # Qwen3 may emit </think> before the JSON even with /no_think.
        # Strip any prefix before the opening brace.
        json_start = content.find("{")
        if json_start > 0:
            content = content[json_start:]

        result = json.loads(content)

        return ValidateResponse(
            passed=bool(result.get("passed", False)),
            errors=[
                CompilerError(
                    type=e.get("type", "grammar"),
                    message=e.get("message", "Unknown error"),
                    suggestion=e.get("suggestion"),
                )
                for e in result.get("errors", [])
            ],
            notes=result.get("notes", []),
        )

    except (httpx.HTTPError, json.JSONDecodeError, KeyError, TypeError) as exc:
        return ValidateResponse(
            passed=False,
            errors=[
                CompilerError(
                    type="grammar",
                    message=f"Compiler service error: {exc}",
                    suggestion="Please try again.",
                )
            ],
            notes=["The compiler could not process this input."],
        )
