from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
from datetime import timedelta

from .models import Customer, Loan
from .serializers import (
    RegisterCustomerSerializer,
    CheckEligibilitySerializer,
    CreateLoanSerializer,
    LoanDetailSerializer,
    LoanListSerializer
)
from .utils import (
    calculate_credit_score,
    determine_interest_rate,
    check_emi_limit,
    calculate_monthly_payment
)


@api_view(['POST'])
def register_customer(request):
    """
    Register a new customer.
    POST /register
    """
    serializer = RegisterCustomerSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    customer = serializer.save()

    response_data = {
        'customer_id': customer.customer_id,
        'name': f"{customer.first_name} {customer.last_name}",
        'age': customer.age,
        'monthly_income': customer.monthly_salary,
        'approved_limit': customer.approved_limit,
        'phone_number': customer.phone_number
    }

    return Response(response_data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def check_eligibility(request):
    """
    Check loan eligibility for a customer.
    POST /check-eligibility
    """
    serializer = CheckEligibilitySerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    customer_id = serializer.validated_data['customer_id']
    loan_amount = serializer.validated_data['loan_amount']
    interest_rate = serializer.validated_data['interest_rate']
    tenure = serializer.validated_data['tenure']

    # Check if customer exists
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Calculate credit score
    credit_score = calculate_credit_score(customer_id)

    # Determine if loan can be approved and corrected interest rate
    can_approve, corrected_rate, original_rate = determine_interest_rate(
        credit_score,
        interest_rate
    )

    # Calculate monthly installment with corrected rate
    monthly_installment = Decimal('0.00')
    if can_approve and corrected_rate:
        monthly_installment = calculate_monthly_payment(
            loan_amount,
            corrected_rate,
            tenure
        )

        # Check EMI limit (50% of monthly salary)
        emi_check, current_emi = check_emi_limit(customer_id, monthly_installment)
        if not emi_check:
            can_approve = False
            corrected_rate = None
            monthly_installment = Decimal('0.00')

    response_data = {
        'customer_id': customer_id,
        'approval': can_approve,
        'interest_rate': float(original_rate),
        'corrected_interest_rate': float(corrected_rate) if corrected_rate else float(original_rate),
        'tenure': tenure,
        'monthly_installment': float(monthly_installment)
    }

    return Response(response_data, status=status.HTTP_200_OK)


@api_view(['POST'])
def create_loan(request):
    """
    Create a new loan based on eligibility.
    POST /create-loan
    """
    serializer = CreateLoanSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    customer_id = serializer.validated_data['customer_id']
    loan_amount = serializer.validated_data['loan_amount']
    interest_rate = serializer.validated_data['interest_rate']
    tenure = serializer.validated_data['tenure']

    # Check if customer exists
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Calculate credit score
    credit_score = calculate_credit_score(customer_id)

    # Determine if loan can be approved
    can_approve, corrected_rate, original_rate = determine_interest_rate(
        credit_score,
        interest_rate
    )

    if not can_approve:
        return Response({
            'loan_id': None,
            'customer_id': customer_id,
            'loan_approved': False,
            'message': 'Loan not approved due to low credit score',
            'monthly_installment': 0.0
        }, status=status.HTTP_200_OK)

    # Calculate monthly installment
    monthly_installment = calculate_monthly_payment(
        loan_amount,
        corrected_rate,
        tenure
    )

    # Check EMI limit
    emi_check, current_emi = check_emi_limit(customer_id, monthly_installment)
    if not emi_check:
        return Response({
            'loan_id': None,
            'customer_id': customer_id,
            'loan_approved': False,
            'message': 'Loan not approved: Sum of all EMIs exceeds 50% of monthly salary',
            'monthly_installment': 0.0
        }, status=status.HTTP_200_OK)

    # Create the loan
    try:
        with transaction.atomic():
            today = timezone.now().date()
            end_date = today + timedelta(days=tenure * 30)  # Approximate

            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=corrected_rate,
                monthly_repayment=monthly_installment,
                emis_paid_on_time=0,
                start_date=today,
                end_date=end_date
            )

            # Update customer's current debt
            customer.current_debt += loan_amount
            customer.save()

            return Response({
                'loan_id': loan.loan_id,
                'customer_id': customer_id,
                'loan_approved': True,
                'message': 'Loan approved successfully',
                'monthly_installment': float(monthly_installment)
            }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response(
            {'error': 'Failed to create loan', 'details': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def view_loan(request, loan_id):
    """
    View details of a specific loan.
    GET /view-loan/<loan_id>
    """
    loan = get_object_or_404(Loan, loan_id=loan_id)
    serializer = LoanDetailSerializer(loan)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def view_loans(request, customer_id):
    """
    View all loans for a specific customer.
    GET /view-loans/<customer_id>
    """
    # Check if customer exists
    customer = get_object_or_404(Customer, customer_id=customer_id)

    # Get all loans for the customer
    loans = Loan.objects.filter(customer=customer)

    serializer = LoanListSerializer(loans, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)
