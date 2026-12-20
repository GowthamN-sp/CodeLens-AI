import { createNDJSONParser } from "../utils/stream";
export const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "")
).replace(/\/$/, "");
export async function request(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 65000);
  try {
    const response = await fetch(API_BASE + path, {
      ...options,
      signal: options.signal || controller.signal,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(
        typeof data.detail === "string"
          ? data.detail
          : response.status === 422
            ? "Please check the request fields."
            : "The service could not complete this request.",
      );
      error.status = response.status;
      throw error;
    }
    return data;
  } catch (err) {
    if (err.name === "AbortError" && !options.signal)
      throw new Error("The service took too long to respond. Please retry.");
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
export const getHealth = () => request("/api/health");
export const getDocuments = () => request("/api/documents");
export const getEvaluationReport = () => request("/api/evaluation/report");
export const runEvaluation = () =>
  request("/api/evaluation/run", { method: "POST" });
export const retrieve = (question, doc_type, top_k) =>
  request("/api/retrieval", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, doc_type, top_k }),
  });
export const previewDocument = (source) =>
  request("/api/documents/" + encodeURIComponent(source) + "/preview");
export const deleteDocument = (source) =>
  request("/api/documents/" + encodeURIComponent(source), { method: "DELETE" });
export const reindexDocument = (source) =>
  request("/api/documents/" + encodeURIComponent(source) + "/reindex", {
    method: "POST",
  });
export function uploadDocument(file, docType, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const form = new FormData();
    form.append("file", file);
    form.append("doc_type", docType);
    xhr.open("POST", API_BASE + "/api/documents/upload");
    xhr.timeout = 120000;
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable)
        onProgress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      let data;
      try {
        data = JSON.parse(xhr.responseText);
      } catch {
        reject(new Error("Invalid upload response."));
        return;
      }
      xhr.status < 300
        ? resolve(data)
        : reject(
            new Error(
              typeof data.detail === "string" ? data.detail : "Upload failed.",
            ),
          );
    };
    xhr.onerror = () => reject(new Error("Upload connection failed."));
    xhr.ontimeout = () =>
      reject(
        new Error("Indexing timed out. Refresh the library before retrying."),
      );
    xhr.send(form);
  });
}
export async function streamChat({ question, docType, onEvent, signal }) {
  const response = await fetch(API_BASE + "/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, doc_type: docType }),
    signal,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const error = new Error(
      typeof data.detail === "string" ? data.detail : "The request failed.",
    );
    error.status = response.status;
    throw error;
  }
  if (!response.body)
    throw new Error("This browser does not support streaming.");
  const reader = response.body.getReader();
  let completed = false;
  const parser = createNDJSONParser((event) => {
    if (event.type === "error") throw new Error(event.message);
    if (event.type === "done") completed = true;
    onEvent(event);
  });
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      parser.push(value);
    }
    parser.finish();
    if (!completed && !signal.aborted)
      throw new Error(
        "The response ended early. Retry to generate a complete answer.",
      );
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
