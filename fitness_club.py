import sys
import os
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, datetime, timedelta
from io import BytesIO

# ---------------- CONFIG ----------------
ADMIN_USER = "admin"
ADMIN_PASS = "gym123"
DATA_FILE = "gym_database.csv"
PAYMENT_METHODS = ["UPI (GPay/PhonePe)", "Cash", "Credit/Debit Card", "Net Banking"]

# ---------------- DATA ENGINE ----------------
def load_data():
    required_columns = [
        "member_id", "full_name", "phone", "gender", "dob", "age", 
        "address", "medical_condition", "emergency_name", "emergency_phone",
        "status", "expiry_date", "trainer", "payment_method", "start_date", 
        "activity_type", "fees_paid"
    ]
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        # Ensure 'start_date' is datetime for growth analysis
        df['start_date'] = pd.to_datetime(df['start_date'])
        for col in required_columns:
            if col not in df.columns:
                df[col] = 0.0 if col == "fees_paid" else "N/A"
        # Convert expiry for display/editing
        df['expiry_date'] = pd.to_datetime(df['expiry_date']).dt.date
        return df
    return pd.DataFrame(columns=required_columns)

# ---------------- UI CONFIG ----------------
st.set_page_config(page_title="Fitness Club Management", layout="wide", page_icon="🏋️")

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    # Login Logic
    col_l, col_m, col_r = st.columns([1,1.5,1])
    with col_m:
        st.title("🔐 Club Admin Login")
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.button("Access System"):
            if u == ADMIN_USER and p == ADMIN_PASS:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Invalid credentials.")
else:
    members = load_data()

    with st.sidebar:
        st.title("Fitness Club")
        page = st.selectbox("Navigation", ["📈 Dashboard", "➕ Add New Member", "👥 Member Directory"])
        if st.sidebar.button("🔓 Log Out"):
            st.session_state.authenticated = False
            st.rerun()

    # --- DASHBOARD PAGE ---
    if page == "📈 Dashboard":
        st.header("Business Analytics (INR ₹)")
        if not members.empty:
            # Metrics
            total_rev = members['fees_paid'].sum()
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Clients", len(members))
            m2.metric("Active Members", len(members[members['status'] == 'Active']))
            m3.metric("Total Revenue", f"₹{total_rev:,.2f}")
            
            st.divider()

            # --- MONTHLY GROWTH CHART ---
            st.subheader("📊 Monthly Revenue Growth")
            # Create a monthly period column
            members['month_year'] = members['start_date'].dt.to_period('M').astype(str)
            growth_df = members.groupby('month_year')['fees_paid'].sum().reset_index()
            growth_df = growth_df.sort_values('month_year')
            
            fig_growth = px.line(growth_df, x='month_year', y='fees_paid', 
                                 markers=True, text='fees_paid',
                                 labels={'month_year': 'Month', 'fees_paid': 'Revenue (₹)'},
                                 title="Total Collection per Month")
            fig_growth.update_traces(textposition="top center")
            st.plotly_chart(fig_growth, use_container_width=True)
            

            st.divider()
            
            col_left, col_right = st.columns(2)
            with col_left:
                st.subheader("🚻 Gender Distribution")
                fig_gen = px.pie(members, names='gender', hole=0.4)
                st.plotly_chart(fig_gen, use_container_width=True)
            with col_right:
                st.subheader("🥋 Revenue by Activity")
                rev_act = members.groupby('activity_type')['fees_paid'].sum().reset_index()
                fig_rev = px.bar(rev_act, x='activity_type', y='fees_paid', color='activity_type')
                st.plotly_chart(fig_rev, use_container_width=True)
        else:
            st.info("No data available yet. Please add members to see analytics.")

    # --- ADD MEMBER PAGE ---
    elif page == "➕ Add New Member":
        st.header("🏋️ New Member Enrollment")
        success_area = st.empty()
        with st.form("enroll_form", clear_on_submit=True):
            st.subheader("📝 1. Personal Details")
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("Full Name*")
            phone = c2.text_input("Phone Number*")
            dob = c3.date_input("Date of Birth", value=date(1995, 1, 1), min_value=date(1950, 1, 1), max_value=date.today())
            gen = c1.selectbox("Gender*", ["Male", "Female", "Other"])
            age = date.today().year - dob.year - ((date.today().month, date.today().day) < (dob.month, dob.day))
            addr = st.text_input("Residential Address")

            st.subheader("🚨 2. Health & Emergency")
            med_cond = st.text_area("Medical Conditions")
            c_e1, c_e2 = st.columns(2)
            e_name = c_e1.text_input("Emergency Contact Name")
            e_phone = c_e2.text_input("Emergency Contact Phone")

            st.subheader("🥋 3. Activity & Fees")
            c4, c5, c6 = st.columns(3)
            activity = c4.text_input("Activity (e.g. Kickboxing, Martial Arts)")
            fees = c5.number_input("Fees Paid (₹)*", min_value=0.0, step=100.0)
            pay_mode = c6.selectbox("Payment Method", PAYMENT_METHODS)
            
            c7, c8, c9 = st.columns(3)
            trainer_name = c7.text_input("Trainer Name")
            s_date = c8.date_input("Registration Date", date.today())
            duration_days = c9.number_input("Duration (Days)", min_value=1, value=30)
            m_status = st.selectbox("Status", ["Active", "Inactive"])

            if st.form_submit_button("🚀 Submit Registration"):
                if name and phone:
                    expiry = s_date + timedelta(days=duration_days)
                    new_member = pd.DataFrame([{
                        "member_id": len(members) + 1, "full_name": name, "phone": phone, "gender": gen,
                        "dob": str(dob), "age": age, "address": addr, "medical_condition": med_cond, 
                        "emergency_name": e_name, "emergency_phone": e_phone, "activity_type": activity, 
                        "fees_paid": fees, "trainer": trainer_name, "payment_method": pay_mode, 
                        "start_date": pd.to_datetime(s_date), "expiry_date": expiry, "status": m_status
                    }])
                    pd.concat([members, new_member], ignore_index=True).to_csv(DATA_FILE, index=False)
                    st.balloons()
                    success_area.success(f"✅ Registration Successfully Completed for {name}!")
                else:
                    st.error("Full Name and Phone are required.")

    # --- DIRECTORY PAGE ---
    elif page == "👥 Member Directory":
        st.header("Search & Export")
        
        # Tools Row
        t1, t2 = st.columns([3, 1])
        search_txt = t1.text_input("🔍 Search Members")
        
        # Excel Export
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            # Drop the helper column before exporting
            export_df = members.copy()
            if 'month_year' in export_df.columns: export_df.drop('month_year', axis=1, inplace=True)
            export_df.to_excel(writer, index=False, sheet_name='GymMembers')
        t2.download_button(label="📊 Export to Excel", data=output.getvalue(), 
                           file_name=f"Club_Data_{date.today()}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        
        df_display = members.copy()
        if search_txt:
            df_display = df_display[df_display['full_name'].str.contains(search_txt, case=False, na=False)]
        
        edited_df = st.data_editor(df_display, use_container_width=True, num_rows="dynamic")
        if st.button("💾 Save Changes"):
            edited_df.to_csv(DATA_FILE, index=False)
            st.success("CSV Saved!")
