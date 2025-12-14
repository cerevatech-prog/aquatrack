import streamlit as st
import sqlite3
import pandas as pd
import os
from datetime import datetime

# --- CONFIGURATIONS ---
# This ensures the DB is always created in the same folder as this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, 'aquatrack.db')
PRICE_PER_CAN = 35

# --- DATABASE SETUP (Runs Automatically) ---
def init_db():
    """Checks if tables exist. If not, creates them."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # 1. Create Customers Table
    c.execute('''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        address TEXT,
        phone TEXT,
        balance_money INTEGER DEFAULT 0,
        balance_cans INTEGER DEFAULT 0
    )''')
    
    # 2. Create Trucks Table
    c.execute('''CREATE TABLE IF NOT EXISTS trucks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        driver_name TEXT,
        password TEXT,
        full_cans_stock INTEGER DEFAULT 0,
        empty_cans_stock INTEGER DEFAULT 0
    )''')

    # 3. Create Transactions Table
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        truck_id INTEGER,
        customer_id INTEGER,
        cans_given INTEGER,
        empties_taken INTEGER,
        amount_collected INTEGER,
        payment_method TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')

    # 4. Add Dummy Data (Only if empty)
    c.execute("SELECT count(*) FROM customers")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO customers (name, balance_money, balance_cans) VALUES ('Test Customer', 0, 0)")
        c.execute("INSERT INTO trucks (id, driver_name, password) VALUES (1, 'Driver 1', '1234')")
        conn.commit()

    conn.close()

# --- DATABASE FUNCTIONS ---
def get_connection():
    return sqlite3.connect(DB_FILE)

def get_customers():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM customers", conn)
    conn.close()
    return df

def save_transaction(truck_id, customer_id, cans_given, empties_taken, payment_method):
    conn = get_connection()
    c = conn.cursor()
    
    # Calculate Amount
    amount = cans_given * PRICE_PER_CAN
    
    # Update Customer Balance
    balance_cans_change = cans_given - empties_taken
    balance_money_change = amount if payment_method == 'CREDIT' else 0
    
    c.execute("""
        UPDATE customers 
        SET balance_cans = balance_cans + ?, 
            balance_money = balance_money + ?
        WHERE id = ?
    """, (balance_cans_change, balance_money_change, customer_id))
    
    # Log Transaction
    c.execute("""
        INSERT INTO transactions (truck_id, customer_id, cans_given, empties_taken, amount_collected, payment_method)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (truck_id, customer_id, cans_given, empties_taken, amount, payment_method))
    
    conn.commit()
    conn.close()

# --- APP INTERFACE ---
def main():
    st.set_page_config(page_title="AquaTrack", page_icon="💧")
    
    # --- RUN THE DB CHECK ---
    init_db() 
    # ------------------------

    st.sidebar.title("🚛 AquaTrack")
    role = st.sidebar.radio("Select Role", ["Driver Mode", "Owner Dashboard"])

    if role == "Driver Mode":
        driver_screen()
    else:
        owner_screen()

def driver_screen():
    st.header("🚛 Driver Delivery")
    
    customers = get_customers()
    if customers.empty:
        st.error("⚠️ Database Error: No customers found. Please restart app.")
        return

    # Dropdown
    cust_options = {f"{row['id']} - {row['name']}": row['id'] for index, row in customers.iterrows()}
    selected_label = st.selectbox("Select Customer:", list(cust_options.keys()))
    customer_id = cust_options[selected_label]

    # Show Status
    cust_data = customers[customers['id'] == customer_id].iloc[0]
    col1, col2 = st.columns(2)
    col1.metric("Pending Money", f"₹{cust_data['balance_money']}")
    col2.metric("Pending Cans", f"{cust_data['balance_cans']}")

    st.divider()

    with st.form("delivery_form"):
        c1, c2 = st.columns(2)
        cans_given = c1.number_input("Given (+)", min_value=0, value=0)
        empties_taken = c2.number_input("Taken (-)", min_value=0, value=0)
        
        payment = st.radio("Payment:", ["CASH 💵", "CREDIT ❌"], horizontal=True)
        
        submitted = st.form_submit_button("✅ SAVE", use_container_width=True)
        
        if submitted:
            pay_method = "CASH" if "CASH" in payment else "CREDIT"
            save_transaction(1, customer_id, cans_given, empties_taken, pay_method)
            st.success(f"Saved for {cust_data['name']}!")
            st.rerun()

