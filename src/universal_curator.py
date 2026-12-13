from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any

import pandas as pd

SAMPLE_RAW_ATTENDANCE_CSV = """Employee ID,Employee Name,Department,Date,Scheduled In,Scheduled Out,Clock In,Clock Out,Break (min),Status,Location
EMP-101,  aarav mehta ,engineering,2026-12-14,09:30,18:30,09:34,,45,present,BLR-HQ Floor 4
EMP-102,Elena Rostova,Product & Design,2026-12-14,09:00,18:00,08:57,18:05,60,Present,LDN-Studio
EMP-103,Marcus Vance,Operations,2026-12-14,08:30,17:30,09:12,17:42,60,late,Remote IP (49.36.x.x)
EMP-104,Priya Nair,Engineering,2026-12-14,09:00,18:00,08:54,18:19,60,Present,BLR-HQ
EMP-105,Liam O'Connor,Revenue,2026-12-14,09:00,18:00,09:02,18:04,60,Present,NY-Hub
EMP-105,Liam O'Connor,Revenue,2026-12-14,09:00,18:00,09:02,18:04,60,Present,NY-Hub
EMP-106,Sofia Chen,Revenue,12/14/2026,09:00,18:00,09:00,18:01,,WFH,Singapore
EMP-107,Devansh Kulkarni,Engineering,2026-12-14,10:00,19:00,09:52,21:25,60,Present,BLR-HQ NOC
EMP-108,Zara Al-Mansoor,Operations,2026-12-14,08:00,17:00,08:42,15:10,45,Early Exit,DXB-Hub
EMP-109,Nadia Kowalski,Finance,2026-12-14,09:00,17:30,,,0,On Leave,Approved PTO
EMP-101,Aarav Mehta,Engineering,2026-12-13,09:30,18:30,09:28,18:36,60,Present,BLR-HQ Floor 4
EMP-102,Elena Rostova,Product & Design,2026-12-13,09:00,18:00,09:22,18:10,60,Late,LDN-Studio
EMP-104,Priya Nair,Engineering,2026-12-13,09:00,18:00,09:00,,60,Present,BLR-HQ
"""

STATUS_NORMALIZATION_MAP = {
    "present": "Present",
    "p": "Present",
    "ok": "Present",
    "verified": "Present",
    "wfh": "WFH",
    "remote": "WFH",
    "work from home": "WFH",
    "late": "Late",
    "tardy": "Late",
    "absent": "Absent",
    "a": "Absent",
    "leave": "On Leave",
    "on leave": "On Leave",
    "pto": "On Leave",
    "sick": "On Leave",
    "half day": "Half Day",
    "early exit": "Short Shift",
    "short shift": "Short Shift",
}


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def infer_column_mapping(columns: list[str]) -> dict[str, str]:
    """Best-effort semantic mapping from arbitrary CSV columns to attendance roles."""
    lowered = {c: c.strip().lower() for c in columns}

    def pick(patterns: list[str], exclude: set[str] | None = None) -> str:
        excl = exclude or set()
        for pat in patterns:
            for orig, low in lowered.items():
                if orig in excl:
                    continue
                if re.search(pat, low):
                    return orig
        return "(None)"

    used: set[str] = set()
    emp_name = pick([r"emp.*name", r"^name$", r"employee", r"staff", r"worker"], used)
    if emp_name != "(None)":
        used.add(emp_name)
    emp_id = pick([r"emp.*id", r"emp.*code", r"badge", r"^id$", r"code"], used)
    if emp_id != "(None)":
        used.add(emp_id)
    dept = pick([r"dept", r"department", r"team", r"division"], used)
    if dept != "(None)":
        used.add(dept)
    date_col = pick([r"^date$", r"shift.*date", r"work.*date", r"day", r"date"], used)
    if date_col != "(None)":
        used.add(date_col)
    clock_in = pick([r"clock.*in", r"check.*in", r"punch.*in", r"time.*in", r"^in$"], used)
    if clock_in != "(None)":
        used.add(clock_in)
    clock_out = pick([r"clock.*out", r"check.*out", r"punch.*out", r"time.*out", r"^out$"], used)
    if clock_out != "(None)":
        used.add(clock_out)
    sched_in = pick([r"sched.*in", r"shift.*start", r"expected.*in"], used)
    if sched_in != "(None)":
        used.add(sched_in)
    sched_out = pick([r"sched.*out", r"shift.*end", r"expected.*out"], used)
    if sched_out != "(None)":
        used.add(sched_out)
    brk = pick([r"break", r"lunch"], used)
    if brk != "(None)":
        used.add(brk)
    status = pick([r"status", r"state", r"attendance", r"remarks"], used)
    if status != "(None)":
        used.add(status)
    location = pick([r"loc", r"site", r"office", r"ip", r"branch"], used)

    return {
        "employee_name": emp_name,
        "employee_id": emp_id,
        "department": dept,
        "date": date_col,
        "clock_in": clock_in,
        "clock_out": clock_out,
        "scheduled_in": sched_in,
        "scheduled_out": sched_out,
        "break_minutes": brk,
        "status": status,
        "location": location,
    }


