"""Conservative AMR value standardization."""

from collections import Counter

import pandas as pd

from data_engineering.text_utils import is_missing_text


STANDARDIZER_VERSION = "1.0.0"


ORGANISMS = {
    "e. coli": "Escherichia coli",
    "e.coli": "Escherichia coli",
    "escherichia coli": "Escherichia coli",
    "k. pneumoniae": "Klebsiella pneumoniae",
    "k.pneumoniae": "Klebsiella pneumoniae",
    "klebsiella pneumoniae": "Klebsiella pneumoniae",
    "a. baumannii": "Acinetobacter baumannii",
    "acinetobacter baumannii": "Acinetobacter baumannii",
    "p. aeruginosa": "Pseudomonas aeruginosa",
    "pseudomonas aeruginosa": "Pseudomonas aeruginosa",
    "s. aureus": "Staphylococcus aureus",
    "staphylococcus aureus": "Staphylococcus aureus",
    "e. faecalis": "Enterococcus faecalis",
    "enterococcus faecalis": "Enterococcus faecalis",
    "e. faecium": "Enterococcus faecium",
    "enterococcus faecium": "Enterococcus faecium",
    "s. pneumoniae": "Streptococcus pneumoniae",
    "streptococcus pneumoniae": "Streptococcus pneumoniae",
    "salmonella enterica": "Salmonella enterica",
    "salmonella spp.": "Salmonella spp.",
    "shigella spp.": "Shigella spp.",
    "acinetobacter spp.": "Acinetobacter spp.",
}


ANTIBIOTICS = {
    name.casefold(): name
    for name in (
        "Amikacin",
        "Gentamicin",
        "Tobramycin",
        "Ciprofloxacin",
        "Levofloxacin",
        "Ampicillin",
        "Amoxicillin",
        "Ceftriaxone",
        "Cefotaxime",
        "Ceftazidime",
        "Cefepime",
        "Cefuroxime",
        "Meropenem",
        "Imipenem",
        "Ertapenem",
        "Colistin",
        "Polymyxin B",
        "Minocycline",
        "Tetracycline",
        "Doxycycline",
        "Tigecycline",
        "Vancomycin",
        "Linezolid",
        "Teicoplanin",
        "Daptomycin",
        "Nitrofurantoin",
        "Fosfomycin",
        "Azithromycin",
        "Erythromycin",
        "Clindamycin",
        "Chloramphenicol",
        "Oxacillin",
        "Cefoxitin",
        "Penicillin",
        "Trimethoprim-sulfamethoxazole",
        "Piperacillin-tazobactam",
        "Amoxicillin-clavulanate",
    )
}


AST_RESULTS = {
    "s": "S",
    "susceptible": "S",
    "i": "I",
    "intermediate": "I",
    "r": "R",
    "resistant": "R",
}


MIC_UNITS = {
    "mg/l": "mg/L",
    "ug/ml": "mg/L",
    "\u00b5g/ml": "mg/L",
    "\u03bcg/ml": "mg/L",
}


ZONE_UNITS = {
    "mm": "mm",
    "millimeter": "mm",
    "millimeters": "mm",
    "millimetre": "mm",
    "millimetres": "mm",
}


FREQUENCIES = {
    "daily": "daily",
    "weekly": "weekly",
    "monthly": "monthly",
    "quarterly": "quarterly",
    "semiannual": "semiannual",
    "semi-annual": "semiannual",
    "half-yearly": "semiannual",
    "annual": "annual",
    "yearly": "annual",
    "irregular": "irregular",
}


SPECIMENS = {
    "blood": "Blood",
    "urine": "Urine",
    "stool": "Stool",
    "faeces": "Stool",
    "feces": "Stool",
    "sputum": "Sputum",
    "cerebrospinal fluid": "Cerebrospinal fluid",
    "csf": "Cerebrospinal fluid",
}


STANDARDS = {
    "clsi": "CLSI",
    "eucast": "EUCAST",
}


VALUE_MAPS = {
    "organism": ORGANISMS,
    "antibiotic": ANTIBIOTICS,
    "ast_result": AST_RESULTS,
    "mic_unit": MIC_UNITS,
    "zone_unit": ZONE_UNITS,
    "reporting_frequency": FREQUENCIES,
    "specimen_type": SPECIMENS,
    "breakpoint_standard": STANDARDS,
}


def normalize_key(value):

    return " ".join(str(value).strip().casefold().split())


def standardize_value(value, mapping):

    if is_missing_text(value):
        return value, "MISSING_PRESERVED"

    if not isinstance(value, str):
        return value, "REVIEW_REQUIRED"

    key = normalize_key(value)

    if key not in mapping:
        return value, "REVIEW_REQUIRED"

    standardized = mapping[key]

    if standardized == value:
        return value, "ALREADY_STANDARD"

    return standardized, "STANDARDIZED"


def standardize_values(data):
    """Return standardized copy and an auditable change report."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if not data.columns.is_unique:
        raise ValueError("Duplicate columns are not supported.")

    original = data.copy(deep=True)
    output = data.copy(deep=True)

    changes = []
    review_items = []
    counts = Counter()
    processed_columns = []

    for column, mapping in VALUE_MAPS.items():

        if column not in data.columns:
            continue

        processed_columns.append(column)


        column_position = output.columns.get_loc(column)

        for position, value in enumerate(data[column]):

            standardized, status = standardize_value(
                value, mapping
            )

            counts[status] += 1

            if status == "STANDARDIZED":

                output.iat[
                    position, column_position
                ] = standardized

                changes.append({
                    "record_position": position + 1,
                    "column": column,
                    "original_value": value,
                    "standardized_value": standardized,
                })

            elif status == "REVIEW_REQUIRED":

                review_items.append({
                    "record_position": position + 1,
                    "column": column,
                    "original_value": value,
                    "reason": "UNRECOGNIZED_OR_AMBIGUOUS_VALUE",
                })

    pd.testing.assert_frame_equal(original, data)

    report = {
        "standardizer_version": STANDARDIZER_VERSION,
        "standardization_status": (
            "REVIEW_REQUIRED"
            if review_items
            else "STRUCTURAL_STANDARDIZATION_COMPLETED"
        ),
        "record_count": len(data),
        "processed_columns": processed_columns,
        "values_modified": len(changes),
        "review_count": len(review_items),
        "status_counts": dict(counts),
        "changes": changes,
        "review_items": review_items,
        "original_dataframe_preserved": True,
        "records_removed": 0,
        "records_added": 0,
        "missing_values_fabricated": 0,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
    }

    return output, report
