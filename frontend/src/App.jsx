import { useCallback, useEffect, useRef, useState } from "react";
import { Sparkles } from "lucide-react";
import Sidebar from "./components/layout/Sidebar";
import Topbar from "./components/layout/Topbar";
import ChatPage from "./pages/ChatPage";
import DocumentsPage from "./pages/DocumentsPage";
import EvaluationPage from "./pages/EvaluationPage";
import { deleteDocument, getDocuments, getEvaluationCases, getHealth, reindexDocument, runEvaluation, streamChat, uploadDocument } from "./services/api";
import { useLocalStorage } from "./hooks/useLocalStorage";

export default function App() {
  const [page, setPage] = useState("chat");
  const [mobileNav, setMobileNav] = useState(false);
  const [question, setQuestion] = useState("");
  const [filter, setFilter] = useLocalStorage("codelens-filter", "all");
  const [messages, setMessages] = useLocalStorage("codelens-chat", []);
  const [documents, setDocuments] = useState([]);
  const [status, setStatus] = useState({ indexed_chunks: 0, llm_model: "llama3.2:3b", document_mutations_enabled: true });
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadType, setUploadType] = useState("engineering");
  const [workingDoc, setWorkingDoc] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [evaluation, setEvaluation] = useState(null);
  const [evaluationLoading, setEvaluationLoading] = useState(false);
  const abortRef = useRef(null);
  const chatSessionRef = useRef(0);

  const refresh = useCallback(async () => {
    try {
      const [health, docs] = await Promise.all([getHealth(), getDocuments()]);
      setStatus(health);
      setDocuments(docs.documents || []);
    } catch (err) {
      setError(err.message || "Could not reach the backend.");
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const sendQuestion = async (eventOrQuestion) => {
    if (eventOrQuestion?.preventDefault) eventOrQuestion.preventDefault();
    const text = typeof eventOrQuestion === "string" ? eventOrQuestion : question;
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    const chatSession = chatSessionRef.current;
    setQuestion("");
    setError(""); setNotice(""); setSources([]); setLoading(true);
    const userId = crypto.randomUUID();
    const assistantId = crypto.randomUUID();
    setMessages((current) => [...current, { id: userId, role: "user", content: trimmed }]);
    setMessages((current) => [...current, { id: assistantId, role: "assistant", content: "", streaming: true, sources: [] }]);

    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamChat({
        question: trimmed,
        docType: status.document_mutations_enabled ? filter : "all",
        signal: controller.signal,
        onEvent: (event) => {
          if (chatSessionRef.current !== chatSession) return;
          if (event.type === "sources") {
            setSources(event.sources || []);
            setMessages((current) => current.map((m) => m.id === assistantId ? { ...m, sources: event.sources || [] } : m));
          }
          if (event.type === "token") {
            setMessages((current) => current.map((m) => m.id === assistantId ? { ...m, content: `${m.content}${event.content}` } : m));
          }
          if (event.type === "done") {
            setMessages((current) => current.map((m) => m.id === assistantId ? { ...m, streaming: false } : m));
          }
          if (event.type === "error") throw new Error(event.message);
        },
      });
    } catch (err) {
      if (chatSessionRef.current === chatSession && err.name !== "AbortError") {
        setError(err.message || "The request failed.");
        setMessages((current) => current.filter((m) => m.id !== assistantId));
      }
    } finally {
      if (chatSessionRef.current === chatSession) {
        abortRef.current = null;
        setLoading(false);
        refresh();
      }
    }
  };

  const stopGeneration = () => {
    chatSessionRef.current += 1;
    abortRef.current?.abort();
    abortRef.current = null;
    setMessages((current) => current.map((m) => m.streaming ? { ...m, streaming: false } : m));
    setLoading(false);
  };

  const startNewChat = () => {
    chatSessionRef.current += 1;
    abortRef.current?.abort();
    abortRef.current = null;
    setPage("chat");
    setMobileNav(false);
    setQuestion("");
    setMessages([]);
    setSources([]);
    setLoading(false);
    setError("");
    setNotice("");
  };

  const handleUpload = async (file) => {
    if (!file) return;
    setUploading(true); setError(""); setNotice("");
    try {
      const result = await uploadDocument(file, uploadType);
      setNotice(result.message);
      await refresh();
      setPage("documents");
    } catch (err) { setError(err.message); }
    finally { setUploading(false); }
  };

  const handleDelete = async (source) => {
    if (!window.confirm(`Delete ${source}? This removes it from local storage and the vector index.`)) return;
    setWorkingDoc(source); setError(""); setNotice("");
    try { await deleteDocument(source); setNotice(`${source} deleted.`); await refresh(); }
    catch (err) { setError(err.message); }
    finally { setWorkingDoc(""); }
  };

  const handleReindex = async (source) => {
    setWorkingDoc(source); setError(""); setNotice("");
    try { await reindexDocument(source); setNotice(`${source} re-indexed.`); await refresh(); }
    catch (err) { setError(err.message); }
    finally { setWorkingDoc(""); }
  };

  const handleEvaluation = async () => {
    setEvaluationLoading(true); setError("");
    try {
      await getEvaluationCases();
      setEvaluation(await runEvaluation());
    } catch (err) { setError(err.message); }
    finally { setEvaluationLoading(false); }
  };

  const pageMeta = {
    chat: ["Knowledge Chat", "Grounded answers from your indexed documents"],
    documents: ["Documents", "Manage your local knowledge base"],
    evaluation: ["RAG Evaluation", "Measure retrieval quality and latency"],
  };

  return (
    <div className="app-shell">
      <Sidebar page={page} onNavigate={(next) => { setPage(next); setMobileNav(false); }} onNewChat={startNewChat} documentCount={documents.length} />
      <div className={`main-area ${mobileNav ? "nav-open" : ""}`}>
        <Topbar title={pageMeta[page][0]} subtitle={pageMeta[page][1]} model={status.llm_model} onMenu={() => setMobileNav((value) => !value)} />
        <div className="toast-area">
          {notice && <div className="toast success"><Sparkles size={15} /> {notice}</div>}
          {error && <div className="toast error">{error}</div>}
        </div>
        {page === "chat" && <ChatPage {...{ messages, question, setQuestion, loading, setFilter, sendQuestion, stopGeneration, sources }} filter={status.document_mutations_enabled ? filter : "all"} onNavigateDocuments={() => setPage("documents")} indexedChunks={status.indexed_chunks} documents={documents} readOnly={!status.document_mutations_enabled} />}
        {page === "documents" && <DocumentsPage {...{ documents, uploadType, setUploadType, onUpload: handleUpload, uploading, onDelete: handleDelete, onReindex: handleReindex, working: workingDoc, readOnly: !status.document_mutations_enabled }} />}
        {page === "evaluation" && <EvaluationPage evaluation={evaluation} evaluationLoading={evaluationLoading} onRun={handleEvaluation} />}
      </div>
    </div>
  );
}
