import { Archive, MessageSquare, Plus, Search } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import HighlightButton from "../../../../components/button/highlight/HighlightButton.jsx";
import {
  getAccessToken,
  refreshSession,
} from "../../../../services/authService.js";
import {
  archiveConversation,
  createConversation,
  deleteConversation,
  getAllConversations,
  renameConversation,
  restoreConversation,
} from "../../../../services/conversationService.js";
import Conversation from "./components/conversation/Conversation.jsx";
import styles from "./Conversations.module.css";

const PAGE_SIZE = 20;

function setLastChat(conversationId) {
  if (conversationId == null) {
    localStorage.removeItem("lastChat");
  } else {
    localStorage.setItem("lastChat", conversationId);
  }
  window.dispatchEvent(new Event("nova:last-chat-changed"));
}

function getId(conversation) {
  return conversation?.id ?? conversation?._id ?? conversation?.conversation_id;
}

function getItems(result) {
  if (Array.isArray(result)) return result;
  if (Array.isArray(result?.conversations)) return result.conversations;
  if (Array.isArray(result?.items)) return result.items;
  if (Array.isArray(result?.data)) return result.data;

  throw new Error("Unexpected conversations response from server.");
}

function validateSuccess(result, message) {
  if (!result?.success) {
    throw new Error(result?.detail || result?.message || message);
  }

  return result;
}

