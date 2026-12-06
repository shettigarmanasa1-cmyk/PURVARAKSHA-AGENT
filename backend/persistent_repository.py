import json
import sqlite3
from pathlib import Path
from agent.data_repository import DatasetRepository

class PersistentDatasetRepository(DatasetRepository):
    def __init__(self):
        super().__init__()
        path = Path("data/local/platform/datasets.sqlite3")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path

        with sqlite3.connect(self.path) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS datasets "
                "(dataset_id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            rows = db.execute("SELECT payload FROM datasets").fetchall()

        for (payload,) in rows:
            super().add(
                self._validate(json.loads(payload))
            )

    def _validate(self, payload):
        from agent.data_contract import AMRDataset
        return AMRDataset.model_validate(payload)

    def add(self, dataset):
        super().add(dataset)

        if dataset.is_synthetic:
            with sqlite3.connect(self.path) as db:
                db.execute(
                    "INSERT OR REPLACE INTO datasets VALUES (?, ?)",
                    (dataset.dataset_id, dataset.model_dump_json())
                )
