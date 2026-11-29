"""Validated in-memory dataset repository."""

from agent.data_contract import AMRDataset


class DatasetNotFoundError(LookupError):
    """Requested dataset is unavailable."""


class DatasetRepository:

    def __init__(self):

        self._datasets: dict[str, AMRDataset] = {}

    def add(self, dataset: AMRDataset):

        if not isinstance(dataset, AMRDataset):

            raise TypeError(
                "Expected a validated AMRDataset."
            )

        # Revalidate before accepting data.

        validated = AMRDataset.model_validate(
            dataset.model_dump()
        )

        if validated.dataset_id in self._datasets:

            raise ValueError(
                "Dataset ID already exists."
            )

        self._datasets[
            validated.dataset_id
        ] = validated

    def ingest(self, payload: dict) -> AMRDataset:

        dataset = AMRDataset.model_validate(
            payload
        )

        self.add(dataset)

        return dataset

    def get(self, dataset_id: str) -> AMRDataset:

        if dataset_id not in self._datasets:

            raise DatasetNotFoundError(
                "Selected dataset was not found."
            )

        return self._datasets[dataset_id]

    def exists(self, dataset_id: str) -> bool:

        return dataset_id in self._datasets

    def list_datasets(self) -> list[dict]:

        return [
            {
                "dataset_id": dataset.dataset_id,
                "name": dataset.name,
                "source": dataset.source,
                "is_synthetic": dataset.is_synthetic,
                "total_records": len(dataset.records),
            }
            for dataset in self._datasets.values()
        ]
