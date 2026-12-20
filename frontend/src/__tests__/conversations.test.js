import { it, expect } from "vitest";
import {
  readConversations,
  saveConversations,
  STORAGE_KEY,
} from "../utils/conversations";
function store(value) {
  return {
    getItem: () => value,
    setItem: (_k, v) => {
      value = v;
    },
  };
}
it("survives invalid or inaccessible storage", () => {
  expect(readConversations(store("broken"))).toEqual([]);
  expect(
    readConversations({
      getItem() {
        throw Error("denied");
      },
    }),
  ).toEqual([]);
  expect(
    saveConversations([], {
      setItem() {
        throw Error("full");
      },
    }),
  ).toBe(false);
});
it("restores bounded history without stale generating flags", () => {
  const storage = store(null);
  saveConversations(
    [
      {
        id: "a",
        title: "Research",
        messages: [
          { role: "assistant", content: "Saved", streaming: true, sources: [] },
        ],
      },
    ],
    storage,
  );
  expect(readConversations(storage)[0].messages[0].streaming).toBe(false);
  expect(STORAGE_KEY).toContain("v1");
});
it("limits conversation and message counts", () => {
  const storage = store(null);
  saveConversations(
    Array.from({ length: 40 }, (_, i) => ({
      id: String(i),
      title: "title",
      messages: Array.from({ length: 100 }, () => ({
        role: "user",
        content: "q",
      })),
    })),
    storage,
  );
  const data = readConversations(storage);
  expect(data).toHaveLength(30);
  expect(data[0].messages).toHaveLength(60);
});
