from __future__ import annotations

import html
import streamlit as st


def inject_custom_css(theme: str = "dark") -> None:
    is_light = theme == "light"

    if is_light:
        bg_app = (
            "radial-gradient(circle at 12% 0%, rgba(99, 102, 241, 0.09), transparent 36%),"
            "radial-gradient(circle at 88% 4%, rgba(16, 185, 129, 0.07), transparent 30%),"
            "#f4f6fb"
        )
        sidebar_bg = "#ffffff"
        surface = "#ffffff"
        elevated = "#f8fafc"
        hero_bg = "linear-gradient(135deg, rgba(255, 255, 255, 0.98), rgba(241, 245, 249, 0.96))"
        border = "rgba(15, 23, 42, 0.09)"
        border_strong = "rgba(99, 102, 241, 0.42)"
        text_primary = "#0f172a"
        text_secondary = "#475569"
        text_muted = "#64748b"
        pill_bg = "rgba(99, 102, 241, 0.1)"
        pill_text = "#4338ca"
        tab_text = "#475569"
        shadow = "0 1px 3px rgba(15, 23, 42, 0.06), 0 14px 30px -18px rgba(15, 23, 42, 0.14)"
    else:
        bg_app = (
            "radial-gradient(circle at 12% 0%, rgba(99, 102, 241, 0.14), transparent 38%),"
            "radial-gradient(circle at 88% 4%, rgba(16, 185, 129, 0.09), transparent 32%),"
            "#07090f"
        )
        sidebar_bg = "#0b0e17"
        surface = "#0d111a"
        elevated = "#131926"
        hero_bg = "linear-gradient(135deg, rgba(19, 25, 38, 0.96), rgba(13, 17, 26, 0.98))"
        border = "rgba(255, 255, 255, 0.08)"
        border_strong = "rgba(99, 102, 241, 0.42)"
        text_primary = "#f8fafc"
        text_secondary = "#94a3b8"
        text_muted = "#64748b"
        pill_bg = "rgba(99, 102, 241, 0.12)"
        pill_text = "#a5b4fc"
        tab_text = "#94a3b8"
        shadow = "0 18px 40px -24px rgba(0, 0, 0, 0.85)"

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {{
            --cad-surface: {surface};
            --cad-elevated: {elevated};
            --cad-border: {border};
            --cad-border-strong: {border_strong};
            --cad-text: {text_primary};
            --cad-secondary: {text_secondary};
            --cad-muted: {text_muted};
        }}

        html, body, [class*="css"] {{
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
            color: var(--cad-text);
        }}

        code, pre, .mono {{
            font-family: 'JetBrains Mono', monospace !important;
            font-variant-numeric: tabular-nums;
        }}

        .stApp {{
            background: {bg_app} !important;
            color: var(--cad-text) !important;
        }}

        .block-container {{
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
            max-width: 1420px !important;
        }}

        section[data-testid="stSidebar"] {{
            background-color: {sidebar_bg} !important;
            border-right: 1px solid var(--cad-border) !important;
        }}

        /* Login Banner Card */
        .cad-login-header {{
            text-align: center;
            padding: 28px 24px 18px 24px;
            background: {hero_bg};
            border: 1px solid var(--cad-border);
            border-radius: 20px;
            box-shadow: {shadow};
            margin-bottom: 16px;
        }}
        .cad-login-icon {{
            width: 54px;
            height: 54px;
            margin: 0 auto 12px auto;
            border-radius: 16px;
            background: linear-gradient(135deg, #6366f1, #10b981);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
            box-shadow: 0 12px 28px -8px rgba(99, 102, 241, 0.65);
        }}
        .cad-login-header h1 {{
            margin: 0 !important;
            font-size: 1.55rem !important;
            font-weight: 800 !important;
            letter-spacing: -0.02em;
            color: var(--cad-text) !important;
        }}
        .cad-login-header p {{
            margin: 6px 0 0 0;
            font-size: 0.88rem;
            color: var(--cad-secondary);
        }}

        /* Hero Banner */
        .cad-hero {{
            position: relative;
            overflow: hidden;
            background: {hero_bg};
            border: 1px solid var(--cad-border);
            border-radius: 20px;
            padding: 22px 26px;
            margin-bottom: 18px;
            box-shadow: {shadow};
        }}
        .cad-hero::after {{
            content: "";
            position: absolute;
            right: -60px;
            top: -70px;
            width: 260px;
            height: 260px;
            background: radial-gradient(circle, rgba(99, 102, 241, 0.22), transparent 70%);
            pointer-events: none;
        }}
        .cad-pill {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 4px 12px;
            border-radius: 999px;
            background: {pill_bg};
            border: 1px solid rgba(99, 102, 241, 0.32);
            color: {pill_text};
            font-size: 12px;
            font-weight: 600;
        }}
        .cad-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #10b981;
            box-shadow: 0 0 8px #10b981;
        }}
        .cad-hero h1 {{
            margin: 10px 0 4px 0 !important;
            font-size: 1.65rem !important;
            font-weight: 800 !important;
            color: var(--cad-text) !important;
            letter-spacing: -0.025em;
        }}
        .cad-hero p {{
            margin: 0;
            color: var(--cad-secondary);
            font-size: 0.9rem;
        }}

        /* KPI Cards */
        .cad-kpi {{
            background: var(--cad-surface);
            border: 1px solid var(--cad-border);
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: {shadow};
            transition: border-color 0.2s ease, transform 0.2s ease;
        }}
        .cad-kpi:hover {{
            border-color: var(--cad-border-strong);
            transform: translateY(-2px);
        }}
        .cad-kpi-head {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }}
        .cad-kpi-label {{
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--cad-muted);
        }}
        .cad-kpi-icon {{
            width: 28px;
            height: 28px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 13px;
            background: rgba(99, 102, 241, 0.12);
            border: 1px solid rgba(99, 102, 241, 0.22);
        }}
        .cad-kpi-value {{
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--cad-text);
            margin-top: 8px;
            line-height: 1.15;
        }}
        .cad-kpi-sub {{
            margin-top: 5px;
            font-size: 12px;
            font-weight: 500;
        }}
        .cad-bar-track {{
            margin-top: 10px;
            height: 6px;
            border-radius: 999px;
            background: rgba(148, 163, 184, 0.18);
            overflow: hidden;
        }}
        .cad-bar-fill {{
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #6366f1, #10b981);
        }}

        /* Surface Card */
        .cad-card {{
            background: var(--cad-surface);
            border: 1px solid var(--cad-border);
            border-radius: 16px;
            padding: 18px 20px;
            margin-bottom: 14px;
            box-shadow: {shadow};
        }}

        /* Upload Zone Polish */
        div[data-testid="stFileUploader"] section {{
            background: var(--cad-surface) !important;
            border: 1.5px dashed rgba(99, 102, 241, 0.45) !important;
            border-radius: 16px !important;
            padding: 18px !important;
        }}

        /* Buttons */
        .stButton > button {{
            border-radius: 10px !important;
            font-weight: 600 !important;
            font-size: 0.83rem !important;
            border: 1px solid var(--cad-border) !important;
            transition: all 0.18s ease !important;
        }}
        .stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #6366f1, #4f46e5) !important;
            border: 1px solid rgba(129, 140, 248, 0.5) !important;
            color: #ffffff !important;
            box-shadow: 0 8px 20px -8px rgba(99, 102, 241, 0.65);
        }}
        .stButton > button[kind="primary"]:hover {{
            filter: brightness(1.08);
        }}

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
            background: var(--cad-surface);
            padding: 6px;
            border-radius: 14px;
            border: 1px solid var(--cad-border);
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 10px !important;
            padding: 8px 16px !important;
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            color: {tab_text} !important;
        }}
        .stTabs [aria-selected="true"] {{
            background: #4f46e5 !important;
            color: #ffffff !important;
        }}

        /* Audit row */
        .cad-audit-row {{
            background: var(--cad-elevated);
            border: 1px solid var(--cad-border);
            border-radius: 12px;
            padding: 10px 14px;
            margin-bottom: 8px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str,
    accent_color: str = "#34d399",
    icon: str = "📊",
    progress_pct: int | None = None,
) -> str:
    bar_html = ""
    if progress_pct is not None:
        clamped = max(0, min(100, progress_pct))
        bar_html = f'<div class="cad-bar-track"><div class="cad-bar-fill" style="width:{clamped}%;"></div></div>'

    return f"""
    <div class="cad-kpi">
        <div class="cad-kpi-head">
            <div class="cad-kpi-label">{html.escape(label)}</div>
            <div class="cad-kpi-icon">{icon}</div>
        </div>
        <div class="cad-kpi-value">{html.escape(value)}</div>
        <div class="cad-kpi-sub" style="color:{accent_color};">{html.escape(subtext)}</div>
        {bar_html}
    </div>
    """
