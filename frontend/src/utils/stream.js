export function createNDJSONParser(onEvent) {
  const decoder = new TextDecoder();
  let buffer = "";
  const emit = (line) => {
    if (line.trim()) onEvent(JSON.parse(line));
  };
  return {
    push(bytes) {
      buffer += decoder.decode(bytes, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      lines.forEach(emit);
    },
    finish() {
      buffer += decoder.decode();
      emit(buffer);
      buffer = "";
    },
  };
}
export function citedIndices(content, sources) {
  const valid = new Set(sources.map((s) => s.citation_index));
  return [
    ...new Set(
      [...content.matchAll(/\[(\d+)\]/g)]
        .map((m) => Number(m[1]))
        .filter((n) => valid.has(n)),
    ),
  ];
}
