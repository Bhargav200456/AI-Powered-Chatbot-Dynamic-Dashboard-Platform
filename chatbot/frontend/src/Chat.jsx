
import { useState, useRef, useEffect } from "react";
import axios from "axios";
import { Send, Bot, User, Sparkles, Plus, LayoutDashboard, Images } from "lucide-react";
import HoldButton from "./HoldButton.jsx";
import "./App.css";

const API_URL = "http://localhost:8000/chat";
const ID_KEY = "conversationId";
const GREETING = {
  role: "assistant",
  content: "Hello! I'm your AI assistant. How can I help you today?",
};

function getConversationId() {
  let id = localStorage.getItem(ID_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(ID_KEY, id);
  }
  return id;
}

function Chat({ onShowDashboard }) {
  const [messages, setMessages] = useState([GREETING]);
  const [conversationId, setConversationId] = useState(getConversationId);
  const [chats, setChats] = useState([]);
  const [pending, setPending] = useState({}); // chat id -> question being answered
  const [input, setInput] = useState("");
  const messagesEndRef = useRef(null);
  // Refs let a late reply see which chat is open now, and which were deleted.
  const activeId = useRef(conversationId);
  const deleted = useRef(new Set());
  const loading = conversationId in pending;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, pending]);

  const loadChats = () =>
    axios
      .get(`${API_URL}s`)
      .then((response) => setChats(response.data.conversations))
      .catch(() => {});

  useEffect(() => {
    loadChats();
  }, []);

  // Show the saved messages of whichever chat is open.
  useEffect(() => {
    let stale = false;
    axios
      .get(`${API_URL}/${conversationId}`)
      .then((response) => {
        if (!stale) setMessages([GREETING, ...response.data.messages]);
      })
      .catch(() => {});
    return () => {
      stale = true;
    };
  }, [conversationId]);

  const openChat = (id) => {
    if (id === activeId.current) return;
    activeId.current = id;
    localStorage.setItem(ID_KEY, id);
    setConversationId(id);
    setMessages([GREETING]);
    setInput("");
  };

  const newChat = () => openChat(crypto.randomUUID());

  const deleteChat = async (id) => {
    try {
      await axios.delete(`${API_URL}/${id}`);
    } catch (error) {
      console.error("Delete failed:", error);
      window.alert("The chat could not be deleted. Is the chatbot backend running?");
      return;
    }
    deleted.current.add(id);
    if (id === activeId.current) newChat();
    loadChats();
  };

  const sendMessage = async () => {
    const message = input.trim();

    if (!message || loading) return;

    const sentFrom = conversationId;
    const question = { role: "user", content: message };
    setInput("");
    setPending((previous) => ({ ...previous, [sentFrom]: message }));

    const show = (reply) => {
      if (activeId.current === sentFrom) {
        setMessages((previous) => [...previous, question, reply]);
      }
    };

    try {
      const response = await axios.post(API_URL, {
        message,
        conversation_id: sentFrom,
      });

      if (deleted.current.has(sentFrom)) {
        // Deleted while waiting: remove the reply that was saved afterwards.
        await axios.delete(`${API_URL}/${sentFrom}`);
      } else {
        const { ai_response, widgets } = response.data;
        show({ role: "assistant", content: ai_response, widgets });

        // A visual request takes the user straight to the dashboard.
        if (widgets?.length && activeId.current === sentFrom) {
          onShowDashboard({ title: message, widgets });
        }
      }
    } catch (error) {
      console.error("Chat API error:", error);
      show({
        role: "assistant",
        content:
          error.response?.data?.detail ||
          "Unable to connect to the AI server. Please check whether the chatbot backend is running.",
      });
    } finally {
      setPending(({ [sentFrom]: done, ...rest }) => rest);
      loadChats();
    }
  };

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={22} />
          </div>
          <h2>AI Workspace</h2>
        </div>

        <button className="new-chat-button" onClick={newChat}>
          <Plus size={18} />
          <span>New Chat</span>
        </button>

        <button className="nav-button" onClick={() => onShowDashboard()}>
          <LayoutDashboard size={18} />
          <span>Dashboard</span>
        </button>

        <a className="nav-button" href="#/memory">
          <Images size={18} />
          <span>Memory</span>
        </a>

        <nav className="chat-list" aria-label="Saved chats">
          {chats.length > 0 && <p>Click to open, hold to delete</p>}
          {chats.map((chat) => (
            <HoldButton
              key={chat.id}
              className={`chat-item ${chat.id === conversationId ? "active" : ""}`}
              title={chat.title}
              onClick={() => openChat(chat.id)}
              onHold={() => deleteChat(chat.id)}
            >
              {chat.title}
            </HoldButton>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="status-indicator">
            <span className="status-dot"></span>
            AI Assistant
          </div>
          <p>Powered by a local model</p>
        </div>
      </aside>

      <main className="chat-container">
        <header className="chat-header">
          <div>
            <h2>AI Chatbot</h2>
            <p>Your intelligent AI assistant</p>
          </div>

        </header>

        <section className="messages-area">
          {messages.map((message, index) => (
            <div
              className={`message-row ${message.role}`}
              key={index}
            >
              <div className="avatar">
                {message.role === "assistant" ? (
                  <Bot size={20} />
                ) : (
                  <User size={20} />
                )}
              </div>

              <div className="message-content">
                <span className="message-name">
                  {message.role === "assistant" ? "AI Assistant" : "You"}
                </span>
                <div className="message-bubble">
                  {message.content}
                </div>
                {message.widgets?.length > 0 && (
                  <button
                    className="open-dashboard"
                    onClick={() =>
                      onShowDashboard({
                        title: messages[index - 1]?.content || "Dashboard",
                        widgets: message.widgets,
                      })
                    }
                  >
                    <LayoutDashboard size={16} />
                    Open in dashboard
                  </button>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message-row user">
              <div className="avatar">
                <User size={20} />
              </div>
              <div className="message-content">
                <span className="message-name">You</span>
                <div className="message-bubble">{pending[conversationId]}</div>
              </div>
            </div>
          )}

          {loading && (
            <div className="message-row assistant">
              <div className="avatar">
                <Bot size={20} />
              </div>
              <div className="message-content">
                <span className="message-name">AI Assistant</span>
                <div className="message-bubble typing">
                  Thinking...
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </section>

        <footer className="input-section">
          <div className="input-wrapper">
            <input
              type="text"
              placeholder="Ask me anything..."
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") sendMessage();
              }}
              disabled={loading}
            />

            <button
              className="send-button"
              onClick={sendMessage}
              disabled={!input.trim() || loading}
              aria-label="Send message"
            >
              <Send size={19} />
            </button>
          </div>

          <p className="input-note">
            AI responses may occasionally be inaccurate.
          </p>
        </footer>
      </main>

    </div>
  );
}

export default Chat;
