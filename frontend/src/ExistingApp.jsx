import Reports from "./pages/Reports";

import EarlyWarnings from "./pages/EarlyWarnings";
import "./styles/risk.css";

import Forecasting from "./pages/Forecasting";
import "./styles/forecast.css";

import ResistanceAnalytics from "./pages/ResistanceAnalytics";
import "./styles/analytics.css";

import DatasetManagement from "./pages/DatasetManagement";

import { BrowserRouter, Routes, Route } from "react-router-dom";
import MainLayout from "./layouts/MainLayout";
import Home from "./pages/Home";
import Dashboard from "./pages/Dashboard";
import Agent from "./pages/Agent";
import ModulePage from "./components/ModulePage";

const modules = [
  
  
  
  
  
];

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<MainLayout/>}>
            <Route path="forecasting" element={<Forecasting/>}/>
            <Route path="alerts" element={<EarlyWarnings/>}/>
            <Route path="reports" element={<Reports/>}/>

            <Route path="analytics" element={<ResistanceAnalytics/>}/>

            <Route path="datasets" element={<DatasetManagement/>}/>

          <Route index element={<Home/>}/>
          <Route path="dashboard" element={<Dashboard/>}/>
          <Route path="agent" element={<Agent/>}/>

          {modules.map(module => (
            <Route key={module.path}
              path={module.path}
              element={<ModulePage {...module}/>}/>
          ))}

          <Route path="*" element={
            <ModulePage title="Page not found"
              description="Select a module from the sidebar."/>
          }/>
        </Route>
      </Routes>
    </BrowserRouter>
  );
}






