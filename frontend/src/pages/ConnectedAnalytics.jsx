
import { useEffect, useState } from "react";
import {
  Activity, ShieldAlert, ShieldCheck, AlertTriangle,
  TrendingUp, Database, Microscope, BellRing
} from "lucide-react";
import { runBackendAnalysis } from "../services/platformService";

const tools = {
  resistance: ["calculate_resistance", "calculate_antibiogram"],
  forecast: ["calculate_resistance", "analyze_trends",
             "forecast_resistance", "detect_anomalies"],
  risk: ["assess_risk", "get_early_warnings"]
};

const pct = n => Number.isFinite(n) ? `${n.toFixed(2)}%` : "N/A";
const num = n => Number.isFinite(n) ? n.toFixed(2) : "N/A";
const rows = result => result?.results || [];
const keyOf = r => JSON.stringify([
  r.bacteria, r.antibiotic, r.location, r.ast_standard
]);

function Metric({label, value, detail, Icon = Activity}) {
  return (
    <article className="forecast-metric">
      <div className="forecast-metric-top">
        <span>{label}</span>
        <div className="dataset-metric-icon"><Icon size={21}/></div>
      </div>
      <strong>{value}</strong>
      <small>{detail}</small>
    </article>
  );
}

function Panel({title, children}) {
  return (
    <article className="dataset-card">
      <div className="dataset-card-header">
        <div><h2>{title}</h2></div>
      </div>
      <div style={{
        padding: "20px 24px",
        display: "flex",
        flexDirection: "column",
        gap: "16px",
        lineHeight: 1.65,
        minWidth: 0
      }}>
        {children}
      </div>
    </article>
  );
}

