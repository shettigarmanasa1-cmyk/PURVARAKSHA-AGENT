import { useEffect, useState } from "react";
import { Sun, Moon } from "lucide-react";

export default function ThemeToggle() {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem("purvaraksha-theme") === "light"
        ? "light" : "dark";
    } catch {
      return "dark";
    }
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("purvaraksha-theme", theme);
    } catch {
      // Theme remains available for the current session.
    }
  }, [theme]);

  return (
    <button
      className="icon-button theme-toggle"
      aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
      title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
      onClick={() => setTheme(t => t === "dark" ? "light" : "dark")}
    >
      {theme === "dark" ? <Sun size={19}/> : <Moon size={19}/>}
    </button>
  );
}

