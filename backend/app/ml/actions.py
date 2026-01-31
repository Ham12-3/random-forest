from __future__ import annotations


def suggest_actions(customer: dict, reasons: list[str]) -> list[str]:
    """
    MVP rules engine: suggest actions based on customer data and identified reasons.
    Returns a list of action strings.
    """
    actions: list[str] = []

    usage = customer.get("avg_weekly_usage_hours")
    if usage is not None and usage < 10:
        actions.append("Send onboarding tips and highlight key features")

    tickets = customer.get("support_tickets_30d")
    if tickets is not None and tickets >= 3:
        actions.append("Proactive support follow up and resolve recurring issues")

    late = customer.get("late_payments_90d")
    if late is not None and late >= 1:
        actions.append("Payment reminder and offer flexible payment options")

    contract = customer.get("contract_type")
    if contract == "Month-to-month":
        actions.append("Offer annual plan discount")

    charges = customer.get("monthly_charges")
    if charges is not None and charges > 80:
        actions.append("Offer plan review or downgrade option")

    if not actions:
        actions.append("Continue monitoring - no immediate action required")

    return actions
