import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { chat } from "../../../../services/api/routes/chat.js";
import { getAccessToken } from "../../../../services/authService.js";
import { createConversation } from "../../../../services/conversationService.js";

import styles from "./EmptyChat.module.css";

const possibleWelcomeTexts = [
  "Good to see you. What's on your mind?",
  "Hey. Ready to build, brainstorm, or just talk?",
  "One Intelligence. Infinite Control.",
  "Systems online. Where should we start?",
  "No script today—just tell me what you're thinking.",
  "Always up for a good problem or random thought.",
  "Curious to see what we tackle next.",
  "Let's turn a good idea into something real.",
  "Everything's connected. What's the first move?",
  "An idea? A question? I'm listening.",
  "Brain engaged. What's the challenge?",
  "Go ahead. Surprise me!",

  // Easter Eggs
  "Also try Quick Switch, my little brother!",
];

function EmptyChat() {
  const navigate = useNavigate();
  const submitting = useRef(false);

  const [welcomeText] = useState(
    () =>
      possibleWelcomeTexts[
        Math.floor(Math.random() * possibleWelcomeTexts.length)
      ],
  );

  const [message, setMessage] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    const content = message.trim();

    if (!content || submitting.current) return;

    submitting.current = true;
    setSending(true);
    setError("");

    try {
      let id = conversationId;

      if (!id) {
        const token = getAccessToken();

        if (!token) {
          throw new Error("Authentication is required.");
        }

        const result = await createConversation(token);
        id = result?.conversation_id;

        if (!result?.success || !id) {
          throw new Error("Failed to create conversation.");
        }

        setConversationId(id);
      }

      const response = await chat({
        conversation_id: id,
        content,
      });

      navigate(`/chat/${id}`, {
        replace: true,
        state: {
          initialMessages: [
            { role: "user", content },
            { role: "assistant", content: response?.content ?? "" },
          ],
        },
      });
    } catch (err) {
      setError(err.message || "Failed to send message.");
    } finally {
      submitting.current = false;
      setSending(false);
    }
  }

  return (
    <section className={styles.chatSection}>
      <div className={styles.welcome}>
        <span className={styles.eyebrow}>NOVA · CHAT</span>
        <h1 className={styles.title}>{welcomeText}</h1>
        <p className={styles.description}>Your digital workspace.</p>
      </div>

      <form className={styles.composer} onSubmit={handleSubmit}>
        <input
          type="text"
          className={styles.messageInput}
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Message NOVA"
          disabled={sending}
        />
      </form>

      {error && <p role="alert">{error}</p>}
    </section>
  );
}

export default EmptyChat;