def owner_screen():
    st.header("🔒 Owner Dashboard")
    password = st.text_input("Password", type="password")
    
    if password == "1234":
        tab1, tab2 = st.tabs(["Overview", "Add Customer"])
        
        with tab1:
            conn = get_connection()
            st.write("Recent Transactions:")
            try:
                df = pd.read_sql("SELECT * FROM transactions ORDER BY id DESC", conn)
                st.dataframe(df)
            except:
                st.write("No transactions yet.")
            conn.close()

        with tab2:
            with st.form("add_cust"):
                name = st.text_input("Name")
                if st.form_submit_button("Add"):
                    conn = get_connection()
                    conn.execute("INSERT INTO customers (name) VALUES (?)", (name,))
                    conn.commit()
                    conn.close()
                    st.success("Added!")
                    st.rerun()

if __name__ == "__main__":
    main()
import streamlit as st
import sqlite3
import pandas as pd
import os
from datetime import datetime

# --- CONFIGURATIONS ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, 'aquatrack.db')
PRICE_PER_CAN = 35
ADMIN_PASSWORD = "1234"

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        balance_money INTEGER DEFAULT 0,
        balance_cans INTEGER DEFAULT 0
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS trucks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        driver_name TEXT,
        full_cans_stock INTEGER DEFAULT 0,
        empty_cans_stock INTEGER DEFAULT 0
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        truck_id INTEGER,
        customer_id INTEGER,
        cans_given INTEGER,
        empties_taken INTEGER,
        amount_collected INTEGER,
        payment_method TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    # Dummy Data if empty
    c.execute("SELECT count(*) FROM customers")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO customers (name, balance_money, balance_cans) VALUES ('Sajith Home', 0, 0)")
        c.execute("INSERT INTO trucks (id, driver_name, full_cans_stock) VALUES (1, 'Raju', 100)")
        conn.commit()
    conn.close()

# --- BACKEND LOGIC ---
def get_connection():
    return sqlite3.connect(DB_FILE)

def get_customers():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM customers", conn)
    conn.close()
    return df

def update_truck_stock(full_added):
    """Morning Load: Add full cans to truck"""
    conn = get_connection()
    conn.execute("UPDATE trucks SET full_cans_stock = full_cans_stock + ? WHERE id = 1", (full_added,))
    conn.commit()
    conn.close()

