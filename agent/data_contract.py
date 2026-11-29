"""Proposed standardized AMR surveillance data contract."""

from datetime import date
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class AMRRecord(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
    )

    period: date

    bacteria: str = Field(
        min_length=1,
        max_length=200,
    )

    antibiotic: str = Field(
        min_length=1,
        max_length=200,
    )

    location: str = Field(
        min_length=1,
        max_length=200,
    )

    tested_count: int = Field(
        ge=1,
        strict=True,
    )

    resistant_count: int = Field(
        ge=0,
        strict=True,
    )

    intermediate_count: int = Field(
        ge=0,
        strict=True,
    )

    susceptible_count: int = Field(
        ge=0,
        strict=True,
    )

    ast_standard: Literal[
        "CLSI",
        "EUCAST",
        "Other",
        "Unknown",
    ] = "Unknown"

    @model_validator(mode="after")
    def validate_counts(self):

        total = (
            self.resistant_count
            + self.intermediate_count
            + self.susceptible_count
        )

        if total != self.tested_count:

            raise ValueError(
                "S, I and R counts must equal tested count."
            )

        return self


class AMRDataset(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
    )

    dataset_id: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9_-]+$",
    )

    name: str = Field(
        min_length=1,
        max_length=200,
    )

    source: str = Field(
        min_length=1,
        max_length=500,
    )

    source_url: str | None = None

    is_synthetic: bool

    records: tuple[AMRRecord, ...] = Field(
        min_length=1,
        max_length=100000,
    )

    @model_validator(mode="after")
    def validate_records(self):

        seen = set()

        for record in self.records:

            key = (
                record.period,
                record.bacteria.casefold(),
                record.antibiotic.casefold(),
                record.location.casefold(),
                record.ast_standard,
            )

            if key in seen:

                raise ValueError(
                    "Duplicate aggregated surveillance record."
                )

            seen.add(key)

        return self
