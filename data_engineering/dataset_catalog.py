"""Metadata-only catalog of AMR data sources."""

from copy import deepcopy


CATALOG_VERSION = "1.0.0"


def _entry(
    source_id,
    name,
    evidence_type,
    description,
    *,
    synthetic=False,
):
    return {
        "source_id": source_id,
        "name": name,
        "evidence_type": evidence_type,
        "description": description,
        "is_synthetic": synthetic,
        "availability_status": (
            "LOCALLY_GENERATED"
            if synthetic
            else "NOT_VERIFIED_IN_AGENT_REPOSITORY"
        ),
        "integration_status": (
            "SYNTHETIC_DEMO_SUPPORTED"
            if synthetic
            else "REVIEW_REQUIRED"
        ),
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
        "repository_ingestion_approved": False,
        "individual_patient_prediction_eligible": False,
    }


_CATALOG = {
    "who_glass": _entry(
        "who_glass",
        "WHO GLASS",
        "aggregate_surveillance",
        "Reported antimicrobial resistance surveillance indicators.",
    ),

    "icmr_amrsn": _entry(
        "icmr_amrsn",
        "ICMR AMRSN",
        "aggregate_surveillance",
        "Indian antimicrobial resistance surveillance reports.",
    ),

    "ncdc_nars_net": _entry(
        "ncdc_nars_net",
        "NCDC NARS-Net",
        "aggregate_surveillance",
        "Indian national antimicrobial resistance surveillance reports.",
    ),

    "bvbrc": _entry(
        "bvbrc",
        "BV-BRC",
        "genome_linked_ast",
        "Genome-linked susceptibility, MIC and zone evidence.",
    ),

    "synthetic_demo": _entry(
        "synthetic_demo",
        "Member 1 Synthetic AMR Demonstration",
        "synthetic_aggregate",
        "Internally generated fictional monthly S/I/R records.",
        synthetic=True,
    ),

    "user_upload": _entry(
        "user_upload",
        "User Uploaded Dataset",
        "unclassified",
        "CSV or Excel data requiring individual validation.",
    ),
}


def list_sources():
    """Return independent copies of catalog entries."""

    return deepcopy(list(_CATALOG.values()))


def get_source(source_id):
    """Retrieve metadata for a recognized source."""

    if not isinstance(source_id, str):
        raise TypeError("Source identifier must be text.")

    source_id = source_id.strip().casefold()

    if source_id not in _CATALOG:
        raise KeyError("Unknown data source.")

    return deepcopy(_CATALOG[source_id])


def filter_sources(*, evidence_type=None, synthetic=None):
    """Filter catalog entries without modifying the catalog."""

    if evidence_type is not None:
        if not isinstance(evidence_type, str):
            raise TypeError("Evidence type must be text.")

        evidence_type = evidence_type.strip().casefold()

    if synthetic is not None and type(synthetic) is not bool:
        raise TypeError("Synthetic filter must be boolean.")

    entries = list_sources()

    if evidence_type is not None:
        entries = [
            entry for entry in entries
            if entry["evidence_type"] == evidence_type
        ]

    if synthetic is not None:
        entries = [
            entry for entry in entries
            if entry["is_synthetic"] is synthetic
        ]

    return entries


def get_catalog_summary():
    """Return metadata-only catalog statistics."""

    entries = list_sources()

    return {
        "catalog_version": CATALOG_VERSION,
        "total_sources": len(entries),
        "synthetic_sources": sum(
            entry["is_synthetic"]
            for entry in entries
        ),
        "sources_requiring_review": sum(
            entry["integration_status"] == "REVIEW_REQUIRED"
            for entry in entries
        ),
        "analytics_approved_sources": sum(
            entry["analytics_approved"]
            for entry in entries
        ),
        "production_approved_sources": sum(
            entry["production_approved"]
            for entry in entries
        ),
        "catalog_contains_raw_records": False,
    }