def _parse_hhmm(val: Any) -> int | None:
    if val is None or pd.isna(val):
        return None
    s = str(val).strip()
    if not s:
        return None
    m = re.match(r"^(\d{1,2}):(\d{2})(?::\d{2})?$", s)
    if m:
        hh, mm = int(m.group(1)), int(m.group(2))
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            return hh * 60 + mm
    # Try AM/PM
    for fmt in ("%I:%M %p", "%I:%M%p"):
        try:
            dt = datetime.strptime(s.upper(), fmt)
            return dt.hour * 60 + dt.minute
        except ValueError:
            pass
    return None


def _fmt_hhmm(minutes: int | None) -> str:
    if minutes is None:
        return ""
    clamped = minutes % 1440
    return f"{clamped // 60:02d}:{clamped % 60:02d}"


def profile_dataframe(
    df: pd.DataFrame, mapping: dict[str, str]
) -> dict[str, Any]:
    total_rows = len(df)
    total_cells = max(1, df.shape[0] * df.shape[1])
    missing_cells = int(df.isna().sum().sum() + (df.astype(str).apply(lambda s: s.str.strip() == "").sum().sum()))
    duplicate_rows = int(df.duplicated().sum())

    emp_col = mapping.get("employee_name")
    if emp_col == "(None)" or emp_col not in df.columns:
        emp_col = mapping.get("employee_id")
    unique_employees = (
        int(df[emp_col].astype(str).str.strip().replace("", pd.NA).dropna().nunique())
        if emp_col and emp_col != "(None)" and emp_col in df.columns
        else 0
    )

    in_col = mapping.get("clock_in")
    out_col = mapping.get("clock_out")
    missing_out = 0
    if in_col in df.columns and out_col in df.columns:
        has_in = df[in_col].astype(str).str.strip() != ""
        no_out = df[out_col].astype(str).str.strip() == ""
        missing_out = int((has_in & no_out).sum())

    completeness = round(((total_cells - missing_cells) / total_cells) * 100, 1)
    return {
        "total_rows": total_rows,
        "total_cols": len(df.columns),
        "unique_employees": unique_employees,
        "missing_cells": missing_cells,
        "duplicate_rows": duplicate_rows,
        "missing_out": missing_out,
        "completeness": completeness,
    }


