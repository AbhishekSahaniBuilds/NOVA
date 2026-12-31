import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import HighlightButton from "../../../../components/button/highlight/HighlightButton.jsx";
import { useUserSettings } from "../../../../contexts/useUserSettings.js";
import {
  chatStream,
  renameMessage,
} from "../../../../services/api/routes/chat.js";
import {
  getAccessToken,
  refreshSession,
} from "../../../../services/authService.js";
import { createConversation } from "../../../../services/conversationService.js";
import { getOrderedMessages } from "../../../../services/messageService.js";

import { SendHorizontal } from "lucide-react";

import styles from "./Chat.module.css";
import MessageBubble from "./MessageBubble.jsx";

const PAGE_SIZE = 50;

function setLastChat(conversationId) {
  if (!conversationId) return;

  localStorage.setItem("lastChat", conversationId);
  window.dispatchEvent(new Event("nova:last-chat-changed"));
}

async function getValidAccessToken() {
  let token = getAccessToken();

  if (!token) {
    await refreshSession();
    token = getAccessToken();
  }

  if (!token) {
    throw new Error("Your session has expired. Please sign in again.");
  }

  return token;
}

function ChatContent({ conversationId: conversation_id }) {
  const location = useLocation();
  const navigate = useNavigate();

  const submitting = useRef(false);
  const editSubmitting = useRef(false);
  const requestId = useRef(0);
  const messageSequence = useRef(0);
  const messagesEndRef = useRef(null);
  const mounted = useRef(true);
  const currentConversationIdRef = useRef(conversation_id);
  const activeStreamController = useRef(null);
  const textareaRef = useRef(null);

  const [messages, setMessages] = useState(() => {
    const initialMessages = location.state?.initialMessages;
    return Array.isArray(initialMessages) ? initialMessages : [];
  });

  const [activeConversationId, setActiveConversationId] = useState(
    conversation_id ?? null,
  );

  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(() => {
    const initialMessages = location.state?.initialMessages;
    return (
      Boolean(conversation_id) &&
      (!Array.isArray(initialMessages) || initialMessages.length === 0)
    );
  });
  const [sending, setSending] = useState(false);
  const [receiving, setReceiving] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [error, setError] = useState("");

  const { settings, loading: settingsLoading } = useUserSettings();

  const saveHistory = settings?.chat?.save_history === true;
  const settingsReady = !settingsLoading;

  const loadMessages = useCallback(async () => {
    if (!conversation_id) return;

    const currentRequest = ++requestId.current;

    setLoading(true);
    setError("");

    try {
      const token = await getValidAccessToken();

      const allMessages = [];
      let page = 1;

      while (true) {
        const response = await getOrderedMessages(token, conversation_id, page);

        if (!mounted.current || currentRequest !== requestId.current) {
          return;
        }

        allMessages.push(...response);

        if (response.length < PAGE_SIZE) {
          break;
        }

        page++;
      }

      if (!mounted.current || currentRequest !== requestId.current) {
        return;
      }

      const initialMessages = location.state?.initialMessages ?? [];

      setMessages(allMessages.length > 0 ? allMessages : initialMessages);

      setActiveConversationId(conversation_id);
      setLastChat(conversation_id);
    } catch (err) {
      if (mounted.current && currentRequest === requestId.current) {
        setError(err.message || "Failed to load conversation.");
      }
    } finally {
      if (mounted.current && currentRequest === requestId.current) {
        setLoading(false);
      }
    }
  }, [conversation_id, location.state]);

  useEffect(() => {
    mounted.current = true;
    const requestIdRef = requestId;

    return () => {
      mounted.current = false;
      requestIdRef.current++;
      activeStreamController.current?.abort();
      activeStreamController.current = null;
    };
  }, []);

  useEffect(() => {
    if (!conversation_id) {
      return;
    }

    const initialMessages = location.state?.initialMessages;

    if (Array.isArray(initialMessages) && initialMessages.length > 0) {
      requestId.current++;
      setLastChat(conversation_id);

      return;
    }

    const loadTimer = window.setTimeout(loadMessages, 0);

    return () => window.clearTimeout(loadTimer);
  }, [conversation_id, location.key, location.state, loadMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, loading, receiving]);

  useEffect(() => {
    const element = textareaRef.current;

    if (!element) return;

    element.style.height = "auto";
    element.style.height = `${element.scrollHeight}px`;
  }, [message]);

  async function handleEditMessage(messageId, content) {
    if (
      editSubmitting.current ||
      !activeConversationId ||
      !messageId ||
      !content.trim()
    ) {
      return false;
    }

    editSubmitting.current = true;
    setRegenerating(true);
    setError("");

    try {
      const token = await getValidAccessToken();
      const response = await renameMessage({
        token,
        conversation_id: activeConversationId,
        message_id: messageId,
        content,
      });

      if (
        !mounted.current ||
        !response?.success ||
        !Array.isArray(response.messages)
      ) {
        throw new Error("The edited conversation could not be loaded.");
      }

      setMessages(response.messages);
      setLastChat(activeConversationId);
      return true;
    } catch (err) {
      if (mounted.current) {
        setError(err.message || "Failed to edit message.");
      }
      return false;
    } finally {
      editSubmitting.current = false;
      if (mounted.current) {
        setRegenerating(false);
      }
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const content = message.trim();
    const submittedConversationId = currentConversationIdRef.current;

    if (
      !content ||
      submitting.current ||
      editSubmitting.current ||
      loading ||
      regenerating ||
      !settingsReady
    ) {
      return;
    }

    submitting.current = true;
    setSending(true);
    setReceiving(false);
    setError("");

    const messageId = ++messageSequence.current;

    const pendingClientId = `pending-${messageId}-${Date.now()}`;
    const assistantClientId = `assistant-${messageId}-${Date.now()}`;

    let streamStarted = false;
    let generatedContent = "";
    let assistantCreated = false;

    const controller = new AbortController();
    activeStreamController.current = controller;

    try {
      const token = await getValidAccessToken();

      if (
        !mounted.current ||
        controller.signal.aborted ||
        currentConversationIdRef.current !== submittedConversationId
      ) {
        return;
      }

      let targetConversationId = activeConversationId;

      if (!targetConversationId && saveHistory) {
        const createdConversation = await createConversation(token, content);

        targetConversationId = createdConversation?.conversation_id;

        if (!targetConversationId) {
          throw new Error(
            "Conversation creation failed: conversation ID was not returned.",
          );
        }

        if (
          !mounted.current ||
          controller.signal.aborted ||
          currentConversationIdRef.current !== submittedConversationId
        ) {
          return;
        }

        setActiveConversationId(targetConversationId);
        setLastChat(targetConversationId);
      }

      const userMessage = {
        _client_id: pendingClientId,
        role: "user",
        content,
      };

      setMessages((previous) => [...previous, userMessage]);
      setMessage("");

      const response = await chatStream({
        token,
        conversation_id: targetConversationId,
        content,
        signal: controller.signal,

        onStart: () => {
          streamStarted = true;
        },

        onToken: (tokenChunk) => {
          if (
            !mounted.current ||
            controller.signal.aborted ||
            currentConversationIdRef.current !== submittedConversationId
          ) {
            return;
          }

          generatedContent += tokenChunk;
          assistantCreated = true;

          setReceiving(true);

          setMessages((previous) => {
            const existingMessage = previous.some(
              (item) => item._client_id === assistantClientId,
            );

            if (existingMessage) {
              return previous.map((item) =>
                item._client_id === assistantClientId
                  ? {
                      ...item,
                      content: item.content + tokenChunk,
                      streaming: true,
                    }
                  : item,
              );
            }

            return [
              ...previous,
              {
                _client_id: assistantClientId,
                role: "assistant",
                content: tokenChunk,
                streaming: true,
              },
            ];
          });
        },
      });

      if (
        !mounted.current ||
        controller.signal.aborted ||
        currentConversationIdRef.current !== submittedConversationId
      ) {
        return;
      }

      const finalContent = generatedContent || response?.content || "";

      const assistantMessage = {
        _client_id: assistantClientId,
        role: "assistant",
        content: finalContent,
        streaming: false,
      };

      if (!assistantCreated) {
        setMessages((previous) => [...previous, assistantMessage]);
      } else {
        setMessages((previous) =>
          previous.map((item) =>
            item._client_id === assistantClientId ? assistantMessage : item,
          ),
        );
      }

      if (targetConversationId) {
        setLastChat(targetConversationId);
      }

      if (targetConversationId && targetConversationId !== conversation_id) {
        navigate(`/chat/${encodeURIComponent(targetConversationId)}`, {
          replace: true,
          state: {
            initialMessages: [...messages, userMessage, assistantMessage],
          },
        });
      }
    } catch (err) {
      if (
        mounted.current &&
        !controller.signal.aborted &&
        currentConversationIdRef.current === submittedConversationId
      ) {
        if (!streamStarted) {
          setMessages((previous) =>
            previous.filter((item) => item._client_id !== pendingClientId),
          );

          setMessage(content);
        } else if (assistantCreated) {
          setMessages((previous) =>
            previous.map((item) =>
              item._client_id === assistantClientId
                ? {
                    ...item,
                    streaming: false,
                  }
                : item,
            ),
          );
        }

        setError(err.message || "Failed to send message.");
      }
    } finally {
      if (activeStreamController.current === controller) {
        activeStreamController.current = null;

        if (mounted.current) {
          submitting.current = false;
          setSending(false);
          setReceiving(false);
        }
      }
    }
  }

  function handleKeyDown(event) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      handleSubmit(event);
    }
  }

  const isEmpty = messages.length === 0;

  return (
    <section className={styles.page}>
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
          messages.map((item, index) => (
            <MessageBubble
              key={item._id || item.id || item._client_id || index}
              message={item}
              conversationId={activeConversationId}
              regenerating={regenerating}
              onEdit={handleEditMessage}
            />
          ))
        )}

        {(sending || regenerating) && !receiving && (
          <div className={`${styles.messageRow} ${styles.assistantRow}`}>
            <div className={styles.typing}>
              {regenerating ? "NOVA is regenerating..." : "NOVA is thinking..."}
            </div>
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
          <textarea
            ref={textareaRef}
            rows={1}
            className={styles.messageInput}
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Message NOVA"
            disabled={
              sending ||
              regenerating ||
              loading ||
              !settingsReady
            }
          />

          <HighlightButton
            className={styles.sendBtn}
            disabled={
              sending ||
              regenerating ||
              loading ||
              !settingsReady ||
              !message.trim()
            }
            aria-label="Send message"
            type="submit"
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

export default function Chat() {
  const { conversation_id } = useParams();

  return (
    <ChatContent
      key={conversation_id ?? "new"}
      conversationId={conversation_id}
    />
  );
}
