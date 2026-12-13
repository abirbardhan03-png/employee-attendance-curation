from __future__ import annotations

import html
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from src.auth import verify_credentials
from src.styles import inject_custom_css, render_kpi_card
from src.universal_curator import (
    SAMPLE_RAW_ATTENDANCE_CSV,
    curate_dataframe,
    infer_column_mapping,
    now_stamp,
    parse_csv_bytes,
    profile_dataframe,
)

st.set_page_config(
    page_title="Employee Attendance Data Curation",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def init_state() -> None:
    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None
    if "theme_mode" not in st.session_state:
        st.session_state.theme_mode = "dark"
    if "raw_df" not in st.session_state:
        st.session_state.raw_df = None
    if "curated_df" not in st.session_state:
        st.session_state.curated_df = None
    if "col_mapping" not in st.session_state:
        st.session_state.col_mapping = {}
    if "dataset_name" not in st.session_state:
        st.session_state.dataset_name = ""
    if "audit_log" not in st.session_state:
        st.session_state.audit_log = []
    if "flash_msg" not in st.session_state:
        st.session_state.flash_msg = None


init_state()
theme_mode: str = st.session_state.theme_mode
inject_custom_css(theme_mode)


def load_dataframe_into_session(df: pd.DataFrame, source_name: str) -> None:
    clean_raw = df.fillna("")
    mapping = infer_column_mapping(list(clean_raw.columns))
    curated, steps = curate_dataframe(clean_raw, mapping)
    st.session_state.raw_df = clean_raw
    st.session_state.col_mapping = mapping
    st.session_state.curated_df = curated
    st.session_state.dataset_name = source_name
    actor = (
        st.session_state.auth_user["display_name"]
        if st.session_state.auth_user
        else "System"
    )
    st.session_state.audit_log = [
        {
            "timestamp": now_stamp(),
            "actor": actor,
            "action": f"Ingested `{source_name}` ({len(clean_raw)} rows)",
            "details": " • ".join(steps),
        }
    ]


# ---------------------------------------------------------------------------
# AUTHENTICATION GATE (matches Employee Attendance Login flow, upgraded UI)
# ---------------------------------------------------------------------------
if st.session_state.auth_user is None:
    st.markdown("<div style='height:32px;'></div>", unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.25, 1])
    with mid:
        st.markdown(
            """
            <div class="cad-login-header">
                <div class="cad-login-icon">🔐</div>
                <h1>Employee Attendance Login</h1>
                <p>Login to access the Employee Attendance Data Curation System</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter username (e.g. admin)")
            password = st.text_input(
                "Password", type="password", placeholder="Enter password"
            )
            submitted = st.form_submit_button(
                "Login", type="primary", width="stretch"
            )
            if submitted:
                user = verify_credentials(username, password)
                if user:
                    st.session_state.auth_user = user
                    st.rerun()
                else:
                    st.error("Invalid username or password.")

        d1, d2 = st.columns([1.6, 1])
        with d1:
            st.caption("Demo accounts: `admin` / `admin123` or `hr` / `attendance2026`")
        with d2:
            if st.button("⚡ Demo Sign-In", width="stretch"):
                st.session_state.auth_user = verify_credentials("admin", "admin123")
                st.rerun()

    st.stop()


# ---------------------------------------------------------------------------
# AUTHENTICATED WORKSPACE
# ---------------------------------------------------------------------------
user: dict[str, Any] = st.session_state.auth_user

# Top bar controls
top_l, top_r1, top_r2 = st.columns([5, 1.3, 1])
with top_l:
    st.markdown(
        f"""
        <div class="cad-hero" style="margin-bottom:12px;">
            <div class="cad-pill"><span class="cad-dot"></span> Signed in as {html.escape(user['display_name'])} • {html.escape(user['role'])}</div>
            <h1>📊 Employee Attendance Data Curation System</h1>
            <p>Upload any raw employee attendance CSV to automatically profile data quality, fix missing punches, normalize timestamps, and export payroll-ready datasets.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top_r1:
    theme_choice = st.segmented_control(
        "Theme",
        options=["dark", "light"],
        format_func=lambda x: "🌙 Dark" if x == "dark" else "☀️ Light",
        default=theme_mode,
        label_visibility="collapsed",
    )
    if theme_choice and theme_choice != st.session_state.theme_mode:
        st.session_state.theme_mode = theme_choice
        st.rerun()
with top_r2:
    if st.button("🚪 Logout", width="stretch"):
        st.session_state.auth_user = None
        st.rerun()

if st.session_state.flash_msg:
    kind, msg = st.session_state.flash_msg
    if kind == "success":
        st.success(msg)
    else:
        st.info(msg)
    st.session_state.flash_msg = None

# ---------------------------------------------------------------------------
# CSV UPLOAD HUB (Matches "Choose a CSV file" + adds instant sample loader)
# ---------------------------------------------------------------------------
up_col, side_col = st.columns([2.2, 1])
with up_col:
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        help="Upload any attendance CSV file (up to 200MB). Columns are mapped automatically.",
    )
    if uploaded_file is not None:
        file_sig = f"{uploaded_file.name}:{uploaded_file.size}"
        if st.session_state.get("last_file_sig") != file_sig:
            parsed_df, err = parse_csv_bytes(uploaded_file.getvalue())
            if err or parsed_df is None:
                st.error(f"Could not parse CSV: {err}")
            else:
                st.session_state.last_file_sig = file_sig
                load_dataframe_into_session(parsed_df, uploaded_file.name)
                st.session_state.flash_msg = (
                    "success",
                    f"Loaded `{uploaded_file.name}` ({len(parsed_df)} rows, {len(parsed_df.columns)} columns).",
                )
                st.rerun()

