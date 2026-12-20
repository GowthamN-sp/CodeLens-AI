export const STORAGE_KEY = "codelens-conversations-v1";
export function readConversations(storage = localStorage) {
  try {
    const data = JSON.parse(storage.getItem(STORAGE_KEY));
    return Array.isArray(data)
      ? data
          .filter(
            (c) =>
              typeof c.id === "string" &&
              typeof c.title === "string" &&
              Array.isArray(c.messages),
          )
          .slice(0, 30)
          .map((c) => ({
            ...c,
            messages: c.messages
              .filter(
                (m) =>
                  ["user", "assistant"].includes(m.role) &&
                  typeof m.content === "string",
              )
              .slice(-60)
              .map((m) => ({
                ...m,
                streaming: false,
                sources: Array.isArray(m.sources) ? m.sources : [],
              })),
          }))
      : [];
  } catch {
    return [];
  }
}
export function saveConversations(items, storage = localStorage) {
  try {
    storage.setItem(
      STORAGE_KEY,
      JSON.stringify(
        items
          .slice(0, 30)
          .map((c) => ({
            ...c,
            messages: c.messages
              .slice(-60)
              .map((m) => ({ ...m, streaming: false })),
          })),
      ),
    );
    return true;
  } catch {
    return false;
  }
}
