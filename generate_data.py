import random
from datetime import datetime, timedelta
import mysql.connector
from faker import Faker

fake = Faker('en_IN')
random.seed(42)

# ── DB connection (update credentials if needed) ──────────────────────────────
DB_CONFIG = dict(
    host='localhost',
    user='root',
    password='Pubg@123',     
    database='food_order_db',
    charset='utf8mb4'
)

# ── Reference data ────────────────────────────────────────────────────────────
CITIES       = ['Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai',
                'Kolkata', 'Pune', 'Ahmedabad', 'Jaipur', 'Surat']
CUISINES     = ['Indian', 'Chinese', 'Italian', 'Mexican', 'Continental',
                'South Indian', 'North Indian', 'Street Food', 'Biryani', 'Japanese']
VEHICLES     = ['Bike', 'Scooter', 'Cycle']
METHODS      = ['UPI', 'Card', 'COD', 'Wallet']
ORDER_STATUS = ['Placed', 'Preparing', 'Out_for_Delivery', 'Delivered', 'Cancelled']
DEL_STATUS   = ['Assigned', 'Picked_Up', 'On_The_Way', 'Delivered']
PAY_STATUS   = ['Paid', 'Pending', 'Failed', 'Refunded']
COMMENTS     = [
    "Great food!", "Loved it!", "Will order again.", "Average experience.",
    "Excellent taste!", "Delivery was fast.", "Highly recommend!",
    "Packaging could be better.", "Fresh ingredients.", "Tasty and affordable."
]

MENU_TEMPLATES = {
    'Indian':       [('Butter Chicken',120,'Main',False), ('Dal Makhani',90,'Main',True),
                     ('Garlic Naan',30,'Starter',True), ('Paneer Tikka',150,'Starter',True),
                     ('Biryani',180,'Main',False), ('Raita',40,'Sides',True),
                     ('Gulab Jamun',60,'Dessert',True)],
    'Chinese':      [('Fried Rice',120,'Main',True), ('Noodles',110,'Main',True),
                     ('Manchurian',130,'Starter',True), ('Spring Rolls',80,'Starter',True),
                     ('Wonton Soup',90,'Starter',True), ('Chilli Chicken',160,'Starter',False)],
    'Italian':      [('Margherita Pizza',250,'Main',True), ('Pasta Arrabiata',200,'Main',True),
                     ('Garlic Bread',80,'Starter',True), ('Tiramisu',150,'Dessert',True),
                     ('Caesar Salad',180,'Starter',True), ('Risotto',220,'Main',True)],
    'Mexican':      [('Tacos',140,'Main',False), ('Burrito',180,'Main',False),
                     ('Nachos',120,'Starter',True), ('Quesadilla',160,'Main',True),
                     ('Guacamole',90,'Starter',True)],
    'South Indian': [('Masala Dosa',80,'Main',True), ('Idli Sambar',60,'Main',True),
                     ('Vada',50,'Starter',True), ('Rasam',40,'Starter',True),
                     ('Filter Coffee',30,'Beverage',True), ('Uttapam',70,'Main',True)],
    'Biryani':      [('Chicken Biryani',200,'Main',False), ('Veg Biryani',150,'Main',True),
                     ('Mutton Biryani',250,'Main',False), ('Egg Biryani',180,'Main',False),
                     ('Raita',40,'Sides',True), ('Salan',50,'Sides',False)],
    'default':      [('Sandwich',90,'Main',True), ('Burger',120,'Main',False),
                     ('Fries',60,'Starter',True), ('Cold Drink',40,'Beverage',True),
                     ('Pasta',150,'Main',True), ('Salad',100,'Starter',True)],
}

def rand_date(start_year=2022, end_year=2025):
    start = datetime(start_year, 1, 1)
    end   = datetime(end_year, 12, 31)
    return start + timedelta(seconds=random.randint(0, int((end - start).total_seconds())))

def insert_many(cursor, table, columns, rows):
    placeholders = ', '.join(['%s'] * len(columns))
    col_str      = ', '.join(columns)
    sql = f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})"
    cursor.executemany(sql, rows)

