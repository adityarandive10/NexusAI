
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";

import {
  ApiError,
  getDevelopmentConfig,
} from "@/lib/api";

import {
  getDevConfig,
  saveDevConfig,
} from "@/lib/dev-config";

import {
  createConversation,
  getConversationMessages,
  listConversations,
  sendConversationMessage,
  type Conversation,
  type Message,
  type SendMessageResponse,
} from "@/lib/conversations";

export default function ChatPage() {
  const [devConfig, setDevConfig] = useState({
    workspaceId: "",
    accessToken: "",
  });

  const workspaceId = devConfig.workspaceId;
  const accessToken = devConfig.accessToken;
  const connected = Boolean(workspaceId && accessToken);

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversation, setActiveConversation] =
    useState<Conversation | null>(null);

  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");

  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);

  const [error, setError] = useState("");
  const [connectionError, setConnectionError] = useState("");
  const [connectionLoading, setConnectionLoading] = useState(false);

  const [lastResponse, setLastResponse] =
    useState<SendMessageResponse | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const requestIdRef = useRef(0);

  // Load saved development configuration after hydration.
  useEffect(() => {
    const loadConfig = () => {
      setDevConfig(getDevConfig());
    };

    queueMicrotask(loadConfig);
  }, []);

  // Connect to the backend development workspace.
  const handleConnectWorkspace = async () => {
    setConnectionLoading(true);
    setConnectionError("");

    try {
      const config = await getDevelopmentConfig();

      saveDevConfig({
        workspaceId: config.workspace_uuid,
        accessToken: config.access_token,
      });

      window.location.reload();
    } catch (err) {
      setConnectionError(
        err instanceof ApiError
          ? err.message
          : "Unable to connect to the development workspace.",
      );
    } finally {
      setConnectionLoading(false);
    }
  };

  // Load existing conversations.
  useEffect(() => {
    if (!connected) return;

    let cancelled = false;

    const fetchConversations = async () => {
      try {
        const response = await listConversations(
          workspaceId,
          accessToken,
        );

        if (!cancelled) {
          setConversations(response.items);
          setError("");
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Unable to load conversations.",
          );
        }
      }
    };

    void fetchConversations();

    return () => {
      cancelled = true;
    };
  }, [connected, workspaceId, accessToken]);

  // Refresh conversation history after sending a message.
  const refreshConversations = useCallback(async () => {
    if (!connected) return;

    const response = await listConversations(
      workspaceId,
      accessToken,
    );

    setConversations(response.items);
  }, [connected, workspaceId, accessToken]);

  // Load messages for a selected conversation.
  const loadMessages = async (conversation: Conversation) => {
    const requestId = ++requestIdRef.current;

    setActiveConversation(conversation);
    setMessages([]);
    setLastResponse(null);
    setLoading(true);
    setError("");

    try {
      const response = await getConversationMessages(
        workspaceId,
        conversation.id,
        accessToken,
      );

      if (requestId === requestIdRef.current) {
        setMessages(response.items);
      }
    } catch (err) {
      if (requestId === requestIdRef.current) {
        setError(
          err instanceof ApiError
            ? err.message
            : "Unable to load messages.",
        );
      }
    } finally {
      if (requestId === requestIdRef.current) {
        setLoading(false);
      }
    }
  };

  // Create a new conversation.
  const handleNewConversation = async () => {
    if (!connected || loading || sending) return;

    setError("");
    setLoading(true);

    try {
      const conversation = await createConversation(
        workspaceId,
        accessToken,
      );

      setConversations((previous) => [
        conversation,
        ...previous.filter((item) => item.id !== conversation.id),
      ]);

      setActiveConversation(conversation);
      setMessages([]);
      setLastResponse(null);
      setInput("");
      requestIdRef.current += 1;
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to create conversation.",
      );
    } finally {
      setLoading(false);
    }
  };

  // Send a message to NexusAI.
  const handleSendMessage = async () => {
    const content = input.trim();
    const conversation = activeConversation;

    if (
      !content ||
      !conversation ||
      sending ||
      loading ||
      !connected
    ) {
      return;
    }

    const requestId = requestIdRef.current;

    setSending(true);
    setInput("");
    setError("");
    setLastResponse(null);

    try {
      const response = await sendConversationMessage(
        workspaceId,
        conversation.id,
        accessToken,
        content,
      );

      if (
        requestId !== requestIdRef.current ||
        activeConversation?.id !== conversation.id
      ) {
        return;
      }

      setMessages((previous) => [
        ...previous,
        response.user_message,
        response.assistant_message,
      ]);

      setLastResponse(response);

      try {
        await refreshConversations();
      } catch {
        // The successful chat response should remain visible
        // even if refreshing the sidebar fails.
      }
    } catch (err) {
      if (requestId === requestIdRef.current) {
        setInput(content);
        setError(
          err instanceof ApiError
            ? err.message
            : "Unable to send your message.",
        );
      }
    } finally {
      setSending(false);
    }
  };

  // Scroll to the latest message.
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, sending]);

  // Development workspace connection screen.
  if (!connected) {
    return (
      <main className="chat-connection">
        <div className="chat-connection-card">
          <div className="chat-brand-mark">N</div>

          <h1>Connect your workspace</h1>

          <p>
            Connect NexusAI to your local development workspace
            to start asking questions about your documents.
          </p>

          <button
            className="chat-primary-button"
            onClick={handleConnectWorkspace}
            disabled={connectionLoading}
          >
            {connectionLoading
              ? "Connecting..."
              : "Connect Development Workspace"}
          </button>

          {connectionError && (
            <div className="chat-error">
              {connectionError}
            </div>
          )}

          <Link href="/" className="chat-back-link">
            Back to dashboard
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="chat-app">
      <aside className="chat-sidebar">
        <div className="chat-sidebar-header">
          <Link href="/" className="chat-brand">
            <span className="chat-brand-mark">N</span>
            <span>
              Nexus<span className="chat-brand-accent">AI</span>
            </span>
          </Link>

          <button
            className="chat-new-button"
            onClick={handleNewConversation}
            disabled={loading || sending}
          >
            + New conversation
          </button>
        </div>

        <div className="chat-history-heading">
          YOUR CONVERSATIONS
        </div>

        <div className="chat-history-list">
          {conversations.length === 0 ? (
            <p className="chat-muted">
              No conversations yet.
            </p>
          ) : (
            conversations.map((conversation) => (
              <button
                key={conversation.id}
                className={`chat-history-item ${
                  activeConversation?.id === conversation.id
                    ? "chat-history-active"
                    : ""
                }`}
                onClick={() => void loadMessages(conversation)}
                disabled={loading || sending}
              >
                <span className="chat-history-icon">◌</span>
                <span className="chat-history-title">
                  {conversation.title}
                </span>
              </button>
            ))
          )}
        </div>

        <div className="chat-sidebar-footer">
          <Link href="/" className="chat-back-link">
            ← Back to dashboard
          </Link>
        </div>
      </aside>

      <section className="chat-main">
        <header className="chat-topbar">
          <div>
            <span className="chat-topbar-label">
              AI ASSISTANT
            </span>

            <h1>
              {activeConversation?.title ?? "New conversation"}
            </h1>
          </div>

          <span className="chat-status">
            <span />
            Workspace connected
          </span>
        </header>

        <div className="chat-messages">
          {!activeConversation && (
            <div className="chat-welcome">
              <div className="chat-welcome-icon">✦</div>

              <h2>Your knowledge, at your fingertips.</h2>

              <p>
                Ask questions about your workspace documents
                and get evidence-backed answers from NexusAI.
              </p>

              <button
                className="chat-primary-button"
                onClick={handleNewConversation}
                disabled={loading}
              >
                Start a conversation
              </button>
            </div>
          )}

          {loading && (
            <div className="chat-loading">
              Loading conversation...
            </div>
          )}

          {activeConversation &&
            !loading &&
            messages.length === 0 && (
              <div className="chat-empty">
                <h2>Start asking questions</h2>

                <p>
                  Ask NexusAI something about the documents
                  in your workspace.
                </p>
              </div>
            )}

          {messages.map((message) => (
            <article
              key={message.id}
              className={`chat-message chat-message-${message.role}`}
            >
              <div className="chat-message-avatar">
                {message.role === "user" ? "You" : "N"}
              </div>

              <div className="chat-message-content">
                <div className="chat-message-author">
                  {message.role === "user" ? "You" : "NexusAI"}
                </div>

                <div className="chat-message-text">
                  {message.content}
                </div>
              </div>
            </article>
          ))}

          {sending && (
            <div className="chat-thinking">
              <span />
              <span />
              <span />
              NexusAI is thinking...
            </div>
          )}

          {lastResponse && (
            <section className="chat-citations">
              <div className="chat-citations-heading">
                Sources and retrieval
              </div>

              <p>
                {lastResponse.retrieval_count} sources retrieved ·{" "}
                {lastResponse.history_messages_used} history messages used
              </p>

              <p>
                Citation validation:{" "}
                {lastResponse.citations.citations_valid
                  ? "Valid"
                  : "Needs review"}
              </p>

              {lastResponse.citations.cited_sources.map((source) => (
                <div
                  className="chat-citation-item"
                  key={source.citation_id}
                >
                  <strong>{source.citation_id}</strong>

                  <span>{source.document_name}</span>

                  <small>
                    Similarity: {source.similarity_score.toFixed(3)}
                  </small>
                </div>
              ))}

              {lastResponse.citations.cited_sources.length === 0 && (
                <p>No document sources were cited in this response.</p>
              )}
            </section>
          )}

          {error && (
            <div className="chat-error" role="alert">
              {error}
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        <footer className="chat-composer-area">
          <div className="chat-composer">
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();
                  void handleSendMessage();
                }
              }}
              placeholder="Ask NexusAI anything about your documents..."
              rows={2}
              maxLength={8000}
              disabled={!activeConversation || sending || loading}
            />

            <button
              className="chat-send-button"
              onClick={() => void handleSendMessage()}
              disabled={
                !input.trim() ||
                !activeConversation ||
                sending ||
                loading
              }
              aria-label="Send message"
            >
              ↑
            </button>
          </div>

          <p className="chat-composer-hint">
            Enter to send · Shift + Enter for a new line
          </p>
        </footer>
      </section>
    </main>
  );
}