def curate_dataframe(
    raw_df: pd.DataFrame,
    mapping: dict[str, str],
    *,
    trim_whitespace: bool = True,
    normalize_names: bool = True,
    normalize_dates: bool = True,
    normalize_times: bool = True,
    round_5min: bool = False,
    deduplicate: bool = True,
    fill_missing_break: int = 60,
    auto_fill_missing_out: bool = False,
    default_shift_start: str = "09:00",
    default_shift_end: str = "18:00",
    late_grace_min: int = 15,
) -> tuple[pd.DataFrame, list[str]]:
    df = raw_df.copy()
    actions_log: list[str] = []

    if trim_whitespace:
        for col in df.select_dtypes(include=["object", "string"]).columns:
            df[col] = df[col].apply(
                lambda x: re.sub(r"\s+", " ", str(x).strip()) if pd.notna(x) and str(x).strip() != "" else ""
            )
        actions_log.append("Trimmed leading/trailing & redundant whitespace across text columns.")

    # Drop completely blank rows
    non_empty_mask = df.apply(lambda r: any(str(v).strip() != "" for v in r), axis=1)
    dropped_blank = int((~non_empty_mask).sum())
    if dropped_blank > 0:
        df = df.loc[non_empty_mask].reset_index(drop=True)
        actions_log.append(f"Removed {dropped_blank} completely blank row(s).")

    # Normalize employee names & departments
    emp_col = mapping.get("employee_name")
    if normalize_names and emp_col and emp_col != "(None)" and emp_col in df.columns:
        df[emp_col] = df[emp_col].apply(lambda x: str(x).title() if str(x).strip() else "")
        actions_log.append(f"Standardized Title Case for `{emp_col}`.")

    dept_col = mapping.get("department")
    if normalize_names and dept_col and dept_col != "(None)" and dept_col in df.columns:
        df[dept_col] = df[dept_col].apply(
            lambda x: str(x).title() if str(x).strip() and str(x).islower() else str(x)
        )

    # Normalize dates
    date_col = mapping.get("date")
    if normalize_dates and date_col and date_col != "(None)" and date_col in df.columns:
        parsed_dates = pd.to_datetime(df[date_col], errors="coerce", format="mixed")
        valid_mask = parsed_dates.notna()
        df.loc[valid_mask, date_col] = parsed_dates.loc[valid_mask].dt.strftime("%Y-%m-%d")
        actions_log.append(f"Normalized `{date_col}` to ISO `YYYY-MM-DD` format.")

    # Normalize clock-in / clock-out / scheduled times
    for role_key in ("clock_in", "clock_out", "scheduled_in", "scheduled_out"):
        col = mapping.get(role_key)
        if normalize_times and col and col != "(None)" and col in df.columns:
            def _norm_t(v: Any, is_punch: bool) -> str:
                m = _parse_hhmm(v)
                if m is None:
                    return str(v).strip() if pd.notna(v) else ""
                if round_5min and is_punch:
                    m = round(m / 5) * 5
                return _fmt_hhmm(m)

            df[col] = df[col].apply(lambda v: _norm_t(v, role_key in ("clock_in", "clock_out")))

    if normalize_times:
        msg = "Standardized time columns to 24h `HH:MM`"
        if round_5min:
            msg += " (rounded punches to nearest 5 min)"
        actions_log.append(msg + ".")

    # Deduplicate
    if deduplicate:
        before = len(df)
        key_cols = [
            c
            for c in (mapping.get("employee_id"), mapping.get("employee_name"), mapping.get("date"))
            if c and c != "(None)" and c in df.columns
        ]
        if key_cols:
            df = df.drop_duplicates(subset=key_cols, keep="first").reset_index(drop=True)
        else:
            df = df.drop_duplicates().reset_index(drop=True)
        removed = before - len(df)
        if removed > 0:
            actions_log.append(f"Deduplicated {removed} overlapping row(s).")

    # Fill missing breaks
    brk_col = mapping.get("break_minutes")
    if brk_col and brk_col != "(None)" and brk_col in df.columns:
        in_col = mapping.get("clock_in")
        filled_brk = 0
        new_brks = []
        for idx, row in df.iterrows():
            raw_b = str(row[brk_col]).strip()
            has_punch = (
                in_col in df.columns and str(row[in_col]).strip() != ""
            )
            if raw_b == "" and has_punch:
                new_brks.append(fill_missing_break)
                filled_brk += 1
            else:
                try:
                    new_brks.append(max(0, int(float(raw_b))) if raw_b != "" else 0)
                except ValueError:
                    new_brks.append(0)
        df[brk_col] = new_brks
        if filled_brk > 0:
            actions_log.append(f"Imputed {fill_missing_break}m standard break on {filled_brk} row(s).")

    # Normalize Status
    status_col = mapping.get("status")
    if status_col and status_col != "(None)" and status_col in df.columns:
        df[status_col] = df[status_col].apply(
            lambda v: STATUS_NORMALIZATION_MAP.get(str(v).strip().lower(), str(v).strip() or "Unclassified")
        )

    # Auto-fill missing clock out if requested
    in_col = mapping.get("clock_in")
    out_col = mapping.get("clock_out")
    sched_in_col = mapping.get("scheduled_in")
    sched_out_col = mapping.get("scheduled_out")
    loc_col = mapping.get("location")

    if auto_fill_missing_out and in_col in df.columns and out_col in df.columns:
        repaired = 0
        for idx, row in df.iterrows():
            if str(row[in_col]).strip() != "" and str(row[out_col]).strip() == "":
                fallback_out = (
                    str(row[sched_out_col]).strip()
                    if sched_out_col in df.columns and str(row[sched_out_col]).strip() != ""
                    else default_shift_end
                )
                df.at[idx, out_col] = fallback_out
                repaired += 1
        if repaired > 0:
            actions_log.append(f"Auto-filled {repaired} missing clock-out timestamp(s).")

    # Compute curated enrichment columns: Net Hours, Anomaly Flags, Confidence Score, Curation Status
    net_hours_list: list[float] = []
    anomalies_list: list[str] = []
    confidence_list: list[int] = []
    curation_status_list: list[str] = []

    default_in_m = _parse_hhmm(default_shift_start) or 540
    default_out_m = _parse_hhmm(default_shift_end) or 1080

    for _, row in df.iterrows():
        in_m = _parse_hhmm(row[in_col]) if in_col in df.columns else None
        out_m = _parse_hhmm(row[out_col]) if out_col in df.columns else None
        s_in_m = (
            _parse_hhmm(row[sched_in_col])
            if sched_in_col in df.columns and _parse_hhmm(row[sched_in_col]) is not None
            else default_in_m
        )
        s_out_m = (
            _parse_hhmm(row[sched_out_col])
            if sched_out_col in df.columns and _parse_hhmm(row[sched_out_col]) is not None
            else default_out_m
        )
        brk_m = int(row[brk_col]) if brk_col in df.columns and str(row[brk_col]).isdigit() else 0
        st_val = str(row[status_col]).strip().lower() if status_col in df.columns else ""
        loc_val = str(row[loc_col]).strip().lower() if loc_col in df.columns else ""

        row_flags: list[str] = []
        net_hrs = 0.0
        if st_val in ("on leave", "absent", "leave", "pto"):
            curation_status_list.append("Approved Leave")
            anomalies_list.append("Clean")
            confidence_list.append(98)
            net_hours_list.append(0.0)
            continue

        if in_m is not None and out_m is None:
            row_flags.append("Missing Out")
        if in_m is not None and (in_m - s_in_m) > late_grace_min:
            row_flags.append("Late In")
        if "remote ip" in loc_val or "unrecognized" in loc_val:
            row_flags.append("Geo Alert")

        if in_m is not None and out_m is not None:
            diff = out_m - in_m
            if diff < 0:
                diff += 1440
            worked_m = max(0, diff - brk_m)
            net_hrs = round(worked_m / 60.0, 2)
            sched_m = max(0, s_out_m - s_in_m - 60)
            if worked_m - sched_m > 90:
                row_flags.append("Overtime")
            elif 0 < worked_m < sched_m - 90:
                row_flags.append("Short Shift")

        if in_m is None and out_m is None:
            row_flags.append("No Punches")

        score = 100
        if "Missing Out" in row_flags:
            score -= 40
        if "Geo Alert" in row_flags:
            score -= 25
        if "No Punches" in row_flags:
            score -= 45
        if "Late In" in row_flags:
            score -= 10
        if "Overtime" in row_flags:
            score -= 12
        if "Short Shift" in row_flags:
            score -= 15
        score = max(20, min(100, score))

        net_hours_list.append(net_hrs)
        anomalies_list.append(", ".join(row_flags) if row_flags else "Clean")
        confidence_list.append(score)
        if not row_flags:
            curation_status_list.append("Verified")
        elif "Missing Out" in row_flags or "Geo Alert" in row_flags or "No Punches" in row_flags:
            curation_status_list.append("Anomaly")
        else:
            curation_status_list.append("Needs Review")

    df["Curated Net Hours"] = net_hours_list
    df["Detected Flags"] = anomalies_list
    df["Confidence %"] = confidence_list
    df["Curation Status"] = curation_status_list

    actions_log.append("Computed Net Hours, Anomaly Flags, Confidence %, and Curation Status.")
    return df, actions_log


def parse_csv_bytes(raw_bytes: bytes) -> tuple[pd.DataFrame | None, str | None]:
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            df = pd.read_csv(io.StringIO(text), dtype=str)
            return df, None
        except Exception as exc:
            last_err = str(exc)
    return None, last_err