with side_col:
    st.markdown(
        """
        <div class="cad-card" style="padding:14px 16px;margin-bottom:8px;">
            <strong style="font-size:13px;">Need test data?</strong>
            <div style="font-size:12px;opacity:0.75;margin-top:2px;">Load a messy attendance batch with missing clock-outs, duplicates & mixed dates.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    s1, s2 = st.columns(2)
    with s1:
        if st.button("✨ Load Sample CSV", type="primary", width="stretch"):
            sample_df, _ = parse_csv_bytes(SAMPLE_RAW_ATTENDANCE_CSV.encode("utf-8"))
            if sample_df is not None:
                st.session_state.last_file_sig = None
                load_dataframe_into_session(sample_df, "sample_attendance_messy.csv")
                st.session_state.flash_msg = (
                    "success",
                    "Loaded sample messy attendance CSV (13 rows with real anomalies).",
                )
                st.rerun()
    with s2:
        st.download_button(
            "⬇️ Sample File",
            data=SAMPLE_RAW_ATTENDANCE_CSV.encode("utf-8"),
            file_name="sample_attendance_messy.csv",
            mime="text/csv",
            width="stretch",
        )

# Empty state before CSV is provided
if st.session_state.curated_df is None:
    st.markdown(
        """
        <div class="cad-card" style="text-align:center;padding:34px 24px;margin-top:8px;">
            <div style="font-size:30px;margin-bottom:8px;">📂</div>
            <strong style="font-size:16px;">Upload an Attendance CSV or Load the Sample Batch to Begin</strong>
            <p style="font-size:13px;opacity:0.75;max-width:600px;margin:8px auto 0 auto;">
                Works with any CSV schema — automatically detects Employee, Date, Clock In/Out, Break, Department, Status, and Location columns, flags anomalies, cleans formatting, and exports a verified ledger.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# ---------------------------------------------------------------------------
# ACTIVE DATA CURATION STUDIO
# ---------------------------------------------------------------------------
raw_df: pd.DataFrame = st.session_state.raw_df
curated_df: pd.DataFrame = st.session_state.curated_df
mapping: dict[str, str] = st.session_state.col_mapping

raw_profile = profile_dataframe(raw_df, mapping)
total_rows = len(curated_df)
verified_rows = int((curated_df["Curation Status"] == "Verified").sum())
leave_rows = int((curated_df["Curation Status"] == "Approved Leave").sum())
clean_rows = verified_rows + leave_rows
open_rows = total_rows - clean_rows
clean_pct = round((clean_rows / max(1, total_rows)) * 100)
avg_conf = round(float(curated_df["Confidence %"].mean()), 1) if total_rows else 100.0
total_net_hrs = round(float(curated_df["Curated Net Hours"].sum()), 1) if total_rows else 0.0

# KPI Row
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        render_kpi_card(
            "Clean Record Rate",
            f"{clean_pct}%",
            f"{clean_rows}/{total_rows} clean • {raw_profile['completeness']}% raw completeness",
            "#10b981",
            icon="🛡️",
            progress_pct=clean_pct,
        ),
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        render_kpi_card(
            "Open Issues / Anomalies",
            str(open_rows),
            f"{raw_profile['missing_out']} missing out • {raw_profile['duplicate_rows']} raw duplicates",
            "#f59e0b" if open_rows > 0 else "#10b981",
            icon="⚠️",
        ),
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        render_kpi_card(
            "Curated Net Hours",
            f"{total_net_hrs:,.1f}h",
            f"{raw_profile['unique_employees']} unique employee(s) in `{st.session_state.dataset_name}`",
            "#6366f1",
            icon="⏱️",
        ),
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        render_kpi_card(
            "Data Confidence Index",
            f"{avg_conf}/100",
            "Composite punch & schema health",
            "#0ea5e9",
            icon="📈",
        ),
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

tab_clean, tab_workbench, tab_analytics, tab_export = st.tabs(
    [
        "🧹 Data Curation Pipeline",
        f"✏️ Interactive Workbench ({open_rows} open)",
        "📈 Analytics & Workforce",
        "⬇️ Export & Audit Log",
    ]
)

# ---------------------------------------------------------------------------
# TAB 1: DATA CURATION PIPELINE & COLUMN MAPPER
# ---------------------------------------------------------------------------
with tab_clean:
    st.markdown("#### 1. Semantic Column Mapping")
    st.caption(
        "Auto-detected from your CSV headers. Adjust any field if your CSV uses custom column names."
    )
    col_choices = ["(None)"] + list(raw_df.columns)

    mc1, mc2, mc3, mc4 = st.columns(4)
    new_mapping = dict(mapping)
    with mc1:
        new_mapping["employee_name"] = st.selectbox(
            "Employee Name",
            col_choices,
            index=col_choices.index(mapping.get("employee_name", "(None)"))
            if mapping.get("employee_name") in col_choices
            else 0,
        )
        new_mapping["employee_id"] = st.selectbox(
            "Employee ID / Code",
            col_choices,
            index=col_choices.index(mapping.get("employee_id", "(None)"))
            if mapping.get("employee_id") in col_choices
            else 0,
        )
        new_mapping["department"] = st.selectbox(
            "Department",
            col_choices,
            index=col_choices.index(mapping.get("department", "(None)"))
            if mapping.get("department") in col_choices
            else 0,
        )
    with mc2:
        new_mapping["date"] = st.selectbox(
            "Shift Date",
            col_choices,
            index=col_choices.index(mapping.get("date", "(None)"))
            if mapping.get("date") in col_choices
            else 0,
        )
        new_mapping["clock_in"] = st.selectbox(
            "Clock In",
            col_choices,
            index=col_choices.index(mapping.get("clock_in", "(None)"))
            if mapping.get("clock_in") in col_choices
            else 0,
        )
        new_mapping["clock_out"] = st.selectbox(
            "Clock Out",
            col_choices,
            index=col_choices.index(mapping.get("clock_out", "(None)"))
            if mapping.get("clock_out") in col_choices
            else 0,
        )
    with mc3:
        new_mapping["scheduled_in"] = st.selectbox(
            "Scheduled In",
            col_choices,
            index=col_choices.index(mapping.get("scheduled_in", "(None)"))
            if mapping.get("scheduled_in") in col_choices
            else 0,
        )
        new_mapping["scheduled_out"] = st.selectbox(
            "Scheduled Out",
            col_choices,
            index=col_choices.index(mapping.get("scheduled_out", "(None)"))
            if mapping.get("scheduled_out") in col_choices
            else 0,
        )
        new_mapping["break_minutes"] = st.selectbox(
            "Break (min)",
            col_choices,
            index=col_choices.index(mapping.get("break_minutes", "(None)"))
            if mapping.get("break_minutes") in col_choices
            else 0,
        )
    with mc4:
        new_mapping["status"] = st.selectbox(
            "Status Column",
            col_choices,
            index=col_choices.index(mapping.get("status", "(None)"))
            if mapping.get("status") in col_choices
            else 0,
        )
        new_mapping["location"] = st.selectbox(
            "Location / Site",
            col_choices,
            index=col_choices.index(mapping.get("location", "(None)"))
            if mapping.get("location") in col_choices
            else 0,
        )

    st.divider()
    st.markdown("#### 2. Automated Cleaning & Normalization Rules")
    r1, r2, r3 = st.columns(3)
    with r1:
        opt_trim = st.toggle("Trim Whitespace & Blank Rows", value=True)
        opt_names = st.toggle("Normalize Name Casing (Title Case)", value=True)
        opt_dates = st.toggle("Standardize Dates (YYYY-MM-DD)", value=True)
    with r2:
        opt_times = st.toggle("Standardize Times (24h HH:MM)", value=True)
        opt_round5 = st.toggle("Snap Punches to 5-Min Intervals", value=False)
        opt_dedup = st.toggle("Deduplicate (Employee + Date)", value=True)
    with r3:
        opt_fill_out = st.toggle("Auto-Fill Missing Clock-Out", value=False)
        opt_break = st.number_input("Impute Missing Break (min)", 0, 120, 60)
        opt_grace = st.number_input("Late Arrival Grace Window (min)", 0, 60, 15)

    p1, p2 = st.columns([1.2, 2.5])
    with p1:
        if st.button("🚀 Apply Curation Pipeline", type="primary", width="stretch"):
            st.session_state.col_mapping = new_mapping
            new_curated, log_steps = curate_dataframe(
                raw_df,
                new_mapping,
                trim_whitespace=opt_trim,
                normalize_names=opt_names,
                normalize_dates=opt_dates,
                normalize_times=opt_times,
                round_5min=opt_round5,
                deduplicate=opt_dedup,
                fill_missing_break=int(opt_break),
                auto_fill_missing_out=opt_fill_out,
                late_grace_min=int(opt_grace),
            )
            st.session_state.curated_df = new_curated
            st.session_state.audit_log.insert(
                0,
                {
                    "timestamp": now_stamp(),
                    "actor": user["display_name"],
                    "action": "Executed Curation Pipeline",
                    "details": " • ".join(log_steps),
                },
            )
            st.session_state.flash_msg = (
                "success",
                f"Curation pipeline applied! {len(new_curated)} normalized row(s) ready.",
            )
            st.rerun()

    with st.expander("📋 Dataset Information, Data Types & Summary Statistics"):
        di1, di2, di3, di4 = st.columns(4)
        di1.metric("Rows", raw_df.shape[0])
        di2.metric("Columns", raw_df.shape[1])
        di3.metric("Missing Cells", raw_profile["missing_cells"])
        di4.metric("Duplicate Rows", raw_profile["duplicate_rows"])
        st.markdown("**Column Names & Data Types**")
        dtype_df = pd.DataFrame(
            {"Column": raw_df.columns, "Dtype": [str(t) for t in raw_df.dtypes]}
        )
        st.dataframe(dtype_df, hide_index=True, width="stretch")
        st.markdown("**Summary Statistics**")
        st.dataframe(curated_df.describe(include="all").astype(str), width="stretch")

    with st.expander("Preview Raw Uploaded Data (Before Curation)"):
        st.dataframe(raw_df, hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# TAB 2: INTERACTIVE WORKBENCH
# ---------------------------------------------------------------------------
with tab_workbench:
    st.progress(clean_pct / 100, text=f"Curation Readiness: {clean_rows}/{total_rows} clean ({clean_pct}%)")

    wf1, wf2, wf3 = st.columns([2, 1.3, 1.3])
    with wf1:
        wb_search = st.text_input(
            "Search curated ledger",
            placeholder="Filter by employee, department, date, location, or flag...",
        )
    with wf2:
        status_opts = sorted(curated_df["Curation Status"].unique().tolist())
        wb_status = st.multiselect(
            "Curation Status", options=status_opts, default=status_opts
        )
    with wf3:
        flag_opts = ["All"] + sorted(curated_df["Detected Flags"].unique().tolist())
        wb_flag = st.selectbox("Detected Flag", flag_opts)

    mask = pd.Series([True] * len(curated_df), index=curated_df.index)
    if wb_status:
        mask &= curated_df["Curation Status"].isin(wb_status)
    if wb_flag != "All":
        mask &= curated_df["Detected Flags"] == wb_flag
    if wb_search.strip():
        q = wb_search.strip().lower()
        mask &= curated_df.apply(
            lambda r: q in " ".join(str(v) for v in r.values).lower(), axis=1
        )

    filtered_view = curated_df.loc[mask].copy()

    if filtered_view.empty:
        st.info("No rows match your current filters.")
    else:
        edited_view = st.data_editor(
            filtered_view,
            hide_index=True,
            width="stretch",
            height=430,
            key="universal_workbench_editor",
            column_config={
                "Confidence %": st.column_config.ProgressColumn(
                    "Confidence %", min_value=0, max_value=100, format="%d%%"
                ),
                "Curation Status": st.column_config.SelectboxColumn(
                    "Curation Status",
                    options=["Verified", "Needs Review", "Anomaly", "Approved Leave"],
                ),
            },
        )

        b1, b2, b3 = st.columns([1.4, 1.4, 1.2])
        with b1:
            if st.button("💾 Save Inline Workbench Edits", type="primary", width="stretch"):
                updated_master = curated_df.copy()
                updated_master.loc[edited_view.index, edited_view.columns] = edited_view
                st.session_state.curated_df = updated_master
                st.session_state.audit_log.insert(
                    0,
                    {
                        "timestamp": now_stamp(),
                        "actor": user["display_name"],
                        "action": "Saved Inline Edits",
                        "details": f"Updated {len(edited_view)} visible row(s) in Interactive Workbench.",
                    },
                )
                st.session_state.flash_msg = ("success", "Inline workbench edits saved.")
                st.rerun()

        with b2:
            if st.button("✅ Mark Filtered Rows Verified", width="stretch"):
                updated_master = curated_df.copy()
                updated_master.loc[filtered_view.index, "Curation Status"] = "Verified"
                updated_master.loc[filtered_view.index, "Confidence %"] = 100
                st.session_state.curated_df = updated_master
                st.session_state.audit_log.insert(
                    0,
                    {
                        "timestamp": now_stamp(),
                        "actor": user["display_name"],
                        "action": "Bulk Verified Rows",
                        "details": f"Marked {len(filtered_view)} filtered row(s) as Verified.",
                    },
                )
                st.session_state.flash_msg = (
                    "success",
                    f"Marked {len(filtered_view)} row(s) Verified.",
                )
                st.rerun()

        with b3:
            st.download_button(
                "⬇️ Download Filtered CSV",
                data=filtered_view.to_csv(index=False).encode("utf-8"),
                file_name="curated_filtered.csv",
                mime="text/csv",
                width="stretch",
            )

# ---------------------------------------------------------------------------
# TAB 3: ANALYTICS & WORKFORCE INSIGHTS
# ---------------------------------------------------------------------------
with tab_analytics:
    axis_color = "#475569" if theme_mode == "light" else "#94a3b8"
    grid_color = "rgba(15,23,42,0.08)" if theme_mode == "light" else "rgba(255,255,255,0.06)"
    legend_color = "#334155" if theme_mode == "light" else "#cbd5e1"

    a_left, a_right = st.columns([1.3, 1])

    with a_left:
        st.markdown(
            '<div class="cad-card"><strong style="font-size:15px;">Attendance Quality by Date</strong>',
            unsafe_allow_html=True,
        )
        date_col = mapping.get("date")
        if date_col and date_col in curated_df.columns:
            by_date = (
                curated_df.groupby([date_col, "Curation Status"], as_index=False)
                .agg(Rows=("Curation Status", "count"), Hours=("Curated Net Hours", "sum"))
            )
            bar = (
                alt.Chart(by_date)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X(f"{date_col}:N", title="Date", axis=alt.Axis(labelAngle=-30, labelColor=axis_color)),
                    y=alt.Y("Rows:Q", title="Records", axis=alt.Axis(labelColor=axis_color, gridColor=grid_color)),
                    color=alt.Color(
                        "Curation Status:N",
                        scale=alt.Scale(
                            domain=["Verified", "Needs Review", "Anomaly", "Approved Leave"],
                            range=["#10b981", "#6366f1", "#f59e0b", "#64748b"],
                        ),
                        legend=alt.Legend(orient="top", title=None, labelColor=legend_color),
                    ),
                    tooltip=[date_col, "Curation Status", "Rows", alt.Tooltip("Hours:Q", format=".1f")],
                )
                .properties(height=270)
                .configure_view(strokeWidth=0, fill="transparent")
                .configure(background="transparent")
            )
            st.altair_chart(bar, width="stretch")
        else:
            st.info("Map a Date column in the Data Curation Pipeline tab to view daily trends.")
        st.markdown("</div>", unsafe_allow_html=True)

    with a_right:
        st.markdown(
            '<div class="cad-card"><strong style="font-size:15px;">Curation Status Breakdown</strong>',
            unsafe_allow_html=True,
        )
        status_counts = (
            curated_df["Curation Status"]
            .value_counts()
            .rename_axis("Status")
            .reset_index(name="Count")
        )
        donut = (
            alt.Chart(status_counts)
            .mark_arc(innerRadius=55, outerRadius=98, cornerRadius=5)
            .encode(
                theta="Count:Q",
                color=alt.Color(
                    "Status:N",
                    scale=alt.Scale(
                        domain=["Verified", "Needs Review", "Anomaly", "Approved Leave"],
                        range=["#10b981", "#6366f1", "#f59e0b", "#64748b"],
                    ),
                    legend=alt.Legend(orient="right", title=None, labelColor=legend_color),
                ),
                tooltip=["Status", "Count"],
            )
            .properties(height=270)
            .configure_view(strokeWidth=0, fill="transparent")
            .configure(background="transparent")
        )
        st.altair_chart(donut, width="stretch")
        st.markdown("</div>", unsafe_allow_html=True)

    # Employee Summary Table
    emp_col = mapping.get("employee_name")
    if emp_col not in curated_df.columns:
        emp_col = mapping.get("employee_id")
    if emp_col and emp_col != "(None)" and emp_col in curated_df.columns:
        st.markdown("### Employee Curated Summary")
        emp_summary = (
            curated_df.assign(
                is_clean=curated_df["Curation Status"].isin(["Verified", "Approved Leave"]).astype(int),
                has_issue=(curated_df["Detected Flags"] != "Clean").astype(int),
            )
            .groupby(emp_col, as_index=False)
            .agg(
                Records=("Curation Status", "count"),
                Clean_Rows=("is_clean", "sum"),
                Flagged_Rows=("has_issue", "sum"),
                Total_Net_Hours=("Curated Net Hours", "sum"),
                Avg_Confidence=("Confidence %", "mean"),
            )
        )
        emp_summary["Total_Net_Hours"] = emp_summary["Total_Net_Hours"].round(2)
        emp_summary["Avg_Confidence"] = emp_summary["Avg_Confidence"].round(1)
        st.dataframe(emp_summary, hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# TAB 4: EXPORT & AUDIT LOG
# ---------------------------------------------------------------------------
with tab_export:
    ex_col, aud_col = st.columns([1, 1.35])

    with ex_col:
        st.markdown("### Download Curated Datasets")
        verified_only = curated_df[
            curated_df["Curation Status"].isin(["Verified", "Approved Leave"])
        ]
        issues_only = curated_df[
            ~curated_df["Curation Status"].isin(["Verified", "Approved Leave"])
        ]

        st.download_button(
            f"⬇️ Download Full Curated CSV ({len(curated_df)} rows)",
            data=curated_df.to_csv(index=False).encode("utf-8"),
            file_name=f"curated_{st.session_state.dataset_name or 'attendance.csv'}",
            mime="text/csv",
            type="primary",
            width="stretch",
        )
        st.download_button(
            f"⬇️ Download Verified Clean CSV ({len(verified_only)} rows)",
            data=verified_only.to_csv(index=False).encode("utf-8"),
            file_name="verified_attendance_clean.csv",
            mime="text/csv",
            width="stretch",
        )
        st.download_button(
            f"⬇️ Download Anomalies / Review Queue ({len(issues_only)} rows)",
            data=issues_only.to_csv(index=False).encode("utf-8"),
            file_name="attendance_anomalies_queue.csv",
            mime="text/csv",
            width="stretch",
        )

    with aud_col:
        st.markdown("### Curation Audit Trail")
        for ev in st.session_state.audit_log:
            st.markdown(
                f"""
                <div class="cad-audit-row">
                    <div style="display:flex;justify-content:space-between;font-size:12px;">
                        <strong>{html.escape(ev['action'])}</strong>
                        <span class="mono" style="opacity:0.65;font-size:11px;">{html.escape(ev['timestamp'])}</span>
                    </div>
                    <div style="font-size:11px;color:#6366f1;font-weight:600;">by {html.escape(ev['actor'])}</div>
                    <div style="font-size:12px;opacity:0.85;margin-top:3px;">{html.escape(ev['details'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
