from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import sqlite3
import os
import random

app = Flask(__name__)
app.secret_key = "hamar_bazar_super_secret_key"

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'hamar_bazar.db')

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Helper function to generate numeric OTPs
def generate_otp():
    return str(random.randint(1000, 9999))

# Middleware/context processor to inject global variables
@app.context_processor
def inject_global_data():
    return dict(
        current_user_id=session.get('user_id'),
        current_user_name=session.get('user_name'),
        current_delivery_boy_id=session.get('delivery_boy_id'),
        current_delivery_boy_name=session.get('delivery_boy_name'),
        current_vendor_shop_id=session.get('vendor_shop_id')
    )

# ----------------- LOGIN/LOGOUT ROUTES -----------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role')
        if role == 'customer':
            phone = request.form.get('phone')
            conn = get_db_connection()
            user = conn.execute('SELECT * FROM users WHERE phone = ?', (phone,)).fetchone()
            if user:
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                conn.close()
                return redirect(url_for('home'))
            else:
                # Dynamic auto-registration for new customer phone numbers
                cursor = conn.cursor()
                cursor.execute('INSERT INTO users (name, phone, address) VALUES (?, ?, ?)',
                               ('New Customer', phone, 'Add your delivery address here'))
                conn.commit()
                new_user_id = cursor.lastrowid
                session['user_id'] = new_user_id
                session['user_name'] = 'New Customer'
                conn.close()
                return redirect(url_for('profile', is_new='true'))
        elif role == 'vendor':
            shop_id = request.form.get('shop_id', 1)
            session['vendor_shop_id'] = int(shop_id)
            return redirect(url_for('vendor_dashboard', shop_id=shop_id))
        elif role == 'delivery':
            session['delivery_boy_id'] = 1
            session['delivery_boy_name'] = 'Amit Kumar'
            return redirect(url_for('delivery_dashboard'))
        elif role == 'admin':
            return redirect(url_for('admin_dashboard'))
            
    conn = get_db_connection()
    shops = conn.execute('SELECT * FROM shops').fetchall()
    conn.close()
    return render_template('login.html', shops=shops)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ----------------- CUSTOMER ROUTES -----------------

@app.route('/')
def home():
    conn = get_db_connection()
    shops = conn.execute('SELECT * FROM shops').fetchall()
    conn.close()
    return render_template('home.html', shops=shops)

@app.route('/category/<string:category_name>')
def shop_by_category(category_name):
    # Monopolistic constraint routing: 1 shop per category
    conn = get_db_connection()
    shop = conn.execute('SELECT id FROM shops WHERE UPPER(category) = ?', (category_name.upper(),)).fetchone()
    conn.close()
    if shop:
        return redirect(url_for('shop_detail', shop_id=shop['id']))
    else:
        return "Category Not Found", 404

@app.route('/shop/<int:shop_id>')
def shop_detail(shop_id):
    conn = get_db_connection()
    shop = conn.execute('SELECT * FROM shops WHERE id = ?', (shop_id,)).fetchone()
    if not shop:
        conn.close()
        return "Shop Not Found", 404
    products = conn.execute('SELECT * FROM products WHERE shop_id = ? AND is_available = 1', (shop_id,)).fetchall()
    conn.close()
    return render_template('shop.html', shop=shop, products=products)

