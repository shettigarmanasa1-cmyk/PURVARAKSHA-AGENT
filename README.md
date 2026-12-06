# PURVARAKSHA AGENT

### AI-Based AMR Early-Warning and Surveillance System

Developed for the Homingo AI Agent Hackathon.

---

## Project Overview

PURVARAKSHA AGENT is an AI-assisted antimicrobial resistance (AMR)
surveillance and early-warning platform designed to investigate
resistance patterns, identify emerging risks and support public-health
surveillance.

The system combines data engineering, agentic investigation,
machine learning, statistical analysis, explainable early warnings
and an interactive dashboard.

## Problem Statement

Antimicrobial resistance is a growing global public-health challenge.
Traditional surveillance reports are often difficult to analyse manually.

PURVARAKSHA AGENT aims to simplify AMR data investigation, identify
emerging resistance patterns and provide evidence-based insights
through an interactive analytical platform.

## Objectives

- Simplify antimicrobial resistance data analysis.
- Support automated AMR surveillance investigations.
- Identify resistance trends and unusual patterns.
- Provide explainable risk assessments and early-warning alerts.
- Integrate analytical tools with an AI investigation agent.
- Present surveillance information through an interactive dashboard.
- Maintain data provenance, transparency and responsible AI practices.

## Key Features

### Data Engineering

- CSV and Excel dataset processing.
- Data cleaning and standardisation.
- Missing-value and duplicate-record detection.
- Dataset validation and quality assessment.
- Research data provenance and suitability assessment.

### AI Investigation Agent

- Natural-language surveillance questions.
- Google Gemini integration.
- Analytical tool calling.
- Evidence-based response generation.
- Dataset discovery and investigation.
- Rule-based fallback when Gemini is unavailable.

### Machine Learning and Analytics

- Resistance and susceptibility calculations.
- Antibiogram generation.
- Historical trend analysis.
- Resistance forecasting.
- Anomaly detection.
- Risk assessment and explainable early-warning alerts.

### Frontend and Dashboard

- Responsive Emerald-themed interface.
- Light and dark modes.
- Interactive surveillance dashboard.
- Dataset upload and preview.
- Resistance visualisations and antibiograms.
- Forecasting and early-warning pages.
- AI investigation chat interface.
- Report generation and export.

## System Architecture

```mermaid
flowchart TD
    A[AMR Data Sources] --> B[Data Engineering]
    B --> C[Validation and Compatibility Assessment]
    C --> D[Supported Dataset Repository]
    D --> E[AI Investigation Agent]
    E --> F[Analytical and ML Tools]
    F --> E
    E --> G[Evidence and Risk Assessment]
    G --> H[FastAPI Backend]
    H --> I[React Frontend]
    J[Local Dataset Upload] --> I
    I --> K[Local Prototype Analytics]
    I --> L[Dashboard and Reports]
```

## Technologies Used

| Category | Technologies |
|----------|-------------|
| Frontend | React, Vite, JavaScript, Tailwind CSS |
| UI Components | Lucide React |
| API Communication | Axios, FastAPI, Uvicorn |
| Data Processing | Pandas, NumPy, OpenPyXL |
| File Processing | Papa Parse, read-excel-file |
| Machine Learning | Scikit-learn, SciPy |
| AI Provider | Google Gemini |
| Validation | Pydantic |
| Testing | Pytest, Node.js Test Runner |
| Version Control | Git, GitHub |
| Development | Visual Studio Code |

## Repository Structure

```text
PURVARAKSHA-AGENT/
|
|-- agent/                  AI investigation agent
|-- backend/                Backend API
|-- data_engineering/       Data processing and validation
|-- ml_risk/                ML analytics and risk assessment
|-- frontend/               React dashboard and interface
|-- tests/                  Backend automated tests
|-- docs/                   Project documentation
|-- requirements-integrated.txt
|-- .env.example
|-- README.md
```

---

# Installation and Execution Guide

## Prerequisites

Install the following software before running the project:

- Python 3.11 (tested integration environment)
- Node.js compatible with the frontend package requirements
- npm
- Git
- Visual Studio Code (optional)
- Authorised Google Gemini API key (optional for fallback demonstration)

