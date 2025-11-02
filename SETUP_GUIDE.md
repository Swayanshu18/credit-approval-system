# Quick Setup Guide

## Prerequisites
- Docker and Docker Compose installed

## Quick Start

1. **Start all services**:
   ```bash
   docker-compose up --build
   ```

   Wait for all services to start. You should see messages indicating:
   - PostgreSQL is ready
   - Django migrations are complete
   - Data ingestion is complete
   - Server is running on 0.0.0.0:8000

2. **Access the API**:
   - API Base URL: `http://localhost:8000`
   - Django Admin: `http://localhost:8000/admin`
     - Username: `admin`
     - Password: `admin`

3. **Test the API**:

   Install requests library:
   ```bash
   pip install requests
   ```

   Run the test script:
   ```bash
   python test_api.py
   ```

## Manual Testing

### 1. Register a Customer
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "age": 30,
    "monthly_income": 50000,
    "phone_number": 9876543210
  }'
```

### 2. Check Eligibility
```bash
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 200000,
    "interest_rate": 10.0,
    "tenure": 12
  }'
```

### 3. Create Loan
```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 200000,
    "interest_rate": 12.0,
    "tenure": 12
  }'
```

### 4. View Loan Details
```bash
curl http://localhost:8000/view-loan/1
```

### 5. View Customer Loans
```bash
curl http://localhost:8000/view-loans/1
```

## Architecture Overview

### Components
- **PostgreSQL**: Database for storing customer and loan data
- **Redis**: Message broker for Celery
- **Django Web App**: REST API server
- **Celery Worker**: Background task processor

### Key Features
1. **Credit Score Calculation**: Multi-factor scoring system
2. **Automatic Interest Rate Correction**: Based on credit score
3. **EMI Calculation**: Compound interest formula
4. **Data Ingestion**: Background workers for Excel file processing
5. **Transaction Safety**: Atomic database operations

### Credit Scoring Algorithm

The system calculates credit scores (0-100) based on 5 components:

1. **Past Loans Paid on Time** (35 points)
   - Ratio of EMIs paid on time to total EMIs

2. **Number of Loans** (20 points)
   - Optimal: 2-5 loans
   - Penalty for too few or too many

3. **Current Year Activity** (20 points)
   - Active loans in current year
   - Optimal: 1-3 loans

4. **Loan Volume** (15 points)
   - Total approved loans vs credit limit
   - Rewards responsible borrowing

5. **Debt Management** (10 points)
   - Current debt ratio
   - Lower is better

### Approval Rules

| Credit Score | Action |
|-------------|--------|
| > 50 | Approve at requested rate |
| 30-50 | Approve with min 12% rate |
| 10-30 | Approve with min 16% rate |
| < 10 | Reject |

Additional checks:
- Total EMIs must be ≤ 50% of monthly salary
- Current loans must be ≤ approved limit

## Troubleshooting

### Database Connection Issues
```bash
# Check if PostgreSQL is running
docker-compose ps

# View logs
docker-compose logs db
```

### Migration Issues
```bash
# Run migrations manually
docker-compose exec web python manage.py migrate
```

### Data Ingestion Issues
```bash
# Run data ingestion manually
docker-compose exec web python manage.py ingest_data
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web
docker-compose logs -f celery
```

## Stopping the Application

```bash
# Stop services
docker-compose down

# Stop and remove all data
docker-compose down -v
```

## Development

### Running Tests
```bash
docker-compose exec web python manage.py test
```

### Django Shell
```bash
docker-compose exec web python manage.py shell
```

### Create Superuser
```bash
docker-compose exec web python manage.py createsuperuser
```

## Project Structure

```
credit_approval_system/
├── credit_system/           # Django project
│   ├── settings.py         # Configuration
│   ├── urls.py             # URL routing
│   ├── celery.py           # Celery config
│   └── __init__.py
├── loans/                   # Main app
│   ├── models.py           # Customer & Loan models
│   ├── serializers.py      # API serializers
│   ├── views.py            # API endpoints
│   ├── utils.py            # Business logic
│   ├── tasks.py            # Celery tasks
│   └── management/
│       └── commands/
│           └── ingest_data.py
├── customer_data.xlsx       # Sample data
├── loan_data.xlsx          # Sample data
├── docker-compose.yml      # Docker orchestration
├── Dockerfile              # Container definition
├── requirements.txt        # Python dependencies
├── entrypoint.sh          # Startup script
├── README.md              # Full documentation
└── test_api.py            # API testing script
```
