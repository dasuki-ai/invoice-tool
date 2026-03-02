#!/usr/bin/env python3
"""
CLI script to create users for the Invoice Tool.
Usage: python create_user.py <username> <password>
"""

import sys
import os

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app.models import User
from app.auth import get_password_hash


def create_user(username: str, password: str) -> bool:
    """Create a new user with the given username and password"""
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if user already exists
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            print(f"Error: User '{username}' already exists.")
            return False
        
        # Create new user
        user = User(
            username=username,
            password_hash=get_password_hash(password)
        )
        db.add(user)
        db.commit()
        
        print(f"Successfully created user '{username}'")
        return True
    except Exception as e:
        print(f"Error creating user: {e}")
        db.rollback()
        return False
    finally:
        db.close()


def list_users():
    """List all users"""
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        users = db.query(User).all()
        if not users:
            print("No users found.")
            return
        
        print("\nExisting users:")
        print("-" * 40)
        for user in users:
            print(f"  - {user.username} (created: {user.created_at})")
        print()
    finally:
        db.close()


def delete_user(username: str) -> bool:
    """Delete a user by username"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            print(f"Error: User '{username}' not found.")
            return False
        
        db.delete(user)
        db.commit()
        print(f"Successfully deleted user '{username}'")
        return True
    except Exception as e:
        print(f"Error deleting user: {e}")
        db.rollback()
        return False
    finally:
        db.close()


def main():
    if len(sys.argv) < 2:
        print("Invoice Tool - User Management")
        print("-" * 40)
        print("Usage:")
        print("  python create_user.py create <username> <password>  - Create a new user")
        print("  python create_user.py list                          - List all users")
        print("  python create_user.py delete <username>             - Delete a user")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "create":
        if len(sys.argv) != 4:
            print("Usage: python create_user.py create <username> <password>")
            sys.exit(1)
        username = sys.argv[2]
        password = sys.argv[3]
        success = create_user(username, password)
        sys.exit(0 if success else 1)
    
    elif command == "list":
        list_users()
        sys.exit(0)
    
    elif command == "delete":
        if len(sys.argv) != 3:
            print("Usage: python create_user.py delete <username>")
            sys.exit(1)
        username = sys.argv[2]
        success = delete_user(username)
        sys.exit(0 if success else 1)
    
    else:
        # Legacy support: python create_user.py <username> <password>
        if len(sys.argv) == 3:
            username = sys.argv[1]
            password = sys.argv[2]
            success = create_user(username, password)
            sys.exit(0 if success else 1)
        else:
            print(f"Unknown command: {command}")
            sys.exit(1)


if __name__ == "__main__":
    main()
