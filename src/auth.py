from __future__ import annotations

import hashlib
import os
from typing import Any

import streamlit as st

DEFAULT_USERS = {
    "abir2602": {
        "password_hash": hashlib.sha256("82580".encode()).hexdigest(),
        "display_name": "Abir Bardhan",
        "role": "System Administrator",
    },
    "admin": {
        "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
        "display_name": "Admin Curator",
        "role": "Lead Data Curator",
    },
    "hr": {
        "password_hash": hashlib.sha256("attendance2026".encode()).hexdigest(),
        "display_name": "HR Operations",
        "role": "People Ops Analyst",
    },
}


def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def verify_credentials(username: str, password: str) -> dict[str, Any] | None:
    uname = username.strip().lower()
    if not uname or not password:
        return None

    # Allow override via st.secrets["users"] if deployed on Streamlit Cloud
    try:
        if "users" in st.secrets:
            secrets_users = st.secrets["users"]
            if uname in secrets_users:
                expected = str(secrets_users[uname])
                if password == expected or _hash(password) == expected:
                    return {
                        "username": uname,
                        "display_name": uname.title(),
                        "role": "Authorized Curator",
                    }
    except Exception:
        pass

    # Allow env override for admin password
    env_pw = os.environ.get("ATTENDANCE_ADMIN_PASSWORD")
    if uname == "admin" and env_pw and password == env_pw:
        return {
            "username": "admin",
            "display_name": "Admin Curator",
            "role": "Lead Data Curator",
        }

    user = DEFAULT_USERS.get(uname)
    if user and _hash(password) == user["password_hash"]:
        return {
            "username": uname,
            "display_name": user["display_name"],
            "role": user["role"],
        }
    return None
