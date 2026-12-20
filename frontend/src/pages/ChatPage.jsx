import { useEffect, useRef, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { ScanLine, ArrowDown, PanelRight } from "lucide-react";
import ChatComposer from "../components/chat/ChatComposer";
import SuggestedQuestions from "../components/chat/SuggestedQuestions";
import MessageBubble from "../components/chat/MessageBubble";
import SourceEvidence from "../components/chat/SourceEvidence";
import Dialog from "../components/ui/Dialog";
import { IconButton } from "../components/ui/Button";
import { citedIndices } from "../utils/stream";
export default function ChatPage() {
  const {
    chat,
    connection,
    evidenceOpen,
    setEvidenceOpen,
    mobileEvidence,
    setMobileEvidence,
  } = useOutletContext();
  const [question, setQuestion] = useState("");
  const [filter, setFilter] = useState("all");
  const [inspected, setInspected] = useState(null);
  const [selected, setSelected] = useState(null);
  const scroll = useRef(null);
  const near = useRef(true);
  const [atBottom, setAtBottom] = useState(true);
  const latest = [...chat.messages]
    .reverse()
    .find((m) => m.role === "assistant");
  const evidence =
    inspected && chat.messages.some((m) => m.id === inspected.id)
      ? inspected
      : latest;
  const sources = evidence?.sources || [];
  useEffect(() => {
    if (near.current && scroll.current)
      scroll.current.scrollTop = scroll.current.scrollHeight;
  }, [chat.messages, chat.stage]);
  useEffect(() => {
    setInspected(null);
    setSelected(null);
    near.current = true;
  }, [chat.active]);
  function send(e) {
    e?.preventDefault();
    if (!question.trim()) return;
    chat.send(question, filter);
    setQuestion("");
    setInspected(null);
    near.current = true;
  }
  function inspect(message, index) {
    setInspected(message);
    setSelected(index);
    setEvidenceOpen(true);
    if (window.innerWidth <= 1200) setMobileEvidence(true);
  }
  const panel = (
    <SourceEvidence
      sources={sources}
      selected={selected}
      onSelect={setSelected}
      onClose={() => {
        setEvidenceOpen(false);
        setMobileEvidence(false);
      }}
      cited={citedIndices(evidence?.content || "", sources)}
    />
  );
  return (
    <div className={"chat-layout " + (evidenceOpen ? "with-evidence" : "")}>
      <div className="chat-main">
        <div
          className="chat-scroll"
          ref={scroll}
          onScroll={() => {
            const el = scroll.current;
            near.current =
              el.scrollHeight - el.scrollTop - el.clientHeight < 100;
            setAtBottom(near.current);
          }}
        >
          {!chat.messages.length ? (
            <div className="chat-welcome">
              <div className="welcome-emblem">
                <ScanLine size={33} />
              </div>
              <div className="eyebrow">
                YOUR ENGINEERING KNOWLEDGE, CONNECTED
              </div>
              <h1>
                Less searching.
                <br />
                <span>More understanding.</span>
              </h1>
              <p>
                Ask across your technical documents.
                <br />
                Get answers you can trace back to the source.
              </p>
              <div className="welcome-meta">
                <span className="status-dot" />
                {connection.documents
                  ? connection.documents.length + " documents available"
                  : "Discovering your knowledge base"}
                <span>·</span>
                <span>Source-grounded responses</span>
              </div>
            </div>
          ) : (
            <div className="conversation">
              {chat.messages.map((m, i) => (
                <MessageBubble
                  key={m.id}
                  {...m}
                  onInspect={(n) => inspect(m, n)}
                  onRetry={
                    m.role === "assistant" &&
                    i === chat.messages.length - 1 &&
                    !chat.loading
                      ? () => {
                          setInspected(null);
                          chat.send(chat.messages[i - 1].content, filter, true);
                        }
                      : undefined
                  }
                />
              ))}
            </div>
          )}
        </div>
        <div className="composer-area">
          {!atBottom && (
            <IconButton
              label="Scroll to latest answer"
              onClick={() => {
                near.current = true;
                scroll.current.scrollTop = scroll.current.scrollHeight;
                setAtBottom(true);
              }}
            >
              <ArrowDown size={17} />
            </IconButton>
          )}
          {chat.loading && (
            <div className="stream-stage" role="status">
              <span className="status-dot connected" />
              {chat.stage}
            </div>
          )}
          <ChatComposer
            value={question}
            onChange={setQuestion}
            onSubmit={send}
            loading={chat.loading}
            onStop={chat.stop}
            filter={filter}
            onFilterChange={setFilter}
            disabled={connection.state !== "connected"}
          />
          {!chat.messages.length && (
            <SuggestedQuestions
              onAsk={setQuestion}
              documents={connection.documents || []}
            />
          )}
          <div className="composer-footer">
            <span>
              Each question is answered independently. Verify important claims.
            </span>
            <button
              onClick={() => {
                setEvidenceOpen(true);
                setMobileEvidence(true);
              }}
            >
              <PanelRight size={13} /> Evidence
            </button>
          </div>
        </div>
      </div>
      {evidenceOpen && <div className="desktop-evidence">{panel}</div>}
      {mobileEvidence && (
        <Dialog
          title="Source evidence"
          onClose={() => setMobileEvidence(false)}
        >
          {panel}
        </Dialog>
      )}
    </div>
  );
}
