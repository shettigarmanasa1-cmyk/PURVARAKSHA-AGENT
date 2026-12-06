"""Conservative, non-destructive AMR column mapping."""

import re

import pandas as pd


COLUMN_ALIASES = {
    "record_id": (
        "record_id",
        "record_identifier",
    ),
    "organism": (
        "organism",
        "bacteria",
        "pathogen",
        "pathogen_name",
        "pathogenname",
    ),
    "antibiotic": (
        "antibiotic",
        "antibiotic_name",
        "antibioticname",
        "antimicrobial",
        "antimicrobial_name",
    ),
    "ast_result": (
        "ast_result",
        "ast_category",
    ),
    "mic_value": (
        "mic",
        "mic_value",
    ),
    "mic_unit": (
        "mic_unit",
        "mic_units",
    ),
    "zone_diameter": (
        "zone_diameter",
    ),
    "zone_unit": (
        "zone_unit",
    ),
    "specimen_type": (
        "specimen",
        "specimen_type",
    ),
    "collection_date": (
        "collection_date",
        "sample_collection_date",
    ),
    "reporting_year": (
        "reporting_year",
        "year",
    ),
    "reporting_period": (
        "reporting_period",
    ),
    "reporting_frequency": (
        "reporting_frequency",
    ),
    "number_tested": (
        "number_tested",
        "total_tested",
        "interpretableast",
        "interpretable_ast",
    ),
    "number_resistant": (
        "number_resistant",
        "resistant",
    ),
    "number_susceptible": (
        "number_susceptible",
    ),
    "number_intermediate": (
        "number_intermediate",
    ),
    "resistance_percentage": (
        "resistance_percentage",
        "resistancepercentage",
        "percentresistant",
        "percent_resistant",
    ),
    "reported_resistance_percentage": (
        "reported_resistance_percentage",
    ),
    "susceptibility_percentage": (
        "susceptibility_percentage",
        "percent_susceptible",
    ),
    "intermediate_percentage": (
        "intermediate_percentage",
    ),
    "testing_method": (
        "testing_method",
        "ast_method",
    ),
    "breakpoint_standard": (
        "breakpoint_standard",
    ),
    "breakpoint_version": (
        "breakpoint_version",
    ),
    "country": (
        "country",
    ),
    "source_id": (
        "source_id",
    ),
    "laboratory_id": (
        "laboratory_id",
        "lab_id",
    ),
}


ANALYTICS_COLUMN_NAMES = {
    "organism": "Bacteria",
    "antibiotic": "Antibiotic",
    "ast_result": "AST_Result",
    "mic_value": "MIC",
    "number_tested": "Total_Tested",
    "number_resistant": "Resistant",
    "resistance_percentage": "Resistance_Percentage",
}


AMBIGUOUS_COLUMNS = {
    "result",
    "value",
    "percentage",
    "count",
    "date",
    "unit",
    "susceptibility",
    "resistance",
    "abtargets",
    "antibioticgroup",
    "antibiotic_group",
    "totalspecimenisolates",
}


def normalize_header(value):

    if not isinstance(value, str):
        raise ValueError("Column names must be text")

    return re.sub(
        r"[\s-]+",
        "_",
        value.strip().casefold()
    )


def build_alias_lookup():

    lookup = {}

    for canonical, aliases in COLUMN_ALIASES.items():

        for alias in aliases:

            normalized = normalize_header(alias)

            if (
                normalized in lookup
                and lookup[normalized] != canonical
            ):
                raise ValueError(
                    "Ambiguous alias configuration"
                )

            lookup[normalized] = canonical

    return lookup


def map_columns(data):

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame")

    original_columns = list(data.columns)

    normalized_columns = [
        normalize_header(column)
        for column in original_columns
    ]

    if not all(normalized_columns):
        raise ValueError("Empty column name detected")

    if len(normalized_columns) != len(
        set(normalized_columns)
    ):
        raise ValueError(
            "Duplicate normalized column names"
        )

    alias_lookup = build_alias_lookup()

    rename_map = {}
    mapping_records = []
    ambiguous_columns = []
    unmapped_columns = []

    for original, normalized in zip(
        original_columns,
        normalized_columns
    ):

        if normalized in alias_lookup:

            canonical = alias_lookup[normalized]

            rename_map[original] = canonical

            mapping_records.append({
                "original_column": original,
                "standard_column": canonical,
                "mapping_status": (
                    "ALREADY_STANDARD"
                    if original == canonical
                    else "MAPPED"
                ),
            })

        elif normalized in AMBIGUOUS_COLUMNS:

            ambiguous_columns.append(original)

            mapping_records.append({
                "original_column": original,
                "standard_column": original,
                "mapping_status": "MANUAL_REVIEW_REQUIRED",
            })

        else:

            unmapped_columns.append(original)

            mapping_records.append({
                "original_column": original,
                "standard_column": original,
                "mapping_status": "PRESERVED_UNMAPPED",
            })

    final_columns = [
        rename_map.get(column, column)
        for column in original_columns
    ]

    normalized_final = [
        normalize_header(column)
        for column in final_columns
    ]

    if len(normalized_final) != len(
        set(normalized_final)
    ):
        raise ValueError(
            "Conflicting aliases map to the same standard column"
        )

    mapped = data.rename(
        columns=rename_map
    ).copy(deep=True)

    analytics_mapping = {
        column: ANALYTICS_COLUMN_NAMES[column]
        for column in mapped.columns
        if column in ANALYTICS_COLUMN_NAMES
    }

    report = {
        "original_columns": original_columns,
        "standard_columns": list(mapped.columns),
        "column_mappings": mapping_records,
        "mapped_column_count": sum(
            item["mapping_status"] == "MAPPED"
            for item in mapping_records
        ),
        "ambiguous_columns": ambiguous_columns,
        "unmapped_columns": unmapped_columns,
        "proposed_analytics_mapping": analytics_mapping,
        "mapping_status": (
            "REVIEW_REQUIRED"
            if ambiguous_columns or unmapped_columns
            else "STRUCTURAL_MAPPING_COMPLETED"
        ),
        "record_count": len(mapped),
        "records_removed": 0,
        "values_modified": 0,
        "analytics_approved": False,
        "production_approved": False,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
    }

    return mapped, report
