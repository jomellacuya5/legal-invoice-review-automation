from datetime import date
import pandas as pd


def _make_key(*parts) -> str:
    return "|".join(str("" if pd.isna(p) else p).strip().lower() for p in parts)


def _fmt_num(val: float) -> int | float:
    return int(val) if float(val).is_integer() else val


def run_invoice_review(
    invoices_df: pd.DataFrame,
    rates_df: pd.DataFrame,
    rules_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Direct 1-for-1 mirror of runInvoiceReview() in Google Apps Script."""
    df = invoices_df.copy().reset_index(drop=True)

    # Read active rules from Billing_Rules
    active_rules = {}
    for _, r in rules_df.iterrows():
        if str(r.get("active", "")).strip().lower() == "yes":
            active_rules[str(r["rule_id"]).strip()] = str(r.get("threshold", "")).strip()

    vague_words = [
        w.strip().lower()
        for w in active_rules.get("R003", "review,work,call,email").split(",")
        if w.strip()
    ]
    blocked_expenses = [
        e.strip().lower()
        for e in active_rules.get("R006", "meals,travel,printing").split(",")
        if e.strip()
    ]
    try:
        max_daily_hours = float(active_rules.get("R004", "8") or 8)
    except ValueError:
        max_daily_hours = 8.0

    # Build rateMap identical to Apps Script
    rate_map: dict[str, float] = {}
    for _, r in rates_df.iterrows():
        key = _make_key(r["law_firm"], r["timekeeper_name"], r["role"])
        rate_map[key] = float(pd.to_numeric(r["approved_rate"], errors="coerce") or 0.0)

    issues: list[dict] = []
    duplicate_map: dict[str, list[int]] = {}
    daily_hours_map: dict[str, dict] = {}

    def make_issue(row_number: int, row: pd.Series, issue_type: str, severity: str, detail: str) -> dict:
        return {
            "Invoice Row": row_number,
            "Invoice ID": row["Invoice ID"],
            "Law Firm": row["Law Firm"],
            "Matter Code": row["Matter Code"],
            "Timekeeper Name": row["Timekeeper Name"],
            "Issue Type": issue_type,
            "Severity": severity,
            "Issue Detail": detail,
        }

    # Pass 1: Row-level checks + build duplicateMap and dailyHoursMap (matches Apps Script loop order)
    for index, row in df.iterrows():
        row_number = index + 2
        hours = float(pd.to_numeric(row.get("Hours", 0), errors="coerce") or 0.0)
        rate = float(pd.to_numeric(row.get("Rate", 0), errors="coerce") or 0.0)
        amount = float(pd.to_numeric(row.get("Amount", 0), errors="coerce") or 0.0)

        dup_key = _make_key(
            row.get("Invoice ID"),
            row.get("Law Firm"),
            row.get("Matter Code"),
            row.get("Timekeeper Name"),
            row.get("Work Date"),
            row.get("Description"),
            hours,
            rate,
            amount,
        )
        duplicate_map.setdefault(dup_key, []).append(row_number)

        daily_key = _make_key(row.get("Timekeeper Name"), row.get("Work Date"))
        daily_hours_map.setdefault(daily_key, {"total": 0.0, "rows": []})
        daily_hours_map[daily_key]["total"] += hours
        daily_hours_map[daily_key]["rows"].append(row_number)

        # R005: Missing matter code
        matter = "" if pd.isna(row.get("Matter Code")) else str(row.get("Matter Code")).strip()
        if "R005" in active_rules and not matter:
            issues.append(make_issue(row_number, row, "Missing matter code", "High", "Matter Code is blank."))

        # R002: Rate exceeds approved rate
        approved_rate = rate_map.get(_make_key(row.get("Law Firm"), row.get("Timekeeper Name"), row.get("Role")))
        if "R002" in active_rules and approved_rate and rate > approved_rate:
            issues.append(
                make_issue(
                    row_number,
                    row,
                    "Rate exceeds approved rate",
                    "High",
                    f"Billed rate {_fmt_num(rate)} exceeds approved rate {_fmt_num(approved_rate)}.",
                )
            )

        # R003: Vague description
        raw_desc = "" if pd.isna(row.get("Description")) else str(row.get("Description")).strip()
        if "R003" in active_rules and raw_desc.lower() in vague_words:
            issues.append(
                make_issue(
                    row_number,
                    row,
                    "Vague description",
                    "Medium",
                    f'Description is too vague: "{raw_desc}".',
                )
            )

        # R006: Non-approved expense
        raw_exp = "" if pd.isna(row.get("Expense Type")) else str(row.get("Expense Type")).strip()
        if "R006" in active_rules and raw_exp.lower() in blocked_expenses:
            issues.append(
                make_issue(
                    row_number,
                    row,
                    "Non-approved expense",
                    "Medium",
                    f'Expense type may require review: "{raw_exp}".',
                )
            )

    # Pass 2: Duplicate line check (R001)
    if "R001" in active_rules:
        for group in duplicate_map.values():
            if len(group) > 1:
                for row_number in group:
                    row = df.iloc[row_number - 2]
                    issues.append(
                        make_issue(
                            row_number,
                            row,
                            "Duplicate invoice line",
                            "High",
                            "This line appears to be duplicated.",
                        )
                    )

    # Pass 3: Excessive daily hours (R004)
    if "R004" in active_rules:
        for group in daily_hours_map.values():
            if group["total"] > max_daily_hours:
                for row_number in group["rows"]:
                    row = df.iloc[row_number - 2]
                    issues.append(
                        make_issue(
                            row_number,
                            row,
                            "Excessive daily hours",
                            "Medium",
                            f"Total daily hours for this timekeeper is {_fmt_num(group['total'])}.",
                        )
                    )

    # writeIssues_() equivalent
    today_str = date.today().strftime("%m/%d/%Y")
    issues_df = pd.DataFrame(
        [
            {
                "Issue ID": f"ISS-{i + 1:04d}",
                "Invoice Row": iss["Invoice Row"],
                "Invoice ID": iss["Invoice ID"],
                "Law Firm": iss["Law Firm"],
                "Matter Code": iss["Matter Code"],
                "Timekeeper Name": iss["Timekeeper Name"],
                "Issue Type": iss["Issue Type"],
                "Severity": iss["Severity"],
                "Issue Detail": iss["Issue Detail"],
                "Review Status": "Open",
                "Created At": today_str,
            }
            for i, iss in enumerate(issues)
        ]
    )

    # updateInvoiceStatuses_() equivalent
    issue_rows: dict[int, list[str]] = {}
    for iss in issues:
        issue_rows.setdefault(iss["Invoice Row"], []).append(iss["Issue Type"])

    df["Status"] = [
        "Flagged" if (i + 2) in issue_rows else "Ready for Approval"
        for i in range(len(df))
    ]
    df["Review Notes"] = [
        "; ".join(issue_rows[i + 2]) if (i + 2) in issue_rows else ""
        for i in range(len(df))
    ]

    # updateDashboard_() equivalent
    high_count = sum(1 for iss in issues if iss["Severity"] == "High")
    medium_count = sum(1 for iss in issues if iss["Severity"] == "Medium")
    clean_lines = len(df) - len({iss["Invoice Row"] for iss in issues})

    dashboard_df = pd.DataFrame(
        [
            {"Metric": "Last Review Run", "Value": today_str},
            {"Metric": "Invoice Lines Reviewed", "Value": len(df)},
            {"Metric": "Total Issues Flagged", "Value": len(issues)},
            {"Metric": "High Severity Issues", "Value": high_count},
            {"Metric": "Medium Severity Issues", "Value": medium_count},
            {"Metric": "Clean Invoice Lines", "Value": clean_lines},
        ]
    )

    return df, issues_df, dashboard_df