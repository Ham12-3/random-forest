# Customer Churn Early Warning System

Full-stack web application for predicting customer churn using a Random Forest classifier. Upload customer data, train a model, and get per-customer risk scores with explainability and suggested retention actions.

## Tech Stack

- **Frontend**: Next.js 14 (TypeScript) + Tailwind CSS
- **Backend**: FastAPI (Python) + SQLAlchemy + Alembic
- **Database**: PostgreSQL 16
- **ML**: scikit-learn RandomForestClassifier with preprocessing pipeline
- **Deployment**: Docker Compose

## Quick Start

```bash
# 1. Clone the repo
git clone <repo-url> && cd random-forest

# 2. Copy environment files
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 3. Start all services
docker compose up --build
```

The app will be available at:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Testing Flow

1. **Generate sample data**: Go to the Upload page and generate 200 sample customers.
2. **Train model**: Select the dataset and click "Train Model". View accuracy metrics and feature importance.
3. **Run predictions**: Click "Predict" to score all customers in the dataset.
4. **Browse customers**: Visit the Customers page to search, filter by risk band, and paginate.
5. **Customer detail**: Click a customer to see their features, churn probability, risk reasons, and suggested actions.
6. **Alerts**: Visit the Alerts page to see all high-risk customers and export the list as CSV.

## CSV Schema

Upload CSVs must include these columns:

| Column | Type | Description |
|--------|------|-------------|
| customer_id | string | Unique identifier |
| name | string | Customer name |
| tenure_months | int | Months as customer |
| contract_type | string | Month-to-month / One year / Two year |
| monthly_charges | float | Monthly bill amount |
| support_tickets_30d | int | Support tickets in last 30 days |
| payment_method | string | Electronic check / Mailed check / Bank transfer / Credit card |
| avg_weekly_usage_hours | float | Average weekly product usage |
| late_payments_90d | int | Late payments in last 90 days |
| satisfaction_score | int | 1-5 satisfaction rating |
| churned | int | 1 = churned, 0 = active (label) |

## Project Structure

```
random-forest/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI endpoints
│   │   ├── models.py        # SQLAlchemy ORM models
│   │   ├── schemas.py       # Pydantic request/response models
│   │   ├── crud.py          # Database operations
│   │   ├── db.py            # Database connection
│   │   └── ml/
│   │       ├── training.py  # Model training pipeline
│   │       ├── explain.py   # Per-customer explainability
│   │       ├── actions.py   # Suggested retention actions
│   │       └── sample_data.py # Sample data generator
│   ├── alembic/             # Database migrations
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── upload/          # Upload & training page
│   │   ├── customers/       # Customer list & detail pages
│   │   └── alerts/          # High-risk alerts page
│   ├── components/          # Shared components
│   ├── lib/api.ts           # API client
│   └── Dockerfile
├── docker-compose.yml
└── data/                    # Uploaded CSVs and trained models
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| GET | /datasets | List uploaded datasets |
| POST | /datasets/upload | Upload CSV file |
| POST | /datasets/generate-sample | Generate sample data |
| POST | /models/train | Train RandomForest model |
| GET | /models/latest | Get latest model run |
| POST | /predict | Score customers |
| GET | /customers | Paginated customer list |
| GET | /customers/{id} | Customer detail |
| GET | /customers/{id}/prediction | Customer prediction |
| GET | /alerts/high-risk | High risk customers |

## Risk Bands

- **Low**: churn probability < 0.30
- **Medium**: 0.30 - 0.60
- **High**: > 0.60
