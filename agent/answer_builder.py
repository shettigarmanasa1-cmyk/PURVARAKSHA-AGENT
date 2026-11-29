"""Convert analytical evidence into readable answers."""

from agent.schemas import AgentResponse


def build_readable_answer(
    result: AgentResponse,
) -> str:

    if result.status != "completed":

        return result.answer

    sections = []

    if result.is_mock:

        sections.append(
            "SYNTHETIC DEMONSTRATION ONLY. "
            "These are not real surveillance findings."
        )

    for evidence in result.evidence:

        data = evidence.values

        if evidence.source == "get_dataset_summary":

            lines = ["Dataset overview:"]

            if "total_records" in data:

                lines.append(
                    f"- Aggregated records: "
                    f"{data['total_records']}"
                )

            if data.get("bacteria"):

                lines.append(
                    "- Bacteria: "
                    + ", ".join(data["bacteria"])
                )

            if data.get("antibiotics"):

                lines.append(
                    "- Antibiotics: "
                    + ", ".join(data["antibiotics"])
                )

            if (
                data.get("period_start")
                and data.get("period_end")
            ):

                lines.append(
                    f"- Surveillance period: "
                    f"{data['period_start']} to "
                    f"{data['period_end']}"
                )

            sections.append("\n".join(lines))

        elif evidence.source == "calculate_resistance":

            lines = ["Observed resistance percentages:"]

            rows = data.get("results", [])

            if not rows and "resistance_percentage" in data:

                rows = [data]

            for row in rows[:20]:

                required = {
                    "bacteria",
                    "antibiotic",
                    "resistance_percentage",
                    "tested_count",
                    "resistant_count",
                }

                if not required.issubset(row):

                    continue

                lines.append(
                    f"- {row['bacteria']} / "
                    f"{row['antibiotic']} "
                    f"({row.get('period', 'period unspecified')}; "
                    f"{row.get('location', 'location unspecified')}; "
                    f"{row.get('ast_standard', 'AST unspecified')}): "
                    f"{row['resistance_percentage']}% resistant "
                    f"({row['resistant_count']} of "
                    f"{row['tested_count']} tested)."
                )

            if len(rows) > 20:

                lines.append(
                    "- Additional results are available "
                    "in the structured evidence."
                )

            if len(lines) == 1:

                lines.append(
                    "- No compatible resistance rows "
                    "were available for display."
                )

            sections.append("\n".join(lines))

        elif evidence.source == "analyze_trends":

            lines = ["Observed resistance trends:"]

            rows = data.get("results", [])

            for row in rows[:20]:

                label = (
                    f"{row.get('bacteria', 'Unknown bacteria')} / "
                    f"{row.get('antibiotic', 'Unknown antibiotic')} "
                    f"({row.get('location', 'location unspecified')}; "
                    f"{row.get('ast_standard', 'AST unspecified')})"
                )

                if row.get("status") == "insufficient_data":

                    lines.append(
                        f"- {label}: insufficient data. "
                        f"{row.get('reason', '')}"
                    )

                    continue

                required = {
                    "first_resistance_percentage",
                    "latest_resistance_percentage",
                    "change_percentage_points",
                    "direction",
                }

                if not required.issubset(row):

                    continue

                lines.append(
                    f"- {label}: "
                    f"{row['first_resistance_percentage']}% "
                    f"to {row['latest_resistance_percentage']}% "
                    f"({row.get('first_period', 'first period')} "
                    f"to {row.get('latest_period', 'latest period')}). "
                    f"Change: "
                    f"{row['change_percentage_points']:+g} "
                    f"percentage points. "
                    f"Direction: {row['direction']}."
                )

            if len(rows) > 20:

                lines.append(
                    "- Additional trends are available "
                    "in the structured evidence."
                )

            if len(lines) == 1:

                lines.append(
                    "- No compatible trend rows "
                    "were available for display."
                )

            sections.append("\n".join(lines))

        elif evidence.source == "assess_risk":

            lines = [
                f"Surveillance risk: {result.risk_level}."
            ]

            for reason in data.get("reasons", []):

                if isinstance(reason, str):

                    lines.append(f"- {reason}")

            if data.get("method"):

                lines.append(
                    f"- Method: {data['method']}"
                )

            sections.append("\n".join(lines))

        else:

            sections.append(
                f"Evidence retrieved from "
                f"{evidence.source}. "
                "See the structured analytical results."
            )

    if not result.evidence:

        sections.append(
            "No analytical evidence is available."
        )

    if result.risk_level == "Unassessed":

        sections.append(
            "Surveillance risk has not been assessed."
        )

    limitations = []

    for evidence in result.evidence:

        for item in evidence.values.get(
            "limitations", []
        ):

            if isinstance(item, str):

                limitations.append(item)

    limitations.extend(result.limitations)

    limitations = list(
        dict.fromkeys(limitations)
    )

    if limitations:

        sections.append(
            "Limitations:\n"
            + "\n".join(
                f"- {item}" for item in limitations
            )
        )

    return "\n\n".join(sections)
