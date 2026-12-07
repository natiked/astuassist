import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  async function sendMessage(e) {
    e.preventDefault();

    const text = question.trim();

    if (!text || loading) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
    ]);

    setQuestion("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: text,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to get a response."
        );
      }

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer,
          sources: data.sources,
        },
      ]);

    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            error.message ||
            "Something went wrong. Please try again.",
          sources: [],
        },
      ]);

    } finally {
      setLoading(false);
    }
  }

  return (
    <main className={darkMode ? "app dark" : "app light"}>
      <div className="container">

        <header className="header">
          <div className="brand">
            <span className="brand-mark">A.</span>
            <span>ASTU ASSIST</span>
          </div>

          <button
            className="theme-toggle"
            onClick={() => setDarkMode(!darkMode)}
            aria-label="Toggle theme"
          >
            {darkMode ? "LIGHT MODE ☼" : "DARK MODE ◐"}
          </button>
        </header>

        <section className="chat">
          {messages.length === 0 ? (
            <div className="welcome">
              <span className="eyebrow">
                ACADEMIC KNOWLEDGE BASE
              </span>

              <h1>Ask anything.</h1>

              <p>
                Your academic assistant, grounded in your
                university documents.
              </p>
            </div>
          ) : (
            <div className="messages">

              {messages.map((message, index) => (
                <article
                  className={`message ${message.role}`}
                  key={index}
                >
                  <span className="message-label">
                    {message.role === "user"
                      ? "YOU"
                      : "ASTU ASSIST"}
                  </span>

                  <div className="message-content">
                    {message.role === "assistant" ? (
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {message.content}
                      </ReactMarkdown>
                    ) : (
                      message.content
                    )}
                  </div>

                  {message.sources?.length > 0 && (
                    <div className="sources">
                      <span className="sources-label">
                        SOURCES
                      </span>

                      {message.sources.map((source, i) => (
                        <div className="source" key={i}>
                          <span>{source.file_name}</span>

                          <span>
                            {source.page_number
                              ? `PAGE ${source.page_number}`
                              : "PAGE N/A"}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}

                </article>
              ))}

              {loading && (
                <div className="loading">
                  <span className="loading-dot" />
                  RETRIEVING AND GENERATING RESPONSE...
                </div>
              )}

            </div>
          )}
        </section>

        <form className="input-area" onSubmit={sendMessage}>
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage(e);
              }
            }}
            placeholder="Ask a question..."
            rows={1}
          />

          <button
            type="submit"
            className="send-button"
            disabled={!question.trim() || loading}
          >
            SEND ↗
          </button>
        </form>

        <footer className="footer">
          <span>ASTU INFORMATION ASSISTANT</span>
          <span>Made by Natnael K.</span>
        </footer>

      </div>
    </main>
  );
}

export default App;
