# PURVARAKSHA AGENT

## Member 1 - Data Engineering Integration Contract

Version: 1.0.0

Status: Proposed for team review.

## 1. Purpose

The data engineering layer provides controlled dataset
ingestion, validation, standardization, classification,
provenance, quality reporting and integration safeguards.

## 2. Main Python Interface

Module: data_engineering.data_service

Class: DataService

Available methods:

- get_service_status()
- list_data_sources()
- get_data_source(source_id)
- assess_dataframe(data, source_id="user_upload")
- assess_local_file(file_path, source_id="user_upload")
- get_synthetic_demo()

Local file assessment is intended for trusted local
paths. It is not a public upload endpoint.

## 3. Basic Usage

    from data_engineering.data_service import DataService

    service = DataService()
    status = service.get_service_status()
    catalog = service.list_data_sources()
    demo = service.get_synthetic_demo()

## 4. Member 2 - AI Agent

Use DataService and DataTools for controlled dataset
information and synthetic demonstration data.

Data tools module: data_engineering.data_tools

The synthetic payload conforms to the existing
AMRDataset contract.

Do not automatically ingest actual research datasets.

Tool registration and live agent integration require
coordination with the AI agent owner.

## 5. Member 3 - ML and Risk Analysis

The synthetic demonstration contains six fictional
monthly aggregate S/I/R records.

These records support technical integration testing,
not scientific model validation.

The eight research datasets require evidence-specific
analytical interfaces.

Do not manufacture missing S/I/R counts, interpolate
annual records into monthly observations, or perform
unsupported MIC and zone conversions.

## 6. Member 4 - Frontend

Suggested dashboard information:

- Dataset source
- Evidence type
- Dataset validation status
- Record count
- Reporting frequency
- Agent compatibility
- Quality report
- Authorization status
- Scientific validation status
- Analytical restrictions
- Synthetic demonstration indicator

Backend endpoints must be agreed with Member 2.

The frontend must distinguish fictional demo records
from actual research inventory metadata.

## 7. Research Reporting Interface

Module: data_engineering.research_report

Available functions:

- build_research_dataset_report(dataset_id)
- build_all_research_reports()
- build_research_integration_report()

These reports contain metadata only.

## 8. Research Inventory

Previously verified datasets: 8

Previously verified research records: 8506

Sources:

- BV-BRC: 6796 records
- WHO GLASS: 341 records
- ICMR AMRSN: 798 records
- NCDC NARS-Net: 571 records

Research record counts are not unique patient counts.

All eight datasets remain incompatible with the
current agent contract based on previous assessment.

## 9. Local Integration Package

Location:

data/local/reports/member1_integration_package.json

The package contains service status, dataset catalog,
synthetic demonstration records, research metadata
and proposed team integration responsibilities.

It does not contain actual research dataset records.

The package is excluded from Git tracking.

## 10. Pending Requirements

- Source data reuse authorization
- Previously developed code reuse authorization
- Scientific and microbiological validation
- Agreement on evidence-specific interfaces
- Live AI agent integration
- Live ML integration
- Backend and frontend integration
- Public upload security and resource limits
- Final team-level regression testing

## 11. Safety Restrictions

The system is intended for AMR surveillance research.

It must not diagnose individual patients, prescribe
antibiotics or claim clinical validation.

No real-data production approval is granted.

No actual dataset transfer or repository ingestion
has been performed during integration preparation.