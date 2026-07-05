import streamlit as st
import pandas as pd

# -----------------------------
# Login Credentials
# -----------------------------
USERNAME = "abir2602"
PASSWORD = "82580"

# -----------------------------
# Login Session
# -----------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# -----------------------------
# Login Page
# -----------------------------
if not st.session_state.logged_in:

    st.set_page_config(
        page_title="Employee Attendance Login",
        page_icon="🔐",
        layout="centered"
    )

    st.title("🔐 Employee Attendance Login")
    st.write("Login to access the Employee Attendance Data Curation System")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        if username == USERNAME and password == PASSWORD:
            st.session_state.logged_in = True
            st.success("✅ Login Successful")
            st.rerun()

        else:
            st.error("❌ Invalid Username or Password")

    st.stop()

# -----------------------------
# Main Application
# -----------------------------
st.set_page_config(
    page_title="Employee Attendance Data Curation",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Employee Attendance Data Curation System")
st.write("Welcome to the Employee Attendance Data Curation System")

# -----------------------------
# Logout
# -----------------------------
if st.button("🚪 Logout"):
    st.session_state.logged_in = False
    st.rerun()

st.markdown("---")

# -----------------------------
# Upload CSV
# -----------------------------
uploaded_file = st.file_uploader(
    "Choose a CSV file",
    type=["csv"]
)

if uploaded_file is not None:

    # Read CSV
    df = pd.read_csv(uploaded_file)

    st.success("✅ File uploaded successfully!")

    # -----------------------------
    # Attendance Data
    # -----------------------------
    st.subheader("📄 Attendance Data")

    st.dataframe(
        df,
        use_container_width=True,
        height=250
    )

    # -----------------------------
    # Search Employee
    # -----------------------------
    st.subheader("🔍 Search Employee")

    search = st.text_input(
        "Enter Employee ID, Name or Department"
    )

    if search:

        result = df[
            df.astype(str).apply(
                lambda row: row.str.contains(
                    search,
                    case=False
                ).any(),
                axis=1
            )
        ]

        if len(result) > 0:

            st.success(f"{len(result)} record(s) found.")

            st.dataframe(
                result,
                use_container_width=True,
                height=200
            )

        else:
            st.warning("No matching employee found.")

    # -----------------------------
    # Dataset Information
    # -----------------------------
    st.subheader("📋 Dataset Information")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Rows", df.shape[0])

    with col2:
        st.metric("Columns", df.shape[1])

    with col3:
        st.metric("Missing Values", df.isnull().sum().sum())

    # -----------------------------
    # Column Names
    # -----------------------------
    st.subheader("📌 Column Names")
    st.write(list(df.columns))

    # -----------------------------
    # Data Preview
    # -----------------------------
    st.subheader("🔍 Data Preview")

    st.dataframe(
        df.head(),
        use_container_width=True,
        height=180
    )

    # -----------------------------
    # Data Types
    # -----------------------------
    st.subheader("📊 Data Types")
    st.write(df.dtypes)

    # -----------------------------
    # Summary Statistics
    # -----------------------------
    st.subheader("📈 Summary Statistics")
    st.write(df.describe(include="all"))
        # -----------------------------
    # Remove Duplicate Records
    # -----------------------------
    st.subheader("🧹 Remove Duplicate Records")

    duplicate_count = df.duplicated().sum()

    st.write("Duplicate Rows:", duplicate_count)

    if st.button("Remove Duplicates"):

        df = df.drop_duplicates()

        st.success("✅ Duplicate records removed.")

        st.dataframe(
            df,
            use_container_width=True,
            height=250
        )

    # -----------------------------
    # Date Validation
    # -----------------------------
    st.subheader("📅 Date Validation")

    if "Date" in df.columns:

        try:

            df["Date"] = pd.to_datetime(
                df["Date"],
                dayfirst=True
            )

            st.success("✅ Date format is valid.")

        except:

            st.error("❌ Invalid date format detected.")

    else:
        st.info("No 'Date' column found in the dataset.")

    # -----------------------------
    # Attendance Summary
    # -----------------------------
    st.subheader("📋 Attendance Summary")

    if "Status" in df.columns:

        present = (df["Status"] == "Present").sum()
        absent = (df["Status"] == "Absent").sum()
        late = (df["Status"] == "Late").sum()

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric("✅ Present", present)

        with c2:
            st.metric("❌ Absent", absent)

        with c3:
            st.metric("⏰ Late", late)

    else:
        st.info("No 'Status' column found in the dataset.")

    # -----------------------------
    # Working Hours
    # -----------------------------
    if "Check_In" in df.columns and "Check_Out" in df.columns:

        st.subheader("⏰ Working Hours")

        try:

            df["Check_In"] = pd.to_datetime(df["Check_In"])
            df["Check_Out"] = pd.to_datetime(df["Check_Out"])

            df["Working Hours"] = (
                df["Check_Out"] - df["Check_In"]
            ).dt.total_seconds() / 3600

            st.dataframe(
                df,
                use_container_width=True,
                height=250
            )

        except:

            st.error("Unable to calculate working hours.")

    # -----------------------------
    # Download Curated Dataset
    # -----------------------------
    st.subheader("💾 Download Curated Dataset")

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="⬇ Download Clean CSV",
        data=csv,
        file_name="clean_attendance.csv",
        mime="text/csv"
    )

    # -----------------------------
    # Footer
    # -----------------------------
    st.markdown("---")

    st.markdown(
        """
        <div style="text-align:center;">
            <h4>Employee Attendance Data Curation System</h4>
        </div>
        """,
        unsafe_allow_html=True
    )