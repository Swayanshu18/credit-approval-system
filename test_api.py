#!/usr/bin/env python
"""
Simple script to test the Credit Approval System API endpoints.
Run this after the server is up to verify all endpoints work correctly.

Usage:
    python test_api.py
"""

import requests
import json

BASE_URL = "http://localhost:8000"


def print_response(title, response):
    """Pretty print API response."""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    print(f"Response:")
    print(json.dumps(response.json(), indent=2))


def test_register_customer():
    """Test customer registration endpoint."""
    url = f"{BASE_URL}/register"
    data = {
        "first_name": "Alice",
        "last_name": "Johnson",
        "age": 28,
        "monthly_income": 60000,
        "phone_number": 9876543210
    }

    response = requests.post(url, json=data)
    print_response("1. REGISTER CUSTOMER", response)
    return response.json().get('customer_id')


def test_check_eligibility(customer_id):
    """Test loan eligibility check endpoint."""
    url = f"{BASE_URL}/check-eligibility"
    data = {
        "customer_id": customer_id,
        "loan_amount": 500000,
        "interest_rate": 10.0,
        "tenure": 24
    }

    response = requests.post(url, json=data)
    print_response("2. CHECK ELIGIBILITY", response)


def test_create_loan(customer_id):
    """Test loan creation endpoint."""
    url = f"{BASE_URL}/create-loan"
    data = {
        "customer_id": customer_id,
        "loan_amount": 300000,
        "interest_rate": 12.0,
        "tenure": 18
    }

    response = requests.post(url, json=data)
    print_response("3. CREATE LOAN", response)
    return response.json().get('loan_id')


def test_view_loan(loan_id):
    """Test view specific loan endpoint."""
    if not loan_id:
        print("\nSkipping view loan test - no loan ID available")
        return

    url = f"{BASE_URL}/view-loan/{loan_id}"
    response = requests.get(url)
    print_response("4. VIEW LOAN", response)


def test_view_loans(customer_id):
    """Test view customer loans endpoint."""
    url = f"{BASE_URL}/view-loans/{customer_id}"
    response = requests.get(url)
    print_response("5. VIEW CUSTOMER LOANS", response)


def main():
    """Run all API tests."""
    print("\n" + "="*60)
    print("CREDIT APPROVAL SYSTEM - API TESTS")
    print("="*60)

    try:
        # Test 1: Register a customer
        customer_id = test_register_customer()

        if not customer_id:
            print("\n❌ Customer registration failed. Cannot proceed with other tests.")
            return

        # Test 2: Check eligibility
        test_check_eligibility(customer_id)

        # Test 3: Create a loan
        loan_id = test_create_loan(customer_id)

        # Test 4: View specific loan
        test_view_loan(loan_id)

        # Test 5: View all customer loans
        test_view_loans(customer_id)

        print("\n" + "="*60)
        print("✅ ALL TESTS COMPLETED")
        print("="*60)

    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to the API server.")
        print("   Make sure the server is running at", BASE_URL)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")


if __name__ == "__main__":
    main()
