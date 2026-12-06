import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  House, LayoutDashboard, Database, Microscope,
  ChartNoAxesCombined, ShieldAlert, Bot, FileText,
  Menu, PanelLeftClose, PanelLeftOpen, X, Activity
} from "lucide-react";

import Logo from "../components/Logo";
import ThemeToggle from "../components/ThemeToggle";
import FloatingAssistant from "../components/FloatingAssistant";

const navigation = [
  { name: "Home", path: "/", icon: House },
  { name: "Overview", path: "/dashboard", icon: LayoutDashboard },
  { name: "Datasets", path: "/datasets", icon: Database },
  { name: "Resistance Analytics", path: "/analytics", icon: Microscope },
  { name: "Forecasting", path: "/forecasting", icon: ChartNoAxesCombined },
  { name: "Early Warnings", path: "/alerts", icon: ShieldAlert },
  { name: "AI Agent", path: "/agent", icon: Bot },
  { name: "Reports", path: "/reports", icon: FileText }
];

export default function MainLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const current = navigation.find(
    item => item.path === location.pathname
  )?.name || "Workspace";

  return (
    <div className="app-shell">
      {mobileOpen && (
        <button className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}/>
      )}

      <aside className={`sidebar ${collapsed ? "collapsed" : ""}
        ${mobileOpen ? "mobile-open" : ""}`}>

        <div className="brand">
          <Logo/>
          <div className="brand-copy">
            <strong>PURVARAKSHA<br/>AGENT</strong>
            <span>AMR INTELLIGENCE</span>
          </div>
          <button className="mobile-close"
            aria-label="Close sidebar"
            onClick={() => setMobileOpen(false)}>
            <X size={20}/>
          </button>
        </div>

        <div className="nav-heading">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map(({ name, path, icon: Icon }) => (
            <NavLink key={path}
              to={path}
              end={path === "/"}
              title={name}
              aria-label={name}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `nav-link ${isActive ? "active" : ""}`}>
              <Icon size={20} strokeWidth={1.8}/>
              <span>{name}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="workspace-icon"><Activity size={19}/></div>
          <div className="brand-copy">
            <strong>Research workspace</strong>
            <span>Prototype v1.0</span>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button desktop-toggle"
              aria-label="Toggle sidebar"
              aria-expanded={!collapsed}
              onClick={() => setCollapsed(!collapsed)}>
              {collapsed ? <PanelLeftOpen size={20}/> :
                <PanelLeftClose size={20}/>}
            </button>

            <button className="icon-button mobile-toggle"
              aria-label="Open navigation"
              onClick={() => setMobileOpen(true)}>
              <Menu size={22}/>
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <span>/</span>
              <strong>{current}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <div className="prototype-label">
              <span className="status-dot"/>Prototype
            </div>
            <ThemeToggle/>
          </div>
        </header>

        <main className="page-content" key={location.pathname}>
          <Outlet/>
        </main>

        <footer className="footer">
          Public-health surveillance only. Not for clinical diagnosis
          or antibiotic prescription.
        </footer>
      </div>

      <FloatingAssistant/>
    </div>
  );
}


