import { useParams } from "react-router-dom";
import styles from "./Chat.module.css";

function Chat() {
  const { conversation_id } = useParams();

  return (
    <section className={styles.chatSection}>
      <div className={styles.conversationInfo}>
        <span className={styles.label}>NOVA · CHAT</span>
        <h1 className={styles.title}>Conversation</h1>
        <p className={styles.conversationId}>{conversation_id}</p>
      </div>
    </section>
  );
}

export default Chat;
