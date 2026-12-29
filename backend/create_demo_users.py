#!/usr/bin/env python3
"""
Script to create demo users for testing different roles
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database.connection import get_db_context
from app.models.user import User
from app.models.client import Client
from app.models.department import Department
from app.services.auth import AuthService
from datetime import datetime

def create_demo_users():
    """Create demo users for different roles"""
    with get_db_context() as db:
        # Create demo client
        demo_client = db.query(Client).filter(Client.name == "Demo Client").first()
        if not demo_client:
            demo_client = Client(
                name="Demo Client",
                contact_email="demo@client.com",
                billing_info='{"address": "456 Demo St", "city": "San Francisco", "state": "CA", "zip": "94102"}'
            )
            db.add(demo_client)
            db.commit()
            db.refresh(demo_client)
            print("Created demo client")

        # Create demo department
        demo_department = db.query(Department).filter(Department.name == "Demo Department").first()
        if not demo_department:
            demo_department = Department(
                name="Demo Department",
                description="Demo department for testing"
            )
            db.add(demo_department)
            db.commit()
            db.refresh(demo_department)
            print("Created demo department")

        # Demo users data
        demo_users = [
            {
                "name": "Admin User",
                "email": "admin@example.com",
                "password": "admin123",
                "role": "admin",
                "client_id": None,
                "department_id": None
            },
            {
                "name": "John Organizer",
                "email": "organizer@example.com",
                "password": "organizer123",
                "role": "organizer",
                "client_id": demo_client.id,
                "department_id": demo_department.id
            },
            {
                "name": "Jane Customer",
                "email": "customer@example.com",
                "password": "customer123",
                "role": "customer",
                "client_id": demo_client.id,
                "department_id": demo_department.id
            },
            {
                "name": "Mike Manager",
                "email": "manager@example.com",
                "password": "manager123",
                "role": "organizer",
                "client_id": demo_client.id,
                "department_id": demo_department.id
            }
        ]

        # Create users
        for user_data in demo_users:
            existing_user = db.query(User).filter(User.email == user_data["email"]).first()
            if not existing_user:
                user = User(
                    name=user_data["name"],
                    email=user_data["email"],
                    password_hash=AuthService.hash_password(user_data["password"]),
                    role=user_data["role"],
                    client_id=user_data["client_id"],
                    department_id=user_data["department_id"],
                    is_active=True,
                    phone="+1-555-0123",
                    created_at=datetime.utcnow()
                )
                db.add(user)
                print(f"Created user: {user_data['email']} ({user_data['role']})")
            else:
                print(f"User already exists: {user_data['email']}")

        db.commit()
        print("\nDemo users created successfully!")
        print("\nDemo Credentials:")
        print("=" * 50)
        for user_data in demo_users:
            print(f"Role: {user_data['role'].title()}")
            print(f"Email: {user_data['email']}")
            print(f"Password: {user_data['password']}")
            print("-" * 30)

if __name__ == "__main__":
    create_demo_users()
