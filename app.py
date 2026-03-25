from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from functools import wraps
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'food_order_secret_2024'

DB_CONFIG = dict(
    host=os.environ.get('MYSQLHOST', 'localhost'),
    user=os.environ.get('MYSQLUSER', 'root'),
    password=os.environ.get('MYSQLPASSWORD', 'Pubg@123'),
    database=os.environ.get('MYSQLDATABASE', 'food_order_db'),
    port=int(os.environ.get('MYSQLPORT', 3306)),
    charset='utf8mb4'
)

# ─────────────────────────────────────────────────────────────────────────────
#  DB Helper
# ─────────────────────────────────────────────────────────────────────────────
def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def query(sql, params=None, fetchone=False, commit=False):
    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params or ())
    if commit:
        conn.commit()
        result = cursor.lastrowid
    elif fetchone:
        result = cursor.fetchone()
    else:
        result = cursor.fetchall()
    cursor.close()
    conn.close()
    return result

# ─────────────────────────────────────────────────────────────────────────────
#  Auth Decorators
# ─────────────────────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('role') not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ─────────────────────────────────────────────────────────────────────────────
#  Auth Routes
# ─────────────────────────────────────────────────────────────────────────────
USERS = {
    'admin':  {'password': 'admin123',  'role': 'admin',  'name': 'Administrator'},
    'staff':  {'password': 'staff123',  'role': 'staff',  'name': 'Admin Staff'},
    'customer':{'password':'cust123',   'role': 'customer','name': 'Demo Customer'},
}

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = USERS.get(username)
        if user and user['password'] == password:
            session['user']  = username
            session['role']  = user['role']
            session['name']  = user['name']
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─────────────────────────────────────────────────────────────────────────────
#  Dashboard
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    stats = {}
    stats['total_orders']      = query("SELECT COUNT(*) AS c FROM Orders", fetchone=True)['c']
    stats['total_customers']   = query("SELECT COUNT(*) AS c FROM Customers", fetchone=True)['c']
    stats['total_restaurants'] = query("SELECT COUNT(*) AS c FROM Restaurants", fetchone=True)['c']
    stats['total_revenue']     = query(
        "SELECT IFNULL(SUM(Amount),0) AS r FROM Payments WHERE Payment_Status='Paid'",
        fetchone=True)['r']
    stats['pending_orders']    = query(
        "SELECT COUNT(*) AS c FROM Orders WHERE Status IN ('Placed','Preparing')",
        fetchone=True)['c']
    recent_orders = query(
        """SELECT o.Order_ID, c.Name AS Customer, r.Name AS Restaurant,
                  o.Order_Date, o.Status, o.Total_Amount
           FROM Orders o
           JOIN Customers c ON o.Customer_ID=c.Customer_ID
           JOIN Restaurants r ON o.Restaurant_ID=r.Restaurant_ID
           ORDER BY o.Order_Date DESC LIMIT 8"""
    )
    top_restaurants = query(
        """SELECT r.Name, COUNT(o.Order_ID) AS order_count,
                  IFNULL(SUM(p.Amount),0) AS revenue
           FROM Restaurants r
           JOIN Orders o ON r.Restaurant_ID=o.Restaurant_ID
           LEFT JOIN Payments p ON o.Order_ID=p.Order_ID AND p.Payment_Status='Paid'
           GROUP BY r.Restaurant_ID, r.Name
           ORDER BY revenue DESC LIMIT 5"""
    )
    return render_template('dashboard.html', stats=stats,
                           recent_orders=recent_orders,
                           top_restaurants=top_restaurants)

# ─────────────────────────────────────────────────────────────────────────────
#  Customers
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/customers')
@login_required
def customers():
    search = request.args.get('q', '')
    if search:
        rows = query(
            "SELECT * FROM Customers WHERE Name LIKE %s OR Email LIKE %s OR City LIKE %s",
            (f'%{search}%', f'%{search}%', f'%{search}%'))
    else:
        rows = query("SELECT * FROM Customers ORDER BY Customer_ID DESC")
    return render_template('customers.html', customers=rows, search=search)

