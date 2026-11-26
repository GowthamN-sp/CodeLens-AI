import { Database, FileCheck2, Sparkles, Upload } from "lucide-react";
import MessageBubble from "../components/chat/MessageBubble";
import SourceEvidence from "../components/chat/SourceEvidence";
import SuggestedQuestions from "../components/chat/SuggestedQuestions";
import ChatComposer from "../components/chat/ChatComposer";

export default function ChatPage({
  messages, question, setQuestion, loading, filter, setFilter, sendQuestion, stopGeneration, sources,
  onNavigateDocuments, indexedChunks, documents,
  readOnly,
}) {
  const mode = readOnly || filter !== "resume" ? "engineering" : "resume";
  return (
    <div className="page-shell chat-page">
      <div className="hero-row">
        <div>
          <div className="page-eyebrow"><Sparkles size={14} /> Retrieval-Augmented Generation</div>
          <h1>Ask your knowledge base.</h1>
          <p>Search engineering sample documents and receive source-backed answers from the configured AI provider.</p>
        </div>
        <button className="outline-button" onClick={onNavigateDocuments}><Upload size={15} /> {readOnly ? "Browse sample docs" : "Add document"}</button>
      </div>

      {messages.length === 0 ? (
        <div className="chat-empty-card">
          <div className="chat-empty-icon"><Sparkles size={22} /></div>
          <h2>What would you like to know?</h2>
          <p>Ask a question about the preloaded engineering samples. CodeLens retrieves relevant evidence before the AI responds.</p>
          <div className="capability-row">
            <span><Database size={14} /> {documents.length} documents</span>
            <span><FileCheck2 size={14} /> {indexedChunks} indexed chunks</span>
            <span>Streaming enabled</span>
          </div>
          <SuggestedQuestions mode={mode} onAsk={setQuestion} />
        </div>
      ) : (
        <div className="conversation">
          {messages.map((message) => <MessageBubble key={message.id} {...message} />)}
          {loading && messages[messages.length - 1]?.role !== "assistant" && <MessageBubble role="assistant" content="" streaming />}
          {sources.length > 0 && !loading && <SourceEvidence sources={sources} />}
        </div>
      )}

      <div className="composer-wrap">
        <ChatComposer value={question} onChange={setQuestion} onSubmit={sendQuestion} disabled={loading} onStop={stopGeneration} filter={filter} onFilterChange={setFilter} onNavigateDocuments={onNavigateDocuments} readOnly={readOnly} />
        <div className="composer-footer"><span>CodeLens AI uses your selected documents as context.</span><span>Enter to ask · Shift+Enter for new line</span></div>
      </div>
    </div>
  );
}
