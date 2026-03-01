"""
Test Bearer Token Authentication Flow

This script demonstrates how to test the authentication system.
Run this after starting the server: uvicorn main:app --reload
"""

import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_authentication_flow():
    """Test the complete authentication flow"""

    print("=" * 60)
    print("TESTING BEARER TOKEN AUTHENTICATION FLOW")
    print("=" * 60)

    # 1. Register a new user
    print("\n1. REGISTER NEW USER")
    print("-" * 60)

    user_data = {
        "email": "testuser@example.com",
        "username": "testuser",
        "full_name": "Test User",
        "password": "securepassword123"
    }

    response = requests.post(
        f"{BASE_URL}/users/",
        json=user_data,
        headers={"Content-Type": "application/json"}
    )

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    # 2. Login to get token
    print("\n2. LOGIN AND GET TOKEN")
    print("-" * 60)

    login_data = {
        "username": "testuser",
        "password": "securepassword123"
    }

    response = requests.post(
        f"{BASE_URL}/auth/login",
        json=login_data,
        headers={"Content-Type": "application/json"}
    )

    print(f"Status Code: {response.status_code}")
    response_json = response.json()
    print(f"Response: {json.dumps(response_json, indent=2)}")

    if response.status_code != 200:
        print("Login failed!")
        return

    # Extract token
    access_token = response_json.get("access_token")
    token_type = response_json.get("token_type")

    print(f"\nToken: {access_token}")
    print(f"Token Type: {token_type}")

    # 3. Get current user profile
    print("\n3. GET CURRENT USER PROFILE")
    print("-" * 60)

    headers = {
        "Authorization": f"{token_type} {access_token}"
    }

    response = requests.get(
        f"{BASE_URL}/auth/me",
        headers=headers
    )

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    # 4. Get all users (protected endpoint)
    print("\n4. GET ALL USERS (PROTECTED ENDPOINT)")
    print("-" * 60)

    response = requests.get(
        f"{BASE_URL}/users/",
        headers=headers
    )

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    # 5. Update user profile
    print("\n5. UPDATE USER PROFILE")
    print("-" * 60)

    update_data = {
        "full_name": "Updated Test User"
    }

    response = requests.put(
        f"{BASE_URL}/users/1",
        json=update_data,
        headers={**headers, "Content-Type": "application/json"}
    )

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    # 6. Logout
    print("\n6. LOGOUT")
    print("-" * 60)

    response = requests.post(
        f"{BASE_URL}/auth/logout",
        headers=headers
    )

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    # 7. Try to access protected endpoint without token
    print("\n7. TRY TO ACCESS PROTECTED ENDPOINT WITHOUT TOKEN")
    print("-" * 60)

    response = requests.get(f"{BASE_URL}/auth/me")

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    print("\n" + "=" * 60)
    print("AUTHENTICATION FLOW TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    try:
        test_authentication_flow()
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to the server!")
        print("Make sure the server is running: uvicorn main:app --reload")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")