The following instructions use Windows PowerShell.

## Step 1 - Clone the Repository

```powershell
git clone https://github.com/shettigarmanasa1-cmyk/PURVARAKSHA-AGENT.git
cd PURVARAKSHA-AGENT
```

## Step 2 - Create a Python Virtual Environment

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

## Step 3 - Install Backend Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-integrated.txt
```

## Step 4 - Configure the AI Provider (Optional)

Refer to `.env.example` for supported environment variables.

An authorised Gemini API key may be configured locally using the
supported environment variable.

Never commit API keys, passwords or private credentials to GitHub.

The current prototype supports rule-based analytical fallback
when live Gemini reasoning is unavailable.

## Step 5 - Start the Backend Server

In the first terminal, run:

```powershell
$env:PURVARAKSHA_DEMO_MODE="1"
python -m uvicorn ml_risk.api:app --host 127.0.0.1 --port 8000
```

Keep this terminal running.

Backend URL:

http://127.0.0.1:8000

Backend health verification:

http://127.0.0.1:8000/health

Interactive API documentation:

http://127.0.0.1:8000/docs

## Step 6 - Install Frontend Dependencies

Open a second terminal inside the repository.

```powershell
cd frontend
npm.cmd install
```

## Step 7 - Start the Frontend Server

```powershell
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

Keep this terminal running.

## Step 8 - Open the Application

Open the following URL in a web browser:

http://127.0.0.1:5173

Both frontend and backend servers must remain running for the
integrated backend demonstration.

---

## How to Use the Application

1. Open the PURVARAKSHA AGENT website.
2. Explore the home page and surveillance dashboard.
3. Navigate to Dataset Management.
4. Upload a bundled synthetic sample dataset.
5. Review dataset quality and validation information.
6. Open Resistance Analytics.
7. Explore resistance percentages and antibiograms.
8. Navigate to Forecasting.
9. Review historical trends and anomaly indicators.
10. Open Early Warnings.
11. Explore the available risk assessments.
12. Open the AI Agent page.
13. Select backend agent mode and the available server dataset.
14. Ask a surveillance-related question.
15. Review the analytical response and supporting evidence.
16. Navigate to Reports and explore export options.

Bundled demonstration datasets are available in:

```text
frontend/public/samples/
```

### Example Agent Questions

- What is the resistance pattern in this dataset?
- Which resistance trends are observed?
- What are the available surveillance datasets?
- Are there unusual resistance patterns?
- Summarise the available AMR evidence.

Complex natural-language interpretation depends on provider
availability and the supported analytical capabilities.

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | /health | Backend health and provider status |
| GET | /api/agent/capabilities | Available analytical capabilities |
| GET | /api/agent/datasets | Available backend datasets |
| GET | /api/agent/datasets/{dataset_id} | Dataset information |
| POST | /api/agent/chat | Submit surveillance questions |
| GET | /docs | Interactive API documentation |

## Research Data Sources

Research data collection and assessment work includes:

- WHO Global Antimicrobial Resistance and Use Surveillance System (GLASS).
- ICMR Antimicrobial Resistance Surveillance Network (AMRSN).
- NCDC National AMR Surveillance Network (NARS-Net).
- Bacterial and Viral Bioinformatics Resource Center (BV-BRC).

Research datasets are subject to source-specific permissions,
data compatibility and scientific validation requirements.

Private and restricted datasets are not required to run the
bundled synthetic demonstration.

## Testing and Verification

The following results were recorded during team integration:

| Verification | Result |
|--------------|--------|
| Backend automated tests | 1,888 passed |
| Frontend automated tests | 153 passed |
| Total automated tests | 2,041 passed |
| Frontend production build | Successful |
| Connected ML analytical tools | 6 |
| Backend dataset retrieval | Verified |
| Frontend-backend communication | Verified |
| Synthetic analytical response | Verified |
| Rule-based fallback | Verified |

### Run Backend Tests

From the repository root with the virtual environment activated:

```powershell
python -m pytest
```

### Run Frontend Tests

```powershell
cd frontend
node --test
```

### Build the Frontend

```powershell
npm.cmd run build
```

