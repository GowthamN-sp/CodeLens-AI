import json
import httpx

from backend.config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    LLM_MAX_TOKENS,
    LLM_PROVIDER,
    LLM_REQUEST_TIMEOUT,
    LLM_TEMPERATURE,
    OLLAMA_BASE_URL,
    OLLAMA_KEEP_ALIVE,
    OLLAMA_MODEL,
    SYSTEM_PROMPT,
)


class OllamaConnectionError(Exception):
    pass


class OllamaModelNotFoundError(Exception):
    pass


class GroqConfigurationError(Exception):
    pass


class GroqRequestError(Exception):
    pass


def build_prompt(question: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    source_map = {}
    context_parts = []
    enriched = []

    for chunk in chunks:
        source = chunk["source"]
        if source not in source_map:
            source_map[source] = len(source_map) + 1
        citation_index = source_map[source]
        item = {**chunk, "citation_index": citation_index}
        enriched.append(item)
        context_parts.append(
            f"[Source {citation_index}: {source} | Chunk {chunk.get('chunk_index', 0)}]\n{chunk['text']}"
        )

    legend = "\n".join(f"[{num}] {src}" for src, num in source_map.items())
    prompt = (
        "Context:\n"
        + "\n\n".join(context_parts)
        + "\n\nSource legend:\n"
        + legend
        + f"\n\nQuestion: {question}\n\n"
        + "Answer only from the context. Put [1], [2], etc. directly after supported claims."
    )
    return prompt, enriched


def handle_ollama_error(exc):
    message = str(exc).lower()
    if "not found" in message or "404" in message:
        raise OllamaModelNotFoundError(
            f"Model '{OLLAMA_MODEL}' is not installed. Run: ollama pull {OLLAMA_MODEL}"
        ) from exc
    raise OllamaConnectionError("Could not connect to Ollama. Make sure Ollama is running.") from exc


def stream_answer(question: str, chunks: list[dict], model: str | None = None):
    if not chunks:
        yield {"type": "token", "content": "I couldn't find enough information in the available documents."}
        return

    prompt, sources = build_prompt(question, chunks)
    yield {"type": "sources", "sources": sources}

    if LLM_PROVIDER == "groq":
        yield from _stream_groq(prompt)
        return
    yield from _stream_ollama(prompt, model or OLLAMA_MODEL)


def _stream_ollama(prompt: str, model: str):
    try:
        try:
            import ollama
        except ImportError as exc:
            raise OllamaConnectionError("Ollama support is not installed.") from exc
        client = ollama.Client(host=OLLAMA_BASE_URL, timeout=LLM_REQUEST_TIMEOUT)
        response_stream = client.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            stream=True,
            keep_alive=OLLAMA_KEEP_ALIVE,
            options={"temperature": LLM_TEMPERATURE, "num_predict": LLM_MAX_TOKENS},
        )
        try:
            for response in response_stream:
                token = response.get("message", {}).get("content", "")
                if token:
                    yield {"type": "token", "content": token}
        finally:
            response_stream.close()
            client._client.close()
    except Exception as exc:
        handle_ollama_error(exc)


def _stream_groq(prompt: str):
    if not GROQ_API_KEY:
        raise GroqConfigurationError("Groq is not configured: GROQ_API_KEY is missing.")

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": LLM_TEMPERATURE,
        "max_tokens": LLM_MAX_TOKENS,
        "stream": True,
    }
    try:
        with httpx.stream(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=LLM_REQUEST_TIMEOUT,
        ) as response:
            if response.status_code == 401:
                raise GroqConfigurationError("Groq rejected the API key.")
            if response.status_code == 404:
                raise GroqRequestError(f"Groq model '{GROQ_MODEL}' is unavailable.")
            if response.status_code == 429:
                raise GroqRequestError("Groq rate limit reached. Please retry shortly.")
            if response.status_code >= 400:
                raise GroqRequestError("Groq is unavailable. Please retry later.")

            for line in response.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    parsed = json.loads(data)
                except json.JSONDecodeError:
                    continue
                choices = parsed.get("choices") or []
                if not choices:
                    continue
                token = choices[0].get("delta", {}).get("content", "")
                if token:
                    yield {"type": "token", "content": token}
    except GroqConfigurationError:
        raise
    except GroqRequestError:
        raise
    except httpx.TimeoutException as exc:
        raise GroqRequestError("Groq request timed out. Please retry.") from exc
    except httpx.HTTPError as exc:
        raise GroqRequestError("Could not connect to Groq.") from exc
