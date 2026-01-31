from __future__ import annotations

import pandas as pd
import numpy as np


def compute_customer_reasons(customer: dict, df_all: pd.DataFrame) -> list[str]:
    """
    Compare a customer's feature values against dataset medians/modes.
    Return top 3 risk-increasing reasons as ordered strings.
    """
    reasons_with_score: list[tuple[float, str]] = []

    # Compute medians for numeric
    median_tenure = df_all["tenure_months"].median()
    median_charges = df_all["monthly_charges"].median()
    median_tickets = df_all["support_tickets_30d"].median()
    median_usage = df_all["avg_weekly_usage_hours"].median()
    median_late = df_all["late_payments_90d"].median()
    median_satisfaction = df_all["satisfaction_score"].median()

    # Check each risk driver

    # Month-to-month contract
    ct = customer.get("contract_type", "")
    if ct == "Month-to-month":
        reasons_with_score.append(
            (3.0, "Month-to-month contract (higher churn risk)")
        )

    # Support tickets above median
    tickets = customer.get("support_tickets_30d")
    if tickets is not None and median_tickets is not None:
        diff = tickets - median_tickets
        if diff > 0:
            reasons_with_score.append(
                (
                    diff / max(median_tickets, 1),
                    f"High support tickets ({tickets} vs median {median_tickets:.0f})",
                )
            )

    # Late payments above median
    late = customer.get("late_payments_90d")
    if late is not None and median_late is not None:
        diff = late - median_late
        if diff > 0:
            reasons_with_score.append(
                (
                    diff / max(median_late, 1),
                    f"Frequent late payments ({late} vs median {median_late:.0f})",
                )
            )

    # Low usage below median
    usage = customer.get("avg_weekly_usage_hours")
    if usage is not None and median_usage is not None:
        diff = median_usage - usage
        if diff > 0:
            reasons_with_score.append(
                (
                    diff / max(median_usage, 1),
                    f"Low product usage ({usage:.1f}h vs median {median_usage:.1f}h)",
                )
            )

    # Low satisfaction below median
    sat = customer.get("satisfaction_score")
    if sat is not None and median_satisfaction is not None:
        diff = median_satisfaction - sat
        if diff > 0:
            reasons_with_score.append(
                (
                    diff / max(median_satisfaction, 1),
                    f"Low satisfaction score ({sat} vs median {median_satisfaction:.0f})",
                )
            )

    # High monthly charges above median
    charges = customer.get("monthly_charges")
    if charges is not None and median_charges is not None:
        diff = charges - median_charges
        if diff > 0:
            reasons_with_score.append(
                (
                    diff / max(median_charges, 1),
                    f"High monthly charges (${charges:.2f} vs median ${median_charges:.2f})",
                )
            )

    # Low tenure below median
    tenure = customer.get("tenure_months")
    if tenure is not None and median_tenure is not None:
        diff = median_tenure - tenure
        if diff > 0:
            reasons_with_score.append(
                (
                    diff / max(median_tenure, 1),
                    f"Short tenure ({tenure} months vs median {median_tenure:.0f} months)",
                )
            )

    # Sort by impact score descending, take top 3
    reasons_with_score.sort(key=lambda x: x[0], reverse=True)
    top_reasons = [r[1] for r in reasons_with_score[:3]]

    # If no reasons found, provide a default
    if not top_reasons:
        top_reasons = ["No significant risk factors identified"]

    return top_reasons
