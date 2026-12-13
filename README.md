# Employee Attendance Data Curation System (Streamlit)

A modern, premium upgrade of the **Employee Attendance Data Curation** Streamlit app featuring a sleek authentication screen, universal CSV schema mapping, automated data cleaning & anomaly detection, an interactive workbench, Altair analytics, and payroll-ready exports.

## Features
- **🔐 Employee Attendance Login:** Glassmorphic login screen (`admin` / `admin123` or `hr` / `attendance2026`, customizable via `st.secrets["users"]` or `ATTENDANCE_ADMIN_PASSWORD`).
- **📂 Universal CSV Uploader (`Choose a CSV file`):** Upload any employee attendance CSV (or load the built-in messy sample CSV batch).
- **🧹 Data Curation Pipeline:** Auto-maps columns, trims whitespace, standardizes dates (`YYYY-MM-DD`) & 24h times (`HH:MM`), deduplicates `(Employee, Date)` rows, imputes breaks, and detects anomalies (`Missing Out`, `Late In`, `Overtime`, `Short Shift`, `Geo Alert`).
- **✏️ Interactive Workbench (`st.data_editor`):** Filter, edit timestamps/statuses inline, bulk-verify, and inspect confidence scores.
- **📈 Analytics & ⬇️ Exports:** Altair daily trend & status charts, per-employee summary table, audit trail, and clean/anomaly CSV downloads.

## Run Locally

```powershell
cd C:\Users\Abirbardhan\.gemini\antigravity\scratch\cadence-attendance-streamlit
C:\Users\Abirbardhan\AppData\Local\Python\pythoncore-3.14-64\python.exe -m streamlit run app.py
```
