import { useEffect, useRef, useState } from "react";
import { readConversations, saveConversations } from "../utils/conversations";
import { streamChat } from "../services/api";
export function useChat() {
  const [conversations, setConversations] = useState(readConversations);
  const [active, setActive] = useState(null);
  const [loading, setLoading] = useState(false);
  const [stage, setStage] = useState("");
  const [storageError, setStorageError] = useState(false);
  const abort = useRef(null);
  const session = useRef(0);
  const busy = useRef(false);
  useEffect(() => {
    if (!loading) setStorageError(!saveConversations(conversations));
  }, [conversations, loading]);
  useEffect(
    () => () => {
      session.current++;
      abort.current?.abort();
    },
    [],
  );
  const current = conversations.find((c) => c.id === active);
  const messages = current?.messages || [];
  function stop() {
    session.current++;
    abort.current?.abort();
    abort.current = null;
    busy.current = false;
    setLoading(false);
    setStage("Stopped");
    setConversations((cs) =>
      cs.map((c) => ({
        ...c,
        messages: c.messages.map((m) =>
          m.streaming ? { ...m, streaming: false, stopped: true } : m,
        ),
      })),
    );
  }
  function select(id) {
    stop();
    setActive(id);
  }
  function newChat() {
    stop();
    setActive(null);
  }
  function remove(id) {
    if (active === id) newChat();
    setConversations((cs) => cs.filter((c) => c.id !== id));
  }
  function rename(id, title) {
    setConversations((cs) =>
      cs.map((c) =>
        c.id === id ? { ...c, title: title.trim().slice(0, 80) || c.title } : c,
      ),
    );
  }
  function clear() {
    newChat();
    setConversations([]);
  }
  async function send(question, docType, replace = false) {
    const text = question.trim();
    if (!text || busy.current) return;
    busy.current = true;
    const ticket = ++session.current;
    const id = active || crypto.randomUUID();
    const aid = crypto.randomUUID();
    const controller = new AbortController();
    abort.current = controller;
    setActive(id);
    setLoading(true);
    setStage("Connecting to generation service");
    setConversations((cs) => {
      const existing = cs.find((c) => c.id === id);
      const base = existing
        ? replace
          ? existing.messages.slice(0, -2)
          : existing.messages
        : [];
      const next = {
        id,
        title: existing?.title || text.slice(0, 54),
        messages: [
          ...base.slice(-58),
          { id: crypto.randomUUID(), role: "user", content: text },
          {
            id: aid,
            role: "assistant",
            content: "",
            sources: [],
            streaming: true,
          },
        ],
      };
      return [next, ...cs.filter((c) => c.id !== id)].slice(0, 30);
    });
    let buffer = "",
      frame = null,
      first = true;
    const update = (patch) => {
      if (session.current !== ticket) return;
      setConversations((cs) =>
        cs.map((c) =>
          c.id === id
            ? {
                ...c,
                messages: c.messages.map((m) =>
                  m.id === aid
                    ? {
                        ...m,
                        ...(typeof patch === "function" ? patch(m) : patch),
                      }
                    : m,
                ),
              }
            : c,
        ),
      );
    };
    const flush = () => {
      frame = null;
      if (buffer) {
        const token = buffer;
        buffer = "";
        update((m) => ({ content: m.content + token }));
      }
    };
    try {
      await streamChat({
        question: text,
        docType,
        signal: controller.signal,
        onEvent: (event) => {
          if (session.current !== ticket) return;
          if (event.type === "token") {
            buffer += event.content;
            if (first) {
              first = false;
              flush();
            } else if (!frame) frame = requestAnimationFrame(flush);
          }
          if (event.type === "sources")
            update({ sources: event.sources || [] });
          if (event.type === "stage") setStage(event.stage);
          if (event.type === "retrieval")
            update({ retrieval_ms: event.retrieval_ms });
          if (event.type === "done") {
            flush();
            update({ streaming: false, metrics: event });
            setStage("Response complete");
          }
        },
      });
    } catch (error) {
      if (session.current === ticket && error.name !== "AbortError") {
        flush();
        update({ error: error.message, streaming: false });
        setStage(
          error.status === 429 ? "Rate limit reached" : "Request failed",
        );
      }
    } finally {
      if (frame) cancelAnimationFrame(frame);
      if (session.current === ticket) {
        flush();
        update({ streaming: false });
        busy.current = false;
        setLoading(false);
        abort.current = null;
      }
    }
  }
  return {
    conversations,
    active,
    messages,
    loading,
    stage,
    storageError,
    send,
    stop,
    select,
    newChat,
    remove,
    rename,
    clear,
  };
}
