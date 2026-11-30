import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import HighlightButton from "../../../../components/button/highlight/HighlightButton.jsx";
import { chat } from "../../../../services/api/routes/chat.js";
import { getAccessToken } from "../../../../services/authService.js";
import { createConversation } from "../../../../services/conversationService.js";
import { getOrderedMessages } from "../../../../services/messageService.js";

import { SendHorizontal } from "lucide-react";

import styles from "./Chat.module.css";

const PAGE_SIZE = 50;

function setLastChat(conversationId) {
  localStorage.setItem("lastChat", conversationId);
  window.dispatchEvent(new Event("nova:last-chat-changed"));
}

function Chat() {
  const { conversation_id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();

  const submitting = useRef(false);
  const requestId = useRef(0);
  const messagesEndRef = useRef(null);
  const mounted = useRef(true);

  const [messages, setMessages] = useState(
    location.state?.initialMessages ?? [],
  );
  const [activeConversationId, setActiveConversationId] = useState(
    conversation_id ?? null,
  );
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(Boolean(conversation_id));
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const loadMessages = useCallback(async () => {
    const currentRequest = ++requestId.current;

    setLoading(true);
    setError("");

    try {
      const token = getAccessToken();

      if (!token) {
        throw new Error("Authentication is required.");
      }

      const allMessages = [];
      let page = 1;

      while (true) {
        const response = await getOrderedMessages(token, conversation_id, page);

        if (currentRequest !== requestId.current) return;

        allMessages.push(...response);

        if (response.length < PAGE_SIZE) break;

        page++;
      }

      if (currentRequest !== requestId.current) return;

      const initialMessages = location.state?.initialMessages ?? [];

      setMessages(allMessages.length > 0 ? allMessages : initialMessages);

      setActiveConversationId(conversation_id);
      setLastChat(conversation_id);
    } catch (err) {
      if (currentRequest === requestId.current) {
        setError(err.message || "Failed to load conversation.");
      }
    } finally {
      if (currentRequest === requestId.current) {
        setLoading(false);
      }
    }
  }, [conversation_id, location.state]);

  useEffect(() => {
    mounted.current = true;

    return () => {
      mounted.current = false;
    };
  }, []);

  useEffect(() => {
    if (!conversation_id) {
      requestId.current++;

      queueMicrotask(() => {
        if (!mounted.current) return;

        setMessages([]);
        setActiveConversationId(null);
        setLoading(false);
        setError("");
      });

      return;
    }

    const initialMessages = location.state?.initialMessages;

    if (Array.isArray(initialMessages) && initialMessages.length > 0) {
      requestId.current++;
      queueMicrotask(() => {
        if (!mounted.current) return;

        setMessages(initialMessages);
        setActiveConversationId(conversation_id);
        setLoading(false);
        setLastChat(conversation_id);
      });

      return;
    }

    queueMicrotask(() => {
      if (mounted.current) {
        loadMessages();
      }
    });
  }, [conversation_id, location.key, location.state, loadMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, loading]);

  async function handleSubmit(event) {
    event.preventDefault();

    const content = message.trim();

    if (!content || submitting.current || loading) return;

    submitting.current = true;
    setSending(true);
    setError("");

    try {
      const token = getAccessToken();

      if (!token) {
        throw new Error("Authentication is required.");
      }

      let targetConversationId = activeConversationId;

      if (!targetConversationId) {
        const createdConversation = await createConversation(token);

        targetConversationId = createdConversation?.conversation_id;

        if (!targetConversationId) {
          throw new Error(
            "Conversation creation failed: conversation ID was not returned.",
          );
        }

        if (!mounted.current) return;

        setActiveConversationId(targetConversationId);
        setLastChat(targetConversationId);
      }

      const userMessage = {
        role: "user",
        content,
      };

      setMessages((previous) => [...previous, userMessage]);
      setMessage("");

      const response = await chat({
        conversation_id: targetConversationId,
        content,
      });

      if (!mounted.current) return;

      const assistantMessage = {
        role: "assistant",
        content: response?.content ?? "",
      };

      setMessages((previous) => [...previous, assistantMessage]);

      setLastChat(targetConversationId);

      if (targetConversationId !== conversation_id) {
        navigate(`/chat/${encodeURIComponent(targetConversationId)}`, {
          replace: true,
          state: {
            initialMessages: [...messages, userMessage, assistantMessage],
          },
        });
      }
    } catch (err) {
      if (mounted.current) {
        setError(err.message || "Failed to send message.");
      }
    } finally {
      if (mounted.current) {
        submitting.current = false;
        setSending(false);
      }
    }
  }

  const isEmpty = messages.length === 0;

  return (
    <section className={styles.chatSection}>
      <main
        className={`${styles.messages} ${
          isEmpty && !loading ? styles.messagesEmpty : ""
        }`}
      >
        {loading && isEmpty ? (
          <div className={styles.status}>Loading conversation...</div>
        ) : isEmpty ? (
          <div className={styles.welcome}>
            <h1 className={styles.welcomeTitle}>What can I help you with?</h1>

            <p className={styles.welcomeDescription}>
              Start a conversation with NOVA. Ask a question, explore an idea,
              or get something done.
            </p>
          </div>
        ) : (
          messages.map((item, index) => {
            const isUser = item.role === "user";

            return (
              <article
                key={item._id || item.id || index}
                className={`${styles.messageRow} ${
                  isUser ? styles.userRow : styles.assistantRow
                }`}
              >
                <div
                  className={`${styles.messageBubble} ${
                    isUser ? styles.userBubble : styles.assistantBubble
                  }`}
                >
                  <span className={styles.messageSender}>
                    {isUser ? "You" : "NOVA"}
                  </span>

                  <p className={styles.messageContent}>{item.content}</p>
                </div>
              </article>
            );
          })
        )}

        {sending && (
          <div className={`${styles.messageRow} ${styles.assistantRow}`}>
            <div className={styles.typing}>NOVA is thinking...</div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </main>

      <div className={styles.composerArea}>
        {error && (
          <p className={styles.error} role="alert">
            {error}
          </p>
        )}

        <form className={styles.composer} onSubmit={handleSubmit}>
          <input
            type="text"
            className={styles.messageInput}
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            placeholder="Message NOVA"
            disabled={sending || loading}
          />

          <HighlightButton
            className={styles.sendBtn}
            disabled={sending || loading || !message.trim()}
          >
            <SendHorizontal size={19} />
          </HighlightButton>
        </form>

        <p className={styles.composerHint}>
          NOVA can make mistakes. Verify important information.
        </p>
      </div>
    </section>
  );
}

export default Chat;
