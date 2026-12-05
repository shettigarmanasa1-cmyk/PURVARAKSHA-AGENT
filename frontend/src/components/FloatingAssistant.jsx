import { useState } from "react";
import { Bot, X, ArrowUpRight, Sparkles } from "lucide-react";
import { useNavigate } from "react-router-dom";

const suggestions = [
  "Analyse resistance patterns",
  "Investigate unusual trends",
  "Explain early-warning alerts"
];

export default function FloatingAssistant() {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  function openAgent(question = "") {
    navigate("/agent", { state: { question } });
    setOpen(false);
  }

  return (
    <div className="floating-assistant">
      {open && (
        <section className="assistant-panel"
          aria-label="AI assistant quick access">
          <div className="assistant-header">
            <div className="assistant-avatar"><Bot size={23}/></div>
            <div>
              <strong>PURVARAKSHA AI</strong>
              <small>Surveillance assistant</small>
            </div>
            <button className="icon-button"
              aria-label="Close assistant"
              onClick={() => setOpen(false)}>
              <X size={18}/>
            </button>
          </div>

          <div className="assistant-body">
            <Sparkles size={24} className="accent-icon"/>
            <h3>What would you like to investigate?</h3>
            <p>Choose a topic to open the AI workspace.</p>

            {suggestions.map(question => (
              <button className="suggestion-button"
                key={question}
                onClick={() => openAgent(question)}>
                {question}<ArrowUpRight size={15}/>
              </button>
            ))}

            <button className="primary-button"
              onClick={() => openAgent()}>
              Open AI workspace
            </button>

            <small className="muted">
              AI responses require backend integration.
            </small>
          </div>
        </section>
      )}

      <button
        className="assistant-launcher"
        aria-label={open ? "Close AI assistant" : "Open AI assistant"}
        aria-expanded={open}
        onClick={() => setOpen(!open)}>
        {open ? <X size={25}/> : <Bot size={27}/>}
      </button>
    </div>
  );
}

