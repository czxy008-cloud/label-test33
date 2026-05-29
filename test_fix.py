import sys
sys.path.insert(0, '.')
from datetime import datetime, timedelta
from app.schemas.schemas import MedicationUpdate, FrequencyType

print("=== MedicationUpdate Validation Tests ===")

print("\n1. Set is_long_term=False without end_date -> should FAIL")
try:
    upd = MedicationUpdate(is_long_term=False)
    print("   FAIL: not blocked")
except Exception as e:
    print(f"   PASS: {str(e)[:60]}...")

print("\n2. Set is_long_term=False with end_date=None explicitly -> should FAIL")
try:
    upd = MedicationUpdate(is_long_term=False, end_date=None)
    print("   FAIL: not blocked")
except Exception as e:
    print(f"   PASS: {str(e)[:60]}...")

print("\n3. Set is_long_term=False with valid end_date -> should PASS")
try:
    upd = MedicationUpdate(is_long_term=False, end_date=datetime.now() + timedelta(days=30))
    print("   PASS: accepted")
except Exception as e:
    print(f"   FAIL: {e}")

print("\n4. Set is_long_term=True with end_date -> should FAIL")
try:
    upd = MedicationUpdate(is_long_term=True, end_date=datetime.now() + timedelta(days=30))
    print("   FAIL: not blocked")
except Exception as e:
    print(f"   PASS: {str(e)[:60]}...")

print("\n5. Set is_long_term=True without end_date -> should PASS")
try:
    upd = MedicationUpdate(is_long_term=True)
    print("   PASS: accepted")
except Exception as e:
    print(f"   FAIL: {e}")

print("\n6. Update only name (no is_long_term change) -> should PASS")
try:
    upd = MedicationUpdate(name="new name")
    print("   PASS: accepted")
except Exception as e:
    print(f"   FAIL: {e}")

print("\n=== Done ===")
