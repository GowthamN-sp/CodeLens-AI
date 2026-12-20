import { Children, cloneElement, isValidElement, memo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import javascript from "highlight.js/lib/languages/javascript";
import python from "highlight.js/lib/languages/python";
import json from "highlight.js/lib/languages/json";
import bash from "highlight.js/lib/languages/bash";
import sql from "highlight.js/lib/languages/sql";
import { Copy, Check } from "lucide-react";
import { IconButton } from "../ui/Button";
function CodeBlock({ children, ...props }) {
  const [copied, setCopied] = useState(false);
  async function copy(e) {
    try {
      await navigator.clipboard.writeText(
        e.currentTarget.closest("pre").querySelector("code").textContent,
      );
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }
  return (
    <pre {...props}>
      <div className="code-toolbar">
        <span>CODE</span>
        <IconButton label={copied ? "Code copied" : "Copy code"} onClick={copy}>
          {copied ? <Check size={14} /> : <Copy size={14} />}
        </IconButton>
      </div>
      {children}
    </pre>
  );
}
function citations(children, sources, onInspect) {
  return Children.map(children, (child) => {
    if (typeof child === "string")
      return child.split(/(\[\d+\])/g).map((part, i) => {
        const match = part.match(/^\[(\d+)\]$/);
        const source =
          match && sources.find((s) => s.citation_index === Number(match[1]));
        return source ? (
          <button
            key={i}
            className="citation"
            onClick={() => onInspect(source.citation_index)}
            aria-label={"Inspect source " + match[1] + ": " + source.source}
          >
            {match[1]}
          </button>
        ) : (
          part
        );
      });
    if (isValidElement(child) && !["code", "pre", "a"].includes(child.type))
      return cloneElement(
        child,
        {},
        citations(child.props.children, sources, onInspect),
      );
    return child;
  });
}
function Markdown({ content, sources = [], onInspect = () => {} }) {
  const components = {
    pre: ({ node: _node, ...props }) => <CodeBlock {...props} />,
    a: ({ node: _node, ...props }) => (
      <a {...props} target="_blank" rel="noopener noreferrer" />
    ),
    table: ({ node: _node, ...props }) => (
      <div className="markdown-table">
        <table {...props} />
      </div>
    ),
  };
  for (const tag of ["p", "li", "h1", "h2", "h3", "h4", "blockquote", "td"]) {
    components[tag] = ({ children }) => {
      const Tag = tag;
      return <Tag>{citations(children, sources, onInspect)}</Tag>;
    };
  }
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      rehypePlugins={[
        [
          rehypeHighlight,
          { languages: { javascript, python, json, bash, sql }, detect: false },
        ],
      ]}
      components={components}
    >
      {content}
    </ReactMarkdown>
  );
}
export default memo(Markdown);