def main():
    conn   = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # ── 1. Restaurants (18) ──────────────────────────────────────────────────
    print("Inserting restaurants …")
    restaurant_rows = []
    for _ in range(18):
        cuisine = random.choice(CUISINES)
        city    = random.choice(CITIES)
        rating  = round(random.uniform(2.5, 5.0), 2)
        restaurant_rows.append((
            fake.company().replace(',', '') + ' ' + random.choice(['Kitchen','Foods','Bites','Eats','House']),
            cuisine,
            fake.street_address(),
            city,
            fake.phone_number()[:15],
            rating,
            random.choice(['Open', 'Closed']),
            random.randint(2010, 2022),
        ))
    insert_many(cursor, 'Restaurants',
                ['Name','Cuisine_Type','Address','City','Phone','Rating','Status','Opening_Year'],
                restaurant_rows)
    conn.commit()
    cursor.execute("SELECT Restaurant_ID, Cuisine_Type FROM Restaurants")
    restaurants = cursor.fetchall()   # [(id, cuisine), …]

    # ── 2. Menu Items ────────────────────────────────────────────────────────
    print("Inserting menu items …")
    menu_rows = []
    item_map  = {}   # restaurant_id → [item_id, …]
    for rest_id, cuisine in restaurants:
        tmpl = MENU_TEMPLATES.get(cuisine, MENU_TEMPLATES['default'])
        for name, base_price, category, is_veg in tmpl:
            price = round(base_price * random.uniform(0.9, 1.3), 2)
            menu_rows.append((rest_id, name, category, price, is_veg, True))
    insert_many(cursor, 'Menu_Items',
                ['Restaurant_ID','Name','Category','Price','Is_Veg','Is_Available'],
                menu_rows)
    conn.commit()

    cursor.execute("SELECT Item_ID, Restaurant_ID, Price FROM Menu_Items")
    items = cursor.fetchall()
    for item_id, rest_id, price in items:
        item_map.setdefault(rest_id, []).append((item_id, price))

    # ── 3. Customers (45) ────────────────────────────────────────────────────
    print("Inserting customers …")
    cust_rows = []
    for _ in range(45):
        reg_date = rand_date(2021, 2023).date()
        cust_rows.append((
            fake.name(),
            fake.unique.email(),
            fake.phone_number()[:15],
            fake.street_address(),
            random.choice(CITIES),
            reg_date,
            True,
        ))
    insert_many(cursor, 'Customers',
                ['Name','Email','Phone','Address','City','Registration_Date','Is_Active'],
                cust_rows)
    conn.commit()
    cursor.execute("SELECT Customer_ID FROM Customers")
    customer_ids = [r[0] for r in cursor.fetchall()]

    # ── 4. Delivery Agents (12) ──────────────────────────────────────────────
    print("Inserting delivery agents …")
    agent_rows = []
    used_phones = set()
    for _ in range(12):
        phone = fake.phone_number()[:15]
        while phone in used_phones:
            phone = fake.phone_number()[:15]
        used_phones.add(phone)
        agent_rows.append((
            fake.name(),
            phone,
            random.choice(VEHICLES),
            True,
            0,
        ))
    insert_many(cursor, 'Delivery_Agents',
                ['Name','Phone','Vehicle_Type','Is_Available','Total_Deliveries'],
                agent_rows)
    conn.commit()
    cursor.execute("SELECT Agent_ID FROM Delivery_Agents")
    agent_ids = [r[0] for r in cursor.fetchall()]

    # ── 5. Orders (180) ─────────────────────────────────────────────────────
    print("Inserting orders …")
    rest_ids   = [r[0] for r in restaurants]
    order_rows = []
    for _ in range(180):
        cust_id   = random.choice(customer_ids)
        rest_id   = random.choice(rest_ids)
        order_dt  = rand_date(2023, 2025)
        status    = random.choices(
            ORDER_STATUS,
            weights=[5, 10, 10, 65, 10]   # mostly Delivered
        )[0]
        del_charge = random.choice([0, 20, 30, 40, 50])
        order_rows.append((cust_id, rest_id, order_dt, status, 0.00, del_charge, None))

    insert_many(cursor, 'Orders',
                ['Customer_ID','Restaurant_ID','Order_Date','Status',
                 'Total_Amount','Delivery_Charges','Special_Instructions'],
                order_rows)
    conn.commit()

    cursor.execute("SELECT Order_ID, Restaurant_ID, Delivery_Charges FROM Orders")
    orders = cursor.fetchall()   # [(order_id, rest_id, del_charge), …]

    # ── 6. Order_Items ───────────────────────────────────────────────────────
    print("Inserting order items …")
    oi_rows    = []
    order_totals = {}
    for order_id, rest_id, del_charge in orders:
        candidates = item_map.get(rest_id, [])
        if not candidates:
            continue
        num_items = random.randint(1, 4)
        chosen    = random.sample(candidates, min(num_items, len(candidates)))
        total     = 0
        for item_id, price in chosen:
            qty   = random.randint(1, 3)
            total += qty * price
            oi_rows.append((order_id, item_id, qty, round(price, 2)))
        order_totals[order_id] = round(total + del_charge, 2)

    insert_many(cursor, 'Order_Items',
                ['Order_ID','Item_ID','Quantity','Unit_Price'], oi_rows)
    conn.commit()

    # Update total amounts
    for order_id, total in order_totals.items():
        cursor.execute("UPDATE Orders SET Total_Amount=%s WHERE Order_ID=%s",
                       (total, order_id))
    conn.commit()

    # ── 7. Deliveries ────────────────────────────────────────────────────────
    print("Inserting deliveries …")
    cursor.execute(
        "SELECT Order_ID, Order_Date FROM Orders WHERE Status IN "
        "('Delivered','Out_for_Delivery','Preparing')"
    )
    deliverable_orders = cursor.fetchall()
    del_rows = []
    for order_id, order_dt in deliverable_orders:
        agent_id    = random.choice(agent_ids)
        assigned_at = order_dt + timedelta(minutes=random.randint(5, 20))
        picked_at   = assigned_at + timedelta(minutes=random.randint(10, 30))
        delivered_at = picked_at  + timedelta(minutes=random.randint(20, 60))
        del_status  = random.choices(DEL_STATUS, weights=[5, 10, 15, 70])[0]
        del_rows.append((
            order_id, agent_id, assigned_at,
            picked_at if del_status in ('Picked_Up','On_The_Way','Delivered') else None,
            delivered_at if del_status == 'Delivered' else None,
            del_status,
        ))
    insert_many(cursor, 'Deliveries',
                ['Order_ID','Agent_ID','Assigned_At','Picked_Up_At',
                 'Delivered_At','Delivery_Status'],
                del_rows)
    conn.commit()

    # ── 8. Payments ──────────────────────────────────────────────────────────
    print("Inserting payments …")
    cursor.execute("SELECT Order_ID, Total_Amount, Order_Date FROM Orders")
    all_orders = cursor.fetchall()
    pay_rows = []
    for order_id, total, order_dt in all_orders:
        method    = random.choice(METHODS)
        pay_status = random.choices(PAY_STATUS, weights=[75, 10, 7, 8])[0]
        pay_date  = order_dt + timedelta(minutes=random.randint(1, 10))
        pay_rows.append((order_id, round(total, 2), pay_date, method, pay_status))
    insert_many(cursor, 'Payments',
                ['Order_ID','Amount','Payment_Date','Payment_Method','Payment_Status'],
                pay_rows)
    conn.commit()

    # ── 9. Reviews ───────────────────────────────────────────────────────────
    print("Inserting reviews …")
    cursor.execute(
        "SELECT o.Order_ID, o.Customer_ID, o.Restaurant_ID, o.Order_Date "
        "FROM Orders o WHERE o.Status = 'Delivered'"
    )
    delivered = cursor.fetchall()
    random.shuffle(delivered)
    review_orders = delivered[:70]
    rev_rows = []
    for order_id, cust_id, rest_id, order_dt in review_orders:
        rating  = random.choices([1,2,3,4,5], weights=[3,5,15,35,42])[0]
        comment = random.choice(COMMENTS) if random.random() > 0.3 else None
        rev_date = (order_dt + timedelta(days=random.randint(1, 5))).date()
        rev_rows.append((order_id, cust_id, rest_id, rating, comment, rev_date))
    insert_many(cursor, 'Reviews',
                ['Order_ID','Customer_ID','Restaurant_ID','Rating','Comment','Review_Date'],
                rev_rows)
    conn.commit()

    # ── Summary ───────────────────────────────────────────────────────────────
    for table in ['Customers','Restaurants','Menu_Items','Orders',
                  'Order_Items','Delivery_Agents','Deliveries','Payments','Reviews']:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"  {table:<22} {count:>5} rows")

    cursor.close()
    conn.close()
    print("\n✅  Data generation complete!")

if __name__ == '__main__':
    main()