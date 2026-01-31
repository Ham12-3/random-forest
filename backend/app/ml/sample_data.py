import numpy as np
import pandas as pd


def generate_sample_data(n_rows: int = 2000, seed: int = 42) -> pd.DataFrame:
    """Generate a realistic churn dataset with sensible correlations."""
    rng = np.random.RandomState(seed)

    customer_ids = [f"CUST-{i:05d}" for i in range(1, n_rows + 1)]

    # Contract type: month-to-month most common
    contract_types = rng.choice(
        ["Month-to-month", "One year", "Two year"],
        size=n_rows,
        p=[0.55, 0.28, 0.17],
    )

    # Payment method
    payment_methods = rng.choice(
        ["Credit card", "Bank transfer", "Direct debit", "Electronic check"],
        size=n_rows,
        p=[0.30, 0.20, 0.25, 0.25],
    )

    # Tenure: longer for annual/two-year contracts
    tenure = np.zeros(n_rows, dtype=int)
    for i in range(n_rows):
        if contract_types[i] == "Month-to-month":
            tenure[i] = max(1, int(rng.exponential(12)))
        elif contract_types[i] == "One year":
            tenure[i] = max(6, int(rng.normal(24, 10)))
        else:
            tenure[i] = max(12, int(rng.normal(42, 12)))
    tenure = np.clip(tenure, 1, 72)

    # Monthly charges
    monthly_charges = np.round(rng.uniform(20, 120, n_rows), 2)

    # Support tickets: poisson
    support_tickets = rng.poisson(1.5, n_rows)
    support_tickets = np.clip(support_tickets, 0, 15)

    # Weekly usage hours
    usage_hours = np.round(rng.normal(15, 8, n_rows), 1)
    usage_hours = np.clip(usage_hours, 0.5, 50)

    # Late payments
    late_payments = rng.poisson(0.8, n_rows)
    late_payments = np.clip(late_payments, 0, 10)

    # Satisfaction score 1-5
    satisfaction = rng.choice(
        [1, 2, 3, 4, 5], size=n_rows, p=[0.08, 0.15, 0.30, 0.30, 0.17]
    )

    # Compute churn probability based on features
    churn_prob = np.zeros(n_rows)
    for i in range(n_rows):
        p = 0.15  # base rate

        # Contract type effect
        if contract_types[i] == "Month-to-month":
            p += 0.20
        elif contract_types[i] == "One year":
            p += 0.05

        # Tenure effect (lower tenure -> higher churn)
        if tenure[i] < 6:
            p += 0.15
        elif tenure[i] < 12:
            p += 0.08

        # Monthly charges (higher -> higher churn)
        if monthly_charges[i] > 80:
            p += 0.10
        elif monthly_charges[i] > 60:
            p += 0.05

        # Support tickets (more -> higher churn)
        if support_tickets[i] >= 4:
            p += 0.15
        elif support_tickets[i] >= 2:
            p += 0.05

        # Usage (lower -> higher churn)
        if usage_hours[i] < 5:
            p += 0.15
        elif usage_hours[i] < 10:
            p += 0.08

        # Late payments
        if late_payments[i] >= 3:
            p += 0.12
        elif late_payments[i] >= 1:
            p += 0.04

        # Satisfaction
        if satisfaction[i] <= 2:
            p += 0.18
        elif satisfaction[i] == 3:
            p += 0.05

        # Payment method
        if payment_methods[i] == "Electronic check":
            p += 0.05

        churn_prob[i] = min(p, 0.95)

    # Add noise and generate binary churn
    noise = rng.normal(0, 0.05, n_rows)
    churn_prob = np.clip(churn_prob + noise, 0.02, 0.98)
    churn = (rng.random(n_rows) < churn_prob).astype(int)

    df = pd.DataFrame(
        {
            "customer_id": customer_ids,
            "tenure_months": tenure,
            "monthly_charges": monthly_charges,
            "contract_type": contract_types,
            "payment_method": payment_methods,
            "support_tickets_30d": support_tickets,
            "avg_weekly_usage_hours": usage_hours,
            "late_payments_90d": late_payments,
            "satisfaction_score": satisfaction,
            "churn_30d": churn,
        }
    )

    return df