@app.route('/cart')
def cart():
    # Customer will place orders via this page
    conn = get_db_connection()
    # We fetch shops for checkout mapping if needed
    shops = conn.execute('SELECT * FROM shops').fetchall()
    conn.close()
    return render_template('cart.html', shops=shops)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    user_id = session.get('user_id')
    if not user_id:
        # Simulator fallback
        session['user_id'] = 1
        session['user_name'] = 'Rahul Sharma'
        user_id = 1
        
    is_new = request.args.get('is_new') == 'true'
    conn = get_db_connection()
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE users 
            SET name = ?, phone = ?, address = ? 
            WHERE id = ?
        ''', (name, phone, address, user_id))
        conn.commit()
        
        # Update session
        session['user_name'] = name
        
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        conn.close()
        return render_template('profile.html', user=user, success=True)
        
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return render_template('profile.html', user=user, is_new=is_new)

@app.route('/orders')
def orders():
    conn = get_db_connection()
    user_orders = conn.execute('''
        SELECT o.*, s.shop_name, s.category 
        FROM orders o
        JOIN shops s ON o.shop_id = s.id
        WHERE o.customer_id = ?
        ORDER BY o.id DESC
    ''', (session.get('user_id'),)).fetchall()
    
    # Get items for all these orders
    orders_data = []
    for order in user_orders:
        items = conn.execute('''
            SELECT oi.*, p.name 
            FROM order_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = ?
        ''', (order['id'],)).fetchall()
        orders_data.append({
            'order': order,
            'items': items
        })
    conn.close()
    return render_template('orders.html', orders=orders_data)

# ----------------- MEDICAL ROUTES -----------------

@app.route('/medical')
def medical_home():
    return render_template('medical_home.html')

@app.route('/medical/prescription')
def medical_prescription():
    return render_template('upload_prescription.html')

@app.route('/medical/medicines')
def medical_medicines():
    return render_template('medicines.html')

@app.route('/medical/track')
def medical_track():
    return render_template('track_medical_order.html')

# ----------------- VENDOR ROUTES -----------------

@app.route('/vendor/dashboard')
def vendor_dashboard():
    # For simulation, we assume vendor controls shop_id = 1 (Shri Kirana Store) by default
    vendor_shop_id = request.args.get('shop_id', 1, type=int)
    conn = get_db_connection()
    shop = conn.execute('SELECT * FROM shops WHERE id = ?', (vendor_shop_id,)).fetchone()
    if not shop:
        conn.close()
        return "Shop not found", 404
        
    products = conn.execute('SELECT * FROM products WHERE shop_id = ?', (vendor_shop_id,)).fetchall()
    
    # Fetch orders for this shop
    shop_orders = conn.execute('''
        SELECT o.*, u.name as customer_name, u.phone as customer_phone, u.address as customer_address
        FROM orders o
        JOIN users u ON o.customer_id = u.id
        WHERE o.shop_id = ?
        ORDER BY o.id DESC
    ''', (vendor_shop_id,)).fetchall()
    
    orders_data = []
    for order in shop_orders:
        items = conn.execute('''
            SELECT oi.*, p.name 
            FROM order_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = ?
        ''', (order['id'],)).fetchall()
        orders_data.append({
            'order': order,
            'items': items
        })
        
    conn.close()
    return render_template('vendor_dashboard.html', shop=shop, products=products, orders=orders_data)

# ----------------- DELIVERY ROUTES -----------------

@app.route('/delivery/dashboard')
def delivery_dashboard():
    conn = get_db_connection()
    # Pool: orders ready for pickup or claimed by current delivery boy
    pool_orders = conn.execute('''
        SELECT o.*, u.name as customer_name, u.address as customer_address, s.shop_name, s.category
        FROM orders o
        JOIN users u ON o.customer_id = u.id
        JOIN shops s ON o.shop_id = s.id
        WHERE o.status = 'READY_FOR_PICKUP' AND o.delivery_boy_id IS NULL
        ORDER BY o.id DESC
    ''').fetchall()
    
    # My Claimed active orders
    my_orders = conn.execute('''
        SELECT o.*, u.name as customer_name, u.phone as customer_phone, u.address as customer_address, s.shop_name, s.category
        FROM orders o
        JOIN users u ON o.customer_id = u.id
        JOIN shops s ON o.shop_id = s.id
        WHERE o.delivery_boy_id = ? AND o.status IN ('READY_FOR_PICKUP', 'OUT_FOR_DELIVERY')
        ORDER BY o.id DESC
    ''', (session.get('delivery_boy_id'),)).fetchall()
    
    conn.close()
    return render_template('delivery_dashboard.html', pool_orders=pool_orders, my_orders=my_orders)

# ----------------- API ROUTINGS (AJAX & ACTIONS) -----------------

@app.route('/api/order/create', methods=['POST'])
def create_order():
    data = request.json
    if not data or 'cart' not in data or 'shop_id' not in data:
        return jsonify({'success': False, 'message': 'Invalid Cart Data'}), 400
        
    customer_id = session.get('user_id')
    shop_id = data['shop_id']
    cart_items = data['cart']
    total_amount = data.get('total_amount', 0.0)
    
    pickup_otp = generate_otp()
    delivery_otp = generate_otp()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Create order
        cursor.execute('''
            INSERT INTO orders (customer_id, shop_id, total_amount, status, pickup_otp, delivery_otp)
            VALUES (?, ?, ?, 'PENDING', ?, ?)
        ''', (customer_id, shop_id, total_amount, pickup_otp, delivery_otp))
        
        order_id = cursor.lastrowid
        
        # Create order items
        for item in cart_items:
            cursor.execute('''
                INSERT INTO order_items (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            ''', (order_id, item['id'], item['quantity'], item['price']))
            
        conn.commit()
        return jsonify({'success': True, 'order_id': order_id, 'message': 'Order placed successfully!'})
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        conn.close()

# API to check order statuses or alerts (JS Polling)
@app.route('/api/check-orders')
def check_orders():
    # If checking for vendor dashboard
    shop_id = request.args.get('shop_id', type=int)
    # If checking for delivery boy
    delivery_boy_id = request.args.get('delivery_boy_id', type=int)
    # If checking for customer
    customer_id = request.args.get('customer_id', type=int)
    
    conn = get_db_connection()
    
    if shop_id:
        # Get count of pending orders to trigger audio beep alert
        pending_count = conn.execute('SELECT COUNT(*) as count FROM orders WHERE shop_id = ? AND status = "PENDING"', (shop_id,)).fetchone()['count']
        orders = conn.execute('SELECT id, status FROM orders WHERE shop_id = ?', (shop_id,)).fetchall()
        conn.close()
        return jsonify({'pending_count': pending_count, 'orders': [dict(o) for o in orders]})
        
    elif delivery_boy_id:
        # Get counts of pool jobs
        pool_count = conn.execute('SELECT COUNT(*) as count FROM orders WHERE status = "READY_FOR_PICKUP" AND delivery_boy_id IS NULL').fetchone()['count']
        conn.close()
        return jsonify({'pool_count': pool_count})
        
    elif customer_id:
        # Return statuses of all active orders for customer live tracking timeline
        active_orders = conn.execute('SELECT id, status FROM orders WHERE customer_id = ? AND status != "DELIVERED"', (customer_id,)).fetchall()
        conn.close()
        return jsonify({'orders': [dict(o) for o in active_orders]})
        
    conn.close()
    return jsonify({'success': False, 'message': 'Parameter missing'}), 400

# Action: Vendor Accepts Order
@app.route('/api/vendor/order/accept/<int:order_id>', methods=['POST'])
def vendor_accept_order(order_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE orders SET status = "ACCEPTED" WHERE id = ? AND status = "PENDING"', (order_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Order accepted!'})

# Action: Vendor Marks Ready
@app.route('/api/vendor/order/ready/<int:order_id>', methods=['POST'])
def vendor_order_ready(order_id):
    conn = get_db_connection()
    order = conn.execute('SELECT pickup_otp FROM orders WHERE id = ?', (order_id,)).fetchone()
    if not order:
        conn.close()
        return jsonify({'success': False, 'message': 'Order not found'}), 404
        
    cursor = conn.cursor()
    cursor.execute('UPDATE orders SET status = "READY_FOR_PICKUP" WHERE id = ? AND status = "ACCEPTED"', (order_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'pickup_otp': order['pickup_otp'], 'message': 'Order is marked ready for pickup!'})

# Action: Vendor toggles product availability
@app.route('/api/vendor/product/toggle/<int:product_id>', methods=['POST'])
def vendor_product_toggle(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT is_available FROM products WHERE id = ?', (product_id,)).fetchone()
    if not product:
        conn.close()
        return jsonify({'success': False, 'message': 'Product not found'}), 404
        
    new_status = 0 if product['is_available'] else 1
    cursor = conn.cursor()
    cursor.execute('UPDATE products SET is_available = ? WHERE id = ?', (new_status, product_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'is_available': bool(new_status)})

# Action: Delivery boy claims job from pool
@app.route('/api/delivery/order/claim/<int:order_id>', methods=['POST'])
def delivery_claim_order(order_id):
    delivery_boy_id = session.get('delivery_boy_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Database row locking validation simulation: ensure it's still unassigned and READY_FOR_PICKUP
    order = conn.execute('SELECT * FROM orders WHERE id = ? AND status = "READY_FOR_PICKUP" AND delivery_boy_id IS NULL', (order_id,)).fetchone()
    if not order:
        conn.close()
        return jsonify({'success': False, 'message': 'Order already claimed or not ready.'}), 400
        
    cursor.execute('UPDATE orders SET delivery_boy_id = ? WHERE id = ?', (delivery_boy_id, order_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Order claimed successfully!'})

# Action: Delivery boy pickup order (Pickup OTP validation)
@app.route('/api/delivery/order/pickup/<int:order_id>', methods=['POST'])
def delivery_pickup_order(order_id):
    data = request.json
    entered_otp = data.get('otp')
    
    conn = get_db_connection()
    order = conn.execute('SELECT pickup_otp FROM orders WHERE id = ? AND delivery_boy_id = ?', (order_id, session.get('delivery_boy_id'))).fetchone()
    
    if not order:
        conn.close()
        return jsonify({'success': False, 'message': 'Order not found or not assigned to you.'}), 404
        
    if order['pickup_otp'] == entered_otp:
        cursor = conn.cursor()
        cursor.execute('UPDATE orders SET status = "OUT_FOR_DELIVERY" WHERE id = ?', (order_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Pickup verified! Order status updated to Out for Delivery.'})
    else:
        conn.close()
        return jsonify({'success': False, 'message': 'Incorrect Pickup OTP. Please verify with the vendor.'}), 400

# Action: Delivery boy deliver order (Delivery OTP validation)
@app.route('/api/delivery/order/deliver/<int:order_id>', methods=['POST'])
def delivery_deliver_order(order_id):
    data = request.json
    entered_otp = data.get('otp')
    
    conn = get_db_connection()
    order = conn.execute('SELECT delivery_otp FROM orders WHERE id = ? AND delivery_boy_id = ?', (order_id, session.get('delivery_boy_id'))).fetchone()
    
    if not order:
        conn.close()
        return jsonify({'success': False, 'message': 'Order not found or not assigned to you.'}), 404
        
    if order['delivery_otp'] == entered_otp:
        cursor = conn.cursor()
        cursor.execute('UPDATE orders SET status = "DELIVERED" WHERE id = ?', (order_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Delivery completed successfully!'})
    else:
        conn.close()
        return jsonify({'success': False, 'message': 'Incorrect Delivery OTP. Please verify with the customer.'}), 400

# ----------------- SUPER ADMIN ROUTES -----------------

@app.route('/admin/dashboard')
def admin_dashboard():
    conn = get_db_connection()
    
    # Shops list
    shops = conn.execute('SELECT * FROM shops').fetchall()
    
    # Active/All Orders list
    orders = conn.execute('''
        SELECT o.*, u.name as customer_name, s.shop_name, s.category, s.commission_pct, d.name as delivery_name
        FROM orders o
        JOIN users u ON o.customer_id = u.id
        JOIN shops s ON o.shop_id = s.id
        LEFT JOIN delivery_boys d ON o.delivery_boy_id = d.id
        ORDER BY o.id DESC
    ''').fetchall()
    
    # Analytics Calculation
    total_sales = 0.0
    commission_earned = 0.0
    completed_orders = 0
    
    for order in orders:
        if order['status'] == 'DELIVERED':
            total_sales += order['total_amount']
            # Calculate commission on total amount
            pct = order['commission_pct'] or 5.0
            commission_earned += (order['total_amount'] * pct) / 100.0
            completed_orders += 1
            
    conn.close()
    return render_template('admin_dashboard.html', 
                           shops=shops, 
                           orders=orders, 
                           total_sales=round(total_sales, 2),
                           commission_earned=round(commission_earned, 2),
                           completed_orders=completed_orders)

@app.route('/api/admin/shop/onboard', methods=['POST'])
def admin_onboard_shop():
    data = request.json
    shop_name = data.get('shop_name')
    category = data.get('category')
    commission_pct = data.get('commission_pct', 5.0)
    
    if not shop_name or not category:
        return jsonify({'success': False, 'message': 'Missing shop name or category'}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Enforce monopolistic category unique check
        cursor.execute('''
            INSERT INTO shops (shop_name, category, commission_pct)
            VALUES (?, ?, ?)
        ''', (shop_name, category, commission_pct))
        conn.commit()
        return jsonify({'success': True, 'message': f'Exclusive {category} shop onboarded successfully!'})
    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({'success': False, 'message': f'A monopolistic shop for the category "{category}" already exists!'}), 400
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/admin/order/delete/<int:order_id>', methods=['POST'])
def admin_delete_order(order_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM order_items WHERE order_id = ?', (order_id,))
        cursor.execute('DELETE FROM orders WHERE id = ?', (order_id,))
        conn.commit()
        return jsonify({'success': True, 'message': 'Order deleted/settled successfully!'})
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        conn.close()

# ----------------- SESSION CONTROLLER FOR MOCKING -----------------
@app.route('/mock/role-switch/<string:role>')
def mock_role_switch(role):
    if role == 'customer':
        session['user_id'] = 1
        session['user_name'] = 'Rahul Sharma'
        return redirect(url_for('home'))
    elif role == 'vendor':
        return redirect(url_for('vendor_dashboard'))
    elif role == 'delivery':
        session['delivery_boy_id'] = 1
        session['delivery_boy_name'] = 'Amit Kumar'
        return redirect(url_for('delivery_dashboard'))
    elif role == 'admin':
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
