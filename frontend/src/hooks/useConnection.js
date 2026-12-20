import { useCallback, useEffect, useRef, useState } from "react";
import { getHealth, getDocuments } from "../services/api";
export function useConnection() {
  const [health, setHealth] = useState(null);
  const [documents, setDocuments] = useState(null);
  const [state, setState] = useState("connecting");
  const [error, setError] = useState("");
  const version = useRef(0);
  const refresh = useCallback(async () => {
    const id = ++version.current;
    setState("connecting");
    setError("");
    const timer = setTimeout(() => {
      if (id === version.current) setState("waking");
    }, 4500);
    try {
      const [h, d] = await Promise.all([getHealth(), getDocuments()]);
      if (id === version.current) {
        setHealth(h);
        setDocuments(d.documents);
        setState("connected");
      }
    } catch (e) {
      if (id === version.current) {
        setState(e.status === 429 ? "limited" : "unavailable");
        setError(e.message);
      }
    } finally {
      clearTimeout(timer);
    }
  }, []);
  useEffect(() => {
    refresh();
    const id = version.current;
    return () => {
      version.current = id + 1;
    };
  }, [refresh]);
  return { health, documents, state, error, refresh };
}
