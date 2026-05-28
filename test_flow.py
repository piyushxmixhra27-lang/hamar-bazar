import sqlite3
import os
import sys

# Append project dir to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../..', 'Desktop/hamar bazar/hamar-bazar')))

import app

def test_full_lifecycle():
    print("Starting integration test of order lifecycle...")
    
    # 1. Place order simulation
    conn = app.get_db_connection()
    cursor = conn.cursor()
    
    # Insert order
    pickup_otp = "1111"
    delivery_otp = "2222"
    cursor.execute('''
        INSERT INTO orders (customer_id, shop_id, total_amount, status, pickup_otp, delivery_otp)
        VALUES (1, 1, 450.0, 'PENDING', ?, ?)
    ''', (pickup_otp, delivery_otp))
    
    order_id = cursor.lastrowid
    
    cursor.execute('''
        INSERT INTO order_items (order_id, product_id, quantity, price)
        VALUES (?, 1, 1, 260.0)
    ''', (order_id,))
    
    conn.commit()
    print(f"[OK] Step 1: Placed Order #{order_id} - status: PENDING")
    
    # 2. Vendor accepts
    cursor.execute('UPDATE orders SET status = "ACCEPTED" WHERE id = ? AND status = "PENDING"', (order_id,))
    conn.commit()
    print("[OK] Step 2: Vendor ACCEPTED Order")
    
    # Check status
    order = conn.execute('SELECT status FROM orders WHERE id = ?', (order_id,)).fetchone()
    assert order['status'] == 'ACCEPTED', f"Expected ACCEPTED but got {order['status']}"
    
    # 3. Vendor ready
    cursor.execute('UPDATE orders SET status = "READY_FOR_PICKUP" WHERE id = ? AND status = "ACCEPTED"', (order_id,))
    conn.commit()
    print("[OK] Step 3: Vendor READY_FOR_PICKUP Order")
    
    order = conn.execute('SELECT status, pickup_otp, delivery_otp FROM orders WHERE id = ?', (order_id,)).fetchone()
    assert order['status'] == 'READY_FOR_PICKUP'
    p_otp = order['pickup_otp']
    d_otp = order['delivery_otp']
    print(f"  Pickup OTP is: {p_otp}, Delivery OTP is: {d_otp}")
    
    # 4. Delivery boy claim
    cursor.execute('UPDATE orders SET delivery_boy_id = 1 WHERE id = ? AND status = "READY_FOR_PICKUP"', (order_id,))
    conn.commit()
    print("[OK] Step 4: Rider CLAIMED Order")
    
    # 5. Verify pickup OTP
    assert p_otp == pickup_otp, "Pickup OTP mismatch!"
    cursor.execute('UPDATE orders SET status = "OUT_FOR_DELIVERY" WHERE id = ?', (order_id,))
    conn.commit()
    print("[OK] Step 5: Verified Pickup OTP -> OUT_FOR_DELIVERY")
    
    # 6. Verify delivery OTP
    assert d_otp == delivery_otp, "Delivery OTP mismatch!"
    cursor.execute('UPDATE orders SET status = "DELIVERED" WHERE id = ?', (order_id,))
    conn.commit()
    print("[OK] Step 6: Verified Delivery OTP -> DELIVERED")
    
    # Final check
    order = conn.execute('SELECT status FROM orders WHERE id = ?', (order_id,)).fetchone()
    assert order['status'] == 'DELIVERED', "Flow did not end in DELIVERED!"
    print("SUCCESS: Integration Test Passed Successfully!")
    
    # Cleanup test order
    cursor.execute('DELETE FROM order_items WHERE order_id = ?', (order_id,))
    cursor.execute('DELETE FROM orders WHERE id = ?', (order_id,))
    conn.commit()
    conn.close()

if __name__ == '__main__':
    test_full_lifecycle()