def save_transaction(truck_id, customer_id, cans_given, empties_taken, payment_method):
    conn = get_connection()
    c = conn.cursor()
    
    # 1. Calc Money
    amount = cans_given * PRICE_PER_CAN
    
    # 2. Update Customer (Money & Cans)
    money_change = amount if payment_method == 'CREDIT' else 0
    cans_change = cans_given - empties_taken # (+) means they hold more, (-) means they returned
    
    c.execute("""
        UPDATE customers 
        SET balance_cans = balance_cans + ?, balance_money = balance_money + ?
        WHERE id = ?
    """, (cans_change, money_change, customer_id))
    
    # 3. Log Transaction
    c.execute("""
        INSERT INTO transactions (truck_id, customer_id, cans_given, empties_taken, amount_collected, payment_method)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (truck_id, customer_id, cans_given, empties_taken, amount, payment_method))
    
    # 4. Update Truck Stock (Reduce Full, Add Empty)
    c.execute("""
        UPDATE trucks 
        SET full_cans_stock = full_cans_stock - ?, empty_cans_stock = empty_cans_stock + ?
        WHERE id = ?
    """, (cans_given, empties_taken, truck_id))
    
    conn.commit()
    conn.close()

# --- FRONTEND (UI) ---
def main():
    st.set_page_config(page_title="AquaTrack v2", page_icon="💧", layout="wide")
    init_db()

    # Sidebar
    st.sidebar.title("🚛 AquaTrack")
    role = st.sidebar.radio("Select Role", ["Driver Mode", "Owner Dashboard"])

    if role == "Driver Mode":
        driver_screen()
    else:
        owner_screen()

def driver_screen():
    st.header("🚛 Driver Delivery")
    
    # 1. Check Stock
    conn = get_connection()
    truck = pd.read_sql("SELECT * FROM trucks WHERE id=1", conn).iloc[0]
    conn.close()
    
    if truck['full_cans_stock'] <= 0:
        st.error("❌ TRUCK EMPTY! Call Owner to Refill.")
        return
    else:
        st.info(f"🚚 Truck Stock: {truck['full_cans_stock']} Full Cans")

    # 2. Select Customer
    customers = get_customers()
    if customers.empty:
        st.warning("No customers.")
        return
    
    cust_options = {f"{row['name']}": row['id'] for index, row in customers.iterrows()}
    selected_name = st.selectbox("Select Customer:", list(cust_options.keys()))
    customer_id = cust_options[selected_name]

    # 3. Delivery Form
    with st.form("delivery"):
        st.subheader(selected_name)
        c1, c2 = st.columns(2)
        given = c1.number_input("Full Cans Given", 0, 10, 0)
        taken = c2.number_input("Empties Returned", 0, 10, 0)
        payment = st.radio("Payment", ["CASH 💵", "CREDIT ❌"], horizontal=True)
        
        if st.form_submit_button("✅ SAVE", use_container_width=True):
            pay_method = "CASH" if "CASH" in payment else "CREDIT"
            save_transaction(1, customer_id, given, taken, pay_method)
            st.success("Saved!")
            st.rerun()

def owner_screen():
    st.header("🔒 Owner Dashboard")
    if st.text_input("Password", type="password") != ADMIN_PASSWORD:
        st.stop()
    
    # KEY METRICS
    conn = get_connection()
    cust = pd.read_sql("SELECT * FROM customers", conn)
    truck = pd.read_sql("SELECT * FROM trucks WHERE id=1", conn).iloc[0]
    
    # Calculate Totals
    total_market_money = cust['balance_money'].sum()
    total_market_cans = cust['balance_cans'].sum()
    
    col1, col2, col3 = st.columns(3)
    col1.metric("💰 Money Stuck in Market", f"₹{total_market_money}")
    col2.metric("🛢️ Cans at Customers", f"{total_market_cans} Cans")
    col3.metric("🚚 Truck Stock", f"{truck['full_cans_stock']} Full")
    
    st.divider()
    
    tab1, tab2, tab3 = st.tabs(["📊 Ledger (Udhaari)", "🚛 Manage Truck", "➕ Add Customer"])
    
    with tab1:
        st.subheader("Customer Balances")
        # Highlight high debt in red
        st.dataframe(cust[['name', 'balance_money', 'balance_cans']].style.background_gradient(cmap='Reds', subset=['balance_money']))
    
    with tab2:
        st.subheader("Morning Load")
        with st.form("load_truck"):
            added_stock = st.number_input("Add Full Cans to Truck", 1, 500)
            if st.form_submit_button("Load Truck"):
                update_truck_stock(added_stock)
                st.success(f"Added {added_stock} cans!")
                st.rerun()

    with tab3:
        with st.form("new_cust"):
            name = st.text_input("Customer Name")
            if st.form_submit_button("Create Customer"):
                conn.execute("INSERT INTO customers (name) VALUES (?)", (name,))
                conn.commit()
                st.success("Created!")
                st.rerun()
    conn.close()

if __name__ == "__main__":
    main()