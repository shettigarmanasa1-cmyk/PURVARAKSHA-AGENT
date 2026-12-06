import {
  getBackendHealth,
  getBackendDatasets,
  sendAgentQuestion,
  getAPIError
} from "../services/apiService";
import {
  useEffect,
  useRef,
  useState
} from "react";

import {
  Link,
  useLocation
} from "react-router-dom";

import {
  Bot,
  Send,
  UserRound,
  Database,
  Trash2,
  Info,
  Sparkles,
  Activity,
  ShieldCheck,
  Copy,
  Check,
  ArrowUpRight,
  MessageSquare
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";

import {
  answerQuestion,
  normalizeQuery,
  MAX_QUERY_LENGTH,
  SUGGESTED_QUESTIONS
} from "../services/agentService";

import "./../styles/agent.css";

const WELCOME = {
  id: "welcome",
  role: "assistant",
  title: "Welcome to PURVARAKSHA AGENT",
  text: "I am your local AMR surveillance assistant. Upload a dataset and ask me about resistance patterns, historical trends, forecasts, data quality or early warning signals.",
  evidence: []
};

function newId() {
  return globalThis.crypto?.randomUUID?.() ||
    `${Date.now()}-${Math.random()}`;
}

export default function Agent() {
  const { dataset, quality } = useDataset();

  return (
    <AgentWorkspace
      key={dataset?.uploadedAt || "empty"}
      dataset={dataset}
      quality={quality}
    />
  );
}

function AgentWorkspace({ dataset, quality }) {
  const location = useLocation();

  const [messages, setMessages] = useState([WELCOME]);

  const [input, setInput] = useState("");
  const [copied, setCopied] = useState(null);
  const [mode, setMode] = useState(dataset?.backendDatasetId ? "backend" : "local");
  const [backendHealth, setBackendHealth] = useState(null);
  const [backendDatasets, setBackendDatasets] = useState([]);
  const [backendDatasetId, setBackendDatasetId] = useState(dataset?.backendDatasetId || "");
  const [connectionState, setConnectionState] = useState("checking");
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const connectionRequest = useRef(0);

  async function refreshBackend() {
    const requestId = ++connectionRequest.current;

    setConnectionState("checking");

    try {
      const health = await getBackendHealth();
      const datasets = await getBackendDatasets();

      if (requestId !== connectionRequest.current) return;

      setBackendHealth(health);
      setBackendDatasets(datasets);

      setBackendDatasetId(previous =>
        datasets.some(item => item.dataset_id === previous)
          ? previous
          : ""
      );

      setConnectionState(
        health.status === "healthy" ? "connected" : "offline"
      );
    } catch {
      if (requestId !== connectionRequest.current) return;

      setBackendHealth(null);
      setBackendDatasets([]);
      setBackendDatasetId("");
      setConnectionState("offline");
    }
  }

  useEffect(() => {
    refreshBackend();

    return () => {
      connectionRequest.current++;
    };
  }, []);

  function changeMode(nextMode) {
    if (busyRef.current || nextMode === mode) return;

    setMode(nextMode);
    setCopied(null);

    setMessages([{
      ...WELCOME,
      text: nextMode === "backend"
        ? "Backend AI Agent mode selected. Questions will be sent to the connected surveillance API. Select a backend dataset for dataset-specific analysis."
        : WELCOME.text
    }]);
  }


  const endRef = useRef(null);
  const inputRef = useRef(null);
  const handledLocation = useRef(null);

  useEffect(() => {
    const state = location.state;

    const suggested =
      typeof state === "string"
        ? state
        : state?.question ??
          state?.prompt ??
          state?.message ??
          state?.query ??
          state?.initialQuestion ??
          state?.initialPrompt;

    if (
      typeof suggested === "string" &&
      handledLocation.current !== location.key
    ) {
      handledLocation.current = location.key;

      setInput(
        suggested.slice(0, MAX_QUERY_LENGTH)
      );

      inputRef.current?.focus();
    }
  }, [location.key, location.state]);

  useEffect(() => {
    if (messages.length > 1) {
      endRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
      });
    }
  }, [messages]);

  async function sendMessage(question = input) {
    const query = normalizeQuery(question);

    if (
      busyRef.current ||
      !query ||
      query.length > MAX_QUERY_LENGTH
    ) return;

    if (mode === "backend" && query.length < 3) {
      setMessages(previous => [
        ...previous,
        {
          id: newId(),
          role: "assistant",
          title: "Question too short",
          text: "Enter at least three characters.",
          evidence: []
        }
      ]);
      return;
    }

    busyRef.current = true;
    setBusy(true);
    setInput("");
    setCopied(null);

    setMessages(previous => [
      ...previous,
      {
        id: newId(),
        role: "user",
        text: query
      }
    ]);

    let answer;

    try {
      if (mode === "local") {
        answer = answerQuestion(query, dataset, quality);

        answer = {
          ...answer,
          title: `Local analysis | ${answer.title}`
        };
      } else {
        const result = await sendAgentQuestion(
          query,
          backendDatasetId || null
        );

        const titles = {
          completed: "Backend agent response",
          not_ready: "Backend agent not ready",
          needs_data: "Additional dataset required",
          error: "Backend analysis could not be verified"
        };

        const evidence = [
          {
            label: "Response status",
            value: result.status
          },
          {
            label: "Risk level",
            value: result.risk_level || "Unassessed"
          },
          {
            label: "Mock response",
            value: result.is_mock ? "Yes" : "No"
          }
        ];

        if (result.dataset_id) {
          evidence.push({
            label: "Backend dataset ID",
            value: result.dataset_id
          });
        }

        for (const item of result.evidence || []) {
          evidence.push({
            label: item.source || "Evidence",
            value: [
              item.description,
              item.dataset_id
                ? `Dataset: ${item.dataset_id}`
                : "",
              item.values
                ? JSON.stringify(item.values)
                : ""
            ].filter(Boolean).join(" | ")
          });
        }

        if (result.tools_used?.length) {
          evidence.push({
            label: "Tools used",
            value: result.tools_used.join(", ")
          });
        }

        for (const limitation of result.limitations || []) {
          evidence.push({
            label: "Limitation",
            value: limitation
          });
        }

        if (result.disclaimer) {
          evidence.push({
            label: "Disclaimer",
            value: result.disclaimer
          });
        }

        answer = {
          title: titles[result.status] || "Backend response",
          text: result.answer,
          evidence
        };
      }
    } catch (error) {
      answer = {
        title: mode === "backend"
          ? "Backend request unsuccessful"
          : "Local analysis unsuccessful",
        text: mode === "backend"
          ? getAPIError(error)
          : "Please verify the uploaded dataset and try again.",
        evidence: []
      };
    } finally {
      busyRef.current = false;
      setBusy(false);
    }

    setMessages(previous => [
      ...previous,
      {
        ...answer,
        id: newId(),
        role: "assistant"
      }
    ]);
  }
  async function copyMessage(message) {
    const text = [
      message.title,
      message.text,
      ...(message.evidence || []).map(
        item => `${item.label}: ${item.value}`
      )
    ].filter(Boolean).join("\n\n");

    try {
      await navigator.clipboard.writeText(text);
      setCopied(message.id);
    } catch {
      setCopied("failed");
    }
  }

  return (
    <section className="agent-workspace">

      <header className="dataset-banner agent-banner">
        <div>
          <span className="dataset-eyebrow">
            INTELLIGENT SURVEILLANCE ASSISTANT
          </span>

          <h1>AI Surveillance Agent</h1>

          <p>
            Explore AMR evidence through a conversational interface.
          </p>
        </div>

        <div className="dataset-banner-icon">
          <Bot size={40}/>
        </div>
      </header>

      <div className="dataset-info">
        <Info size={18}/>

        <span>
          Choose an execution mode below. Do not enter patient identifiers or sensitive personal information.
        </span>
      </div>

      <article className="agent-connection-panel">

        <div className="agent-connection-top">
          <div>
            <h3>Agent execution mode</h3>
            <p>
              Choose local preliminary analysis or the connected backend.
            </p>
          </div>

          <button
            type="button"
            className="dataset-outline-button"
            onClick={refreshBackend}
            disabled={busy || connectionState === "checking"}
          >
            <Activity size={16}/>
            Refresh connection
          </button>
        </div>

        <div className="agent-mode-options">

          <button
            type="button"
            className={`agent-mode-option ${mode === "local" ? "selected" : ""}`}
            onClick={() => changeMode("local")}
            disabled={busy}
            aria-pressed={mode === "local"}
          >
            <Database size={21}/>
            <div>
              <strong>Local Analytical Assistant</strong>
              <small>Browser-based preliminary analysis</small>
            </div>
          </button>

          <button
            type="button"
            className={`agent-mode-option ${mode === "backend" ? "selected" : ""}`}
            onClick={() => changeMode("backend")}
            disabled={busy}
            aria-pressed={mode === "backend"}
          >
            <Bot size={21}/>
            <div>
              <strong>Backend AI Agent</strong>
              <small>Connected surveillance API</small>
            </div>
          </button>

        </div>

        <div className="agent-connection-status">

          <span>
            Backend: <strong>{connectionState}</strong>
          </span>

          <span>
            Gemini: <strong>{
              backendHealth
                ? backendHealth.llm_configured
                  ? "Configured"
                  : "Not configured"
                : "Unknown"
            }</strong>
          </span>

          <span>
            Fallback: <strong>{
              backendHealth
                ? backendHealth.fallback_available
                  ? "Available"
                  : "Unavailable"
                : "Unknown"
            }</strong>
          </span>

          <span>
            Server datasets: <strong>{backendDatasets.length}</strong>
          </span>

        </div>

        {mode === "backend" && (
          <div className="agent-backend-dataset">

            <label htmlFor="agent-backend-dataset">
              Backend dataset
            </label>

            <select
              id="agent-backend-dataset"
              value={backendDatasetId}
              disabled={busy || connectionState !== "connected"}
              onChange={event => {
                setBackendDatasetId(event.target.value);
                setMessages([{
                  ...WELCOME,
                  text: "Backend dataset selection changed. Start a new question using the selected dataset."
                }]);
              }}
            >
              <option value="">No dataset selected</option>

              {backendDatasets.map(item => (
                <option
                  key={item.dataset_id}
                  value={item.dataset_id}
                >
                  {item.name || item.dataset_id}
                  {item.is_synthetic ? " (Synthetic)" : ""}
                </option>
              ))}
            </select>

            <p>
              Local uploads are not automatically sent to the backend.
              Only your submitted question and selected backend dataset ID
              are transmitted.
            </p>

            {backendDatasets.length === 0 && (
              <p>No datasets are currently registered on the server.</p>
            )}

            {backendHealth && !backendHealth.llm_configured && (
              <p>
                Gemini is not configured. Some questions may return
                a not-ready response.
              </p>
            )}

          </div>
        )}

      </article>

      <div className="agent-layout">

        <aside className="agent-sidebar">

          <article className="agent-side-card">

            <div className="agent-side-heading">
              <Database size={19}/>
              <h3>Dataset context</h3>
            </div>

            {dataset ? (
              <>
                <strong className="agent-dataset-name">
                  {dataset.name}
                </strong>

                <p>
                  {dataset.rows.length.toLocaleString()}
                  {" uploaded records"}
                </p>

                <span className="agent-status">
                  Dataset available
                </span>
              </>
            ) : (
              <p>No dataset uploaded.</p>
            )}

            <Link
              to="/datasets"
              className="dataset-outline-button"
            >
              {dataset ? "Manage dataset" : "Upload dataset"}
              <ArrowUpRight size={15}/>
            </Link>

          </article>

          <article className="agent-side-card">

            <div className="agent-side-heading">
              <Sparkles size={19}/>
              <h3>Suggested questions</h3>
            </div>

            <div className="agent-suggestions">
              {SUGGESTED_QUESTIONS.map(question => (
                <button
                  type="button"
                  key={question}
                  disabled={busy}
                  onClick={() => sendMessage(question)}
                >
                  <MessageSquare size={15}/>
                  <span>{question}</span>
                </button>
              ))}
            </div>

          </article>

          <article className="agent-side-card">

            <div className="agent-side-heading">
              <ShieldCheck size={19}/>
              <h3>Responsible analysis</h3>
            </div>

            <p>
              No diagnosis, prescribing or individual
              patient risk predictions.
            </p>

            <p>
              Scientific validation and complete analytical integration remain pending.
            </p>

          </article>

        </aside>

        <article className="agent-chat">

          <header className="agent-chat-header">

            <div className="agent-avatar">
              <Bot size={25}/>
            </div>

            <div className="agent-chat-title">
              <h2>PURVARAKSHA Assistant</h2>

              <p>
                <span className="agent-online-dot"/>
                {mode === "local" ? "Local analytical mode" : "Backend AI Agent mode"}
              </p>
            </div>

            <button
              type="button"
              className="dataset-outline-button"
              disabled={busy}
              onClick={() => {
                setMessages([{
                  ...WELCOME,
                  text: mode === "backend"
                    ? "Backend AI Agent ready for a new question."
                    : WELCOME.text
                }]);
                setInput("");
                setCopied(null);
              }}
            >
              <Trash2 size={16}/>
              Clear chat
            </button>

          </header>

          <div
            className="agent-messages"
            role="log"
            aria-live="polite"
          >

            {messages.map(message => (

              <div
                key={message.id}
                className={`agent-message ${message.role}`}
              >

                <div className="agent-message-avatar">
                  {message.role === "assistant"
                    ? <Bot size={19}/>
                    : <UserRound size={19}/>}
                </div>

                <div className="agent-message-body">

                  <div className="agent-message-author">
                    {message.role === "assistant"
                      ? "PURVARAKSHA"
                      : "You"}
                  </div>

                  <div className="agent-message-bubble">

                    {message.title && (
                      <h3>{message.title}</h3>
                    )}

                    <p>{message.text}</p>

                    {message.evidence?.length > 0 && (

                      <div className="agent-evidence">

                        <div className="agent-evidence-heading">
                          <Activity size={16}/>
                          Response evidence and details
                        </div>

                        {message.evidence.map((item, index) => (
                          <div
                            key={`${item.label}-${index}`}
                            className="agent-evidence-row"
                          >
                            <span>{item.label}</span>
                            <strong>{item.value}</strong>
                          </div>
                        ))}

                      </div>

                    )}

                  </div>

                  {message.role === "assistant" && (

                    <button
                      type="button"
                      className="agent-copy-button"
                      onClick={() => copyMessage(message)}
                    >
                      {copied === message.id
                        ? <Check size={14}/>
                        : <Copy size={14}/>}

                      {copied === message.id
                        ? "Copied"
                        : "Copy response"}
                    </button>

                  )}

                </div>

              </div>

            ))}

            {busy && (
              <div className="agent-processing" role="status">
                <Activity size={18}/>
                Processing your question...
              </div>
            )}

            <div ref={endRef}/>

          </div>

          {copied === "failed" && (
            <p className="agent-copy-error" role="status">
              Clipboard unavailable. Select and copy the response manually.
            </p>
          )}

          <form
            className="agent-composer"
            onSubmit={event => {
              event.preventDefault();
              sendMessage();
            }}
          >

            <div className="agent-input-wrap">

              <textarea
                ref={inputRef}
                value={input}
                maxLength={MAX_QUERY_LENGTH}
                rows={2}
                aria-label="Ask the surveillance assistant"
                placeholder="Ask about your AMR dataset..."
                onChange={event =>
                  setInput(event.target.value)
                }
                onKeyDown={event => {
                  if (
                    event.key === "Enter" &&
                    !event.shiftKey &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault();
                    sendMessage();
                  }
                }}
              />

              <button
                type="submit"
                className="agent-send-button"
                disabled={busy || !normalizeQuery(input)}
                aria-label="Send question"
              >
                <Send size={20}/>
              </button>

            </div>

            <div className="agent-composer-footer">
              <span>
                Enter to send | Shift + Enter for new line
              </span>

              <span>
                {input.length}/{MAX_QUERY_LENGTH}
              </span>
            </div>

          </form>

        </article>

      </div>

      <article className="dataset-integration-card">

        <div className="dataset-metric-icon">
          <Bot size={24}/>
        </div>

        <div>
          <h3>AI agent integration readiness</h3>

          <p>
            The chat interface supports local analysis and backend API communication. Provider configuration and complete analytical tool integration remain dependent on the backend.
          </p>
        </div>

        <span className="integration-pending">
          {connectionState === "connected" ? "API connected" : "API unavailable"}
        </span>

      </article>

    </section>
  );
}

