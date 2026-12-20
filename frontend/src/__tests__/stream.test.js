import { describe, it, expect } from "vitest";
import { createNDJSONParser, citedIndices } from "../utils/stream";
describe("NDJSON transport", () => {
  it("decodes fragmented Unicode and multiple frames", () => {
    const events = [],
      p = createNDJSONParser((e) => events.push(e)),
      bytes = new TextEncoder().encode(
        JSON.stringify({ type: "token", content: "Engineering → evidence" }) +
          "\n" +
          JSON.stringify({ type: "done" }),
      );
    for (let i = 0; i < bytes.length; i += 2) p.push(bytes.slice(i, i + 2));
    p.finish();
    expect(events).toEqual([
      { type: "token", content: "Engineering → evidence" },
      { type: "done" },
    ]);
  });
  it("rejects malformed events", () => {
    const p = createNDJSONParser(() => {});
    expect(() => p.push(new TextEncoder().encode("oops\n"))).toThrow();
  });
  it("ignores empty frames", () => {
    const events = [],
      p = createNDJSONParser((e) => events.push(e));
    p.push(new TextEncoder().encode("\n\n"));
    p.finish();
    expect(events).toEqual([]);
  });
});
it("only recognizes citation numbers in retrieved metadata", () => {
  expect(
    citedIndices("Claim [1], unknown [99], repeat [1].", [
      { citation_index: 1 },
    ]),
  ).toEqual([1]);
});
