from rest_framework import serializers
from .models import Customer, Loan
from decimal import Decimal
import math


class CustomerSerializer(serializers.ModelSerializer):
    """Serializer for Customer model."""

    class Meta:
        model = Customer
        fields = ['customer_id', 'first_name', 'last_name', 'age',
                  'phone_number', 'monthly_salary', 'approved_limit']
        read_only_fields = ['customer_id', 'approved_limit']


class RegisterCustomerSerializer(serializers.Serializer):
    """Serializer for customer registration."""

    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    age = serializers.IntegerField(min_value=18)
    monthly_income = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    phone_number = serializers.IntegerField()

    def create(self, validated_data):
        # Calculate approved limit: 36 * monthly_salary, rounded to nearest lakh
        monthly_income = validated_data['monthly_income']
        approved_limit = 36 * monthly_income

        # Round to nearest lakh (100,000)
        approved_limit = round(approved_limit / 100000) * 100000

        customer = Customer.objects.create(
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            age=validated_data['age'],
            phone_number=validated_data['phone_number'],
            monthly_salary=monthly_income,
            approved_limit=approved_limit
        )
        return customer


class CheckEligibilitySerializer(serializers.Serializer):
    """Serializer for checking loan eligibility."""

    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=0.01)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0)
    tenure = serializers.IntegerField(min_value=1)


class CreateLoanSerializer(serializers.Serializer):
    """Serializer for creating a new loan."""

    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=0.01)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0)
    tenure = serializers.IntegerField(min_value=1)


class LoanDetailSerializer(serializers.ModelSerializer):
    """Serializer for detailed loan view."""

    customer = serializers.SerializerMethodField()
    repayments_left = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = ['loan_id', 'customer', 'loan_amount', 'interest_rate',
                  'monthly_repayment', 'tenure', 'repayments_left']

    def get_customer(self, obj):
        return {
            'id': obj.customer.customer_id,
            'first_name': obj.customer.first_name,
            'last_name': obj.customer.last_name,
            'phone_number': obj.customer.phone_number,
            'age': obj.customer.age
        }

    def get_repayments_left(self, obj):
        return obj.repayments_left


class LoanListSerializer(serializers.ModelSerializer):
    """Serializer for listing customer loans."""

    repayments_left = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = ['loan_id', 'loan_amount', 'interest_rate',
                  'monthly_repayment', 'repayments_left']

    def get_repayments_left(self, obj):
        return obj.repayments_left
