from decimal import Decimal
from django.utils import timezone
from django.db.models import Sum, Q
from .models import Loan, Customer
import math


def calculate_monthly_payment(principal, annual_rate, tenure_months):
    """
    Calculate monthly EMI using compound interest formula.
    EMI = [P x R x (1+R)^N] / [(1+R)^N-1]
    """
    if annual_rate == 0:
        return principal / tenure_months

    # Convert annual rate to monthly rate
    monthly_rate = float(annual_rate) / 100 / 12
    principal = float(principal)

    # Calculate EMI using compound interest formula
    emi = principal * monthly_rate * math.pow(1 + monthly_rate, tenure_months) / \
          (math.pow(1 + monthly_rate, tenure_months) - 1)

    return Decimal(str(round(emi, 2)))


def calculate_credit_score(customer_id):
    """
    Calculate credit score for a customer based on historical loan data.

    Components:
    1. Past loans paid on time (35 points max)
    2. Number of loans taken in past (20 points max)
    3. Loan activity in current year (20 points max)
    4. Loan approved volume (15 points max)
    5. Current debt vs approved limit (10 points max)

    Returns: credit score (0-100)
    """
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return 0

    # Check if sum of current loans > approved limit
    current_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=timezone.now().date()
    )

    total_current_loan_amount = current_loans.aggregate(
        total=Sum('loan_amount')
    )['total'] or Decimal('0')

    if total_current_loan_amount > customer.approved_limit:
        return 0

    score = 0
    all_loans = Loan.objects.filter(customer=customer)
    total_loans = all_loans.count()

    if total_loans == 0:
        # New customer with no history
        return 50

    # Component 1: Past loans paid on time (35 points)
    total_emis = 0
    total_paid_on_time = 0

    for loan in all_loans:
        total_emis += loan.tenure
        total_paid_on_time += loan.emis_paid_on_time

    if total_emis > 0:
        on_time_ratio = total_paid_on_time / total_emis
        score += on_time_ratio * 35

    # Component 2: Number of loans taken (20 points)
    # More loans = more experience, but too many can be risky
    # Optimal range: 2-5 loans
    if total_loans >= 2 and total_loans <= 5:
        score += 20
    elif total_loans == 1:
        score += 10
    elif total_loans > 5:
        score += max(0, 20 - (total_loans - 5) * 2)

    # Component 3: Loan activity in current year (20 points)
    current_year = timezone.now().year
    current_year_loans = all_loans.filter(
        start_date__year=current_year
    ).count()

    if current_year_loans > 0 and current_year_loans <= 3:
        score += 20
    elif current_year_loans > 3:
        score += max(0, 20 - (current_year_loans - 3) * 5)

    # Component 4: Loan approved volume (15 points)
    total_approved = all_loans.aggregate(
        total=Sum('loan_amount')
    )['total'] or Decimal('0')

    if customer.approved_limit > 0:
        volume_ratio = float(total_approved) / float(customer.approved_limit)
        if volume_ratio <= 2:
            score += 15
        elif volume_ratio <= 5:
            score += 10
        else:
            score += 5

    # Component 5: Current debt management (10 points)
    if customer.approved_limit > 0:
        debt_ratio = float(customer.current_debt) / float(customer.approved_limit)
        if debt_ratio <= 0.3:
            score += 10
        elif debt_ratio <= 0.5:
            score += 7
        elif debt_ratio <= 0.7:
            score += 4
        else:
            score += 0

    return min(100, int(score))


def determine_interest_rate(credit_score, requested_rate):
    """
    Determine the corrected interest rate based on credit score.

    Rules:
    - credit_rating > 50: approve loan with requested rate
    - 50 > credit_rating > 30: approve with interest rate > 12%
    - 30 > credit_rating > 10: approve with interest rate > 16%
    - 10 > credit_rating: don't approve
    """
    if credit_score > 50:
        return True, requested_rate, requested_rate

    elif credit_score > 30:
        min_rate = Decimal('12.0')
        if requested_rate >= min_rate:
            return True, requested_rate, requested_rate
        else:
            return True, min_rate, requested_rate

    elif credit_score > 10:
        min_rate = Decimal('16.0')
        if requested_rate >= min_rate:
            return True, requested_rate, requested_rate
        else:
            return True, min_rate, requested_rate

    else:
        return False, None, requested_rate


def check_emi_limit(customer_id, new_monthly_emi):
    """
    Check if sum of all current EMIs + new EMI > 50% of monthly salary.
    Returns: (can_approve, current_emi_sum)
    """
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return False, Decimal('0')

    # Get all active loans
    active_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=timezone.now().date()
    )

    total_current_emi = active_loans.aggregate(
        total=Sum('monthly_repayment')
    )['total'] or Decimal('0')

    total_emi = total_current_emi + new_monthly_emi
    fifty_percent_salary = customer.monthly_salary * Decimal('0.5')

    return total_emi <= fifty_percent_salary, total_current_emi
