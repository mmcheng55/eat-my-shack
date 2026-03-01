"""
Quick Start Guide for Bearer Token Authentication

This is a simple Python script to quickly test the authentication system.
Make sure your server is running first: uvicorn main:app --reload
"""

import requests
import json
from typing import Optional, Dict, Any

BASE_URL = "http://localhost:8000/api/v1"

class AuthClient:
    """Simple authentication client for testing"""

    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.token: Optional[str] = None
        self.token_type: str = "bearer"

    def register(self, email: str, username: str, password: str, full_name: str = None) -> Dict[str, Any]:
        """Register a new user"""
        data = {
            "email": email,
            "username": username,
            "password": password,
            "full_name": full_name or username
        }
        response = requests.post(f"{self.base_url}/users/", json=data)
        return response.json()

    def login(self, username: str, password: str) -> bool:
        """Login and store token"""
        data = {"username": username, "password": password}
        response = requests.post(f"{self.base_url}/auth/login", json=data)

        if response.status_code == 200:
            result = response.json()
            self.token = result.get("access_token")
            self.token_type = result.get("token_type", "bearer")
            return True
        return False

    def get_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        if not self.token:
            return {}
        return {"Authorization": f"{self.token_type} {self.token}"}

    def get_profile(self) -> Dict[str, Any]:
        """Get current user profile"""
        response = requests.get(f"{self.base_url}/auth/me", headers=self.get_headers())
        return response.json()

    def get_all_users(self) -> Dict[str, Any]:
        """Get all users"""
        response = requests.get(f"{self.base_url}/users/", headers=self.get_headers())
        return response.json()

    def get_user(self, user_id: int) -> Dict[str, Any]:
        """Get a specific user"""
        response = requests.get(f"{self.base_url}/users/{user_id}", headers=self.get_headers())
        return response.json()

    def logout(self) -> Dict[str, Any]:
        """Logout (invalidate token)"""
        response = requests.post(f"{self.base_url}/auth/logout", headers=self.get_headers())
        if response.status_code == 200:
            self.token = None
        return response.json()

if __name__ == "__main__":
    # Example usage
    client = AuthClient()

    print("=== Bearer Token Authentication Test ===\n")

    # 1. Register
    print("1. Registering user...")
    try:
        result = client.register(
            email="test@example.com",
            username="testuser",
            password="securepass123",
            full_name="Test User"
        )
        print(f"   Result: {json.dumps(result, indent=2)}\n")
    except Exception as e:
        print(f"   Error: {e}\n")

    # 2. Login
    print("2. Logging in...")
    if client.login("testuser", "securepass123"):
        print(f"   ✅ Login successful")
        print(f"   Token: {client.token[:20]}...\n")
    else:
        print(f"   ❌ Login failed\n")
        exit(1)

    # 3. Get profile
    print("3. Getting user profile...")
    try:
        profile = client.get_profile()
        print(f"   Result: {json.dumps(profile, indent=2)}\n")
    except Exception as e:
        print(f"   Error: {e}\n")

    # 4. Get all users
    print("4. Getting all users...")
    try:
        users = client.get_all_users()
        print(f"   Found {len(users)} users\n")
    except Exception as e:
        print(f"   Error: {e}\n")

    # 5. Logout
    print("5. Logging out...")
    try:
        result = client.logout()
        print(f"   Result: {json.dumps(result, indent=2)}\n")
    except Exception as e:
        print(f"   Error: {e}\n")

    print("=== Test Complete ===")

