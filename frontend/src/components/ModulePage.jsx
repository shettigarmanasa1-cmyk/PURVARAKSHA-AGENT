import { Construction } from "lucide-react";

export default function ModulePage({ title, description }) {
  return (
    <section>
      <div className="page-heading">
        <span>PURVARAKSHA INTELLIGENCE</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>

      <div className="module-placeholder">
        <div className="feature-icon">
          <Construction size={30} />
        </div>
        <h2>Module under development</h2>
        <p>
          This workspace will display analytical results
          after development and integration.
        </p>
      </div>
    </section>
  );
}