@app.route('/customers/add', methods=['GET','POST'])
@login_required
@role_required('admin','staff')
def add_customer():
    if request.method == 'POST':
        f = request.form
        query(
            """INSERT INTO Customers (Name,Email,Phone,Address,City,Registration_Date,Is_Active)
               VALUES (%s,%s,%s,%s,%s,%s,1)""",
            (f['name'],f['email'],f['phone'],f['address'],f['city'],
             datetime.now().date()),
            commit=True)
        flash('Customer added successfully!', 'success')
        return redirect(url_for('customers'))
    return render_template('customer_form.html', customer=None)

@app.route('/customers/edit/<int:cid>', methods=['GET','POST'])
@login_required
@role_required('admin','staff')
def edit_customer(cid):
    if request.method == 'POST':
        f = request.form
        query(
            "UPDATE Customers SET Name=%s,Email=%s,Phone=%s,Address=%s,City=%s WHERE Customer_ID=%s",
            (f['name'],f['email'],f['phone'],f['address'],f['city'],cid), commit=True)
        flash('Customer updated!', 'success')
        return redirect(url_for('customers'))
    customer = query("SELECT * FROM Customers WHERE Customer_ID=%s", (cid,), fetchone=True)
    return render_template('customer_form.html', customer=customer)

# ─────────────────────────────────────────────────────────────────────────────
#  Restaurants
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/restaurants')
@login_required
def restaurants():
    cuisine_filter = request.args.get('cuisine', '')
    if cuisine_filter:
        rows = query("SELECT * FROM Restaurants WHERE Cuisine_Type=%s ORDER BY Rating DESC",
                     (cuisine_filter,))
    else:
        rows = query("SELECT * FROM Restaurants ORDER BY Rating DESC")
    cuisines = query("SELECT DISTINCT Cuisine_Type FROM Restaurants ORDER BY Cuisine_Type")
    return render_template('restaurant.html', restaurants=rows,
                           cuisines=cuisines, cuisine_filter=cuisine_filter)

