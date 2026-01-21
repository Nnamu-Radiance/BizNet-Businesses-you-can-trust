#!/usr/bin/env python3
"""
Setup script to initialize admin user
Run this once after creating your first user to promote them to admin
"""

import firebase_admin
from firebase_admin import credentials, firestore
import os
import sys

# Initialize Firebase
FIREBASE_KEY_PATH = os.path.join(os.path.dirname(__file__), "services/auth/firebase-key.json")

if os.path.exists(FIREBASE_KEY_PATH):
    cred = credentials.Certificate(FIREBASE_KEY_PATH)
    firebase_admin.initialize_app(cred)
else:
    print("❌ firebase-key.json not found!")
    sys.exit(1)

db = firestore.client()

def make_admin(username):
    """Promote a user to admin"""
    try:
        # Find user by username
        users_ref = db.collection('users')
        query = users_ref.where('username', '==', username).limit(1)
        docs = list(query.stream())
        
        if not docs:
            print(f"❌ User '{username}' not found")
            return False
        
        user_doc = docs[0]
        user_id = user_doc.id
        
        # Update user to be admin
        user_doc.reference.update({'is_admin': True})
        
        print(f"✅ User '{username}' (UID: {user_id}) has been promoted to admin!")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def list_users():
    """List all users"""
    try:
        users_ref = db.collection('users')
        docs = list(users_ref.stream())
        
        if not docs:
            print("❌ No users found")
            return
        
        print("\n📋 All Users:")
        print("-" * 60)
        for doc in docs:
            data = doc.to_dict()
            admin_badge = "👨‍💼 ADMIN" if data.get('is_admin') else ""
            verified_badge = "✅ VERIFIED" if data.get('email_verified') else "⏳ UNVERIFIED"
            print(f"  • {data['username']:20} ({data['email']:30}) {verified_badge} {admin_badge}")
        print("-" * 60)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python setup_admin.py <username>")
        print("  or")
        print("       python setup_admin.py --list")
        print("\nExample:")
        print("  python setup_admin.py john_doe")
        list_users()
        sys.exit(0)
    
    if sys.argv[1] == "--list":
        list_users()
    else:
        username = sys.argv[1]
        make_admin(username)
