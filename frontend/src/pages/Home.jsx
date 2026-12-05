import { Link } from "react-router-dom";
import {
  ArrowUpRight, ArrowRight, Database, Microscope,
  ChartNoAxesCombined, ShieldAlert, Bot,
  LayoutDashboard, Sparkles
} from "lucide-react";
import Logo from "../components/Logo";

const features = [
  {
    title: "Data Intelligence",
    description: "Upload and validate surveillance datasets.",
    icon: Database, path: "/datasets", color: "cyan"
  },
  {
    title: "Resistance Analytics",
    description: "Explore resistance and susceptibility patterns.",
    icon: Microscope, path: "/analytics", color: "violet"
  },
  {
    title: "Predictive Surveillance",
    description: "Investigate trends, forecasts and anomalies.",
    icon: ChartNoAxesCombined, path: "/forecasting", color: "cyan"
  },
  {
    title: "Early Warnings",
    description: "Review risks and explainable surveillance alerts.",
    icon: ShieldAlert, path: "/alerts", color: "orange"
  },
  {
    title: "AI Surveillance Agent",
    description: "Investigate AMR using natural-language questions.",
    icon: Bot, path: "/agent", color: "violet"
  },
  {
    title: "Surveillance Overview",
    description: "Monitor key indicators and analytical results.",
    icon: LayoutDashboard, path: "/dashboard", color: "cyan"
  }
];

export default function Home() {
  return (
    <div className="home-page">
      <section className="hero">
        <div className="hero-content">
          <div className="eyebrow">
            <Sparkles size={15}/>
            NEXT-GENERATION AMR INTELLIGENCE
          </div>

          <h1>
            Detect emerging resistance.<br/>
            <span>Enable early action.</span>
          </h1>

          <p>
            AI-powered antimicrobial resistance surveillance,
            intelligent investigation and explainable early warnings.
          </p>

          <div className="hero-actions">
            <Link to="/dashboard" className="primary-button">
              Explore dashboard <ArrowRight size={18}/>
            </Link>

            <Link to="/agent" className="secondary-button">
              <Bot size={18}/> Ask AI Agent
            </Link>
          </div>
        </div>

        <div className="hero-visual" aria-hidden="true">
          <div className="orbit orbit-one"/>
          <div className="orbit orbit-two"/>
          <div className="orbit orbit-three"/>
          <div className="orbit-node node-one"/>
          <div className="orbit-node node-two"/>
          <div className="orbit-node node-three"/>
          <div className="hero-logo"><Logo size={116}/></div>
        </div>
      </section>

      <section className="section-heading">
        <div>
          <span>YOUR WORKSPACE</span>
          <h2>Surveillance modules</h2>
        </div>
        <small>06 modules</small>
      </section>

      <div className="feature-grid">
        {features.map(({title, description, icon: Icon, path, color}) => (
          <Link className="feature-card" to={path} key={title}>
            <div className="feature-top">
              <div className={`feature-icon ${color}`}>
                <Icon size={23} strokeWidth={1.8}/>
              </div>
              <ArrowUpRight size={19} className="feature-arrow"/>
            </div>
            <h3>{title}</h3>
            <p>{description}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}