async function getToken() {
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

export default function Conversations() {
  const navigate = useNavigate();

  const [conversations, setConversations] = useState([]);
  const [activeTab, setActiveTab] = useState("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [skip, setSkip] = useState(0);
  const [hasMore, setHasMore] = useState(false);

  const loadConversations = useCallback(
    async (reset = false) => {
      if (reset) {
        setLoading(true);
        setError("");
      } else {
        setLoadingMore(true);
      }

      try {
        const token = await getToken();
        const offset = reset ? 0 : skip;

        const result = await getAllConversations(token, offset, PAGE_SIZE);
        const items = getItems(result);

        setConversations((previous) => {
          if (reset) return items;

          const existingIds = new Set(previous.map(getId));
          const newItems = items.filter(
            (item) => !existingIds.has(getId(item)),
          );

          return [...previous, ...newItems];
        });

        setSkip(offset + items.length);
        setHasMore(items.length === PAGE_SIZE);
      } catch (err) {
        setError(err.message || "Unable to load conversations.");
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [skip],
  );

  useEffect(() => {
    let active = true;

    async function loadInitial() {
      try {
        const token = await getToken();
        const result = await getAllConversations(token, 0, PAGE_SIZE);
        const items = getItems(result);

        if (active) {
          setConversations(items);
          setSkip(items.length);
          setHasMore(items.length === PAGE_SIZE);
          setError("");
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Unable to load conversations.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadInitial();

    return () => {
      active = false;
    };
  }, []);

  const visibleConversations = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return conversations.filter((conversation) => {
      const archived = Boolean(conversation.is_archived);

      const matchesTab = activeTab === "archived" ? archived : !archived;

      const matchesSearch =
        !normalizedSearch ||
        (conversation.title || "New conversation")
          .toLowerCase()
          .includes(normalizedSearch);

      return matchesTab && matchesSearch;
    });
  }, [conversations, activeTab, search]);

  async function handleCreate() {
    setCreating(true);
    setError("");

    try {
      const token = await getToken();

      const result = validateSuccess(
        await createConversation(token),
        "Unable to create conversation.",
      );

      if (!result.conversation_id) {
        throw new Error("The server did not return a conversation ID.");
      }
      setLastChat(result.conversation_id);
      navigate(`/chat/${encodeURIComponent(result.conversation_id)}`);
    } catch (err) {
      setError(err.message || "Unable to create conversation.");
    } finally {
      setCreating(false);
    }
  }

  function handleChange(id, updatedConversation) {
    setConversations((previous) =>
      previous.map((conversation) =>
        getId(conversation) === id
          ? { ...conversation, ...updatedConversation }
          : conversation,
      ),
    );
  }

  function handleRemove(id) {
    setConversations((previous) =>
      previous.filter((conversation) => getId(conversation) !== id),
    );
  }

  async function handleRename(id, title) {
    const token = await getToken();

    const result = validateSuccess(
      await renameConversation(token, id, title),
      "Unable to rename conversation.",
    );

    if (!result.conversation) {
      throw new Error("The server did not return the updated conversation.");
    }

    handleChange(id, result.conversation);
  }

  async function handleArchive(id) {
    const token = await getToken();

    validateSuccess(
      await archiveConversation(token, id),
      "Unable to archive conversation.",
    );

    handleChange(id, { is_archived: true });
  }

  async function handleRestore(id) {
    const token = await getToken();

    const result = validateSuccess(
      await restoreConversation(token, id),
      "Unable to restore conversation.",
    );

    handleChange(id, result.conversation || { is_archived: false });
  }

  async function handleDelete(id) {
    const token = await getToken();

    const result = validateSuccess(
      await deleteConversation(token, id),
      "Unable to delete conversation.",
    );

    if (result.deleted_conversation_id !== id) {
      throw new Error("The server returned an unexpected conversation ID.");
    }

    if (String(localStorage.getItem("lastChat")) === String(id)) {
      setLastChat(null);
    }

    handleRemove(id);
  }

  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <HighlightButton
          type="button"
          className={styles.createButton}
          onClick={handleCreate}
          disabled={creating}
        >
          <Plus size={18} />
          {creating ? "Creating..." : "New conversation"}
        </HighlightButton>
      </header>

      <section className={styles.toolbar}>
        <div className={styles.tabs}>
          <button
            type="button"
            className={activeTab === "all" ? styles.activeTab : ""}
            onClick={() => setActiveTab("all")}
          >
            <MessageSquare size={17} />
            All
          </button>

          <button
            type="button"
            className={activeTab === "archived" ? styles.activeTab : ""}
            onClick={() => setActiveTab("archived")}
          >
            <Archive size={17} />
            Archived
          </button>
        </div>

        <label className={styles.search}>
          <Search size={18} />
          <input
            type="search"
            placeholder="Search conversations..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
      </section>

      {error && (
        <div className={styles.error} role="alert">
          <span>{error}</span>
          <button type="button" onClick={() => loadConversations(true)}>
            Retry
          </button>
        </div>
      )}

      <section className={styles.list}>
        {loading ? (
          <div className={styles.status}>Loading conversations...</div>
        ) : visibleConversations.length === 0 ? (
          <div className={styles.empty}>
            <div className={styles.emptyIcon}>
              {activeTab === "archived" ? (
                <Archive size={25} />
              ) : (
                <MessageSquare size={25} />
              )}
            </div>

            <h2>
              {search
                ? "No matching conversations"
                : activeTab === "archived"
                  ? "No archived conversations"
                  : "No conversations yet"}
            </h2>

            <p>
              {search
                ? "Try searching with a different title."
                : activeTab === "archived"
                  ? "Conversations you archive will appear here."
                  : "Start a conversation with NOVA to see it here."}
            </p>
          </div>
        ) : (
          <>
            <div className={styles.conversationList}>
              {visibleConversations.map((conversation) => (
                <Conversation
                  key={getId(conversation)}
                  conversation={conversation}
                  archived={activeTab === "archived"}
                  onOpen={() => {
                    setLastChat(getId(conversation));
                    navigate(
                      `/chat/${encodeURIComponent(getId(conversation))}`,
                    );
                  }}
                  onRename={(title) => handleRename(getId(conversation), title)}
                  onArchive={() => handleArchive(getId(conversation))}
                  onRestore={() => handleRestore(getId(conversation))}
                  onDelete={() => handleDelete(getId(conversation))}
                />
              ))}
            </div>

            {hasMore && !search && (
              <button
                type="button"
                className={styles.loadMore}
                onClick={() => loadConversations(false)}
                disabled={loadingMore}
              >
                {loadingMore ? "Loading..." : "Load more"}
              </button>
            )}
          </>
        )}
      </section>
    </main>
  );
}
