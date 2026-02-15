import streamlit as st
import sqlite3
import pandas as pd

# ---------------- Database ----------------
conn = sqlite3.connect("sla_monitor.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS servers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    ip TEXT,
    sla REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS downtime (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    server_id INTEGER,
    downtime_hours REAL
)
""")

conn.commit()

st.set_page_config(page_title="SLA Monitoring System", layout="wide")
st.title("🖥 IT SLA Monitoring & Uptime Tracking System")

menu = st.sidebar.selectbox("Menu", 
                            ["Add Server", "Log Downtime", "Dashboard"])

# ---------------- Add Server ----------------
if menu == "Add Server":
    st.subheader("➕ Add New Server")

    name = st.text_input("Server Name")
    ip = st.text_input("IP Address")
    sla = st.number_input("SLA % (Example: 99.9)", min_value=0.0, max_value=100.0)

    if st.button("Add Server"):
        if name and ip:
            cursor.execute(
                "INSERT INTO servers (name, ip, sla) VALUES (?, ?, ?)",
                (name, ip, sla)
            )
            conn.commit()
            st.success("✅ Server Added Successfully!")
        else:
            st.error("⚠ Please fill all fields")

# ---------------- Log Downtime ----------------
elif menu == "Log Downtime":
    st.subheader("⏱ Log Downtime")

    df_servers = pd.read_sql_query("SELECT * FROM servers", conn)

    if not df_servers.empty:
        server_ids = df_servers["id"].tolist()
        selected_id = st.selectbox("Select Server ID", server_ids)
        downtime_hours = st.number_input("Downtime (in Hours)", min_value=0.0)

        if st.button("Add Downtime"):
            cursor.execute(
                "INSERT INTO downtime (server_id, downtime_hours) VALUES (?, ?)",
                (selected_id, downtime_hours)
            )
            conn.commit()
            st.success("Downtime Logged Successfully!")
    else:
        st.info("No servers available. Please add a server first.")

# ---------------- Dashboard ----------------
elif menu == "Dashboard":
    st.subheader("📊 SLA Dashboard")

    df_servers = pd.read_sql_query("SELECT * FROM servers", conn)
    df_downtime = pd.read_sql_query("SELECT * FROM downtime", conn)

    if not df_servers.empty:
        total_servers = len(df_servers)
        st.metric("Total Servers", total_servers)

        for index, server in df_servers.iterrows():
            server_id = server["id"]
            total_downtime = df_downtime[df_downtime["server_id"] == server_id]["downtime_hours"].sum()

            total_time = 720  # Assuming 30 days * 24 hours
            availability = ((total_time - total_downtime) / total_time) * 100

            st.write(f"### Server: {server['name']} ({server['ip']})")
            st.write(f"🔹 SLA Target: {server['sla']}%")
            st.write(f"🔹 Downtime: {total_downtime} hours")
            st.write(f"🔹 Calculated Availability: {availability:.2f}%")

            if availability >= server["sla"]:
                st.success("✅ SLA Met")
            else:
                st.error("❌ SLA Breached")

            st.markdown("---")
    else:
        st.info("No servers available.")
