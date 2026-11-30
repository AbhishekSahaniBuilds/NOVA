import styles from "./MessageBubble.module.css";

function MessageBubble({ message }) {
  const isUser = message.role === "user";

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

        <p className={styles.messageContent}>{message.content}</p>
      </div>
    </article>
  );
}

export default MessageBubble;