@app.route('/restaurants/add', methods=['GET','POST'])
@login_required
@role_required('admin','staff')
def add_restaurant():
    if request.method == 'POST':
        f = request.form
        query(
            """INSERT INTO Restaurants (Name,Cuisine_Type,Address,City,Phone,Rating,Status,Opening_Year)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (f['name'],f['cuisine'],f['address'],f['city'],f['phone'],
             0, f['status'], f['opening_year']),
            commit=True)
        flash('Restaurant added!', 'success')
        return redirect(url_for('restaurants'))
    return render_template('restaurant_form.html', restaurant=None)

@app.route('/restaurants/<int:rid>/menu')
@login_required
def restaurant_menu(rid):
    restaurant = query("SELECT * FROM Restaurants WHERE Restaurant_ID=%s", (rid,), fetchone=True)
    menu = query("SELECT * FROM Menu_Items WHERE Restaurant_ID=%s ORDER BY Category, Name", (rid,))
    return render_template('menu.html', restaurant=restaurant, menu=menu)

@app.route('/menu/toggle/<int:item_id>')
@login_required
@role_required('admin','staff')
def toggle_menu_item(item_id):
    query("UPDATE Menu_Items SET Is_Available = NOT Is_Available WHERE Item_ID=%s",
          (item_id,), commit=True)
    flash('Item availability updated.', 'success')
    return redirect(request.referrer or url_for('restaurants'))

@app.route('/menu/add/<int:rid>', methods=['POST'])
@login_required
@role_required('admin','staff')
def add_menu_item(rid):
    f = request.form
    query(
        "INSERT INTO Menu_Items (Restaurant_ID,Name,Category,Price,Is_Veg) VALUES (%s,%s,%s,%s,%s)",
        (rid, f['name'], f['category'], f['price'], 1 if f.get('is_veg') else 0),
        commit=True)
    flash('Menu item added!', 'success')
    return redirect(url_for('restaurant_menu', rid=rid))

# ─────────────────────────────────────────────────────────────────────────────
#  Orders
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/orders')
@login_required
def orders():
    status_filter = request.args.get('status', '')
    date_from     = request.args.get('date_from', '')
    date_to       = request.args.get('date_to', '')
    sql = """SELECT o.Order_ID, c.Name AS Customer, r.Name AS Restaurant,
                    o.Order_Date, o.Status, o.Total_Amount,
                    p.Payment_Status, p.Payment_Method
             FROM Orders o
             JOIN Customers c ON o.Customer_ID=c.Customer_ID
             JOIN Restaurants r ON o.Restaurant_ID=r.Restaurant_ID
             LEFT JOIN Payments p ON o.Order_ID=p.Order_ID
             WHERE 1=1"""
    params = []
    if status_filter:
        sql += " AND o.Status=%s"; params.append(status_filter)
    if date_from:
        sql += " AND DATE(o.Order_Date) >= %s"; params.append(date_from)
    if date_to:
        sql += " AND DATE(o.Order_Date) <= %s"; params.append(date_to)
    sql += " ORDER BY o.Order_Date DESC"
    rows = query(sql, params)
    return render_template('orders.html', orders=rows,
                           status_filter=status_filter,
                           date_from=date_from, date_to=date_to)

@app.route('/orders/<int:oid>')
@login_required
def order_detail(oid):
    order = query(
        """SELECT o.*, c.Name AS Customer, c.Phone AS CPhone, c.Email,
                  r.Name AS Restaurant, r.Cuisine_Type, r.Phone AS RPhone
           FROM Orders o
           JOIN Customers c ON o.Customer_ID=c.Customer_ID
           JOIN Restaurants r ON o.Restaurant_ID=r.Restaurant_ID
           WHERE o.Order_ID=%s""", (oid,), fetchone=True)
    items = query(
        """SELECT mi.Name, oi.Quantity, oi.Unit_Price,
                  oi.Quantity * oi.Unit_Price AS Subtotal
           FROM Order_Items oi JOIN Menu_Items mi ON oi.Item_ID=mi.Item_ID
           WHERE oi.Order_ID=%s""", (oid,))
    payment  = query("SELECT * FROM Payments WHERE Order_ID=%s", (oid,), fetchone=True)
    delivery = query(
        """SELECT d.*, a.Name AS Agent, a.Phone AS AgentPhone, a.Vehicle_Type
           FROM Deliveries d JOIN Delivery_Agents a ON d.Agent_ID=a.Agent_ID
           WHERE d.Order_ID=%s""", (oid,), fetchone=True)
    review = query("SELECT * FROM Reviews WHERE Order_ID=%s", (oid,), fetchone=True)
    return render_template('order_detail.html', order=order, items=items,
                           payment=payment, delivery=delivery, review=review)

@app.route('/orders/<int:oid>/update_status', methods=['POST'])
@login_required
@role_required('admin','staff')
def update_order_status(oid):
    new_status = request.form['status']
    query("UPDATE Orders SET Status=%s WHERE Order_ID=%s", (new_status, oid), commit=True)
    flash(f'Order status updated to {new_status}.', 'success')
    return redirect(url_for('order_detail', oid=oid))

@app.route('/orders/place', methods=['GET','POST'])
@login_required
@role_required('admin','staff','customer')
def place_order():
    if request.method == 'POST':
        f = request.form
        cust_id  = int(f['customer_id'])
        rest_id  = int(f['restaurant_id'])
        item_ids = request.form.getlist('item_ids')
        qtys     = request.form.getlist('quantities')
        del_charge = float(f.get('delivery_charges', 40))

        # Calculate total
        total = 0
        for item_id, qty in zip(item_ids, qtys):
            price = query("SELECT Price FROM Menu_Items WHERE Item_ID=%s",
                          (item_id,), fetchone=True)['Price']
            total += float(price) * int(qty)
        total += del_charge

        order_id = query(
            """INSERT INTO Orders (Customer_ID,Restaurant_ID,Order_Date,Status,
               Total_Amount,Delivery_Charges,Special_Instructions)
               VALUES (%s,%s,%s,'Placed',%s,%s,%s)""",
            (cust_id, rest_id, datetime.now(), round(total,2),
             del_charge, f.get('notes','')), commit=True)

        for item_id, qty in zip(item_ids, qtys):
            price = query("SELECT Price FROM Menu_Items WHERE Item_ID=%s",
                          (item_id,), fetchone=True)['Price']
            query("INSERT INTO Order_Items (Order_ID,Item_ID,Quantity,Unit_Price) VALUES(%s,%s,%s,%s)",
                  (order_id, item_id, qty, price), commit=True)

        flash(f'Order #{order_id} placed successfully!', 'success')
        return redirect(url_for('order_detail', oid=order_id))

    customers_list  = query("SELECT Customer_ID, Name FROM Customers WHERE Is_Active=1 ORDER BY Name")
    restaurants_list= query("SELECT Restaurant_ID, Name, Cuisine_Type FROM Restaurants WHERE Status='Open' ORDER BY Name")
    return render_template('place_order.html',
                           customers=customers_list, restaurants=restaurants_list)

@app.route('/api/menu/<int:rid>')
def api_menu(rid):
    items = query(
        "SELECT Item_ID, Name, Category, Price, Is_Veg FROM Menu_Items "
        "WHERE Restaurant_ID=%s AND Is_Available=1 ORDER BY Category, Name", (rid,))
    return jsonify(items)

# ─────────────────────────────────────────────────────────────────────────────
#  Delivery Agents
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/agents')
@login_required
@role_required('admin','staff')
def agents():
    rows = query(
        """SELECT a.*, COUNT(d.Delivery_ID) AS active_deliveries
           FROM Delivery_Agents a
           LEFT JOIN Deliveries d ON a.Agent_ID=d.Agent_ID
                AND d.Delivery_Status != 'Delivered'
           GROUP BY a.Agent_ID ORDER BY a.Name""")
    return render_template('agents.html', agents=rows)

@app.route('/agents/add', methods=['GET','POST'])
@login_required
@role_required('admin')
def add_agent():
    if request.method == 'POST':
        f = request.form
        query(
            "INSERT INTO Delivery_Agents (Name,Phone,Vehicle_Type,Is_Available,Total_Deliveries)"
            " VALUES (%s,%s,%s,1,0)",
            (f['name'], f['phone'], f['vehicle']), commit=True)
        flash('Agent added!', 'success')
        return redirect(url_for('agents'))
    return render_template('agent_form.html')

# ─────────────────────────────────────────────────────────────────────────────
#  Reports  (Admin / Staff)
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/reports')
@login_required
@role_required('admin','staff')
def reports():
    return render_template('reports.html')

@app.route('/reports/revenue')
@login_required
@role_required('admin','staff')
def report_revenue():
    rows = query(
        """SELECT r.Name AS Restaurant, r.Cuisine_Type,
                  SUM(p.Amount) AS Total_Revenue,
                  COUNT(o.Order_ID) AS Total_Orders,
                  ROUND(AVG(p.Amount),2) AS Avg_Order_Value
           FROM Restaurants r
           JOIN Orders o ON r.Restaurant_ID=o.Restaurant_ID
           JOIN Payments p ON o.Order_ID=p.Order_ID
           WHERE p.Payment_Status='Paid'
           GROUP BY r.Restaurant_ID, r.Name, r.Cuisine_Type
           ORDER BY Total_Revenue DESC"""
    )
    return render_template('report_revenue.html', rows=rows)

@app.route('/reports/monthly')
@login_required
@role_required('admin','staff')
def report_monthly():
    rows = query(
        """SELECT r.Name AS Restaurant,
                  YEAR(o.Order_Date) AS Year,
                  MONTH(o.Order_Date) AS Month,
                  COUNT(o.Order_ID) AS Total_Orders,
                  ROUND(AVG(o.Total_Amount),2) AS Avg_Value,
                  SUM(o.Total_Amount) AS Month_Revenue
           FROM Restaurants r
           JOIN Orders o ON r.Restaurant_ID=o.Restaurant_ID
           WHERE o.Status='Delivered'
           GROUP BY r.Name, Year, Month
           ORDER BY r.Name, Year, Month"""
    )
    return render_template('report_monthly.html', rows=rows)

@app.route('/reports/top_orders')
@login_required
@role_required('admin','staff')
def report_top_orders():
    rows = query(
        """SELECT o.Order_ID, c.Name AS Customer, c.Phone,
                  r.Name AS Restaurant, r.Cuisine_Type,
                  o.Order_Date, o.Total_Amount,
                  p.Payment_Method, p.Payment_Status
           FROM Orders o
           JOIN Customers c ON o.Customer_ID=c.Customer_ID
           JOIN Restaurants r ON o.Restaurant_ID=r.Restaurant_ID
           LEFT JOIN Payments p ON o.Order_ID=p.Order_ID
           ORDER BY o.Total_Amount DESC LIMIT 20"""
    )
    return render_template('report_top_orders.html', rows=rows)

@app.route('/reports/customers_active')
@login_required
@role_required('admin','staff')
def report_customers_active():
    rows = query(
        """SELECT DISTINCT c.Customer_ID, c.Name, c.Email, c.City,
                  COUNT(o.Order_ID) AS Order_Count
           FROM Customers c
           JOIN Orders o ON c.Customer_ID=o.Customer_ID
           WHERE o.Order_Date > '2024-01-31'
           GROUP BY c.Customer_ID, c.Name, c.Email, c.City
           ORDER BY Order_Count DESC"""
    )
    return render_template('report_customers.html', rows=rows)

@app.route('/reports/top_restaurant_2023')
@login_required
@role_required('admin','staff')
def report_top_restaurant_2023():
    row = query(
        """SELECT r.Restaurant_ID, r.Name, r.Cuisine_Type, r.City,
                  SUM(o.Total_Amount) AS Total_Revenue,
                  COUNT(o.Order_ID) AS Order_Count
           FROM Restaurants r
           JOIN Orders o ON r.Restaurant_ID=o.Restaurant_ID
           JOIN Payments p ON o.Order_ID=p.Order_ID
           WHERE YEAR(o.Order_Date)=2023 AND p.Payment_Status='Paid'
           GROUP BY r.Restaurant_ID ORDER BY Total_Revenue DESC LIMIT 1""",
        fetchone=True)
    return render_template('report_top_2023.html', row=row)

# ─────────────────────────────────────────────────────────────────────────────
#  Admin — Raw Queries Panel
# ─────────────────────────────────────────────────────────────────────────────
@app.route('/admin/queries', methods=['GET','POST'])
@login_required
@role_required('admin')
def admin_queries():
    results, columns, error, sql = [], [], None, ''
    if request.method == 'POST':
        sql = request.form.get('sql', '').strip()
        try:
            conn   = get_db()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(sql)
            results = cursor.fetchall()
            columns = list(results[0].keys()) if results else []
            cursor.close(); conn.close()
        except Exception as e:
            error = str(e)
    predefined = [
        ("Q1 — Customers post Jan 2024",
         "SELECT DISTINCT c.Customer_ID, c.Name, c.Email, c.City FROM Customers c JOIN Orders o ON c.Customer_ID=o.Customer_ID WHERE o.Order_Date > '2024-01-31' ORDER BY c.Name"),
        ("Q2 — Indian restaurants rating > 4",
         "SELECT Restaurant_ID, Name, City, Rating FROM Restaurants WHERE Cuisine_Type='Indian' AND Rating > 4.00 AND Status='Open' ORDER BY Rating DESC"),
        ("Q4 — Top revenue restaurant 2023",
         "SELECT r.Name, SUM(o.Total_Amount) AS Revenue FROM Restaurants r JOIN Orders o ON r.Restaurant_ID=o.Restaurant_ID JOIN Payments p ON o.Order_ID=p.Order_ID WHERE YEAR(o.Order_Date)=2023 AND p.Payment_Status='Paid' GROUP BY r.Restaurant_ID ORDER BY Revenue DESC LIMIT 1"),
        ("Q6 — Most expensive order",
         "SELECT o.Order_ID, c.Name Customer, r.Name Restaurant, o.Order_Date, o.Total_Amount FROM Orders o JOIN Customers c ON o.Customer_ID=c.Customer_ID JOIN Restaurants r ON o.Restaurant_ID=r.Restaurant_ID ORDER BY o.Total_Amount DESC LIMIT 1"),
    ]
    return render_template('admin_queries.html', results=results, columns=columns,
                           error=error, sql=sql, predefined=predefined)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)