"""Synthetic dataset for data integration testing."""

from agent.data_repository import DatasetRepository


def build_demo_payload() -> dict:

    records = []

    pairs = [
        ("Escherichia coli", "Ciprofloxacin", 20),
        ("Klebsiella pneumoniae", "Amikacin", 10),
    ]

    for month in range(1, 4):

        for bacteria, antibiotic, base in pairs:

            resistant = base + month * 5

            records.append({
                "period": f"2026-{month:02d}-01",
                "bacteria": bacteria,
                "antibiotic": antibiotic,
                "location": "Demo Region",
                "tested_count": 100,
                "resistant_count": resistant,
                "intermediate_count": 5,
                "susceptible_count": (
                    100 - resistant - 5
                ),
                "ast_standard": "CLSI",
            })

    return {
        "dataset_id": "integration_demo",
        "name": "Synthetic AMR Integration Dataset",
        "source": "Locally generated demonstration data",
        "is_synthetic": True,
        "records": records,
    }


def build_demo_repository():

    repository = DatasetRepository()

    repository.ingest(
        build_demo_payload()
    )

    return repository
