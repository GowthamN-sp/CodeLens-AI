import ollama

from backend.config import OLLAMA_KEEP_ALIVE, OLLAMA_MODEL, SYSTEM_PROMPT


class OllamaConnectionError(Exception):
    pass


class OllamaModelNotFoundError(Exception):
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


def stream_answer(question: str, chunks: list[dict], model: str = OLLAMA_MODEL):
    if not chunks:
        yield {"type": "token", "content": "I couldn't find enough information in the available documents."}
        return

    prompt, sources = build_prompt(question, chunks)
    yield {"type": "sources", "sources": sources}

    try:
        response_stream = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            stream=True,
            keep_alive=OLLAMA_KEEP_ALIVE,
        )
        for response in response_stream:
            token = response.get("message", {}).get("content", "")
            if token:
                yield {"type": "token", "content": token}
    except Exception as exc:
        handle_ollama_error(exc)