Automated software tests establish implementation behaviour,
not real-world clinical accuracy.

## Real-World Model Performance

The Machine Learning and Risk Analysis module was evaluated using
actual historical antimicrobial resistance surveillance data.

Synthetic datasets were not used for this performance evaluation.

### Evaluation Dataset

| Evaluation Parameter | Details |
|----------------------|---------|
| Research datasets | 8 |
| Total research records | 8,506 |
| Forecasting test observations | 35 |
| Evaluation data | Actual historical AMR data |
| Synthetic data used for performance evaluation | No |
| Member 3 automated tests | 129 passed |

### Historical Forecasting Results

| Performance Metric | Result |
|--------------------|--------|
| Predictions within 5 percentage points of actual resistance | 91.43% |
| Predictions within 10 percentage points of actual resistance | 97.14% |
| Mean Absolute Error (MAE) | 2.44 percentage points |
| Root Mean Squared Error (RMSE) | 4.30 percentage points |
| Weighted Absolute Percentage Error (WAPE) | 5.03% |

### Interpretation of Results

The forecasting evaluation demonstrated that 91.43% of predictions
were within five percentage points of the observed antimicrobial
resistance values, while 97.14% were within ten percentage points.

The mean absolute forecasting error was 2.44 percentage points,
with a weighted absolute percentage error of 5.03%.

These results demonstrate promising historical forecasting
performance within the evaluated research scope.

They do not represent overall AI agent accuracy, clinical accuracy,
diagnostic accuracy or independently validated production performance.

The evaluation results were reported by Member 3 and are based on
35 forecasting test observations.

### Research Agent Integration

Four research tools have been developed to support retrieval of
the actual model evaluation results through the AI investigation agent:

| Research Tool | Purpose |
|---------------|---------|
| get_research_evaluation_summary | Retrieve historical evaluation results |
| get_research_model_comparison | Retrieve model comparison results |
| get_research_error_analysis | Retrieve forecasting error analysis |
| get_research_limitations | Retrieve evaluation limitations |

The research adapter has been implemented and merged into the
main project codebase.

Final registration and live execution of these research tools
through the AI agent remain pending.

Integration documentation:

[Member 3 Research Agent Handover](docs/member3/agent_research_handover.md)

### Evaluation Transparency

- Historical forecasting performance is separate from AI agent accuracy.
- Automated software test results are separate from model performance.
- Research dataset evaluation is separate from the synthetic live demo.
- Further independent scientific and clinical validation is required.

---

## Team Contributions

| Member | Responsibility |
|--------|----------------|
| Member 1 | Data Collection, Microbiology and Data Engineering |
| Member 2 | AI Agent and Agentic Investigation |
| Member 3 | Machine Learning and Risk Analysis |
| Member 4 | Frontend, Dashboard and Team Integration |

## Current Limitations

- Live Gemini reasoning has not been successfully verified.
- The integrated demonstration uses synthetic surveillance data.
- Rule-based fallback is available for supported analytical questions.
- Authorised real-data execution requires further compatibility
  assessment and scientific validation.
- Research evaluation tools require final agent registration.
- Dashboard analytical pages include preliminary local calculations
  rather than complete backend ML integration.
- Fresh-clone execution should be independently verified.
- The system has not been clinically validated.

## Future Scope

- Integration of authorised real-world surveillance datasets.
- Further evaluation of forecasting and anomaly detection models.
- Complete backend-driven dashboard analytics.
- Improved natural-language investigation.
- Extended research-tool integration.
- Secure institutional deployment.
- Continuous surveillance and early-warning monitoring.

## Responsible AI and Disclaimer

PURVARAKSHA AGENT is a research and educational prototype
for antimicrobial resistance surveillance and early-warning analysis.

It is not intended for individual patient diagnosis,
antibiotic prescription or clinical treatment decisions.

Synthetic demonstration results must not be interpreted
as actual surveillance findings.

## Hackathon Details

- Event: Homingo AI Agent Hackathon
- Project: PURVARAKSHA AGENT
- Domain: Artificial Intelligence and Public Health
- Application: Antimicrobial Resistance Surveillance

---

**PURVARAKSHA AGENT**

Detect emerging resistance. Enable early action.
