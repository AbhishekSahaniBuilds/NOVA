import {
  Archive,
  EllipsisVertical,
  MessageSquare,
  Pencil,
  RotateCcw,
  Trash2,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { formatLocalDateTime } from "../../../../../../services/timeService.js";
import styles from "./Conversation.module.css";

export default function Conversation({
  conversation,
  archived,
  onOpen,
  onRename,
  onArchive,
  onRestore,
  onDelete,
}) {
  const menuRef = useRef(null);

  const [menuOpen, setMenuOpen] = useState(false);
  const [renaming, setRenaming] = useState(false);
  const [title, setTitle] = useState(conversation.title || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setTitle(conversation.title || "");
  }, [conversation.title]);

  useEffect(() => {
    function handleOutsideClick(event) {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setMenuOpen(false);
      }
    }

    document.addEventListener("pointerdown", handleOutsideClick);

    return () => {
      document.removeEventListener("pointerdown", handleOutsideClick);
    };
  }, []);

  async function runAction(action) {
    setBusy(true);
    setError("");
    setMenuOpen(false);

    try {
      await action();
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRename(event) {
    event.preventDefault();

    const nextTitle = title.trim();

    if (!nextTitle) {
      setError("Conversation title cannot be empty.");
      return;
    }

    if (nextTitle === (conversation.title || "")) {
      setRenaming(false);
      return;
    }

    await runAction(async () => {
      await onRename(nextTitle);
      setRenaming(false);
    });
  }

  function handleDelete() {
    setMenuOpen(false);

    if (!window.confirm("Permanently delete this conversation?")) {
      return;
    }

    runAction(onDelete);
  }

  const date = conversation.updated_at || conversation.created_at;
  const formattedDate = formatLocalDateTime(date);

  return (
    <article className={styles.card}>
      <div className={styles.icon}>
        <MessageSquare size={20} />
      </div>

      <div className={styles.content}>
        {renaming ? (
          <form className={styles.renameForm} onSubmit={handleRename}>
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              autoFocus
              disabled={busy}
              aria-label="Conversation title"
            />

            <button type="submit" disabled={busy}>
              Save
            </button>

            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setTitle(conversation.title || "");
                setRenaming(false);
                setError("");
              }}
            >
              Cancel
            </button>
          </form>
        ) : (
          <button
            type="button"
            className={styles.title}
            onClick={onOpen}
            disabled={busy}
          >
            {conversation.title || "New conversation"}
          </button>
        )}

        {formattedDate && <span className={styles.date}>{formattedDate}</span>}

        {error && (
          <span className={styles.error} role="alert">
            {error}
          </span>
        )}
      </div>

      <div className={styles.menuWrapper} ref={menuRef}>
        <button
          type="button"
          className={styles.menuButton}
          onClick={() => setMenuOpen((open) => !open)}
          disabled={busy}
          aria-label="Conversation actions"
          aria-expanded={menuOpen}
        >
          <EllipsisVertical size={20} />
        </button>

        {menuOpen && (
          <div className={styles.menu}>
            <button
              type="button"
              onClick={() => {
                setTitle(conversation.title || "");
                setRenaming(true);
                setMenuOpen(false);
                setError("");
              }}
            >
              <Pencil size={16} />
              Rename
            </button>

            {archived ? (
              <button type="button" onClick={() => runAction(onRestore)}>
                <RotateCcw size={16} />
                Restore
              </button>
            ) : (
              <button type="button" onClick={() => runAction(onArchive)}>
                <Archive size={16} />
                Archive
              </button>
            )}

            <button
              type="button"
              className={styles.deleteButton}
              onClick={handleDelete}
            >
              <Trash2 size={16} />
              Delete permanently
            </button>
          </div>
        )}
      </div>
    </article>
  );
}
