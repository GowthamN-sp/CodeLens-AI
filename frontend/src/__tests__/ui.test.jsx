// @vitest-environment jsdom
import { it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ChatComposer from "../components/chat/ChatComposer";
import Markdown from "../components/chat/Markdown";
import { PrimaryButton } from "../components/ui/Button";
import Sidebar from "../components/layout/Sidebar";
afterEach(cleanup);
it("shows unknown connection without claiming it is operational", () => {
  render(
    <MemoryRouter>
      <Sidebar
        chat={{ conversations: [] }}
        connection={{ state: "connecting", documents: null }}
        onClose={() => {}}
        onCollapse={() => {}}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText("Connecting to backend")).toBeTruthy();
  expect(screen.queryByText("Backend connected")).toBeNull();
});
it("sends Enter, preserves Shift+Enter and exposes stop generation", () => {
  const submit = vi.fn(),
    props = {
      value: "Question",
      onChange: () => {},
      onSubmit: submit,
      filter: "all",
      onFilterChange: () => {},
    };
  const { rerender } = render(<ChatComposer {...props} />);
  const input = screen.getByRole("textbox");
  fireEvent.keyDown(input, { key: "Enter", shiftKey: true });
  expect(submit).not.toHaveBeenCalled();
  fireEvent.keyDown(input, { key: "Enter" });
  expect(submit).toHaveBeenCalledOnce();
  const stop = vi.fn();
  rerender(<ChatComposer {...props} loading onStop={stop} />);
  fireEvent.click(screen.getByRole("button", { name: "Stop generation" }));
  expect(stop).toHaveBeenCalledOnce();
});
it("validates inline citations and never renders raw document HTML", () => {
  const inspect = vi.fn();
  render(
    <Markdown
      content={"Evidence [1] missing [7]. <script>alert(1)</script>"}
      sources={[{ citation_index: 1, source: "sample.txt" }]}
      onInspect={inspect}
    />,
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Inspect source 1: sample.txt" }),
  );
  expect(inspect).toHaveBeenCalledWith(1);
  expect(document.querySelector("script")).toBeNull();
  expect(screen.queryByRole("button", { name: /source 7/ })).toBeNull();
});
it("disables loading actions and exposes their label", () => {
  render(<PrimaryButton loading>Retrieving</PrimaryButton>);
  expect(screen.getByRole("button", { name: "Retrieving" }).disabled).toBe(
    true,
  );
});