function Table({headers, data}) {
  return (
    <div style={{overflowX:"auto"}}>
      <table style={{width:"100%", borderCollapse:"collapse"}}>
        <thead>
          <tr>{headers.map(h => (
            <th key={h} style={{padding:12,textAlign:"left"}}>{h}</th>
          ))}</tr>
        </thead>
        <tbody>
          {data.map((row,i) => (
            <tr key={i} style={{borderTop:"1px solid #94a3b833"}}>
              {row.map((cell,j) => (
                <td key={j} style={{padding:12}}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!data.length && <p>No available results.</p>}
    </div>
  );
}

function TrendGraph({history, prediction}) {
  const points = history.map(r => ({
    period:r.period,
    rate:r.resistance_percentage
  }));

  if (!points.length) return <p>No historical observations.</p>;

  const hasForecast = Number.isFinite(
    prediction?.predicted_resistance_percentage
  );

  const all = hasForecast ? [...points,{
    period:prediction.forecast_period,
    rate:prediction.predicted_resistance_percentage
  }] : points;

  const x = i => 65 + i * 785 / Math.max(1,all.length-1);
  const y = rate => 25 + (100-rate)*2.5;

  return (
    <div style={{overflowX:"auto"}}>
      <svg viewBox="0 0 900 340" style={{width:"100%",minWidth:550}}>
        {[0,25,50,75,100].map(v => (
          <g key={v}>
            <line x1="65" x2="850" y1={y(v)} y2={y(v)}
              stroke="currentColor" opacity=".12"/>
            <text x="48" y={y(v)+4} textAnchor="end"
              fill="currentColor" fontSize="12">{v}%</text>
          </g>
        ))}

        <polyline
          points={points.map((p,i)=>`${x(i)},${y(p.rate)}`).join(" ")}
          fill="none" stroke="#16805d" strokeWidth="3"/>

        {hasForecast && (
          <line x1={x(points.length-1)}
            y1={y(points.at(-1).rate)}
            x2={x(points.length)}
            y2={y(all.at(-1).rate)}
            stroke="#d97706" strokeWidth="3" strokeDasharray="8 6"/>
        )}

        {all.map((p,i)=>(
          <g key={`${p.period}-${i}`}>
            <circle cx={x(i)} cy={y(p.rate)} r="5"
              fill={i>=points.length?"#d97706":"#16805d"}>
              <title>{p.period}: {pct(p.rate)}</title>
            </circle>
            <text x={x(i)} y={y(p.rate)-12} textAnchor="middle"
              fill="currentColor" fontSize="12">{pct(p.rate)}</text>
            <text x={x(i)} y="303" textAnchor="middle"
              fill="currentColor" fontSize="11">{p.period}</text>
          </g>
        ))}
      </svg>
      <div className="forecast-legend">
        <span><i className="historical"/>Observed resistance</span>
        {hasForecast && <span><i className="predicted"/>Backend forecast</span>}
      </div>
    </div>
  );
}

export default function ConnectedAnalytics({dataset,mode}) {
  const id = dataset.backendDatasetId;
  const [results,setResults] = useState({});
  const [loading,setLoading] = useState(true);
  const [error,setError] = useState("");
  const [selection,setSelection] = useState("");

  useEffect(()=>{
    let active = true;
    setLoading(true);
    setError("");
    setResults({});
    setSelection("");

    Promise.all(tools[mode].map(async tool => [
      tool, await runBackendAnalysis(id,tool)
    ])).then(entries=>{
      if(active) setResults(Object.fromEntries(entries));
    }).catch(e=>{
      if(active) setError(e.message);
    }).finally(()=>{
      if(active) setLoading(false);
    });

    return ()=>{active=false;};
  },[id,mode]);

  const history = rows(results.calculate_resistance);
  const assessments = rows(results.assess_risk);
  const groups = [...new Map(
    [...history,...assessments].map(r=>[keyOf(r),r])
  ).entries()];

  const selected = selection || groups[0]?.[0] || "";
  const match = r => keyOf(r)===selected;

  const observed = history.filter(match)
    .sort((a,b)=>a.period.localeCompare(b.period));

  const latest = observed.at(-1);
  const trend = rows(results.analyze_trends).find(match);
  const prediction = rows(results.forecast_resistance).find(match);
  const anomaly = rows(results.detect_anomalies).find(match);
  const risk = assessments.find(match);
  const warnings = rows(results.get_early_warnings).filter(match);

  const counts = observed.reduce((a,r)=>({
    total:a.total+r.tested_count,
    R:a.R+r.resistant_count,
    S:a.S+r.susceptible_count,
    I:a.I+r.intermediate_count
  }),{total:0,R:0,S:0,I:0});

  const rate = n => counts.total ? n/counts.total*100 : null;

  const title = {
    resistance:"Resistance Analytics",
    forecast:"Forecasting & Trend Analysis",
    risk:"Risk Assessment & Early Warnings"
  }[mode];

  const banner = {
    resistance:"analytics-banner",
    forecast:"forecast-banner",
    risk:"risk-banner"
  }[mode];

  return (
    <section className={
      mode==="risk"?"risk-page":
      mode==="forecast"?"forecast-page":"analytics-page"
    } style={{display:"grid",gap:22}}>

      <header className={`dataset-banner ${banner}`}>
        <div>
          <span className="dataset-eyebrow">AMR SURVEILLANCE INTELLIGENCE</span>
          <h1>{title}</h1>
          <p>Explore surveillance evidence from connected analytical models.</p>
        </div>
        <Database size={42}/>
      </header>

      <article className="dataset-integration-card">
        <div className="dataset-metric-icon"><Activity size={24}/></div>
        <div>
          <h3>Backend analytical connection</h3>
          <p>{dataset.name}</p>
          <small>Synthetic demonstration only. Not clinical findings.</small>
        </div>
        <span style={{color:error?"#dc2626":"#16805d",fontWeight:700}}>
          {loading?"Connecting...":error?"Connection failed":"Backend connected"}
        </span>
      </article>

      {loading && <Panel title="Running analytical models">
        <p>Retrieving results from the backend...</p>
      </Panel>}

      {error && <div className="analytics-warning">{error}</div>}

      {!loading && !error && <>
        <Panel title="Analysis filters">
          <label style={{
            display: "block",
            fontSize: "14px",
            fontWeight: 600,
            lineHeight: 1.6
          }}>
            Surveillance group
            <select value={selected}
              onChange={e=>setSelection(e.target.value)}
              style={{
                display:"block",width:"100%",padding:12,
                marginTop:10,fontSize:"14px",minHeight:48,boxSizing:"border-box",border:"1px solid #94a3b866",
                borderRadius:8,background:"transparent",color:"inherit"
              }}>
              {groups.map(([key,r])=>(
                <option key={key} value={key}>
                  {r.bacteria} | {r.antibiotic} | {r.location} | {r.ast_standard}
                </option>
              ))}
            </select>
          </label>
        </Panel>

        {mode==="resistance" && <>
          <div className="forecast-metrics">
            <Metric label="Resistant" value={pct(rate(counts.R))}
              detail={`${counts.R} resistant`} Icon={ShieldAlert}/>
            <Metric label="Susceptible" value={pct(rate(counts.S))}
              detail={`${counts.S} susceptible`} Icon={ShieldCheck}/>
            <Metric label="Intermediate" value={pct(rate(counts.I))}
              detail={`${counts.I} intermediate`} Icon={AlertTriangle}/>
            <Metric label="Total tested" value={counts.total}
              detail={`${observed.length} reporting periods`} Icon={Database}/>
          </div>

          <Panel title="Resistance distribution">
            {[
              ["Resistant",counts.R,"#dc2626"],
              ["Susceptible",counts.S,"#16805d"],
              ["Intermediate",counts.I,"#d97706"]
            ].map(([label,n,color])=>(
              <div key={label} style={{margin:"18px 0"}}>
                <div style={{display:"flex",justifyContent:"space-between"}}>
                  <strong>{label}</strong><span>{pct(rate(n))}</span>
                </div>
                <div style={{height:14,borderRadius:8,background:"#94a3b833",
                  marginTop:8,overflow:"hidden"}}>
                  <div style={{height:"100%",width:`${rate(n)||0}%`,background:color}}/>
                </div>
              </div>
            ))}
          </Panel>

          <Panel title="Antibiogram">
            <Table headers={["Period","Pathogen","Antibiotic","R %","S %","I %"]}
              data={rows(results.calculate_antibiogram).filter(match).map(r=>[
                r.period,r.bacteria,r.antibiotic,
                <strong style={{
                  display:"inline-block",padding:"7px 12px",borderRadius:6,
                  color:r.resistance_percentage>=50?"#dc2626":"#16805d",
                  background:r.resistance_percentage>=50?"#dc262622":"#16805d22"
                }}>{pct(r.resistance_percentage)}</strong>,
                pct(r.susceptibility_percentage),
                pct(r.intermediate_percentage)
              ])}/>
          </Panel>

          <Panel title="Historical resistance">
            <TrendGraph history={observed}/>
          </Panel>
        </>}

        {mode==="forecast" && <>
          <div className="forecast-metrics">
            <Metric label="Latest resistance"
              value={pct(latest?.resistance_percentage)}
              detail={latest?.period} Icon={Activity}/>
            <Metric label="Overall change"
              value={`${num(trend?.change_percentage_points)} pp`}
              detail="First to latest period" Icon={TrendingUp}/>
            <Metric label="Model trend"
              value={trend?.direction||"Unavailable"}
              detail="Backend trend analysis"/>
            <Metric label="Unusual changes"
              value={anomaly?.status==="screened"?(anomaly.is_anomaly?1:0):"N/A"}
              detail="Historical anomaly screening" Icon={AlertTriangle}/>
          </div>

          <Panel title="Historical resistance and forecast">
            <TrendGraph history={observed} prediction={prediction}/>
            <p className="analytics-note">
              Exploratory forecasts only. Prediction intervals are unavailable.
            </p>
          </Panel>

          <Panel title="Model diagnostics">
            <Table headers={["Metric","Backend result"]} data={[
              ["Selected model",prediction?.model||"Unavailable"],
              ["Forecast period",prediction?.forecast_period||"Unavailable"],
              ["Predicted resistance",pct(prediction?.predicted_resistance_percentage)],
              ["Linear regression MAE",num(prediction?.evaluation?.linear_mae_pp)],
              ["Linear regression RMSE",num(prediction?.evaluation?.linear_rmse_pp)],
              ["Persistence baseline MAE",num(prediction?.evaluation?.baseline_mae_pp)],
              ["Persistence baseline RMSE",num(prediction?.evaluation?.baseline_rmse_pp)],
              ["Validation observations",prediction?.evaluation?.validation_points??"N/A"]
            ]}/>
          </Panel>

          <Panel title="Anomaly detection">
            <Table headers={["Period","Resistance","Z-score","Status"]}
              data={anomaly?[[
                anomaly.latest_period,
                pct(anomaly.latest_resistance_percentage),
                num(anomaly.z_score),
                anomaly.status!=="screened"?"Unassessed":
                  anomaly.is_anomaly?"Unusual increase":"Not flagged"
              ]]:[]}/>
          </Panel>
        </>}

        {mode==="risk" && <>
          <div className="forecast-metrics">
            {["Critical","High","Medium","Low","Unassessed"].map(level=>(
              <Metric key={level} label={`${level} risk`}
                value={assessments.filter(r=>r.risk_level===level).length}
                detail="Surveillance groups"
                Icon={level==="High"||level==="Critical"?ShieldAlert:ShieldCheck}/>
            ))}
          </div>

          <Panel title="Early warning monitor">
            {!warnings.length && <p>No warnings returned for this group.</p>}
            {warnings.map(w=>(
              <article key={w.alert_id} style={{
                padding:22,borderRadius:14,marginBottom:16,
                border:"1px solid #d9770666",
                borderLeft:"5px solid #d97706"
              }}>
                <div style={{display:"flex",alignItems:"center",gap:10}}>
                  <BellRing size={24} color="#d97706"/>
                  <strong style={{color:"#d97706"}}>{w.risk_level} priority</strong>
                </div>
                <h3>{w.bacteria} - {w.antibiotic}</h3>
                <p>{w.location} | {w.period}</p>
                <div className="forecast-metrics">
                  <Metric label="Observed resistance" value={pct(w.resistance_percentage)}/>
                  <Metric label="Tested count" value={w.tested_count}/>
                  <Metric label="Anomaly" value={w.anomaly_detected?"Flagged":"Not flagged"}/>
                </div>
                <p>{w.explanation}</p>
                <strong>Recommended action</strong>
                <p>{w.recommended_action}</p>
              </article>
            ))}
          </Panel>

          <Panel title="Detailed risk assessment">
            {risk ? <>
              <h3>{risk.risk_level} surveillance priority</h3>
              <Table headers={["Evidence","Result"]} data={[
                ["Latest period",risk.latest_period],
                ["Latest resistance",pct(risk.latest_resistance_percentage)],
                ["Tested count",risk.latest_tested_count],
                ["Previous period change",`${num(risk.previous_change_percentage_points)} pp`],
                ["95% confidence interval",
                  `${pct(risk.resistance_ci_95?.lower)} - ${pct(risk.resistance_ci_95?.upper)}`]
              ]}/>
              <ul>{(risk.reasons||[]).map((r,i)=><li key={i}>{r}</li>)}</ul>
            </>:<p>No assessment available.</p>}
          </Panel>
        </>}

        <Panel title="Scientific limitations">
          <p>Results are exploratory surveillance outputs, not patient-level predictions or treatment recommendations.</p>
          <ul>{[...new Set(Object.values(results).flatMap(r=>r.limitations||[]))]
            .map((r,i)=><li key={i}>{r}</li>)}</ul>
        </Panel>
      </>}
    </section>
  );
}
