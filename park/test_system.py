"""
Quick test script to verify system functionality
Run this after setup to ensure everything works
"""

import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def test_health():
    """Test if server is running"""
    print_header("Testing Server Health")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"✓ Server is running: {response.json()}")
        return True
    except Exception as e:
        print(f"✗ Server not responding: {e}")
        return False

def test_slots():
    """Test slot management"""
    print_header("Testing Slot Management")
    try:
        response = requests.get(f"{BASE_URL}/api/slots/summary")
        data = response.json()
        if data['success']:
            print(f"✓ Total Slots: {data['overall']['total']}")
            print(f"✓ Available: {data['overall']['available']}")
            print(f"✓ Occupied: {data['overall']['occupied']}")
            print(f"✓ Occupancy Rate: {data['overall']['occupancy_rate']}%")
            return True
    except Exception as e:
        print(f"✗ Slot test failed: {e}")
        return False

def test_vehicle_entry():
    """Test vehicle entry"""
    print_header("Testing Vehicle Entry")
    try:
        test_plate = f"TEST{int(time.time()) % 1000}"
        response = requests.post(
            f"{BASE_URL}/api/entry",
            json={"license_plate": test_plate}
        )
        data = response.json()
        if data.get('success'):
            print(f"✓ Vehicle entered: {test_plate}")
            print(f"✓ Assigned slot: {data['slot']['slot_number']}")
            return test_plate
        else:
            print(f"✗ Entry failed: {data.get('error')}")
            return None
    except Exception as e:
        print(f"✗ Entry test failed: {e}")
        return None

def test_vehicle_exit(license_plate):
    """Test vehicle exit"""
    print_header("Testing Vehicle Exit & Billing")
    try:
        # Wait a bit to have some parking time
        print("Waiting 2 seconds to simulate parking time...")
        time.sleep(2)

        response = requests.post(
            f"{BASE_URL}/api/exit",
            json={
                "license_plate": license_plate,
                "payment_method": "cash"
            }
        )
        data = response.json()
        if data.get('success'):
            transaction = data['transaction']
            print(f"✓ Vehicle exited: {license_plate}")
            print(f"✓ Duration: {transaction['duration_minutes']} minutes")
            print(f"✓ Total Amount: ₹{transaction['total_amount']}")
            print(f"✓ Grace Period Applied: {transaction['grace_period_applied']}")
            return True
        else:
            print(f"✗ Exit failed: {data.get('error')}")
            return False
    except Exception as e:
        print(f"✗ Exit test failed: {e}")
        return False

def test_reservation():
    """Test reservation system"""
    print_header("Testing Reservation System")
    try:
        test_plate = f"RES{int(time.time()) % 1000}"
        response = requests.post(
            f"{BASE_URL}/api/reservations",
            json={
                "license_plate": test_plate,
                "user_phone": "+919876543210",
                "slot_type": "regular"
            }
        )
        data = response.json()
        if data.get('success'):
            print(f"✓ Reservation created: {test_plate}")
            print(f"✓ Slot: {data['slot']['slot_number']}")
            print(f"✓ Expires in: {data['expires_in_seconds']} seconds")

            # Test cancellation
            reservation_id = data['reservation']['id']
            cancel_response = requests.post(
                f"{BASE_URL}/api/reservations/{reservation_id}/cancel"
            )
            if cancel_response.json().get('success'):
                print(f"✓ Reservation cancelled successfully")
            return True
        else:
            print(f"✗ Reservation failed: {data.get('error')}")
            return False
    except Exception as e:
        print(f"✗ Reservation test failed: {e}")
        return False

def test_billing_api():
    """Test billing API"""
    print_header("Testing Billing API")
    try:
        # Get pricing
        response = requests.get(f"{BASE_URL}/api/billing/pricing")
        data = response.json()
        if data.get('success'):
            pricing = data['pricing']
            print(f"✓ Base Rate: ₹{pricing['base_rate']}")
            print(f"✓ Hourly Rate: ₹{pricing['hourly_rate']}")
            print(f"✓ Daily Rate: ₹{pricing['daily_rate']}")
            print(f"✓ Grace Period: {pricing['grace_period_minutes']} minutes")

        # Get revenue
        revenue_response = requests.get(f"{BASE_URL}/api/billing/revenue?period=today")
        revenue_data = revenue_response.json()
        if revenue_data.get('success'):
            print(f"✓ Today's Revenue: ₹{revenue_data['summary']['total_revenue']}")
            print(f"✓ Transactions: {revenue_data['summary']['total_transactions']}")
            return True
    except Exception as e:
        print(f"✗ Billing test failed: {e}")
        return False

def test_dashboard():
    """Test dashboard API"""
    print_header("Testing Dashboard API")
    try:
        response = requests.get(f"{BASE_URL}/api/admin/dashboard")
        data = response.json()
        if data.get('success'):
            print(f"✓ Vehicles Active: {data['vehicles']['active']}")
            print(f"✓ Slots Available: {data['slots']['available']}")
            print(f"✓ Active Reservations: {data['reservations']['active']}")
            print(f"✓ Today's Revenue: ₹{data['revenue']['today']}")
            return True
    except Exception as e:
        print(f"✗ Dashboard test failed: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("  SMART PARKING SYSTEM - TEST SUITE")
    print("="*60)
    print(f"  Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    results = {}

    # Test 1: Health check
    results['health'] = test_health()
    if not results['health']:
        print("\n✗ Server is not running. Please start the application first.")
        return

    # Test 2: Slots
    results['slots'] = test_slots()

    # Test 3: Vehicle Entry & Exit
    test_plate = test_vehicle_entry()
    if test_plate:
        results['entry'] = True
        results['exit'] = test_vehicle_exit(test_plate)
    else:
        results['entry'] = False
        results['exit'] = False

    # Test 4: Reservations
    results['reservations'] = test_reservation()

    # Test 5: Billing
    results['billing'] = test_billing_api()

    # Test 6: Dashboard
    results['dashboard'] = test_dashboard()

    # Summary
    print_header("TEST RESULTS SUMMARY")
    total_tests = len(results)
    passed_tests = sum(1 for v in results.values() if v)

    for test_name, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name.upper():20s} {status}")

    print("\n" + "-"*60)
    print(f"Total: {passed_tests}/{total_tests} tests passed")
    print("-"*60)

    if passed_tests == total_tests:
        print("\n🎉 All tests passed! System is working correctly.")
        print("\nNext steps:")
        print("1. Open http://localhost:3000 in your browser")
        print("2. Test the real-time dashboard")
        print("3. Configure your camera URLs in .env")
        print("4. Adjust slot coordinates in config/parking_slots.json")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")

    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    try:
        run_all_tests()
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user.")
    except Exception as e:
        print(f"\n\n✗ Unexpected error: {e}")
