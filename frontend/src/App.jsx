
import { useState, useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [activePage, setActivePage] = useState("university");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [ownerToken] = useState(() => {
    let token = localStorage.getItem("study-owner-token");

    if (!token) {
      token = crypto.randomUUID() + crypto.randomUUID();
      localStorage.setItem("study-owner-token", token);
    }

    return token;
  });

  // University Assistant state
  const [question, setQuestion] = useState("");

  const [messages, setMessages] = useState(() => {
    try {
      const saved = localStorage.getItem("astu-chat-history");
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  const [loading, setLoading] = useState(false);

  // Study session state
  const [studySessions, setStudySessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [sessionsLoaded, setSessionsLoaded] = useState(false);
  const [sessionError, setSessionError] = useState("");
  const [creatingSession, setCreatingSession] = useState(false);

  // Study document state
  const [documents, setDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [documentError, setDocumentError] = useState("");
  const [uploadProgress, setUploadProgress] = useState("");

  // Study Companion chat state
  const [studyMessages, setStudyMessages] = useState([]);
  const [studyQuestion, setStudyQuestion] = useState("");
  const [studyMessagesLoading, setStudyMessagesLoading] = useState(false);
  const [studyChatLoading, setStudyChatLoading] = useState(false);
  const [studyChatError, setStudyChatError] = useState("");

  const chatRef = useRef(null);
  const studyChatRef = useRef(null);
  const activeSessionIdRef = useRef(null);
  const textareaRef = useRef(null);
  const studyTextareaRef = useRef(null);
  const fileInputRef = useRef(null);

  // Save University Assistant conversation
  useEffect(() => {
    try {
      localStorage.setItem(
        "astu-chat-history",
        JSON.stringify(messages)
      );
    } catch (error) {
      console.error("Failed to save chat history:", error);
    }
  }, [messages]);

  // Scroll chat to latest message
  useEffect(() => {
    if (chatRef.current) {
      chatRef.current.scrollTo({
        top: chatRef.current.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [messages, loading]);

  // Load study sessions
  useEffect(() => {
    let cancelled = false;

    async function loadStudySessions() {
      try {
        setSessionError("");

        const response = await fetch(`${API_URL}/study/sessions`, {
          headers: {
            "X-Owner-Token": ownerToken,
          },
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Failed to load sessions.");
        }

        if (!cancelled) {
          setStudySessions(data);

          const savedSessionId = localStorage.getItem(
            "active-study-session-id"
          );

          const restoredId = data.some(
            (session) => session.id === savedSessionId
          )
            ? savedSessionId
            : null;

          setActiveSessionId(restoredId);
          setSessionsLoaded(true);
        }
      } catch (error) {
        if (!cancelled) {
          setSessionError(error.message);
        }
      } finally {
        if (!cancelled) {
          setSessionsLoading(false);
        }
      }
    }

    loadStudySessions();

    return () => {
      cancelled = true;
    };
  }, [ownerToken]);

  // Keep a current reference for async Study Companion requests
  useEffect(() => {
    activeSessionIdRef.current = activeSessionId;
  }, [activeSessionId]);

  // Save active session ID
  useEffect(() => {
    if (!sessionsLoaded) return;

    if (activeSessionId) {
      localStorage.setItem(
        "active-study-session-id",
        activeSessionId
      );
    } else {
      localStorage.removeItem("active-study-session-id");
    }
  }, [activeSessionId, sessionsLoaded]);

  // Load documents whenever the active session changes
  useEffect(() => {
    if (!activeSessionId) {
      setDocuments([]);
      setDocumentError("");
      setDocumentsLoading(false);
      return;
    }

    let cancelled = false;

    async function loadDocuments() {
      setDocumentsLoading(true);
      setDocumentError("");
      setDocuments([]);

      try {
        const response = await fetch(
          `${API_URL}/study/sessions/${activeSessionId}/documents`,
          {
            headers: {
              "X-Owner-Token": ownerToken,
            },
          }
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || "Failed to load documents."
          );
        }

        if (!cancelled) {
          setDocuments(data);
        }
      } catch (error) {
        if (!cancelled) {
          setDocumentError(error.message);
        }
      } finally {
        if (!cancelled) {
          setDocumentsLoading(false);
        }
      }
    }

    loadDocuments();

    return () => {
      cancelled = true;
    };
  }, [activeSessionId, ownerToken]);

  // Load saved Study Companion messages whenever the active session changes
  useEffect(() => {
    if (!activeSessionId) {
      setStudyMessages([]);
      setStudyChatError("");
      setStudyMessagesLoading(false);
      setStudyChatLoading(false);
      return;
    }

    let cancelled = false;

    async function loadStudyMessages() {
      setStudyMessagesLoading(true);
      setStudyChatError("");
      setStudyMessages([]);
      setStudyChatLoading(false);

      try {
        const response = await fetch(
          `${API_URL}/study/sessions/${activeSessionId}/messages`,
          {
            headers: {
              "X-Owner-Token": ownerToken,
            },
          }
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || "Failed to load conversation."
          );
        }

        if (!cancelled) {
          setStudyMessages(
            Array.isArray(data)
              ? data.map((message) => ({
                  role: message.role,
                  content: message.content,
                  sources: message.sources || [],
                }))
              : []
          );
        }
      } catch (error) {
        if (!cancelled) {
          setStudyChatError(error.message);
        }
      } finally {
        if (!cancelled) {
          setStudyMessagesLoading(false);
        }
      }
    }

    loadStudyMessages();

    return () => {
      cancelled = true;
    };
  }, [activeSessionId, ownerToken]);

  // Keep the Study Companion conversation scrolled to the latest message
  useEffect(() => {
    if (studyChatRef.current) {
      studyChatRef.current.scrollTo({
        top: studyChatRef.current.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [studyMessages, studyChatLoading]);

  // Send a question to the active Study Companion session
  async function sendStudyMessage(event) {
    event.preventDefault();

    const text = studyQuestion.trim();
    const sessionId = activeSessionId;

    if (!text || !sessionId || studyChatLoading) return;

    setStudyQuestion("");
    setStudyChatError("");
    setStudyMessages((prev) => [
      ...prev,
      { role: "user", content: text },
    ]);
    setStudyChatLoading(true);

    if (studyTextareaRef.current) {
      studyTextareaRef.current.style.height = "auto";
    }

    try {
      const response = await fetch(
        `${API_URL}/study/sessions/${sessionId}/chat`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Owner-Token": ownerToken,
          },
          body: JSON.stringify({
            question: text,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to get a response."
        );
      }

      if (activeSessionIdRef.current === sessionId) {
        setStudyMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: data.answer,
            sources: data.sources || [],
          },
        ]);
      }
    } catch (error) {
      if (activeSessionIdRef.current === sessionId) {
        setStudyChatError(error.message);
      }
    } finally {
      if (activeSessionIdRef.current === sessionId) {
        setStudyChatLoading(false);
      }
    }
  }

  // Create a new study session
  async function createStudySession() {
    if (creatingSession) return;

    try {
      setCreatingSession(true);
      setSessionError("");

      const title = `Study session ${studySessions.length + 1}`;

      const response = await fetch(`${API_URL}/study/sessions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Owner-Token": ownerToken,
        },
        body: JSON.stringify({ title }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to create session."
        );
      }

      setStudySessions((prev) => [data, ...prev]);
      setActiveSessionId(data.id);
      setActivePage("study");
      setSidebarOpen(false);
    } catch (error) {
      setSessionError(error.message);
    } finally {
      setCreatingSession(false);
    }
  }

  // Delete a study session
  async function deleteStudySession(sessionId) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this study session?"
    );

    if (!confirmed) return;

    try {
      setSessionError("");

      const response = await fetch(
        `${API_URL}/study/sessions/${sessionId}`,
        {
          method: "DELETE",
          headers: {
            "X-Owner-Token": ownerToken,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to delete session."
        );
      }

      setStudySessions((prev) =>
        prev.filter((session) => session.id !== sessionId)
      );

      if (activeSessionIdRef.current === sessionId) {
        setActiveSessionId(null);
      }
    } catch (error) {
      setSessionError(error.message);
    }
  }

  // Upload multiple PDFs
  async function uploadDocuments(event) {
    const files = Array.from(event.target.files || []);

    // Allow selecting the same files again
    event.target.value = "";

    if (!files.length || !activeSessionId || uploading) return;

    const invalidFiles = files.filter(
      (file) =>
        file.type !== "application/pdf" ||
        !file.name.toLowerCase().endsWith(".pdf") ||
        file.size > 10 * 1024 * 1024 ||
        file.size === 0
    );

    if (invalidFiles.length) {
      setDocumentError(
        "Some files are invalid. Select non-empty PDFs smaller than 10 MB each."
      );
      return;
    }

    setUploading(true);
    setDocumentError("");

    let successfulUploads = 0;
    const failedFiles = [];

    try {
      for (let i = 0; i < files.length; i++) {
        const file = files[i];

        setUploadProgress(
          `Uploading ${i + 1} of ${files.length}: ${file.name}`
        );

        try {
          const formData = new FormData();
          formData.append("file", file);

          const response = await fetch(
            `${API_URL}/study/sessions/${activeSessionId}/documents`,
            {
              method: "POST",
              headers: {
                "X-Owner-Token": ownerToken,
              },
              body: formData,
            }
          );

          const data = await response.json();

          if (!response.ok) {
            throw new Error(
              data.detail || "Upload failed."
            );
          }

          successfulUploads++;
        } catch (error) {
          failedFiles.push(
            `${file.name}: ${error.message}`
          );
        }
      }

      // Refresh the document list
      const response = await fetch(
        `${API_URL}/study/sessions/${activeSessionId}/documents`,
        {
          headers: {
            "X-Owner-Token": ownerToken,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Could not refresh documents."
        );
      }

      setDocuments(data);

      if (failedFiles.length) {
        setDocumentError(
          `${successfulUploads} uploaded successfully. ${failedFiles.join(" | ")}`
        );
      }
    } catch (error) {
      setDocumentError(error.message);
    } finally {
      setUploading(false);
      setUploadProgress("");
    }
  }

  // Delete an uploaded PDF
  async function removeStudyDocument(documentId, fileName) {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${fileName}"?`
    );

    if (!confirmed) return;

    try {
      setDocumentError("");

      const response = await fetch(
        `${API_URL}/study/sessions/${activeSessionId}/documents/${documentId}`,
        {
          method: "DELETE",
          headers: {
            "X-Owner-Token": ownerToken,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to delete document."
        );
      }

      setDocuments((prev) =>
        prev.filter((document) => document.id !== documentId)
      );
    } catch (error) {
      setDocumentError(error.message);
    }
  }

  // Start a new University Assistant chat
  function startNewChat() {
    if (loading) return;

    setMessages([]);
    setQuestion("");
    localStorage.removeItem("astu-chat-history");

    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  }

  // Send a University Assistant message
  async function sendMessage(e) {
    e.preventDefault();

    const text = question.trim();

    if (!text || loading) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
    ]);

    setQuestion("");

    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: text,
          conversation_history: messages
            .slice(-8)
            .map(({ role, content }) => ({
              role,
              content,
            })),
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

  // Theme configuration
  const theme = darkMode
    ? {
        page: "bg-[#090909] text-white",
        sidebar: "bg-[#101010]",
        muted: "text-white/40",
        border: "border-white/10",
        surface: "bg-[#171717]",
        hover: "hover:bg-white/10",
        active: "bg-white/10 text-white",
        input: "bg-[#171717] border-white/10",
        user: "bg-[#1c1c1c]",
      }
    : {
        page: "bg-[#f7f5ef] text-[#252522]",
        sidebar: "bg-[#f0eee7]",
        muted: "text-[#77766f]",
        border: "border-black/10",
        surface: "bg-white",
        hover: "hover:bg-black/5",
        active: "bg-black/5 text-[#252522]",
        input: "bg-white border-black/10",
        user: "bg-[#eeece5]",
      };

  const activeSession = studySessions.find(
    (session) => session.id === activeSessionId
  );

  return (
    <main
      className={`min-h-screen transition-colors duration-300 ${theme.page}`}
    >
      {/* Mobile sidebar backdrop */}
      {sidebarOpen && (
        <button
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-30 bg-black/50 md:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed bottom-0 left-0 top-0 z-40 flex w-[260px] flex-col border-r ${theme.border} ${theme.sidebar} transition-transform duration-300 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        } md:translate-x-0`}
      >
        {/* Brand */}
        <div className="flex h-[72px] items-center gap-3 border-b border-inherit px-6">
          <span className="text-xl font-bold text-[#a78bfa]">
            A.
          </span>

          <span className="text-xs font-bold tracking-[2px]">
            ASTU ASSIST
          </span>
        </div>

        {/* Navigation */}
        <div className="flex-1 overflow-y-auto px-4 py-6">
          <p
            className={`mb-3 px-3 text-[9px] font-semibold tracking-[1.8px] ${theme.muted}`}
          >
            WORKSPACES
          </p>

          <button
            onClick={() => {
              setActivePage("university");
              setSidebarOpen(false);
            }}
            className={`mb-1 flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-xs transition-colors ${
              activePage === "university"
                ? theme.active
                : theme.muted + " " + theme.hover
            }`}
          >
            <span className="text-base">⌂</span>
            University Assistant
          </button>

          <button
            onClick={() => {
              setActivePage("study");
              setSidebarOpen(false);
            }}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-xs transition-colors ${
              activePage === "study"
                ? theme.active
                : theme.muted + " " + theme.hover
            }`}
          >
            <span className="text-base">▤</span>
            Study Companion
          </button>

          {sessionError && activePage === "study" && (
            <p className="mt-3 px-3 text-[10px] text-red-400">
              {sessionError}
            </p>
          )}

          {/* Study sessions */}
          {activePage === "study" && (
            <div className="mt-9">
              <div className="mb-3 flex items-center justify-between px-3">
                <p
                  className={`text-[9px] font-semibold tracking-[1.8px] ${theme.muted}`}
                >
                  YOUR SESSIONS
                </p>

                <button
                  onClick={createStudySession}
                  disabled={creatingSession}
                  title="Create a new session"
                  className={`text-lg leading-none ${theme.muted} transition-colors hover:text-[#a78bfa] disabled:opacity-40`}
                >
                  +
                </button>
              </div>

              {sessionsLoading ? (
                <p className={`px-3 text-[10px] ${theme.muted}`}>
                  Loading sessions...
                </p>
              ) : studySessions.length === 0 ? (
                <p
                  className={`px-3 text-[10px] leading-6 ${theme.muted}`}
                >
                  Your study sessions will appear here.
                </p>
              ) : (
                <div className="flex flex-col gap-1">
                  {studySessions.map((session) => (
                    <div
                      key={session.id}
                      className={`group flex items-center rounded-lg transition-colors ${
                        activeSessionId === session.id
                          ? theme.active
                          : theme.hover
                      }`}
                    >
                      <button
                        onClick={() => {
                          setActiveSessionId(session.id);
                          setSessionError("");
                          setSidebarOpen(false);
                        }}
                        className={`flex min-w-0 flex-1 items-center gap-3 px-3 py-2.5 text-left text-[11px] ${
                          activeSessionId === session.id
                            ? ""
                            : theme.muted
                        }`}
                      >
                        <span className="text-sm">◷</span>

                        <span className="truncate">
                          {session.title}
                        </span>
                      </button>

                      <button
                        onClick={() =>
                          deleteStudySession(session.id)
                        }
                        title="Delete session"
                        aria-label={`Delete ${session.title}`}
                        className="mr-2 rounded-md px-2 py-1 text-sm text-red-400 opacity-60 transition-opacity hover:bg-red-400/10 hover:opacity-100"
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar footer */}
        <div className={`border-t ${theme.border} px-6 py-4`}>
          <p className={`text-[9px] ${theme.muted}`}>
            ASTU ASSIST · YOUR LEARNING SPACE
          </p>
        </div>
      </aside>

      {/* Main application area */}
      <div className="min-h-screen md:ml-[260px]">
        {/* Header */}
        <header
          className={`fixed left-0 right-0 top-0 z-20 h-[72px] border-b ${theme.border} ${theme.page} md:left-[260px]`}
        >
          <div className="flex h-full items-center justify-between px-5 sm:px-8">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setSidebarOpen(true)}
                aria-label="Open navigation"
                className={`rounded-lg p-2 text-lg md:hidden ${theme.hover}`}
              >
                ☰
              </button>

              <div>
                <p className="text-xs font-semibold">
                  {activePage === "university"
                    ? "University Assistant"
                    : "Study Companion"}
                </p>

                <p className={`mt-1 text-[9px] ${theme.muted}`}>
                  {activePage === "university"
                    ? "ASTU knowledge assistant"
                    : "Your personal study workspace"}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              {activePage === "university" && (
                <button
                  onClick={startNewChat}
                  disabled={loading}
                  className={`rounded-full border ${theme.border} px-3 py-2 text-[10px] transition-all duration-200 ${theme.hover} disabled:opacity-30`}
                >
                  + New chat
                </button>
              )}

              <button
                onClick={() => setDarkMode(!darkMode)}
                aria-label="Toggle theme"
                title={
                  darkMode
                    ? "Switch to light mode"
                    : "Switch to dark mode"
                }
                className={`flex h-9 w-9 items-center justify-center rounded-full border ${theme.border} text-lg transition-all duration-300 hover:rotate-12 hover:scale-110 ${theme.hover}`}
              >
                {darkMode ? "☼" : "◐"}
              </button>
            </div>
          </div>
        </header>

        {/* University Assistant */}
        {activePage === "university" && (
          <>
            <section
              ref={chatRef}
              className="chat-scroll fixed bottom-[150px] left-0 right-0 top-[73px] overflow-y-auto md:left-[260px]"
            >
              <div className="mx-auto flex min-h-full w-full max-w-[760px] flex-col px-5 sm:px-8">
                {messages.length === 0 ? (
                  <div className="flex flex-1 flex-col items-center justify-center text-center">
                    <h1 className="text-2xl font-medium tracking-tight sm:text-3xl">
                      Where should we start?
                    </h1>

                    <p className={`mt-4 text-xs ${theme.muted}`}>
                      Your university knowledge assistant.
                    </p>
                  </div>
                ) : (
                  <div className="flex flex-col gap-10 py-10">
                    {messages.map((message, index) => (
                      <article
                        key={index}
                        className="flex flex-col gap-3"
                      >
                        <span
                          className={`text-[10px] font-semibold tracking-[1.5px] ${theme.muted}`}
                        >
                          {message.role === "user"
                            ? "YOU"
                            : "ASTU ASSIST"}
                        </span>

                        <div
                          className={`max-w-full overflow-hidden text-[13px] leading-[1.9] sm:text-sm ${
                            message.role === "user"
                              ? `w-fit max-w-[90%] rounded-2xl px-5 py-3 ${theme.user}`
                              : ""
                          }`}
                        >
                          {message.role === "assistant" ? (
                            <ReactMarkdown
                              remarkPlugins={[remarkGfm]}
                              components={{
                                p: ({ children }) => (
                                  <p className="mb-4 last:mb-0">
                                    {children}
                                  </p>
                                ),
                                h1: ({ children }) => (
                                  <h1 className="mb-3 mt-5 text-lg font-semibold">
                                    {children}
                                  </h1>
                                ),
                                h2: ({ children }) => (
                                  <h2 className="mb-3 mt-5 text-base font-semibold">
                                    {children}
                                  </h2>
                                ),
                                h3: ({ children }) => (
                                  <h3 className="mb-2 mt-4 font-semibold">
                                    {children}
                                  </h3>
                                ),
                                ul: ({ children }) => (
                                  <ul className="mb-4 ml-5 list-disc space-y-2">
                                    {children}
                                  </ul>
                                ),
                                ol: ({ children }) => (
                                  <ol className="mb-4 ml-5 list-decimal space-y-2">
                                    {children}
                                  </ol>
                                ),
                                li: ({ children }) => <li>{children}</li>,
                                strong: ({ children }) => (
                                  <strong className="font-semibold">
                                    {children}
                                  </strong>
                                ),
                                code: ({ children }) => (
                                  <code
                                    className={`rounded bg-black/10 px-1.5 py-0.5 text-[12px] ${
                                      darkMode
                                        ? "text-purple-300"
                                        : "text-purple-800"
                                    }`}
                                  >
                                    {children}
                                  </code>
                                ),
                                pre: ({ children }) => (
                                  <pre
                                    className={`my-4 overflow-x-auto rounded-xl p-4 text-xs ${
                                      darkMode
                                        ? "bg-[#171717]"
                                        : "bg-[#eeece5]"
                                    }`}
                                  >
                                    {children}
                                  </pre>
                                ),
                              }}
                            >
                              {message.content}
                            </ReactMarkdown>
                          ) : (
                            message.content
                          )}
                        </div>

                        {message.sources?.length > 0 && (
                          <div className="mt-3 flex flex-col gap-2">
                            <span
                              className={`text-[10px] font-semibold tracking-[1.5px] ${theme.muted}`}
                            >
                              SOURCES
                            </span>

                            {message.sources.map((source, i) => (
                              <div
                                key={i}
                                className={`flex items-center justify-between gap-3 rounded-lg border ${theme.border} ${theme.surface} px-4 py-3 text-[10px]`}
                              >
                                <span className="break-all">
                                  {source.file_name}
                                </span>

                                <span className={`shrink-0 ${theme.muted}`}>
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
                      <div
                        className={`flex items-center gap-3 text-[10px] ${theme.muted}`}
                      >
                        <span className="h-2 w-2 animate-pulse rounded-full bg-[#a78bfa]" />
                        THINKING...
                      </div>
                    )}
                  </div>
                )}
              </div>
            </section>

            {/* University Assistant input */}
            <div
              className={`fixed bottom-0 left-0 right-0 z-20 px-4 pb-4 pt-5 md:left-[260px] ${theme.page}`}
            >
              <form
                onSubmit={sendMessage}
                className={`mx-auto flex w-full max-w-[760px] items-end gap-3 rounded-2xl border ${theme.input} p-3 shadow-lg transition-colors duration-300`}
              >
                <textarea
                  ref={textareaRef}
                  value={question}
                  onChange={(e) => {
                    setQuestion(e.target.value);
                    e.target.style.height = "auto";
                    e.target.style.height =
                      Math.min(e.target.scrollHeight, 160) + "px";
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      sendMessage(e);
                    }
                  }}
                  placeholder="Ask anything..."
                  rows={1}
                  className="max-h-40 min-h-7 flex-1 resize-none bg-transparent px-2 py-1 text-xs leading-6 outline-none placeholder:text-current placeholder:opacity-40 sm:text-sm"
                />

                <button
                  type="submit"
                  disabled={!question.trim() || loading}
                  aria-label="Send message"
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#a78bfa] text-lg text-black transition-all duration-200 hover:scale-105 hover:bg-[#b99cff] disabled:cursor-not-allowed disabled:opacity-30"
                >
                  ↑
                </button>
              </form>

              <p className={`mt-3 text-center text-[9px] ${theme.muted}`}>
                ASTU ASSIST · Your academic companion
              </p>
            </div>
          </>
        )}

        {/* Study Companion */}
        {activePage === "study" && (
          <section className="min-h-screen px-5 pb-12 pt-[72px] sm:px-8">
            <div className="mx-auto max-w-[900px] pt-16 sm:pt-24">
              {!activeSession ? (
                <div className="mx-auto max-w-[560px] text-center">
                  <div className="mb-6 text-3xl text-[#a78bfa]">
                    ✳
                  </div>

                  <h1 className="text-2xl font-medium tracking-tight sm:text-3xl">
                    Your study space.
                  </h1>

                  <p className={`mx-auto mt-4 max-w-[390px] text-xs leading-6 ${theme.muted}`}>
                    Create a session for a course or topic. Add your
                    materials and use them to study with an AI assistant.
                  </p>

                  <button
                    onClick={createStudySession}
                    disabled={creatingSession}
                    className="mt-8 rounded-full bg-[#a78bfa] px-6 py-3 text-xs font-medium text-black transition-all hover:scale-[1.02] hover:bg-[#b99cff] disabled:opacity-40"
                  >
                    {creatingSession
                      ? "Creating..."
                      : "+ Create a study session"}
                  </button>
                </div>
              ) : (
                <div>
                  {/* Session header */}
                  <div className="mb-10 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <p className={`mb-2 text-[10px] tracking-[1.5px] ${theme.muted}`}>
                        STUDY SESSION
                      </p>

                      <h1 className="text-2xl font-medium tracking-tight">
                        {activeSession.title}
                      </h1>

                      <p className={`mt-2 text-xs ${theme.muted}`}>
                        {documents.length}{" "}
                        {documents.length === 1 ? "document" : "documents"}
                      </p>
                    </div>

                    <button
                      onClick={createStudySession}
                      disabled={creatingSession}
                      className={`w-fit rounded-full border ${theme.border} px-4 py-2.5 text-[10px] transition-colors ${theme.hover} disabled:opacity-40`}
                    >
                      {creatingSession ? "Creating..." : "+ New session"}
                    </button>
                  </div>

                  {/* Materials */}
                  <div className={`rounded-2xl border ${theme.border} ${theme.surface} p-6 sm:p-9`}>
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <h2 className="text-base font-medium">
                          Your materials
                        </h2>

                        <p className={`mt-1 text-[11px] ${theme.muted}`}>
                          Upload PDFs to build your personal study library.
                        </p>
                      </div>

                      <button
                        onClick={() => fileInputRef.current?.click()}
                        disabled={uploading || documentsLoading}
                        className="w-fit rounded-full bg-[#a78bfa] px-5 py-2.5 text-[10px] font-medium text-black transition-all hover:bg-[#b99cff] disabled:opacity-40"
                      >
                        {uploading ? "Uploading..." : "+ Add PDFs"}
                      </button>

                      <input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf,application/pdf"
                        multiple
                        onChange={uploadDocuments}
                        className="hidden"
                      />
                    </div>

                    {/* Upload area */}
                    <div className={`mt-6 rounded-xl border border-dashed ${theme.border} p-5 text-center`}>
                      <div className="mb-2 text-2xl text-[#a78bfa]">
                        ⇧
                      </div>

                      <p className="text-xs font-medium">
                        Add your course materials
                      </p>

                      <p className={`mt-2 text-[10px] ${theme.muted}`}>
                        PDF files only · Maximum 10 MB per file
                      </p>
                    </div>

                    {/* Upload progress */}
                    {uploading && (
                      <div className={`mt-5 rounded-lg ${theme.user} p-4`}>
                        <div className="flex items-center gap-3">
                          <span className="h-2 w-2 animate-pulse rounded-full bg-[#a78bfa]" />

                          <p className="text-[11px]">
                            {uploadProgress}
                          </p>
                        </div>
                      </div>
                    )}

                    {/* Document errors */}
                    {documentError && (
                      <div className="mt-5 rounded-lg border border-red-400/20 bg-red-400/5 p-4">
                        <p className="text-[11px] leading-5 text-red-400">
                          {documentError}
                        </p>
                      </div>
                    )}

                    {/* Document list */}
                    <div className="mt-8">
                      <div className="mb-4 flex items-center justify-between">
                        <p className={`text-[10px] font-semibold tracking-[1.5px] ${theme.muted}`}>
                          UPLOADED DOCUMENTS
                        </p>

                        {documents.length > 0 && (
                          <span className={`text-[10px] ${theme.muted}`}>
                            {documents.length} files
                          </span>
                        )}
                      </div>

                      {documentsLoading ? (
                        <p className={`py-6 text-center text-xs ${theme.muted}`}>
                          Loading documents...
                        </p>
                      ) : documents.length === 0 ? (
                        <div className={`rounded-xl ${theme.user} px-5 py-8 text-center`}>
                          <p className={`text-xs ${theme.muted}`}>
                            No documents uploaded yet.
                          </p>
                        </div>
                      ) : (
                        <div className="flex flex-col gap-3">
                          {documents.map((document) => (
                            <div
                              key={document.id}
                              className={`flex items-center justify-between gap-3 rounded-xl border ${theme.border} p-4`}
                            >
                              <div className="flex min-w-0 items-center gap-3">
                                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#a78bfa]/10 text-sm text-[#a78bfa]">
                                  PDF
                                </div>

                                <div className="min-w-0">
                                  <p className="truncate text-xs font-medium">
                                    {document.file_name}
                                  </p>

                                  <p className={`mt-1 text-[10px] ${theme.muted}`}>
                                    {(document.file_size / (1024 * 1024)).toFixed(2)} MB
                                    {" · "}
                                    {document.page_count} pages
                                    {" · "}
                                    {document.status}
                                  </p>
                                </div>
                              </div>

                              <button
                                onClick={() =>
                                  removeStudyDocument(
                                    document.id,
                                    document.file_name
                                  )
                                }
                                disabled={uploading}
                                title="Delete document"
                                aria-label={`Delete ${document.file_name}`}
                                className="shrink-0 rounded-lg px-3 py-2 text-sm text-red-400 transition-colors hover:bg-red-400/10 disabled:opacity-30"
                              >
                                ×
                              </button>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Study Companion chat */}
                  <div className={`mt-8 overflow-hidden rounded-2xl border ${theme.border} ${theme.surface}`}>
                    <div className={`border-b ${theme.border} px-6 py-5 sm:px-8`}>
                      <h2 className="text-base font-medium">
                        Study chat
                      </h2>
                      <p className={`mt-1 text-[11px] ${theme.muted}`}>
                        Ask questions about the PDFs in this study session.
                      </p>
                    </div>

                    <div
                      ref={studyChatRef}
                      className="max-h-[520px] min-h-[220px] overflow-y-auto px-5 py-6 sm:px-8"
                    >
                      {studyMessagesLoading ? (
                        <p className={`py-12 text-center text-xs ${theme.muted}`}>
                          Loading conversation...
                        </p>
                      ) : studyMessages.length === 0 ? (
                        <div className="flex min-h-[180px] flex-col items-center justify-center text-center">
                          <div className="mb-4 text-2xl text-[#a78bfa]">
                            ✳
                          </div>
                          <p className="text-sm font-medium">
                            Ready when you are.
                          </p>
                          <p className={`mt-2 max-w-[320px] text-[11px] leading-5 ${theme.muted}`}>
                            Ask for explanations, summaries, examples, or help understanding a concept from your materials.
                          </p>
                        </div>
                      ) : (
                        <div className="flex flex-col gap-8">
                          {studyMessages.map((message, index) => (
                            <article
                              key={`${activeSessionId}-${index}`}
                              className="flex flex-col gap-3"
                            >
                              <span className={`text-[10px] font-semibold tracking-[1.5px] ${theme.muted}`}>
                                {message.role === "user" ? "YOU" : "STUDY COMPANION"}
                              </span>

                              <div
                                className={`max-w-full overflow-hidden text-[13px] leading-[1.9] sm:text-sm ${
                                  message.role === "user"
                                    ? `w-fit max-w-[90%] rounded-2xl px-5 py-3 ${theme.user}`
                                    : ""
                                }`}
                              >
                                {message.role === "assistant" ? (
                                  <ReactMarkdown
                                    remarkPlugins={[remarkGfm]}
                                    components={{
                                      p: ({ children }) => (
                                        <p className="mb-4 last:mb-0">{children}</p>
                                      ),
                                      h1: ({ children }) => (
                                        <h1 className="mb-3 mt-5 text-lg font-semibold">{children}</h1>
                                      ),
                                      h2: ({ children }) => (
                                        <h2 className="mb-3 mt-5 text-base font-semibold">{children}</h2>
                                      ),
                                      h3: ({ children }) => (
                                        <h3 className="mb-2 mt-4 font-semibold">{children}</h3>
                                      ),
                                      ul: ({ children }) => (
                                        <ul className="mb-4 ml-5 list-disc space-y-2">{children}</ul>
                                      ),
                                      ol: ({ children }) => (
                                        <ol className="mb-4 ml-5 list-decimal space-y-2">{children}</ol>
                                      ),
                                      li: ({ children }) => <li>{children}</li>,
                                      strong: ({ children }) => (
                                        <strong className="font-semibold">{children}</strong>
                                      ),
                                      code: ({ children }) => (
                                        <code
                                          className={`rounded bg-black/10 px-1.5 py-0.5 text-[12px] ${
                                            darkMode ? "text-purple-300" : "text-purple-800"
                                          }`}
                                        >
                                          {children}
                                        </code>
                                      ),
                                      pre: ({ children }) => (
                                        <pre
                                          className={`my-4 overflow-x-auto rounded-xl p-4 text-xs ${
                                            darkMode ? "bg-[#171717]" : "bg-[#eeece5]"
                                          }`}
                                        >
                                          {children}
                                        </pre>
                                      ),
                                    }}
                                  >
                                    {message.content}
                                  </ReactMarkdown>
                                ) : (
                                  message.content
                                )}
                              </div>

                              {message.sources?.length > 0 && (
                                <div className="mt-2 flex flex-col gap-2">
                                  <span className={`text-[10px] font-semibold tracking-[1.5px] ${theme.muted}`}>
                                    SOURCES
                                  </span>
                                  {message.sources.map((source, sourceIndex) => (
                                    <div
                                      key={sourceIndex}
                                      className={`flex items-center justify-between gap-3 rounded-lg border ${theme.border} ${theme.surface} px-4 py-3 text-[10px]`}
                                    >
                                      <span className="break-all">{source.file_name}</span>
                                      <span className={`shrink-0 ${theme.muted}`}>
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

                          {studyChatLoading && (
                            <div className={`flex items-center gap-3 text-[10px] ${theme.muted}`}>
                              <span className="h-2 w-2 animate-pulse rounded-full bg-[#a78bfa]" />
                              THINKING...
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {studyChatError && (
                      <div className="mx-5 mb-4 rounded-lg border border-red-400/20 bg-red-400/5 p-3 sm:mx-8">
                        <p className="text-[11px] leading-5 text-red-400">
                          {studyChatError}
                        </p>
                      </div>
                    )}

                    <div className={`border-t ${theme.border} p-4 sm:px-6`}>
                      <form
                        onSubmit={sendStudyMessage}
                        className={`mx-auto flex w-full items-end gap-3 rounded-2xl border ${theme.input} p-3`}
                      >
                        <textarea
                          ref={studyTextareaRef}
                          value={studyQuestion}
                          onChange={(event) => {
                            setStudyQuestion(event.target.value);
                            event.target.style.height = "auto";
                            event.target.style.height =
                              Math.min(event.target.scrollHeight, 160) + "px";
                          }}
                          onKeyDown={(event) => {
                            if (event.key === "Enter" && !event.shiftKey) {
                              event.preventDefault();
                              sendStudyMessage(event);
                            }
                          }}
                          placeholder="Ask a question about your materials..."
                          rows={1}
                          disabled={studyMessagesLoading || !activeSessionId}
                          className="max-h-40 min-h-7 flex-1 resize-none bg-transparent px-2 py-1 text-xs leading-6 outline-none placeholder:text-current placeholder:opacity-40 sm:text-sm"
                        />

                        <button
                          type="submit"
                          disabled={!studyQuestion.trim() || studyChatLoading || studyMessagesLoading}
                          aria-label="Send study question"
                          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#a78bfa] text-lg text-black transition-all duration-200 hover:scale-105 hover:bg-[#b99cff] disabled:cursor-not-allowed disabled:opacity-30"
                        >
                          ↑
                        </button>
                      </form>

                      <p className={`mt-3 text-center text-[9px] ${theme.muted}`}>
                        Answers are grounded in the documents uploaded to this session.
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}

export default App;
