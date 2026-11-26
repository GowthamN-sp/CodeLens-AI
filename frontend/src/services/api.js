export const API_BASE =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");

export async function getHealth() {
  const response = await fetch(`${API_BASE}/api/health`);
  if (!response.ok) throw new Error("Backend is unavailable.");
  return response.json();
}

export async function getDocuments() {
  const response = await fetch(`${API_BASE}/api/documents`);
  if (!response.ok) throw new Error("Could not load documents.");
  return response.json();
}

export async function uploadDocument(file, docType) {
  const form = new FormData();
  form.append("file", file);
  form.append("doc_type", docType);
  const response = await fetch(`${API_BASE}/api/documents/upload`, { method: "POST", body: form });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Upload failed.");
  return data;
}

export async function deleteDocument(source) {
  const response = await fetch(`${API_BASE}/api/documents/${encodeURIComponent(source)}`, { method: "DELETE" });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Delete failed.");
  return data;
}

export async function reindexDocument(source) {
  const response = await fetch(`${API_BASE}/api/documents/${encodeURIComponent(source)}/reindex`, { method: "POST" });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Re-index failed.");
  return data;
}

export async function getEvaluationCases() {
  const response = await fetch(`${API_BASE}/api/evaluation/cases`);
  if (!response.ok) throw new Error("Could not load evaluation cases.");
  return response.json();
}

export async function runEvaluation() {
  const response = await fetch(`${API_BASE}/api/evaluation/run`, { method: "POST" });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Evaluation failed.");
  return data;
}

export async function streamChat({ question, docType, onEvent, signal }) {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, doc_type: docType }),
    signal,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.detail || "The request failed.");
  }
  if (!response.body) throw new Error("Streaming is not supported by this browser.");

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (!line.trim()) continue;
      onEvent(JSON.parse(line));
    }
  }
  if (buffer.trim()) onEvent(JSON.parse(buffer));
}
