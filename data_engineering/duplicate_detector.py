
"""
PURVARAKSHA - Member 1
Stage 2: Automated Duplicate File Detection

Uses SHA-256 hashing to identify exact file duplicates.
Original dataset files are never modified or deleted.
"""

import argparse
import hashlib
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_FOLDER = (
    PROJECT_ROOT / "reports" / "member1" / "local"
)


def calculate_sha256(file_path):
    """Calculate the SHA-256 hash of a file."""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024), b""
        ):
            sha256.update(block)

    return sha256.hexdigest()


def detect_duplicates(dataset_folder):
    """Scan files and identify exact duplicates."""

    dataset_folder = Path(dataset_folder).resolve()

    if not dataset_folder.is_dir():
        raise NotADirectoryError(
            f"Dataset folder not found: {dataset_folder}"
        )

    records = []

    for file_path in sorted(dataset_folder.rglob("*")):

        if not file_path.is_file():
            continue

        record = {
            "file_name": file_path.name,
            "relative_path": str(
                file_path.relative_to(dataset_folder)
            ),
            "extension": file_path.suffix.lower(),
            "size_bytes": None,
            "sha256": "",
            "status": "",
            "duplicate_group": "",
            "error": ""
        }

        try:

            file_size = file_path.stat().st_size

            record["size_bytes"] = file_size

            if file_size == 0:

                record["status"] = "EMPTY_SKIPPED"

            else:

                record["sha256"] = calculate_sha256(
                    file_path
                )

                record["status"] = "UNIQUE"

        except OSError as error:

            record["status"] = "READ_ERROR"
            record["error"] = str(error)

        records.append(record)

    columns = [
        "file_name",
        "relative_path",
        "extension",
        "size_bytes",
        "sha256",
        "status",
        "duplicate_group",
        "error"
    ]

    results = pd.DataFrame(
        records,
        columns=columns
    )

    valid_files = results[
        results["status"] == "UNIQUE"
    ]

    group_number = 0

    for file_hash, group in valid_files.groupby("sha256"):

        if len(group) > 1:

            group_number += 1

            group_id = f"DUP_{group_number:03d}"

            results.loc[
                group.index,
                "status"
            ] = "DUPLICATE_GROUP_MEMBER"

            results.loc[
                group.index,
                "duplicate_group"
            ] = group_id

    return results


def generate_summary(results):
    """Display duplicate detection results."""

    duplicates = results[
        results["status"] == "DUPLICATE_GROUP_MEMBER"
    ]

    unique_files = results[
        results["status"] == "UNIQUE"
    ]

    empty_files = results[
        results["status"] == "EMPTY_SKIPPED"
    ]

    errors = results[
        results["status"] == "READ_ERROR"
    ]

    duplicate_groups = (
        duplicates["duplicate_group"].nunique()
    )

    redundant_copies = (
        len(duplicates) - duplicate_groups
    )

    print("\n" + "=" * 65)
    print("PURVARAKSHA - DUPLICATE FILE DETECTION")
    print("=" * 65)

    print(f"\nTotal files scanned: {len(results)}")

    print(f"Unique files: {len(unique_files)}")

    print(
        f"Files in duplicate groups: {len(duplicates)}"
    )

    print(f"Duplicate groups: {duplicate_groups}")

    print(
        f"Redundant copies: {redundant_copies}"
    )

    print(f"Empty files skipped: {len(empty_files)}")

    print(f"Read errors: {len(errors)}")

    if not duplicates.empty:

        print("\nDUPLICATE GROUP DETAILS")
        print("-" * 50)

        for group_id, group in duplicates.groupby(
            "duplicate_group"
        ):

            print(f"\n{group_id}:")

            for path in group["relative_path"]:

                print(f" - {path}")

    else:

        print("\nNo exact duplicate files detected.")

    print("\nOriginal files have not been deleted.")
    print("=" * 65)


def save_reports(results):
    """Save duplicate detection reports locally."""

    OUTPUT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    csv_path = OUTPUT_FOLDER / "duplicate_audit.csv"

    excel_path = OUTPUT_FOLDER / "duplicate_audit.xlsx"

    duplicates = results[
        results["status"] == "DUPLICATE_GROUP_MEMBER"
    ]

    summary = (
        results["status"]
        .value_counts()
        .rename_axis("status")
        .reset_index(name="file_count")
    )

    results.to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig"
    )

    with pd.ExcelWriter(
        excel_path,
        engine="openpyxl"
    ) as writer:

        results.to_excel(
            writer,
            sheet_name="All Files",
            index=False
        )

        duplicates.to_excel(
            writer,
            sheet_name="Duplicate Groups",
            index=False
        )

        summary.to_excel(
            writer,
            sheet_name="Summary",
            index=False
        )

    print("\nREPORTS GENERATED")

    print(f"CSV report: {csv_path}")

    print(f"Excel report: {excel_path}")


def main():

    parser = argparse.ArgumentParser(
        description="PURVARAKSHA Duplicate Detection"
    )

    parser.add_argument(
        "--dataset-folder",
        required=True
    )

    args = parser.parse_args()

    print("Starting duplicate file detection...")

    print(f"Scanning: {args.dataset_folder}")

    results = detect_duplicates(
        args.dataset_folder
    )

    generate_summary(results)

    save_reports(results)

    print("\nDuplicate detection completed successfully.")


if __name__ == "__main__":
    main()
