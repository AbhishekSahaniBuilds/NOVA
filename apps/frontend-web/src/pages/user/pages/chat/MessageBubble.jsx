import "katex/dist/katex.min.css";
import { Check, Copy } from "lucide-react";
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import rehypeKatex from "rehype-katex";
import remarkBreaks from "remark-breaks";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { useUserSettings } from "../../../../contexts/UserSettingsContext.jsx";
import styles from "./MessageBubble.module.css";

function normalizeMessageContent(content) {
  if (typeof content !== "string") {
    return "";
  }

  let normalized = content
    .replace(/&#x20;|&#32;|&nbsp;/gi, " ")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;/gi, "'");

  normalized = normalized.replace(
    /\[\s*\\\s*([\s\S]*?)\\\s*\]/g,
    (_, expression) => {
      const math = expression
        .replace(/^\s+|\s+$/g, "")
        .replace(/\\\s*$/g, "")
        .trim();

      return `\n\n$$\n${math}\n$$\n\n`;
    },
  );

  normalized = normalized.replace(
    /(^|[^\$])\\\[\s*([\s\S]*?)\s*\\\]/g,
    (_, prefix, expression) => {
      return `${prefix}\n\n$$\n${expression.trim()}\n$$\n\n`;
    },
  );

  normalized = normalized.replace(
    /\\\(([\s\S]*?)\\\)/g,
    (_, expression) => `$${expression.trim()}$`,
  );

  return normalized;
}

function CodeBlock({ language, code }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };

  const { settings, loading } = useUserSettings();

  if (loading) return null;

  const is_code_highlighting = settings.chat.code_highlighting;

  return (
    <div className={styles.codeContainer}>
      <div className={styles.codeHeader}>
        <span className={styles.codeLanguage}>{language || "text"}</span>

        <button
          type="button"
          className={styles.copyButton}
          onClick={handleCopy}
          aria-label={copied ? "Code copied" : "Copy code"}
        >
          {copied ? <Check size={14} /> : <Copy size={14} />}
          <span>{copied ? "Copied" : "Copy"}</span>
        </button>
      </div>

      {is_code_highlighting ? (
        <SyntaxHighlighter
          language={language || "text"}
          style={oneDark}
          PreTag="div"
          className={styles.codeBlock}
          customStyle={{
            margin: 0,
            padding: "16px",
            borderRadius: 0,
            fontSize: "13px",
            lineHeight: "1.7",
            background: "#14111D",
          }}
        >
          {code}
        </SyntaxHighlighter>
      ) : (
        <SyntaxHighlighter
          style={oneDark}
          PreTag="div"
          className={styles.codeBlock}
          customStyle={{
            margin: 0,
            padding: "16px",
            borderRadius: 0,
            fontSize: "13px",
            lineHeight: "1.7",
            background: "#14111D",
          }}
        >
          {code}
        </SyntaxHighlighter>
      )}
    </div>
  );
}

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  const content = normalizeMessageContent(message.content);

  return (
    <article
      className={`${styles.messageRow} ${
        isUser ? styles.userRow : styles.assistantRow
      }`}
    >
      <div
        className={`${styles.messageBubble} ${
          isUser ? styles.userBubble : styles.assistantBubble
        }`}
      >
        <span className={styles.messageSender}>{isUser ? "You" : "NOVA"}</span>

        <div className={styles.messageContent}>
          <ReactMarkdown
            remarkPlugins={[remarkGfm, remarkMath, remarkBreaks]}
            rehypePlugins={[rehypeKatex]}
            components={{
              code({ className, children, ...props }) {
                const match = /language-([\w-]+)/.exec(className || "");

                const code = String(children).replace(/\n$/, "");

                if (match) {
                  return <CodeBlock language={match[1]} code={code} />;
                }

                return (
                  <code className={styles.inlineCode} {...props}>
                    {children}
                  </code>
                );
              },

              pre({ children }) {
                return <>{children}</>;
              },
            }}
          >
            {content}
          </ReactMarkdown>
        </div>
      </div>
    </article>
  );
}

export default MessageBubble;
