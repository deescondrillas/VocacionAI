#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Única puerta al modelo de lenguaje: salida estructurada, reintentos y falla simulada."""

import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
import ollama
from pydantic import BaseModel
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential_jitter

import config

log = logging.getLogger(__name__)


@dataclass
class LLMResult:
    text: str
    prompt_tokens: int
    output_tokens: int
    latency_s: float
    model: str


def _is_transient(exc: BaseException) -> bool:
    """Solo se reintentan fallas transitorias: conexión, timeout, 5xx y 429. Los 4xx no."""
    if isinstance(exc, ollama.ResponseError):
        return exc.status_code >= config.RETRYABLE_STATUS_MIN or exc.status_code == config.RETRYABLE_STATUS_TOO_MANY
    return isinstance(exc, (ConnectionError, TimeoutError, httpx.ConnectError, httpx.TimeoutException))


def _log_retry(retry_state) -> None:
    exc = retry_state.outcome.exception()
    log.warning("Falla transitoria del modelo (%s: %s). Reintento %d de %d en %.1f s.",
                       type(exc).__name__, exc, retry_state.attempt_number,
                       config.API_MAX_ATTEMPTS - 1, retry_state.next_action.sleep)


@retry(retry=retry_if_exception(_is_transient), stop=stop_after_attempt(config.API_MAX_ATTEMPTS),
       wait=wait_exponential_jitter(initial=config.API_BACKOFF_BASE_S, max=config.API_BACKOFF_MAX_S),
       before_sleep=_log_retry, reraise=True)
def _call_ollama(messages: list[dict], schema: type[BaseModel]) -> LLMResult:
    if config.SIMULATE_FAILURE:
        raise ConnectionError("Falla simulada del modelo (SIMULATE_FAILURE=1)")
    client = ollama.Client(timeout=config.LLM_TIMEOUT_S)
    start = time.perf_counter()
    resp = client.chat(model=config.OLLAMA_MODEL, messages=messages,
                       keep_alive=config.LLM_KEEP_ALIVE,
                       format=schema.model_json_schema(),  # decodificación restringida al esquema
                       options={"temperature": config.LLM_TEMPERATURE, "seed": config.SEED,
                                "num_ctx": config.LLM_NUM_CTX, "num_predict": config.LLM_NUM_PREDICT})
    return LLMResult(text=resp["message"]["content"],
                     prompt_tokens=resp.get("prompt_eval_count") or 0,
                     output_tokens=resp.get("eval_count") or 0,
                     latency_s=round(time.perf_counter() - start, 2), model=config.OLLAMA_MODEL)


def generate(messages: list[dict], schema: type[BaseModel]) -> LLMResult:
    """Genera una respuesta JSON que cumple `schema`. Lanza la última excepción si se agotan los reintentos."""
    if config.LLM_PROVIDER == "ollama":
        return _call_ollama(messages, schema)
    # AQUÍ se agregaría otro proveedor (p. ej. Gemini): misma firma y mismo LLMResult.
    raise ValueError(f"Proveedor de LLM no soportado: {config.LLM_PROVIDER!r}")
