#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from app.models import CustomUser

# Test 1: Check if CustomUser table exists
print("=" * 50)
print("TEST 1: Checking CustomUser table...")
try:
    count = CustomUser.objects.count()
    print(f"OK - CustomUser table exists. Current users: {count}")
except Exception as e:
    print(f"ERROR accessing CustomUser: {e}")
    sys.exit(1)

# Test 2: Try to create a user
print("\n" + "=" * 50)
print("TEST 2: Creating test user...")
try:
    # Delete if exists
    CustomUser.objects.filter(username='debugtest').delete()

    user = CustomUser.objects.create_user(
        username='debugtest',
        email='debug@test.com',
        password='DebugPass123'
    )
    print(f"OK - User created successfully!")
    print(f"   Username: {user.username}")
    print(f"   Email: {user.email}")
    print(f"   Role: {user.role}")
    print(f"   ID: {user.id}")

except Exception as e:
    print(f"ERROR creating user: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 3: Try to fetch the user
print("\n" + "=" * 50)
print("TEST 3: Fetching user...")
try:
    fetched = CustomUser.objects.get(username='debugtest')
    print(f"OK - User fetched successfully!")
    print(f"   Username: {fetched.username}")
    print(f"   Email: {fetched.email}")
    print(f"   Role: {fetched.role}")
except Exception as e:
    print(f"ERROR fetching user: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("ALL TESTS PASSED!")
print("The database and user creation are working fine.")
print("The 500 error must be coming from the serializer or view logic.")
