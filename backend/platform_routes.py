from fastapi import HTTPException
from pydantic import ValidationError
from ml_risk.handlers import build_ml_handlers
from ml_risk.antibiogram import calculate_antibiogram

def register_platform_routes(app, repository):
    handlers = build_ml_handlers()
    handlers["calculate_antibiogram"] = calculate_antibiogram

    @app.post("/api/platform/datasets")
    def ingest_dataset(payload: dict):
        try:
            dataset = repository.ingest(payload)
            return {
                "status": "accepted",
                "dataset_id": dataset.dataset_id,
                "total_records": len(dataset.records),
                "is_synthetic": dataset.is_synthetic,
            }
        except (ValueError, ValidationError) as exc:
            raise HTTPException(status_code=422, detail=str(exc))

    @app.post("/api/platform/analytics/{dataset_id}/{tool_name}")
    def run_analysis(dataset_id: str, tool_name: str):
        if tool_name not in handlers:
            raise HTTPException(status_code=404, detail="Unknown analytical tool")
        try:
            dataset = repository.get(dataset_id)
        except LookupError:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return handlers[tool_name](dataset=dataset, question="")


    @app.get("/api/platform/research/{tool_name}")
    def research_evidence(tool_name: str):
        from ml_risk.research_agent_adapter import execute_research_tool

        allowed = {
            "get_research_evaluation_summary",
            "get_research_model_comparison",
            "get_research_error_analysis",
            "get_research_limitations",
        }

        if tool_name not in allowed:
            raise HTTPException(status_code=404, detail="Unknown research tool")

        return execute_research_tool(tool_name, {})

    @app.get("/api/platform/report/{dataset_id}")
    def platform_report(dataset_id: str):
        try:
            dataset = repository.get(dataset_id)
        except LookupError:
            raise HTTPException(status_code=404, detail="Dataset not found")

        return {
            "dataset_id": dataset.dataset_id,
            "source": dataset.source,
            "is_synthetic": dataset.is_synthetic,
            "clinical_validation": False,
            "analyses": {
                name: handler(dataset=dataset, question="")
                for name, handler in handlers.items()
            },
        }

    return app
