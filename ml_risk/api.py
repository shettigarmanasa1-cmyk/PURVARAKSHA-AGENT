"""Integrated API entrypoint without replacing Member 2's API."""

import json
import os

from pathlib import Path

from backend.agent_api import create_app
from agent.data_repository import DatasetRepository
from ml_risk.handlers import build_ml_handlers
from ml_risk.demo import build_extended_demo


def create_integrated_app(
    repository=None,
    llm_service=None,
):
    if repository is None:
        repository = DatasetRepository()

        dataset_path = os.getenv(
            "PURVARAKSHA_DATASET_JSON"
        )

        if dataset_path:
            payload = json.loads(
                Path(dataset_path).read_text(
                    encoding="utf-8-sig"
                )
            )

            repository.ingest(payload)

        elif os.getenv(
            "PURVARAKSHA_DEMO_MODE", "0"
        ) == "1":

            dataset = build_extended_demo()

            repository.ingest(
                dataset.model_dump(mode="json")
            )

    return create_app(
        repository=repository,
        handlers=build_ml_handlers(),
        llm_service=llm_service,
    )


app = create_integrated_app()
