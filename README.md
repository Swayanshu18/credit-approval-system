# Credit Approval System

A Django-based REST API system for managing credit approvals based on customer data and historical loan information.

## Features

- Customer registration with automatic credit limit calculation
- Loan eligibility checking based on credit score
- Loan creation with automatic interest rate correction
- Credit score calculation based on multiple factors
- Background task processing using Celery
- PostgreSQL database
- Fully dockerized application

## Tech Stack

- Python 3.11
- Django 4.2+
- Django REST Framework
- PostgreSQL 15
- Redis (for Celery)
- Celery (background tasks)
- Docker & Docker Compose

## Project Structure

```
credit_approval_system/
├── credit_system/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py
├── loans/                  # Main application
│   ├── models.py          # Customer and Loan models
│   ├── serializers.py     # DRF serializers
│   ├── views.py           # API endpoints
│   ├── urls.py            # URL routing
│   ├── utils.py           # Credit score calculation logic
│   ├── tasks.py           # Celery tasks
│   ├── admin.py           # Django admin configuration
│   └── management/
│       └── commands/
│           └── ingest_data.py  # Data ingestion command
├── customer_data.xlsx     # Sample customer data
├── loan_data.xlsx         # Sample loan data
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Setup Instructions

### Prerequisites

- Docker
- Docker Compose

### Running the Application

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd credit_approval_system
   ```

2. Build and start all services:
   ```bash
   docker-compose up --build
   ```

   This will start:
   - PostgreSQL database (port 5432)
   - Redis (port 6379)
   - Django web server (port 8000)
   - Celery worker

3. In a new terminal, run migrations:
   ```bash
   docker-compose exec web python manage.py makemigrations
   docker-compose exec web python manage.py migrate
   ```

4. Ingest the Excel data:
   ```bash
   docker-compose exec web python manage.py ingest_data
   ```

5. (Optional) Create a superuser for Django admin:
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

6. The API is now available at `http://localhost:8000`

### Stopping the Application

```bash
docker-compose down
```

To remove all data (including database):
```bash
docker-compose down -v
```

## API Endpoints

### 1. Register Customer

**POST** `/register`

Register a new customer with automatic credit limit calculation.

**Request Body:**
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_income": 50000,
  "phone_number": 9876543210
}
```

**Response:**
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_income": 50000,
  "approved_limit": 1800000,
  "phone_number": 9876543210
}
```

### 2. Check Eligibility

**POST** `/check-eligibility`

Check if a customer is eligible for a loan.

**Request Body:**
```json
{
  "customer_id": 1,
  "loan_amount": 200000,
  "interest_rate": 10.5,
  "tenure": 12
}
```

**Response:**
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 10.5,
  "corrected_interest_rate": 12.0,
  "tenure": 12,
  "monthly_installment": 17740.83
}
```

### 3. Create Loan

**POST** `/create-loan`

Create a new loan for a customer.

**Request Body:**
```json
{
  "customer_id": 1,
  "loan_amount": 200000,
  "interest_rate": 12.0,
  "tenure": 12
}
```

**Response:**
```json
{
  "loan_id": 1,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 17740.83
}
```

### 4. View Loan

**GET** `/view-loan/<loan_id>`

View details of a specific loan.

**Response:**
```json
{
  "loan_id": 1,
  "customer": {
    "id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": 9876543210,
    "age": 30
  },
  "loan_amount": 200000,
  "interest_rate": 12.0,
  "monthly_repayment": 17740.83,
  "tenure": 12,
  "repayments_left": 12
}
```

### 5. View Customer Loans

**GET** `/view-loans/<customer_id>`

View all loans for a specific customer.

**Response:**
```json
[
  {
    "loan_id": 1,
    "loan_amount": 200000,
    "interest_rate": 12.0,
    "monthly_repayment": 17740.83,
    "repayments_left": 12
  }
]
```

## Credit Score Calculation

The system calculates credit scores (0-100) based on:

1. **Past loans paid on time** (35 points max)
   - Ratio of EMIs paid on time vs total EMIs

2. **Number of loans taken** (20 points max)
   - Optimal range: 2-5 loans

3. **Loan activity in current year** (20 points max)
   - Active loans in the current year

4. **Loan approved volume** (15 points max)
   - Total loan amount vs approved limit

5. **Current debt management** (10 points max)
   - Current debt ratio vs approved limit

### Approval Rules

- **Credit score > 50**: Loan approved at requested interest rate
- **50 > Credit score > 30**: Loan approved with minimum 12% interest rate
- **30 > Credit score > 10**: Loan approved with minimum 16% interest rate
- **Credit score < 10**: Loan not approved
- **Sum of EMIs > 50% of monthly salary**: Loan not approved
- **Current loans > Approved limit**: Credit score = 0

## EMI Calculation

The system uses the compound interest formula:

```
EMI = [P × R × (1+R)^N] / [(1+R)^N - 1]
```

Where:
- P = Principal loan amount
- R = Monthly interest rate (annual rate / 12 / 100)
- N = Tenure in months

## Data Ingestion

The system includes a management command to ingest data from Excel files:

```bash
python manage.py ingest_data
```

This command:
- Reads `customer_data.xlsx` and `loan_data.xlsx`
- Creates or updates Customer records
- Creates or updates Loan records
- Handles errors gracefully

For background processing, you can also use the Celery task:

```python
from loans.tasks import ingest_data_async
ingest_data_async.delay()
```

## Django Admin

Access the Django admin interface at `http://localhost:8000/admin`

You can manage:
- Customers
- Loans

## Development

### Local Development (without Docker)

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables:
   ```bash
   export DB_NAME=credit_system
   export DB_USER=postgres
   export DB_PASSWORD=postgres
   export DB_HOST=localhost
   export DB_PORT=5432
   ```

3. Run migrations:
   ```bash
   python manage.py migrate
   ```

4. Start the development server:
   ```bash
   python manage.py runserver
   ```

5. Start Celery worker (in another terminal):
   ```bash
   celery -A credit_system worker --loglevel=info
   ```

## Testing

The application includes proper error handling and validation:

- Input validation using DRF serializers
- Database transaction management
- Proper HTTP status codes
- Error messages for debugging

## Architecture Highlights

- **Separation of Concerns**: Business logic separated into utils.py
- **Transaction Management**: Atomic database operations
- **Error Handling**: Comprehensive error handling with appropriate status codes
- **Scalability**: Celery for background tasks
- **Database Optimization**: Proper indexes on frequently queried fields
- **Security**: Input validation and sanitization

## License

This project is created for an internship assignment.
