
import io
import re
import uuid
import json
from pathlib import Path
from supabase import create_client, Client

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image

# =========================================================
# CONFIG
# =========================================================
st.set_page_config(page_title="MD-1 Staff Elite Definitiva", layout="wide", initial_sidebar_state="expanded")

APP_DIR = Path("app_data")
APP_DIR.mkdir(exist_ok=True)

OBJECTIVE_METRICS = ["CMJ", "RSI_mod", "VMP"]
ALL_METRICS = ["CMJ", "RSI_mod", "VMP", "sRPE"]

LABELS = {"CMJ": "CMJ", "RSI_mod": "RSI mod", "VMP": "VMP sentadilla", "sRPE": "sRPE"}
MICROCYCLE_OPTIONS = ["MD+1", "MD+2", "MD-4", "MD-3", "MD-2", "MD-1"]
VALID_BASELINE_DAYS = ["MD-4", "MD-3", "MD-2", "MD-1"]

FORCE_PROFILE_COLORS = {
    "Avión": "#2563EB",
    "Tanque": "#7C3AED",
    "Elástico": "#059669",
    "Base por desarrollar": "#DC2626",
}
PROFILE_TABLE_NAME = "player_profiles"
PLAYER_PROFILES_SQL = """
create table if not exists public.player_profiles (
  "Jugador" text primary key,
  "Peso_corporal" double precision,
  "Carga_sentadilla" double precision,
  "updated_at" timestamp default now()
);

alter table public.player_profiles enable row level security;

drop policy if exists "player_profiles_select" on public.player_profiles;
create policy "player_profiles_select"
on public.player_profiles
for select
using (true);

drop policy if exists "player_profiles_insert" on public.player_profiles;
create policy "player_profiles_insert"
on public.player_profiles
for insert
with check (true);

drop policy if exists "player_profiles_update" on public.player_profiles;
create policy "player_profiles_update"
on public.player_profiles
for update
using (true)
with check (true);

drop policy if exists "player_profiles_delete" on public.player_profiles;
create policy "player_profiles_delete"
on public.player_profiles
for delete
using (true);

NOTIFY pgrst, 'reload schema';
"""
RISK_ORDER = ["Estado óptimo","Buen estado","Fatiga leve","Fatiga leve-moderada","Fatiga moderada","Fatiga moderada-alta","Fatiga crítica"]
SEVERITY_COLORS = {
    "Buen estado": "#16A34A",
    "Fatiga leve": "#EAB308",
    "Fatiga moderada": "#F97316",
    "Fatiga crítica": "#C62828",
    "Sin referencia": "#94A3B8",
}
RISK_COLORS = {
    "Estado óptimo": "#15803D",
    "Buen estado": "#2E8B57",
    "Fatiga leve": "#E3A008",
    "Fatiga leve-moderada": "#F59E0B",
    "Fatiga moderada": "#F97316",
    "Fatiga moderada-alta": "#EA580C",
    "Fatiga crítica": "#B91C1C",
}

st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 1.25rem;}
.hero {
    background: linear-gradient(135deg, #0F172A 0%, #1F4E79 100%);
    color: white; border-radius: 20px; padding: 24px 26px; margin-bottom: 14px;
    box-shadow: 0 10px 28px rgba(2,6,23,0.22);
}
.card {
    background: white; border-radius: 18px; padding: 16px 18px;
    border: 1px solid rgba(15,23,42,0.08);
    box-shadow: 0 6px 18px rgba(15,23,42,0.06); margin-bottom: 10px;
}
.kpi {
    background: white; border-radius: 16px; padding: 14px 16px;
    border: 1px solid rgba(15,23,42,0.08);
    box-shadow: 0 6px 18px rgba(15,23,42,0.06);
    min-height: 94px;
}
.kpi-label {font-size: 0.82rem; color: #475467;}
.kpi-value {font-size: 1.65rem; font-weight: 800; color: #101828; line-height: 1.1;}
.kpi-sub {font-size: 0.80rem; color: #667085;}
.section-title {font-size: 1.15rem; font-weight: 800; color: #101828; margin: 0.4rem 0 0.7rem 0;}
.pill {
    display:inline-block; padding:4px 10px; border-radius:999px; color:white;
    font-weight:700; font-size:0.78rem; margin-right:6px; margin-top:4px;
}
.player-card {
    background: linear-gradient(135deg, #0F172A 0%, #1D4ED8 100%);
    color: white; border-radius: 24px; padding: 20px 22px; margin-bottom: 12px;
    box-shadow: 0 16px 36px rgba(15,23,42,0.22);
}
.player-card h3 {margin:0; font-size:1.7rem; line-height:1.1;}
.player-card .sub {opacity:0.9; margin-top:0.25rem; font-size:0.95rem;}
.player-badge {
    display:inline-block; padding:6px 12px; border-radius:999px; font-weight:800; font-size:0.82rem;
    color:white; margin-top:10px; margin-bottom:12px;
}
.player-msg {
    background:#F8FAFC; border:1px solid rgba(15,23,42,0.08); border-radius:16px; padding:14px 16px;
    color:#0F172A; font-size:0.96rem; line-height:1.45; margin-top:10px;
}
.mini-grid {
    display:grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap:10px; margin-top:12px;
}
.mini-stat {
    background: rgba(255,255,255,0.10); border:1px solid rgba(255,255,255,0.12); border-radius:16px; padding:12px 14px;
}
.mini-stat .lab {font-size:0.78rem; opacity:0.85;}
.mini-stat .val {font-size:1.2rem; font-weight:800; margin-top:2px;}
.tag-soft {
    display:inline-block; padding:5px 10px; border-radius:999px; font-weight:700; font-size:0.78rem;
    background:#EEF2FF; color:#1D4ED8; margin-right:6px; margin-top:4px;
}
.summary-strip {
    display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:14px; margin:8px 0 16px 0;
}
.summary-tile {
    position: relative;
    overflow: hidden;
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #2563EB 100%);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 22px;
    padding: 16px 18px 16px 18px;
    box-shadow: 0 16px 34px rgba(15,23,42,0.18);
}
.summary-tile::after {
    content: "";
    position: absolute;
    top: -30px;
    right: -20px;
    width: 90px;
    height: 90px;
    border-radius: 999px;
    background: rgba(255,255,255,0.10);
}
.summary-tile .icon {
    width: 34px;
    height: 34px;
    border-radius: 12px;
    display:flex;
    align-items:center;
    justify-content:center;
    background: rgba(255,255,255,0.12);
    font-size: 1rem;
    margin-bottom: 10px;
}
.summary-tile .top {font-size:0.78rem; color:rgba(255,255,255,0.78); font-weight:700;}
.summary-tile .big {font-size:1.72rem; font-weight:900; color:#FFFFFF; line-height:1.06; margin-top:4px;}
.summary-tile .sub {font-size:0.84rem; color:rgba(255,255,255,0.84); margin-top:6px; line-height:1.3;}
.premium-panel {
    background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
    border:1px solid rgba(15,23,42,0.08);
    border-radius:22px;
    padding:16px 18px;
    box-shadow: 0 10px 26px rgba(15,23,42,0.08);
    margin-bottom:12px;
}
.premium-heading {
    display:flex;
    align-items:center;
    gap:10px;
    font-size:1rem;
    font-weight:900;
    color:#0F172A;
    margin-bottom:12px;
}
.premium-heading .dot {
    width:10px;
    height:10px;
    border-radius:999px;
    background:#2563EB;
    box-shadow: 0 0 0 6px rgba(37,99,235,0.12);
}
.quick-chip {
    display:inline-block; padding:7px 11px; border-radius:999px; font-weight:800; font-size:0.79rem;
    margin-right:8px; margin-bottom:8px; color:white; box-shadow: 0 6px 16px rgba(15,23,42,0.10);
}

.results-grid {
    display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:12px; margin:10px 0 14px 0;
}
.result-card {
    background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
    border:1px solid rgba(15,23,42,0.08);
    border-radius:20px;
    padding:14px 16px;
    box-shadow: 0 8px 20px rgba(15,23,42,0.06);
}
.result-card .lab {font-size:0.78rem; color:#667085; font-weight:700;}
.result-card .big {font-size:1.5rem; color:#101828; font-weight:900; margin-top:4px; line-height:1.05;}
.result-card .mini {font-size:0.80rem; color:#475467; margin-top:6px; line-height:1.35;}
.result-up {color:#15803D; font-weight:800;}
.result-down {color:#C2410C; font-weight:800;}
.result-neutral {color:#334155; font-weight:800;}

.prepost-grid {
    display:grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap:12px; margin:10px 0 14px 0;
}
.prepost-card {
    background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
    border:1px solid rgba(15,23,42,0.08);
    border-radius:20px;
    padding:14px 16px;
    box-shadow: 0 8px 20px rgba(15,23,42,0.06);
}
.prepost-card .lab {font-size:0.82rem; color:#667085; font-weight:700;}
.prepost-card .big {font-size:1.35rem; color:#101828; font-weight:900; margin-top:4px;}
.prepost-card .mini {font-size:0.80rem; color:#475467; margin-top:6px; line-height:1.35;}
.soft-note {
    background:#EFF6FF;
    border:1px solid #DBEAFE;
    color:#1D4ED8;
    border-radius:16px;
    padding:12px 14px;
    font-size:0.9rem;
    font-weight:700;
    margin-top:10px;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# DB
# =========================================================
@st.cache_resource
def get_supabase() -> Client:
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

def init_db():
    # Supabase gestiona la persistencia; no se crea DB local.
    pass

def load_monitoring():
    try:
        supabase = get_supabase()
        res = supabase.table("monitoring").select("*").execute()
        data = res.data if getattr(res, "data", None) else []
    except Exception as e:
        st.error(f"Error al leer desde Supabase: {e}")
        return pd.DataFrame(columns=["Fecha","Jugador","Microciclo","Posicion","Minutos","CMJ","RSI_mod","CMJ_post","RSI_mod_post","VMP","sRPE","Observaciones"])

    if not data:
        return pd.DataFrame(columns=["Fecha","Jugador","Microciclo","Posicion","Minutos","CMJ","RSI_mod","CMJ_post","RSI_mod_post","VMP","sRPE","Observaciones"])

    df = pd.DataFrame(data)

    expected_cols = ["Fecha","Jugador","Microciclo","Posicion","Minutos","CMJ","RSI_mod","CMJ_post","RSI_mod_post","VMP","sRPE","Observaciones","updated_at"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = np.nan

    df = df[expected_cols].copy()

    if "Fecha" in df.columns:
        df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")
    for c in ["Minutos", *ALL_METRICS, "CMJ_post", "RSI_mod_post"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    if "Jugador" in df.columns:
        df["Jugador"] = df["Jugador"].astype(str).str.strip()

    return df.sort_values(["Jugador","Fecha"]).reset_index(drop=True)

def upsert_monitoring(df):
    if df.empty:
        return
    supabase = get_supabase()
    now = pd.Timestamp.now().isoformat(timespec="seconds")
    rows = []
    for _, r in df.iterrows():
        rows.append({
            "Fecha": str(pd.to_datetime(r["Fecha"]).date()),
            "Jugador": str(r["Jugador"]),
            "Microciclo": None if pd.isna(r.get("Microciclo")) else str(r.get("Microciclo")),
            "Posicion": None if pd.isna(r.get("Posicion")) else str(r.get("Posicion")),
            "Minutos": None if pd.isna(r.get("Minutos")) else float(r.get("Minutos")),
            "CMJ": None if pd.isna(r.get("CMJ")) else float(r.get("CMJ")),
            "RSI_mod": None if pd.isna(r.get("RSI_mod")) else float(r.get("RSI_mod")),
            "CMJ_post": None if pd.isna(r.get("CMJ_post")) else float(r.get("CMJ_post")),
            "RSI_mod_post": None if pd.isna(r.get("RSI_mod_post")) else float(r.get("RSI_mod_post")),
            "VMP": None if pd.isna(r.get("VMP")) else float(r.get("VMP")),
            "sRPE": None if pd.isna(r.get("sRPE")) else float(r.get("sRPE")),
            "Observaciones": None if pd.isna(r.get("Observaciones")) else str(r.get("Observaciones")),
            "updated_at": now,
        })
    supabase.table("monitoring").upsert(rows, on_conflict="Fecha,Jugador").execute()

def delete_session_by_date(date_str, micro=None):
    supabase = get_supabase()
    q = supabase.table("monitoring").delete().eq("Fecha", date_str)
    if micro is not None and str(micro).strip() != "" and str(micro).strip().upper() != "NA":
        q = q.eq("Microciclo", micro)
    q.execute()


def load_player_profiles():
    try:
        supabase = get_supabase()
        res = supabase.table(PROFILE_TABLE_NAME).select("*").execute()
        data = res.data if getattr(res, "data", None) else []
    except Exception as e:
        return pd.DataFrame(columns=["Jugador","Peso_corporal","Carga_sentadilla"]), str(e)

    if not data:
        return pd.DataFrame(columns=["Jugador","Peso_corporal","Carga_sentadilla"]), None

    df = pd.DataFrame(data)
    keep_cols = [c for c in ["Jugador","Peso_corporal","Carga_sentadilla","updated_at"] if c in df.columns]
    df = df[keep_cols].copy()
    if "Jugador" in df.columns:
        df["Jugador"] = df["Jugador"].astype(str).str.strip()
    for c in ["Peso_corporal","Carga_sentadilla"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df, None

def upsert_player_profiles(df):
    if df.empty:
        return
    supabase = get_supabase()
    now = pd.Timestamp.now().isoformat(timespec="seconds")
    rows = []
    for _, r in df.iterrows():
        jugador = str(r.get("Jugador", "")).strip()
        if not jugador:
            continue
        peso = r.get("Peso_corporal")
        carga = r.get("Carga_sentadilla")
        rows.append({
            "Jugador": jugador,
            "Peso_corporal": None if pd.isna(peso) else float(peso),
            "Carga_sentadilla": None if pd.isna(carga) else float(carga),
            "updated_at": now,
        })
    if rows:
        supabase.table(PROFILE_TABLE_NAME).upsert(rows, on_conflict="Jugador").execute()

def estimate_pct_1rm_from_vmp(vmp):
    if pd.isna(vmp):
        return np.nan
    # Fórmula exacta del proyecto para estimar el porcentaje de 1RM desde VMP.
    # porcentaje_1RM_estimado = 1.3142857142857143 - 0.7142857142857143 * VMP
    # Se devuelve en porcentaje, manteniendo compatibilidad con estimate_1rm_from_load_vmp().
    pct_fraction = 1.3142857142857143 - 0.7142857142857143 * float(vmp)
    pct = pct_fraction * 100.0
    return float(np.clip(pct, 30, 95))

def estimate_1rm_from_load_vmp(load_kg, vmp):
    if pd.isna(load_kg) or pd.isna(vmp) or float(vmp) <= 0:
        return np.nan
    pct = estimate_pct_1rm_from_vmp(vmp)
    if pd.isna(pct) or pct <= 0:
        return np.nan
    return float(load_kg) / (pct / 100.0)

def force_reactivity_profile_label(rsi_mod, est_1rm_rel, rsi_ref, rel_ref):
    if pd.isna(rsi_mod) or pd.isna(est_1rm_rel) or pd.isna(rsi_ref) or pd.isna(rel_ref):
        return np.nan
    if rsi_mod >= rsi_ref and est_1rm_rel >= rel_ref:
        return "Avión"
    if rsi_mod < rsi_ref and est_1rm_rel >= rel_ref:
        return "Tanque"
    if rsi_mod >= rsi_ref and est_1rm_rel < rel_ref:
        return "Elástico"
    return "Base por desarrollar"

def build_force_reactivity_df(metrics_df, selected_date):
    profiles_df, err = load_player_profiles()
    day_df = metrics_df[metrics_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()].copy()
    if day_df.empty:
        return day_df, profiles_df, err, np.nan, np.nan

    # último registro del día por jugador
    day_df = day_df.sort_values(["Jugador","Fecha"]).groupby("Jugador", as_index=False).tail(1)
    if profiles_df.empty:
        merged = day_df.copy()
        merged["Peso_corporal"] = np.nan
        merged["Carga_sentadilla"] = np.nan
    else:
        merged = day_df.merge(
            profiles_df[["Jugador","Peso_corporal","Carga_sentadilla"]],
            on="Jugador", how="left"
        )

    merged["est_1rm"] = merged.apply(lambda r: estimate_1rm_from_load_vmp(r.get("Carga_sentadilla"), r.get("VMP")), axis=1)
    merged["est_1rm_rel"] = np.where(
        merged["Peso_corporal"].notna() & (merged["Peso_corporal"] > 0),
        merged["est_1rm"] / merged["Peso_corporal"],
        np.nan
    )

    valid = merged.dropna(subset=["RSI_mod", "est_1rm_rel"]).copy()
    rsi_ref = valid["RSI_mod"].median() if not valid.empty else np.nan
    rel_ref = valid["est_1rm_rel"].median() if not valid.empty else np.nan
    merged["perfil_fr"] = merged.apply(lambda r: force_reactivity_profile_label(r.get("RSI_mod"), r.get("est_1rm_rel"), rsi_ref, rel_ref), axis=1)

    return merged.sort_values("Jugador"), profiles_df, err, rsi_ref, rel_ref

def plot_force_reactivity_scatter(df, rsi_ref, rel_ref):
    fig = go.Figure()
    plot_df = df.dropna(subset=["RSI_mod", "est_1rm_rel"]).copy()

    if plot_df.empty:
        fig.update_layout(height=520, margin=dict(l=10, r=10, t=40, b=10), title="Perfil fuerza-reactividad")
        return fig

    for profile_name in ["Avión", "Tanque", "Elástico", "Base por desarrollar"]:
        sub = plot_df[plot_df["perfil_fr"] == profile_name].copy()
        if sub.empty:
            continue
        fig.add_trace(go.Scatter(
            x=sub["RSI_mod"],
            y=sub["est_1rm_rel"],
            mode="markers+text",
            name=profile_name,
            text=sub["Jugador"],
            textposition="top center",
            marker=dict(size=13, color=FORCE_PROFILE_COLORS[profile_name], line=dict(color="white", width=1.5)),
            customdata=np.stack([
                sub["VMP"].astype(float),
                sub["Carga_sentadilla"].fillna(np.nan).astype(float),
                sub["Peso_corporal"].fillna(np.nan).astype(float),
                sub["est_1rm"].fillna(np.nan).astype(float),
            ], axis=1),
            hovertemplate="<b>%{text}</b><br>RSI mod: %{x:.3f}<br>1RM relativa: %{y:.2f} kg/kg<br>VMP: %{customdata[0]:.3f} m/s<br>Carga usada: %{customdata[1]:.1f} kg<br>Peso corporal: %{customdata[2]:.1f} kg<br>1RM estimada: %{customdata[3]:.1f} kg<extra></extra>",
        ))

    if pd.notna(rsi_ref):
        fig.add_vline(x=float(rsi_ref), line_width=2, line_color="#475467")
    if pd.notna(rel_ref):
        fig.add_hline(y=float(rel_ref), line_width=2, line_color="#475467")

    x_min = max(0.10, float(plot_df["RSI_mod"].min()) - 0.05)
    x_max = float(plot_df["RSI_mod"].max()) + 0.05
    y_min = max(0.4, float(plot_df["est_1rm_rel"].min()) - 0.15)
    y_max = float(plot_df["est_1rm_rel"].max()) + 0.15
    fig.update_xaxes(range=[x_min, x_max], title="RSI modificado")
    fig.update_yaxes(range=[y_min, y_max], title="1RM relativa estimada (kg/kg)")

    if pd.notna(rsi_ref) and pd.notna(rel_ref):
        fig.add_annotation(x=x_max, y=y_max, text="AVIÓN", showarrow=False, xanchor="right", yanchor="top", font=dict(size=13, color=FORCE_PROFILE_COLORS["Avión"]))
        fig.add_annotation(x=x_min, y=y_max, text="TANQUE", showarrow=False, xanchor="left", yanchor="top", font=dict(size=13, color=FORCE_PROFILE_COLORS["Tanque"]))
        fig.add_annotation(x=x_max, y=y_min, text="ELÁSTICO", showarrow=False, xanchor="right", yanchor="bottom", font=dict(size=13, color=FORCE_PROFILE_COLORS["Elástico"]))
        fig.add_annotation(x=x_min, y=y_min, text="BASE POR DESARROLLAR", showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=12, color=FORCE_PROFILE_COLORS["Base por desarrollar"]))

    fig.update_layout(
        title="RSI modificado vs 1RM relativa estimada",
        height=560,
        margin=dict(l=10, r=10, t=45, b=10),
        legend_title="Perfil",
    )
    return fig


def fr_delta_text(value, ref, decimals=2, suffix=""):
    if pd.isna(value) or pd.isna(ref):
        return "Sin referencia"
    delta = value - ref
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.{decimals}f}{suffix}"

def force_profile_focus(profile_name):
    mapping = {
        "Avión": "Perfil muy completo: combina buena reactividad y buena fuerza relativa. La prioridad es mantener.",
        "Tanque": "Predomina la fuerza relativa. La pista de mejora está en ganar reactividad y velocidad de expresión.",
        "Elástico": "Predomina la reactividad. La pista de mejora está en ganar fuerza relativa sin perder frescura.",
        "Base por desarrollar": "Todavía hay margen claro tanto en reactividad como en fuerza relativa. Conviene un trabajo global."
    }
    return mapping.get(profile_name, "Perfil no disponible.")

def build_force_profile_message(row, rsi_ref, rel_ref):
    profile = row.get("perfil_fr")
    name = row.get("Jugador", "Jugador")
    rsi = row.get("RSI_mod")
    rel = row.get("est_1rm_rel")
    parts = [f"{name} se sitúa ahora mismo en el perfil **{profile}**."]
    parts.append(force_profile_focus(profile))

    if pd.notna(rsi) and pd.notna(rsi_ref):
        if rsi >= rsi_ref:
            parts.append(f"Su RSI mod ({rsi:.3f}) está por encima de la referencia del grupo ({rsi_ref:.3f}).")
        else:
            parts.append(f"Su RSI mod ({rsi:.3f}) está por debajo de la referencia del grupo ({rsi_ref:.3f}).")

    if pd.notna(rel) and pd.notna(rel_ref):
        if rel >= rel_ref:
            parts.append(f"Su 1RM relativa estimada ({rel:.2f} kg/kg) también está por encima de la referencia del grupo ({rel_ref:.2f} kg/kg).")
        else:
            parts.append(f"Su 1RM relativa estimada ({rel:.2f} kg/kg) está por debajo de la referencia del grupo ({rel_ref:.2f} kg/kg).")

    if profile == "Avión":
        parts.append("Mensaje práctico: mantener la base actual y afinar detalles sin meter fatiga innecesaria.")
    elif profile == "Tanque":
        parts.append("Mensaje práctico: priorizar tareas de salto, RSI, stiffness y acciones explosivas de baja pérdida técnica.")
    elif profile == "Elástico":
        parts.append("Mensaje práctico: introducir trabajo de fuerza útil para elevar la base sin apagar su componente reactivo.")
    elif profile == "Base por desarrollar":
        parts.append("Mensaje práctico: progresión equilibrada de fuerza general, técnica de sentadilla y tareas reactivas básicas.")
    return " ".join(parts)


def latest_previous_player_row(metrics_df, player, selected_date):
    if metrics_df.empty:
        return None
    dfp = metrics_df[metrics_df["Jugador"] == player].copy()
    dfp = dfp[dfp["Fecha"].dt.normalize() < pd.to_datetime(selected_date).normalize()]
    if dfp.empty:
        return None
    return dfp.sort_values("Fecha").iloc[-1]

def player_ma3_context(metrics_df, player, selected_date):
    if metrics_df.empty:
        return {}
    dfp = metrics_df[metrics_df["Jugador"] == player].copy()
    dfp = dfp[dfp["Fecha"].dt.normalize() <= pd.to_datetime(selected_date).normalize()]
    if dfp.empty:
        return {}
    dfp = dfp.sort_values("Fecha").tail(3)
    out = {}
    for col in ["RSI_mod", "VMP", "CMJ"]:
        vals = pd.to_numeric(dfp[col], errors="coerce").dropna()
        out[f"{col}_ma3"] = vals.mean() if not vals.empty else np.nan
    return out

def force_profile_priority(profile_name):
    mapping = {
        "Avión": "Mantener y afinar",
        "Tanque": "Potenciar reactividad",
        "Elástico": "Potenciar fuerza relativa",
        "Base por desarrollar": "Desarrollo global",
    }
    return mapping.get(profile_name, "Sin prioridad definida")

def force_profile_strengths(profile_name):
    mapping = {
        "Avión": ("Buena reactividad", "Buena fuerza relativa"),
        "Tanque": ("Base de fuerza sólida", "Potencial de transferencia alto"),
        "Elástico": ("Buen componente reactivo", "Expresión neuromuscular interesante"),
        "Base por desarrollar": ("Margen de mejora amplio", "Perfil muy moldeable"),
    }
    return mapping.get(profile_name, ("—", "—"))

def force_profile_score(rsi, rel, rsi_ref, rel_ref):
    if pd.isna(rsi) or pd.isna(rel) or pd.isna(rsi_ref) or pd.isna(rel_ref) or rsi_ref <= 0 or rel_ref <= 0:
        return np.nan
    score = 50 * (rsi / rsi_ref) + 50 * (rel / rel_ref)
    return float(np.clip(score, 0, 100))

def score_label(score):
    if pd.isna(score):
        return "Sin score"
    if score >= 85:
        return "Perfil muy completo"
    if score >= 70:
        return "Buen perfil"
    if score >= 55:
        return "Perfil con margen"
    return "Perfil por desarrollar"

def compact_delta(curr, prev, decimals=3, suffix=""):
    if pd.isna(curr) or pd.isna(prev):
        return "Sin referencia"
    delta = curr - prev
    pct = (delta / prev * 100) if prev != 0 else np.nan
    arrow = "↑" if delta > 0 else ("↓" if delta < 0 else "→")
    if pd.isna(pct):
        return f"{arrow} {delta:.{decimals}f}{suffix}"
    return f"{arrow} {delta:.{decimals}f}{suffix} ({pct:+.1f}%)"


def render_force_profile_card(row, rsi_ref, rel_ref, metrics_df=None, selected_date=None):
    profile = row.get("perfil_fr", "Perfil no disponible")
    color = FORCE_PROFILE_COLORS.get(profile, "#334155")
    rsi = row.get("RSI_mod")
    rel = row.get("est_1rm_rel")
    est = row.get("est_1rm")
    vmp = row.get("VMP")
    peso = row.get("Peso_corporal")
    carga = row.get("Carga_sentadilla")
    player = row.get("Jugador", "Jugador")

    prev_row = latest_previous_player_row(metrics_df, player, selected_date) if metrics_df is not None and selected_date is not None else None
    ctx_ma3 = player_ma3_context(metrics_df, player, selected_date) if metrics_df is not None and selected_date is not None else {}
    prev_rsi = prev_row["RSI_mod"] if prev_row is not None and "RSI_mod" in prev_row else np.nan
    prev_vmp = prev_row["VMP"] if prev_row is not None and "VMP" in prev_row else np.nan
    score = force_profile_score(rsi, rel, rsi_ref, rel_ref)
    strength_1, strength_2 = force_profile_strengths(profile)
    priority = force_profile_priority(profile)

    def fnum(x, d=2):
        return "—" if pd.isna(x) else f"{x:.{d}f}"

    card = f"""
    <div class="player-card">
        <div style="font-size:0.9rem; opacity:0.88;">Tarjeta individual</div>
        <h3>{player}</h3>
        <div class="sub">Lectura rápida del perfil fuerza-reactividad en la fecha seleccionada.</div>
        <div class="player-badge" style="background:{color};">{profile}</div>
        <div class="mini-grid">
            <div class="mini-stat"><div class="lab">RSI mod</div><div class="val">{fnum(rsi,3)}</div><div class="lab">vs última: {compact_delta(rsi, prev_rsi, 3)}</div></div>
            <div class="mini-stat"><div class="lab">1RM relativa</div><div class="val">{fnum(rel,2)} kg/kg</div><div class="lab">vs equipo: {fr_delta_text(rel, rel_ref, 2)}</div></div>
            <div class="mini-stat"><div class="lab">1RM estimada</div><div class="val">{fnum(est,1)} kg</div><div class="lab">estimación</div></div>
            <div class="mini-stat"><div class="lab">VMP</div><div class="val">{fnum(vmp,3)} m/s</div><div class="lab">vs última: {compact_delta(vmp, prev_vmp, 3, " m/s")}</div></div>
        </div>
    </div>
    """
    st.markdown(card, unsafe_allow_html=True)

    t1, t2 = st.columns(2)
    with t1:
        st.markdown(f'<span class="tag-soft">Fortaleza 1: {strength_1}</span>', unsafe_allow_html=True)
        st.markdown(f'<span class="tag-soft">Fortaleza 2: {strength_2}</span>', unsafe_allow_html=True)
        st.markdown(f'<span class="tag-soft">Prioridad: {priority}</span>', unsafe_allow_html=True)
    with t2:
        tags = []
        if pd.notna(peso): tags.append(f'<span class="tag-soft">Peso corporal: {peso:.1f} kg</span>')
        if pd.notna(carga): tags.append(f'<span class="tag-soft">Carga sentadilla: {carga:.1f} kg</span>')
        if pd.notna(ctx_ma3.get("RSI_mod_ma3", np.nan)): tags.append(f'<span class="tag-soft">RSI MA3: {ctx_ma3["RSI_mod_ma3"]:.3f}</span>')
        if pd.notna(score): tags.append(f'<span class="tag-soft">Score F-R: {score:.0f}/100 · {score_label(score)}</span>')
        for tag in tags:
            st.markdown(tag, unsafe_allow_html=True)

    st.markdown(f'<div class="player-msg">{build_force_profile_message(row, rsi_ref, rel_ref)}</div>', unsafe_allow_html=True)


def classify_balance_level(rsi, rel, rsi_ref, rel_ref):
    if pd.isna(rsi) or pd.isna(rel) or pd.isna(rsi_ref) or pd.isna(rel_ref) or rsi_ref <= 0 or rel_ref <= 0:
        return "Sin clasificar"
    nr = rsi / rsi_ref
    nf = rel / rel_ref
    diff = abs(nr - nf)
    mean_level = (nr + nf) / 2

    if diff <= 0.10:
        if mean_level >= 1.05:
            return "Equilibrado alto"
        elif mean_level >= 0.90:
            return "Equilibrado medio"
        else:
            return "Equilibrado bajo"
    else:
        if nr > nf:
            return "Desequilibrado reactivo"
        else:
            return "Desequilibrado fuerza"

def action_priority_label(profile_name, balance_label):
    if balance_label == "Equilibrado alto":
        return "Mantener"
    if balance_label == "Equilibrado medio":
        return "Ajustar"
    if balance_label == "Equilibrado bajo":
        return "Desarrollo global"
    if profile_name == "Tanque":
        return "Potenciar reactividad"
    if profile_name == "Elástico":
        return "Potenciar fuerza"
    if profile_name == "Base por desarrollar":
        return "Desarrollo global"
    return "Mantener"

def trend_arrow(curr, prev):
    if pd.isna(curr) or pd.isna(prev):
        return "—"
    if curr > prev:
        return "↑"
    if curr < prev:
        return "↓"
    return "→"

def build_team_force_summary(valid_df, metrics_df, selected_date, rsi_ref, rel_ref):
    rows = []
    for _, row in valid_df.iterrows():
        prev = latest_previous_player_row(metrics_df, row["Jugador"], selected_date)
        prev_rsi = prev["RSI_mod"] if prev is not None and "RSI_mod" in prev else np.nan
        prev_vmp = prev["VMP"] if prev is not None and "VMP" in prev else np.nan
        prev_est_1rm = np.nan
        if prev is not None:
            prev_est_1rm = estimate_1rm_from_load_vmp(row.get("Carga_sentadilla"), prev.get("VMP"))
        prev_rel = prev_est_1rm / row["Peso_corporal"] if pd.notna(prev_est_1rm) and pd.notna(row.get("Peso_corporal")) and row.get("Peso_corporal") > 0 else np.nan
        score = force_profile_score(row.get("RSI_mod"), row.get("est_1rm_rel"), rsi_ref, rel_ref)
        balance_label = classify_balance_level(row.get("RSI_mod"), row.get("est_1rm_rel"), rsi_ref, rel_ref)
        rows.append({
            "Jugador": row["Jugador"],
            "Perfil": row["perfil_fr"],
            "Equilibrio": balance_label,
            "Score F-R": round(score, 1) if pd.notna(score) else np.nan,
            "RSI mod": row["RSI_mod"],
            "1RM relativa (kg/kg)": row["est_1rm_rel"],
            "Cambio RSI": trend_arrow(row["RSI_mod"], prev_rsi),
            "Cambio 1RM rel": trend_arrow(row["est_1rm_rel"], prev_rel),
            "Prioridad": action_priority_label(row["perfil_fr"], balance_label),
        })
    return pd.DataFrame(rows)

def plot_force_reactivity_filtered(df, rsi_ref, rel_ref, selected_profiles=None, show_names=True):
    if selected_profiles:
        df = df[df["perfil_fr"].isin(selected_profiles)].copy()
    fig = go.Figure()
    plot_df = df.dropna(subset=["RSI_mod", "est_1rm_rel"]).copy()
    if plot_df.empty:
        fig.update_layout(height=560, title="RSI modificado vs 1RM relativa estimada")
        return fig

    for profile_name in ["Avión", "Tanque", "Elástico", "Base por desarrollar"]:
        sub = plot_df[plot_df["perfil_fr"] == profile_name].copy()
        if sub.empty:
            continue
        fig.add_trace(go.Scatter(
            x=sub["RSI_mod"],
            y=sub["est_1rm_rel"],
            mode="markers+text" if show_names else "markers",
            name=profile_name,
            text=sub["Jugador"] if show_names else None,
            textposition="top center",
            marker=dict(size=13, color=FORCE_PROFILE_COLORS[profile_name], line=dict(color="white", width=1.5)),
            customdata=np.stack([
                sub["VMP"].astype(float),
                sub["Carga_sentadilla"].fillna(np.nan).astype(float),
                sub["Peso_corporal"].fillna(np.nan).astype(float),
                sub["est_1rm"].fillna(np.nan).astype(float),
            ], axis=1),
            hovertemplate="<b>%{text}</b><br>RSI mod: %{x:.3f}<br>1RM relativa: %{y:.2f} kg/kg<br>VMP: %{customdata[0]:.3f} m/s<br>Carga usada: %{customdata[1]:.1f} kg<br>Peso corporal: %{customdata[2]:.1f} kg<br>1RM estimada: %{customdata[3]:.1f} kg<extra></extra>",
        ))

    if pd.notna(rsi_ref):
        fig.add_vline(x=float(rsi_ref), line_width=2, line_color="#475467")
    if pd.notna(rel_ref):
        fig.add_hline(y=float(rel_ref), line_width=2, line_color="#475467")

    x_min = max(0.10, float(plot_df["RSI_mod"].min()) - 0.05)
    x_max = float(plot_df["RSI_mod"].max()) + 0.05
    y_min = max(0.4, float(plot_df["est_1rm_rel"].min()) - 0.15)
    y_max = float(plot_df["est_1rm_rel"].max()) + 0.15
    fig.update_xaxes(range=[x_min, x_max], title="RSI modificado")
    fig.update_yaxes(range=[y_min, y_max], title="1RM relativa estimada (kg/kg)")

    if pd.notna(rsi_ref) and pd.notna(rel_ref):
        fig.add_annotation(x=x_max, y=y_max, text="AVIÓN", showarrow=False, xanchor="right", yanchor="top", font=dict(size=13, color=FORCE_PROFILE_COLORS["Avión"]))
        fig.add_annotation(x=x_min, y=y_max, text="TANQUE", showarrow=False, xanchor="left", yanchor="top", font=dict(size=13, color=FORCE_PROFILE_COLORS["Tanque"]))
        fig.add_annotation(x=x_max, y=y_min, text="ELÁSTICO", showarrow=False, xanchor="right", yanchor="bottom", font=dict(size=13, color=FORCE_PROFILE_COLORS["Elástico"]))
        fig.add_annotation(x=x_min, y=y_min, text="BASE POR DESARROLLAR", showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=12, color=FORCE_PROFILE_COLORS["Base por desarrollar"]))
    fig.update_layout(title="RSI modificado vs 1RM relativa estimada", height=560, margin=dict(l=10, r=10, t=45, b=10), legend_title="Perfil")
    return fig



def render_team_summary_tiles(team_summary):
    if team_summary.empty:
        return
    top_score = team_summary.sort_values("Score F-R", ascending=False).iloc[0]
    top_balance = team_summary[team_summary["Equilibrio"].isin(["Equilibrado alto","Equilibrado medio"])]
    top_balance_name = top_balance.iloc[0]["Jugador"] if not top_balance.empty else "—"
    top_priority = team_summary["Prioridad"].value_counts().idxmax() if not team_summary["Prioridad"].empty else "—"
    mean_score = team_summary["Score F-R"].dropna().mean() if "Score F-R" in team_summary.columns else np.nan
    html = f"""
    <div class="summary-strip">
        <div class="summary-tile">
            <div class="icon">🏆</div>
            <div class="top">Mejor score global</div>
            <div class="big">{top_score['Jugador']}</div>
            <div class="sub">{top_score['Score F-R']:.0f}/100 · {top_score['Perfil']}</div>
        </div>
        <div class="summary-tile">
            <div class="icon">📈</div>
            <div class="top">Media del equipo</div>
            <div class="big">{mean_score:.0f}/100</div>
            <div class="sub">score fuerza-reactividad del grupo</div>
        </div>
        <div class="summary-tile">
            <div class="icon">⚖️</div>
            <div class="top">Equilibrio destacado</div>
            <div class="big">{top_balance_name}</div>
            <div class="sub">perfil más consistente del día</div>
        </div>
        <div class="summary-tile">
            <div class="icon">🎯</div>
            <div class="top">Prioridad dominante</div>
            <div class="big">{top_priority}</div>
            <div class="sub">tendencia principal del grupo</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def plot_team_priority_bar(team_summary):
    counts = team_summary["Prioridad"].value_counts().reset_index()
    counts.columns = ["Prioridad","Jugadores"]
    fig = px.bar(
        counts,
        x="Prioridad",
        y="Jugadores",
        text="Jugadores",
        title="Prioridades de trabajo del grupo"
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(height=320, margin=dict(l=10,r=10,t=45,b=10), xaxis_title="", yaxis_title="Jugadores")
    return fig

def plot_balance_donut(team_summary):
    counts = team_summary["Equilibrio"].value_counts().reset_index()
    counts.columns = ["Equilibrio","Jugadores"]
    fig = px.pie(
        counts,
        names="Equilibrio",
        values="Jugadores",
        hole=0.55,
        title="Distribución del equilibrio del equipo"
    )
    fig.update_layout(height=320, margin=dict(l=10,r=10,t=45,b=10), legend_title="")
    return fig

def style_team_summary(df):
    def color_priority(val):
        colors = {
            "Mantener":"background-color: rgba(22,163,74,0.16); color:#166534; font-weight:700;",
            "Ajustar":"background-color: rgba(59,130,246,0.14); color:#1D4ED8; font-weight:700;",
            "Potenciar reactividad":"background-color: rgba(124,58,237,0.14); color:#6D28D9; font-weight:700;",
            "Potenciar fuerza":"background-color: rgba(234,88,12,0.14); color:#C2410C; font-weight:700;",
            "Desarrollo global":"background-color: rgba(220,38,38,0.14); color:#B91C1C; font-weight:700;",
        }
        return colors.get(val, "")
    def color_profile(val):
        colors = {
            "Avión":"background-color: rgba(37,99,235,0.14); color:#1D4ED8; font-weight:700;",
            "Tanque":"background-color: rgba(124,58,237,0.14); color:#6D28D9; font-weight:700;",
            "Elástico":"background-color: rgba(5,150,105,0.14); color:#047857; font-weight:700;",
            "Base por desarrollar":"background-color: rgba(220,38,38,0.14); color:#B91C1C; font-weight:700;",
        }
        return colors.get(val, "")
    def color_balance(val):
        colors = {
            "Equilibrado alto":"background-color: rgba(22,163,74,0.14); color:#166534; font-weight:700;",
            "Equilibrado medio":"background-color: rgba(59,130,246,0.14); color:#1D4ED8; font-weight:700;",
            "Equilibrado bajo":"background-color: rgba(245,158,11,0.16); color:#B45309; font-weight:700;",
            "Desequilibrado reactivo":"background-color: rgba(124,58,237,0.14); color:#6D28D9; font-weight:700;",
            "Desequilibrado fuerza":"background-color: rgba(234,88,12,0.14); color:#C2410C; font-weight:700;",
        }
        return colors.get(val, "")
    styler = df.style.format({
        "Score F-R":"{:.1f}",
        "RSI mod":"{:.3f}",
        "1RM relativa (kg/kg)":"{:.2f}",
    })
    styler = styler.map(color_profile, subset=["Perfil"])
    styler = styler.map(color_balance, subset=["Equilibrio"])
    styler = styler.map(color_priority, subset=["Prioridad"])
    return styler

def page_force_reactivity(metrics_df):
    if metrics_df.empty:
        st.info("No hay datos disponibles.")
        return

    st.markdown('<div class="hero"><div style="font-size:0.92rem; opacity:0.9;">Perfil fuerza-reactividad</div><div style="font-size:2.05rem; font-weight:900; margin-top:0.15rem;">RSI mod vs 1RM relativa estimada</div><div style="font-size:1rem; opacity:0.92; margin-top:0.4rem;">Comparación de la reactividad y la fuerza relativa del equipo con perfiles por cuadrantes.</div></div>', unsafe_allow_html=True)

    metrics_df = metrics_df.copy()
    if "Microciclo" in metrics_df.columns:
        metrics_df["Microciclo"] = (
            metrics_df["Microciclo"]
            .fillna("MD-1")
            .astype(str)
            .str.strip()
            .replace({"NA": "MD-1", "N/A": "MD-1", "None": "MD-1", "NONE": "MD-1", "": "MD-1"})
        )

    sessions = (
        metrics_df[["Fecha", "Microciclo"]]
        .dropna(subset=["Fecha"])
        .drop_duplicates()
        .sort_values(["Fecha", "Microciclo"])
        .reset_index(drop=True)
    )
    if sessions.empty:
        st.info("No hay fechas disponibles.")
        return
    sessions["session_label"] = sessions.apply(
        lambda r: format_session_label(r["Fecha"], r.get("Microciclo", np.nan)),
        axis=1
    )
    selected_label = st.selectbox(
        "Fecha de análisis del perfil",
        sessions["session_label"].tolist(),
        index=len(sessions) - 1,
        key="fr_date"
    )
    session_row = sessions[sessions["session_label"] == selected_label].iloc[-1]
    selected_date = pd.to_datetime(session_row["Fecha"])
    selected_micro = session_row.get("Microciclo", np.nan)

    fr_df, profiles_df, profiles_err, rsi_ref, rel_ref = build_force_reactivity_df(metrics_df, selected_date)
    if "Microciclo" in fr_df.columns:
        fr_df["Microciclo"] = (
            fr_df["Microciclo"]
            .fillna("MD-1")
            .astype(str)
            .str.strip()
            .replace({"NA": "MD-1", "N/A": "MD-1", "None": "MD-1", "NONE": "MD-1", "": "MD-1"})
        )
        fr_df = fr_df[fr_df["Microciclo"] == selected_micro].copy()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi("Jugadores del día", fr_df["Jugador"].nunique(), format_session_label(selected_date, selected_micro))
    valid = fr_df.dropna(subset=["RSI_mod", "est_1rm_rel"]).copy()
    with c2:
        kpi("Con perfil calculado", len(valid), "peso + carga completos")
    with c3:
        kpi("RSI referencia", f"{rsi_ref:.3f}" if pd.notna(rsi_ref) else "—", "mediana equipo")
    with c4:
        kpi("1RM relativa ref.", f"{rel_ref:.2f}" if pd.notna(rel_ref) else "—", "kg/kg mediana")

    if profiles_err:
        st.warning("La tabla de perfiles de jugador no está disponible todavía. Crea la tabla en Supabase con el SQL del desplegable inferior para poder guardar pesos y cargas.")
    with st.expander("SQL para crear la tabla de pesos y cargas en Supabase"):
        st.code(PLAYER_PROFILES_SQL, language="sql")

    missing_body = fr_df[fr_df["Peso_corporal"].isna()]["Jugador"].dropna().tolist() if "Peso_corporal" in fr_df.columns else []
    missing_load = fr_df[fr_df["Carga_sentadilla"].isna()]["Jugador"].dropna().tolist() if "Carga_sentadilla" in fr_df.columns else []
    if missing_body or missing_load:
        msg = []
        if missing_body:
            msg.append("sin peso corporal: " + ", ".join(missing_body))
        if missing_load:
            msg.append("sin carga de sentadilla: " + ", ".join(missing_load))
        st.info("Para que el perfil se calcule completo, faltan datos en: " + " · ".join(msg))

    left, right = st.columns([1.55, 1], gap="large")
    with left:
        st.markdown('<div class="premium-heading"><span class="dot"></span><span>Scatter colectivo</span></div>', unsafe_allow_html=True)
        filter_col1, filter_col2 = st.columns([1.5, 1])
        with filter_col1:
            selected_profiles = st.multiselect(
                "Filtrar por perfil",
                ["Avión", "Tanque", "Elástico", "Base por desarrollar"],
                default=["Avión", "Tanque", "Elástico", "Base por desarrollar"],
                key="fr_profiles_filter"
            )
        with filter_col2:
            show_names = st.toggle("Mostrar nombres", value=True, key="fr_show_names")

        st.markdown('<div class="premium-panel">', unsafe_allow_html=True)
        st.plotly_chart(
            plot_force_reactivity_filtered(fr_df, rsi_ref, rel_ref, selected_profiles=selected_profiles, show_names=show_names),
            use_container_width=True
        )
        st.markdown('</div>', unsafe_allow_html=True)

        if not valid.empty:
            valid["score_fr"] = valid.apply(lambda r: force_profile_score(r.get("RSI_mod"), r.get("est_1rm_rel"), rsi_ref, rel_ref), axis=1)
            team_summary = build_team_force_summary(valid, metrics_df, selected_date, rsi_ref, rel_ref)

            st.markdown('<div class="premium-heading"><span class="dot"></span><span>Panel colectivo del equipo</span></div>', unsafe_allow_html=True)
            sort_by = st.selectbox(
                "Ordenar tabla por",
                ["Score F-R", "Jugador", "Perfil", "Equilibrio", "Prioridad"],
                index=0,
                key="fr_sort_team"
            )
            ascending = sort_by in ["Jugador", "Perfil", "Equilibrio", "Prioridad"]
            render_team_summary_tiles(team_summary)

            cvis1, cvis2 = st.columns([1,1], gap="large")
            with cvis1:
                st.markdown('<div class="premium-panel">', unsafe_allow_html=True)
                st.plotly_chart(plot_balance_donut(team_summary), use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with cvis2:
                st.markdown('<div class="premium-panel">', unsafe_allow_html=True)
                st.plotly_chart(plot_team_priority_bar(team_summary), use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="premium-heading"><span class="dot"></span><span>Tabla-resumen visual</span></div>', unsafe_allow_html=True)
            st.markdown('<div class="premium-panel">', unsafe_allow_html=True)
            st.dataframe(
                style_team_summary(team_summary.sort_values(sort_by, ascending=ascending)),
                use_container_width=True,
                hide_index=True
            )
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="premium-heading"><span class="dot"></span><span>Lectura rápida del grupo</span></div>', unsafe_allow_html=True)
            balance_counts = team_summary["Equilibrio"].value_counts()
            priority_counts = team_summary["Prioridad"].value_counts()
            chips = []
            for label in ["Equilibrado alto", "Equilibrado medio", "Equilibrado bajo", "Desequilibrado reactivo", "Desequilibrado fuerza"]:
                n = int(balance_counts.get(label, 0))
                if n > 0:
                    color = "#166534" if "alto" in label else "#1D4ED8" if "medio" in label else "#B45309" if "bajo" in label else "#6D28D9" if "reactivo" in label else "#C2410C"
                    chips.append(f'<span class="quick-chip" style="background:{color};">{label}: {n}</span>')
            for label in ["Mantener", "Ajustar", "Potenciar reactividad", "Potenciar fuerza", "Desarrollo global"]:
                n = int(priority_counts.get(label, 0))
                if n > 0:
                    color = "#166534" if label=="Mantener" else "#1D4ED8" if label=="Ajustar" else "#6D28D9" if label=="Potenciar reactividad" else "#C2410C" if label=="Potenciar fuerza" else "#B91C1C"
                    chips.append(f'<span class="quick-chip" style="background:{color};">{label}: {n}</span>')
            st.markdown(f'<div class="premium-panel">{"".join(chips)}</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="premium-heading"><span class="dot"></span><span>Vista jugador-friendly</span></div>', unsafe_allow_html=True)
        if valid.empty:
            st.info("No hay suficientes datos para generar tarjetas individuales.")
        else:
            valid["score_fr"] = valid.apply(lambda r: force_profile_score(r.get("RSI_mod"), r.get("est_1rm_rel"), rsi_ref, rel_ref), axis=1)
            players = valid["Jugador"].dropna().astype(str).sort_values().unique().tolist()
            selected_player = st.selectbox("Selecciona un jugador", players, index=0, key="fr_player")
            row = valid[valid["Jugador"] == selected_player].iloc[0]
            render_force_profile_card(row, rsi_ref, rel_ref, metrics_df=metrics_df, selected_date=selected_date)

            st.markdown('<div class="premium-heading"><span class="dot"></span><span>Recomendación automática</span></div>', unsafe_allow_html=True)
            balance_label = classify_balance_level(row.get("RSI_mod"), row.get("est_1rm_rel"), rsi_ref, rel_ref)
            st.markdown(f'<div class="soft-note">Prioridad principal para <b>{selected_player}</b>: <b>{action_priority_label(row["perfil_fr"], balance_label)}</b>.</div>', unsafe_allow_html=True)

            st.markdown('<div class="premium-heading"><span class="dot"></span><span>Rankings rápidos</span></div>', unsafe_allow_html=True)
            rr1, rr2 = st.columns(2)
            with rr1:
                top_global = valid.sort_values("score_fr", ascending=False)[["Jugador","score_fr"]].head(3).copy()
                st.markdown("**Top 3 score global**")
                for i, (_, rr) in enumerate(top_global.iterrows(), start=1):
                    st.markdown(f"{i}. **{rr['Jugador']}** · {rr['score_fr']:.0f}/100")
            with rr2:
                team_summary = build_team_force_summary(valid, metrics_df, selected_date, rsi_ref, rel_ref)
                top_bal = team_summary[team_summary["Equilibrio"].isin(["Equilibrado alto","Equilibrado medio"])].copy()
                top_bal = top_bal.sort_values(["Equilibrio","Score F-R"], ascending=[True, False]).head(3)
                st.markdown("**Perfiles equilibrados**")
                if top_bal.empty:
                    st.markdown("Sin jugadores equilibrados con datos suficientes.")
                else:
                    for i, (_, rr) in enumerate(top_bal.iterrows(), start=1):
                        st.markdown(f"{i}. **{rr['Jugador']}** · {rr['Equilibrio']}")

            st.markdown('<div class="premium-heading"><span class="dot"></span><span>Cómo leer el perfil</span></div>', unsafe_allow_html=True)
            st.markdown(
                "- **Avión**: alto RSI mod y alta fuerza relativa.\n"
                "- **Tanque**: buena fuerza relativa, pero menor componente reactivo.\n"
                "- **Elástico**: buena reactividad, pero menor base de fuerza relativa.\n"
                "- **Base por desarrollar**: margen claro en ambas dimensiones."
            )

# =========================================================
# PARSER
# =========================================================
def safe_num(x):
    if pd.isna(x):
        return np.nan
    s = str(x).strip().replace("%", "").replace(",", ".")
    if s == "":
        return np.nan
    try:
        return float(s)
    except Exception:
        return np.nan

def std_name(x):
    if pd.isna(x):
        return np.nan
    return " ".join(str(x).strip().split()).title()

def try_parse_date(val):
    if pd.isna(val):
        return None
    s = str(val).strip()
    try:
        d = pd.to_datetime(s, dayfirst=True, errors="raise")
        if 2000 <= d.year <= 2100:
            return d
    except Exception:
        pass
    m = re.search(r"(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?", s)
    if m:
        day = int(m.group(1))
        month = int(m.group(2))
        year = m.group(3)
        if year is None:
            year = pd.Timestamp.now().year
        else:
            year = int(year)
            if year < 100:
                year += 2000
        try:
            return pd.Timestamp(year=year, month=month, day=day)
        except Exception:
            return None
    return None

def first_valid_numeric(values):
    vals = [safe_num(v) for v in values]
    vals = [v for v in vals if not pd.isna(v)]
    return vals[0] if vals else np.nan

def detect_format(df_raw):
    cols = [str(c).lower().strip() for c in df_raw.columns]
    joined_cols = " ".join(cols)
    if any(k in joined_cols for k in ["jugador","player"]) and any(k in joined_cols for k in ["cmj","rsi","vmp"]):
        return "tidy"
    flat = " ".join(df_raw.astype(str).fillna("").values.flatten().tolist()).lower()
    if "cmj" in flat or "rsi" in flat or "vmp" in flat:
        return "block"
    if df_raw.shape[1] <= 6:
        return "block"
    return "unknown"

def read_uploaded(uploaded_file):
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        uploaded_file.seek(0)
        return pd.read_csv(uploaded_file)
    if name.endswith(".xlsx") or name.endswith(".xls"):
        uploaded_file.seek(0)
        return pd.read_excel(uploaded_file, header=None)
    raise ValueError("Formato no soportado. Usa .csv, .xlsx o .xls")

def parse_tidy(df_raw, forced_date=None):
    df = df_raw.copy()
    tmp_cols = [str(c).strip().lower() for c in df.columns]
    first_row = [str(v).strip().lower() if pd.notna(v) else "" for v in df.iloc[0].tolist()] if len(df) else []
    if not any(k in " ".join(tmp_cols) for k in ["jugador","player","cmj","rsi","vmp"]) and any(k in " ".join(first_row) for k in ["jugador","player","cmj","rsi","vmp","fecha","date"]):
        df.columns = [str(v).strip() for v in df.iloc[0].tolist()]
        df = df.iloc[1:].reset_index(drop=True)
    else:
        df.columns = [str(c).strip() for c in df.columns]

    rename = {}
    for c in df.columns:
        low = str(c).lower().strip()
        if low in ["fecha","date"]:
            rename[c] = "Fecha"
        elif low in ["jugador","player","nombre"]:
            rename[c] = "Jugador"
        elif "pos" in low:
            rename[c] = "Posicion"
        elif "min" in low:
            rename[c] = "Minutos"
        elif "cmj" in low and "post" in low:
            rename[c] = "CMJ_post"
        elif ("rsi" in low or "rsi mod" in low or "rsi_mod" in low) and "post" in low:
            rename[c] = "RSI_mod_post"
        elif "cmj" in low:
            rename[c] = "CMJ"
        elif "rsi" in low:
            rename[c] = "RSI_mod"
        elif "vmp" in low:
            rename[c] = "VMP"
        elif "srpe" in low or "s-rpe" in low or low == "rpe":
            rename[c] = "sRPE"
        elif "obs" in low:
            rename[c] = "Observaciones"
    df = df.rename(columns=rename)

    needed = ["Jugador","CMJ","RSI_mod"]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas: {missing}")

    if "Fecha" not in df.columns:
        if forced_date is None:
            raise ValueError("Falta la columna 'Fecha'. Selecciona una fecha antes de subir el archivo.")
        df["Fecha"] = pd.to_datetime(forced_date)

    for optional in ["Posicion","Minutos","Observaciones","sRPE","VMP","CMJ_post","RSI_mod_post"]:
        if optional not in df.columns:
            df[optional] = np.nan

    df = df[["Fecha","Jugador","Posicion","Minutos","CMJ","RSI_mod","CMJ_post","RSI_mod_post","VMP","sRPE","Observaciones"]].copy()

    if forced_date is not None:
        df["Fecha"] = pd.to_datetime(forced_date)
    else:
        df["Fecha"] = pd.to_datetime(df["Fecha"], dayfirst=True, errors="coerce")

    df["Jugador"] = df["Jugador"].apply(std_name)
    for c in ["Minutos", *ALL_METRICS, "CMJ_post", "RSI_mod_post"]:
        df[c] = df[c].apply(safe_num)
    return df.dropna(subset=["Fecha","Jugador"]).drop_duplicates(subset=["Fecha","Jugador"], keep="last")

def parse_block(df_raw):
    df = df_raw.copy()
    df.columns = range(df.shape[1])
    df = df.replace(r"^\s*$", np.nan, regex=True)

    # =====================================================
    # FORMATO BLOQUE PRE/POST
    # NOMBRE | VARIABLES | PRE | POST
    # =====================================================
    header = [str(v).strip().lower() if pd.notna(v) else "" for v in df.iloc[0].tolist()] if len(df) else []
    if header and any("nombre" in x for x in header) and any("variable" in x for x in header) and any(x == "pre" for x in header) and any(x == "post" for x in header):
        col_name = next((i for i, x in enumerate(header) if "nombre" in x), 0)
        col_var = next((i for i, x in enumerate(header) if "variable" in x), 1)
        col_pre = next((i for i, x in enumerate(header) if x == "pre"), 2)
        col_post = next((i for i, x in enumerate(header) if x == "post"), 3)

        records = []
        current_player = None
        bucket = {
            "CMJ": np.nan,
            "RSI_mod": np.nan,
            "CMJ_post": np.nan,
            "RSI_mod_post": np.nan,
            "VMP": np.nan,
            "sRPE": np.nan,
        }

        def flush_player(player_name, data_bucket):
            if player_name is None:
                return
            if all(pd.isna(data_bucket[k]) for k in ["CMJ", "RSI_mod", "CMJ_post", "RSI_mod_post", "VMP", "sRPE"]):
                return
            records.append({
                "Fecha": pd.NaT,
                "Jugador": std_name(player_name),
                "Posicion": np.nan,
                "Minutos": np.nan,
                "CMJ": data_bucket["CMJ"],
                "RSI_mod": data_bucket["RSI_mod"],
                "CMJ_post": data_bucket["CMJ_post"],
                "RSI_mod_post": data_bucket["RSI_mod_post"],
                "VMP": data_bucket["VMP"],
                "sRPE": data_bucket["sRPE"],
                "Observaciones": np.nan,
            })

        for i in range(1, len(df)):
            player_cell = df.iat[i, col_name] if col_name < df.shape[1] else np.nan
            var_cell = df.iat[i, col_var] if col_var < df.shape[1] else np.nan
            pre_cell = df.iat[i, col_pre] if col_pre < df.shape[1] else np.nan
            post_cell = df.iat[i, col_post] if col_post < df.shape[1] else np.nan

            if pd.notna(player_cell) and str(player_cell).strip() != "":
                flush_player(current_player, bucket)
                current_player = str(player_cell).strip()
                bucket = {
                    "CMJ": np.nan,
                    "RSI_mod": np.nan,
                    "CMJ_post": np.nan,
                    "RSI_mod_post": np.nan,
                    "VMP": np.nan,
                    "sRPE": np.nan,
                }

            var_txt = str(var_cell).strip().lower() if pd.notna(var_cell) else ""
            pre_val = safe_num(pre_cell)
            post_val = safe_num(post_cell)

            if "cmj" in var_txt:
                bucket["CMJ"] = pre_val
                bucket["CMJ_post"] = post_val
            elif "rsi" in var_txt:
                bucket["RSI_mod"] = pre_val
                bucket["RSI_mod_post"] = post_val
            elif "vmp" in var_txt:
                bucket["VMP"] = pre_val
            elif "rpe" in var_txt:
                bucket["sRPE"] = pre_val

        flush_player(current_player, bucket)
        out = pd.DataFrame(records)
        if not out.empty:
            return out.drop_duplicates(subset=["Jugador"], keep="last")

    # =====================================================
    # FORMATOS BLOQUE HISTÓRICOS ANTIGUOS
    # =====================================================
    first_row = [str(v).strip().lower() if pd.notna(v) else "" for v in df.iloc[0].tolist()] if len(df) else []
    if first_row and "nombre" in first_row[0] and any("variable" in x for x in first_row):
        date_cols = []
        for c in range(2, df.shape[1]):
            d = try_parse_date(df.iat[0, c])
            if d is not None:
                date_cols.append((c, d))
        records = []
        i = 1
        while i + 3 < len(df):
            player = df.iat[i, 0]
            var1 = str(df.iat[i, 1]).strip().lower() if pd.notna(df.iat[i, 1]) else ""
            var2 = str(df.iat[i+1, 1]).strip().lower() if pd.notna(df.iat[i+1, 1]) else ""
            var3 = str(df.iat[i+2, 1]).strip().lower() if pd.notna(df.iat[i+2, 1]) else ""
            var4 = str(df.iat[i+3, 1]).strip().lower() if pd.notna(df.iat[i+3, 1]) else ""
            looks_like_group = pd.notna(player) and "cmj" in var1 and "rsi" in var2 and "vmp" in var3 and ("rpe" in var4 or "srpe" in var4 or "s-rpe" in var4)
            if looks_like_group:
                player_name = std_name(player)
                for c, d in date_cols:
                    cmj = safe_num(df.iat[i, c]) if c < df.shape[1] else np.nan
                    rsi = safe_num(df.iat[i+1, c]) if c < df.shape[1] else np.nan
                    vmp = safe_num(df.iat[i+2, c]) if c < df.shape[1] else np.nan
                    srpe = safe_num(df.iat[i+3, c]) if c < df.shape[1] else np.nan
                    if sum(pd.notna(x) for x in [cmj, rsi, vmp, srpe]) >= 2:
                        records.append({"Fecha": d, "Jugador": player_name, "Posicion": np.nan, "Minutos": np.nan, "CMJ": cmj, "RSI_mod": rsi, "CMJ_post": np.nan, "RSI_mod_post": np.nan, "VMP": vmp, "sRPE": srpe, "Observaciones": np.nan})
                i += 4
                continue
            i += 1
        out = pd.DataFrame(records)
        if not out.empty:
            return out.drop_duplicates(subset=["Fecha","Jugador"], keep="last")

    records = []
    current_date = None
    current_player = None
    i = 0
    while i < len(df):
        row = df.iloc[i].tolist()
        parsed_dates = [try_parse_date(v) for v in row if pd.notna(v)]
        parsed_dates = [d for d in parsed_dates if d is not None]
        if parsed_dates:
            current_date = parsed_dates[0]
        tokens = [str(v).strip() for v in row if pd.notna(v) and str(v).strip() != ""]
        if tokens:
            first = tokens[0]
            if first.lower() not in ["cmj","rsi mod","rsi_mod","vmp","srpe","s-rpe","rpe"]:
                if try_parse_date(first) is None and pd.isna(safe_num(first)):
                    current_player = std_name(first)

        if current_player is not None and current_date is not None and i + 3 < len(df):
            labels = []; nums = []
            for j in range(0,4):
                row_j = df.iloc[i+j].tolist()
                non_empty = [str(v).strip().lower() for v in row_j if pd.notna(v) and str(v).strip() != ""]
                label_j = ""
                for tok in non_empty:
                    if any(k in tok for k in ["cmj","rsi","vmp","rpe","srpe","s-rpe"]):
                        label_j = tok
                        break
                labels.append(label_j)
                nums.append(first_valid_numeric(row_j))
            if "cmj" in labels[0] and "rsi" in labels[1] and "vmp" in labels[2] and any(k in labels[3] for k in ["rpe","srpe","s-rpe"]) and sum(pd.notna(v) for v in nums) >= 3:
                records.append({"Fecha": current_date, "Jugador": current_player, "Posicion": np.nan, "Minutos": np.nan, "CMJ": nums[0], "RSI_mod": nums[1], "CMJ_post": np.nan, "RSI_mod_post": np.nan, "VMP": nums[2], "sRPE": nums[3], "Observaciones": np.nan})
                i += 4
                continue

        if current_player is not None and current_date is not None and i + 4 < len(df):
            labels = []; nums = []
            for j in range(1,5):
                row_j = df.iloc[i+j].tolist()
                non_empty = [str(v).strip().lower() for v in row_j if pd.notna(v) and str(v).strip() != ""]
                label_j = ""
                for tok in non_empty:
                    if any(k in tok for k in ["cmj","rsi","vmp","rpe","srpe","s-rpe"]):
                        label_j = tok
                        break
                labels.append(label_j)
                nums.append(first_valid_numeric(row_j))
            if "cmj" in labels[0] and "rsi" in labels[1] and "vmp" in labels[2] and any(k in labels[3] for k in ["rpe","srpe","s-rpe"]) and sum(pd.notna(v) for v in nums) >= 3:
                records.append({"Fecha": current_date, "Jugador": current_player, "Posicion": np.nan, "Minutos": np.nan, "CMJ": nums[0], "RSI_mod": nums[1], "CMJ_post": np.nan, "RSI_mod_post": np.nan, "VMP": nums[2], "sRPE": nums[3], "Observaciones": np.nan})
                i += 5
                continue
        i += 1

    out = pd.DataFrame(records)
    if out.empty:
        raise ValueError("No se pudo interpretar el formato bloque del archivo.")
    return out.drop_duplicates(subset=["Fecha","Jugador"], keep="last")

def parse_uploaded(uploaded_file, forced_date=None):
    df_raw = read_uploaded(uploaded_file)
    fmt = detect_format(df_raw)
    if fmt == "tidy":
        parsed = parse_tidy(df_raw, forced_date=forced_date)
    elif fmt == "block":
        parsed = parse_block(df_raw)
        if forced_date is not None:
            parsed["Fecha"] = pd.to_datetime(forced_date)
    else:
        raise ValueError("No se pudo detectar el formato del archivo.")
    if "CMJ_post" not in parsed.columns:
        parsed["CMJ_post"] = np.nan
    if "RSI_mod_post" not in parsed.columns:
        parsed["RSI_mod_post"] = np.nan
    if forced_date is not None:
        parsed["Fecha"] = pd.to_datetime(forced_date)
    return parsed

# =========================================================
# METRICS / DIAGNOSTIC
# =========================================================
def severity_from_pct(pct_change):
    if pd.isna(pct_change):
        return "Sin referencia", np.nan
    if pct_change >= -2.5:
        return "Buen estado", 0.0
    if pct_change > -5.0:
        return "Fatiga leve", 1.0
    if pct_change > -10.0:
        return "Fatiga moderada", 2.0
    return "Fatiga crítica", 3.0

def classify_risk_from_counts(n_leve, n_mod, n_crit):
    if n_crit >= 2:
        return "Fatiga crítica"
    if n_mod >= 2 and n_crit >= 1:
        return "Fatiga moderada-alta"
    if n_mod >= 2 or n_crit >= 1:
        return "Fatiga moderada"
    if n_leve >= 2 and n_mod >= 1:
        return "Fatiga leve-moderada"
    if n_leve >= 2 or n_mod >= 1:
        return "Fatiga leve"
    if n_leve == 1:
        return "Buen estado"
    return "Estado óptimo"

def slope_last_n(series, n=3):
    s = pd.Series(series).dropna()
    if len(s) < 2:
        return np.nan
    s = s.tail(n).reset_index(drop=True)
    x = np.arange(len(s))
    try:
        return np.polyfit(x, s, 1)[0]
    except Exception:
        return np.nan

def trend_label_from_slope(slope):
    if pd.isna(slope):
        return "Sin tendencia"
    if slope > 0.15:
        return "Empeorando"
    if slope < -0.15:
        return "Mejorando"
    return "Estable"

def zscore_prior_or_full(group_series):
    full_mean = group_series.mean()
    full_std = group_series.std(ddof=0)
    prior_mean = group_series.shift(1).expanding().mean()
    prior_std = group_series.shift(1).expanding().std(ddof=0)
    mean = prior_mean.fillna(full_mean)
    std = prior_std.fillna(full_std).replace(0, np.nan)
    return mean, std

def historical_percentile(player_df, value, metric):
    series = player_df[metric].dropna()
    if len(series) == 0 or pd.isna(value):
        return np.nan
    return round((series <= value).mean() * 100, 1)

def infer_fatigue_profile(row):
    vals = {m: row.get(f"{m}_pct_vs_baseline", np.nan) for m in OBJECTIVE_METRICS}
    clean = {k:v for k,v in vals.items() if pd.notna(v)}
    worst_metric, worst_value = (None, None)
    if clean:
        worst_metric = min(clean, key=clean.get)
        worst_value = clean[worst_metric]
    if worst_metric == "CMJ":
        main = "perfil de fatiga predominantemente explosivo"
    elif worst_metric == "RSI_mod":
        main = "perfil de fatiga predominantemente reactivo"
    elif worst_metric == "VMP":
        main = "perfil de fatiga predominantemente de fuerza/velocidad"
    else:
        main = "perfil sin una afectación dominante clara"
    moderate_or_worse = sum(int(row.get(f"{m}_severity_points", np.nan) >= 2) if pd.notna(row.get(f"{m}_severity_points", np.nan)) else 0 for m in OBJECTIVE_METRICS)
    if moderate_or_worse >= 2:
        pattern = "afectación global"
    elif moderate_or_worse == 1:
        pattern = "afectación específica"
    else:
        pattern = "alteración ligera"
    return main, pattern, worst_metric, worst_value

def flags_for_player(player_df, row):
    flags = []
    if row["objective_loss_score"] == player_df["objective_loss_score"].max():
        flags.append("Peor objective loss score del periodo")
    if row.get("trend_label") == "Empeorando":
        flags.append("Tendencia reciente negativa")
    if pd.notna(row.get("objective_z_score")) and row.get("objective_z_score") <= -1.5:
        flags.append("Valor anómalo para su patrón habitual")
    if row.get("risk_label") in ["Fatiga moderada","Fatiga moderada-alta","Fatiga crítica"]:
        flags.append("Requiere decisión individual")
    return flags



def compute_pre_post_fields(df):
    df = df.copy()
    for metric in ["CMJ", "RSI_mod"]:
        post_col = f"{metric}_post"
        if metric not in df.columns:
            df[metric] = np.nan
        if post_col not in df.columns:
            df[post_col] = np.nan

        df[f"{metric}_delta_abs"] = np.where(
            df[metric].notna() & df[post_col].notna(),
            df[post_col] - df[metric],
            np.nan,
        )
        df[f"{metric}_delta_pct"] = np.where(
            df[metric].notna() & (df[metric] != 0) & df[post_col].notna(),
            (df[post_col] - df[metric]) / df[metric] * 100,
            np.nan,
        )
    return df

def render_pre_post_cards(row):
    cards = []
    for metric, label, suffix, dec in [("CMJ","CMJ"," cm",1),("RSI_mod","RSI mod","",3)]:
        pre = row.get(metric, np.nan)
        post = row.get(f"{metric}_post", np.nan)
        delta_abs = row.get(f"{metric}_delta_abs", np.nan)
        delta_pct = row.get(f"{metric}_delta_pct", np.nan)
        if pd.isna(delta_pct):
            trend_class = "result-neutral"; trend_text = "Sin dato post"
        elif delta_pct > 0:
            trend_class = "result-up"; trend_text = f"{delta_pct:+.1f}%"
        elif delta_pct < 0:
            trend_class = "result-down"; trend_text = f"{delta_pct:+.1f}%"
        else:
            trend_class = "result-neutral"; trend_text = f"{delta_pct:+.1f}%"
        pre_txt = "—" if pd.isna(pre) else f"{pre:.{dec}f}{suffix}"
        post_txt = "—" if pd.isna(post) else f"{post:.{dec}f}{suffix}"
        delta_abs_txt = "—" if pd.isna(delta_abs) else f"{delta_abs:+.{dec}f}{suffix}"
        cards.append(
            f'<div class="prepost-card">'
            f'<div class="lab">{label} · PRE vs POST</div>'
            f'<div class="big">{pre_txt} → {post_txt}</div>'
            f'<div class="mini"><span class="{trend_class}">{trend_text} intra-sesión</span></div>'
            f'<div class="mini">cambio absoluto: <b>{delta_abs_txt}</b></div>'
            f'</div>'
        )
    st.markdown(f'<div class="prepost-grid">{"".join(cards)}</div>', unsafe_allow_html=True)

def plot_pre_post_current(row):
    fig = make_subplots(rows=1, cols=2, subplot_titles=("CMJ", "RSI mod"))

    cmj_pre = row.get("CMJ", np.nan)
    cmj_post = row.get("CMJ_post", np.nan)
    rsi_pre = row.get("RSI_mod", np.nan)
    rsi_post = row.get("RSI_mod_post", np.nan)

    fig.add_trace(go.Bar(x=["PRE","POST"], y=[cmj_pre, cmj_post]), row=1, col=1)
    fig.add_trace(go.Bar(x=["PRE","POST"], y=[rsi_pre, rsi_post]), row=1, col=2)

    fig.update_layout(height=340)
    return fig

def plot_delta_timeline(player_df, metric, selected_date):
    fig = go.Figure()
    y = player_df.get(f"{metric}_delta_pct", pd.Series(index=player_df.index, dtype=float))
    fig.add_trace(go.Scatter(x=player_df["Fecha"], y=y, mode="lines+markers", name="Δ % post-pre", line=dict(width=3)))
    fig.add_hline(y=0, line_dash="dot")
    sel = player_df[player_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()]
    if not sel.empty:
        val = sel.iloc[-1].get(f"{metric}_delta_pct", np.nan)
        fig.add_trace(go.Scatter(x=[sel.iloc[-1]["Fecha"]], y=[val], mode="markers", name="Fecha", marker=dict(size=12, color="#C62828", symbol="diamond")))
    fig.update_layout(title=f"{LABELS.get(metric, metric)} · Δ % POST vs PRE", height=300, margin=dict(l=10,r=10,t=40,b=10))
    return fig

def plot_team_pre_post_delta(team_df):
    rows = []
    for metric in ["CMJ","RSI_mod"]:
        col = f"{metric}_delta_pct"
        vals = pd.to_numeric(team_df[col], errors="coerce").dropna() if col in team_df.columns else pd.Series(dtype=float)
        rows.append({"Métrica": LABELS.get(metric, metric), "Delta_pct": vals.mean() if not vals.empty else np.nan})
    temp = pd.DataFrame(rows)
    fig = px.bar(temp, x="Métrica", y="Delta_pct", text="Delta_pct", title="Respuesta media PRE → POST del equipo")
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.add_hline(y=0, line_dash="dot")
    fig.update_layout(height=320, margin=dict(l=10,r=10,t=40,b=10), yaxis_title="%")
    return fig
def progressive_filtered_baseline(group, metric):
    out = []
    group = group.copy()
    if "Microciclo" in group.columns:
        group["Microciclo"] = (
            group["Microciclo"]
            .fillna("MD-1")
            .astype(str)
            .str.strip()
            .replace({"NA": "MD-1", "N/A": "MD-1", "None": "MD-1", "": "MD-1"})
        )

    full_mean = pd.to_numeric(group[metric], errors="coerce").mean()
    has_micro = "Microciclo" in group.columns

    for i in range(len(group)):
        prev = group.iloc[:i].copy()
        vals_prev = pd.to_numeric(prev[metric], errors="coerce")

        if prev.empty:
            out.append(full_mean)
            continue

        if not has_micro:
            vals = vals_prev.dropna()
            out.append(vals.mean() if len(vals) > 0 else full_mean)
            continue

        prev = prev[prev["Microciclo"].isin(VALID_BASELINE_DAYS)].copy()
        if prev.empty:
            out.append(full_mean)
            continue

        prev[metric] = pd.to_numeric(prev[metric], errors="coerce")

        md1_vals = prev.loc[prev["Microciclo"] == "MD-1", metric].dropna().tolist()

        if len(md1_vals) == 0:
            vals = prev[metric].dropna()
            out.append(vals.mean() if len(vals) > 0 else full_mean)
            continue

        included = md1_vals.copy()
        provisional = float(pd.Series(included).mean())

        aux_days = prev[prev["Microciclo"].isin(["MD-4", "MD-3", "MD-2"])][metric].dropna().tolist()
        for v in aux_days:
            pct_loss = ((v - provisional) / provisional) * 100 if provisional != 0 else np.nan
            if pd.notna(pct_loss) and pct_loss >= -5:
                included.append(v)
                provisional = float(pd.Series(included).mean())

        out.append(float(pd.Series(included).mean()) if len(included) > 0 else full_mean)

    return pd.Series(out, index=group.index)

def progressive_ma3_by_cycle(group, metric):
    vals = pd.to_numeric(group[metric], errors="coerce")
    return vals.rolling(window=3, min_periods=1).mean()

def compute_metrics(df):
    if df.empty:
        return df.copy()
    sort_cols = ["Jugador", "Fecha"] + (["Microciclo"] if "Microciclo" in df.columns else [])
    df = df.copy().sort_values(sort_cols).reset_index(drop=True)

    # =========================
    # MÉTRICAS 100% INDIVIDUALES
    # =========================
    for metric in ALL_METRICS:
        df[f"{metric}_baseline"] = (
            df.groupby("Jugador", group_keys=False)
              .apply(lambda g: progressive_filtered_baseline(g, metric))
              .reset_index(level=0, drop=True)
        )

        df[f"{metric}_pct_vs_baseline"] = np.where(
            df[f"{metric}_baseline"].notna() & (df[f"{metric}_baseline"] != 0),
            (df[metric] - df[f"{metric}_baseline"]) / df[f"{metric}_baseline"] * 100,
            np.nan,
        )

        df[f"{metric}_ma3"] = (
            df.groupby("Jugador", group_keys=False)
              .apply(lambda g: progressive_ma3_by_cycle(g, metric))
              .reset_index(level=0, drop=True)
        )

    # Loss score y readiness SOLO desde la referencia individual
    for metric in OBJECTIVE_METRICS:
        sev = df[f"{metric}_pct_vs_baseline"].apply(severity_from_pct)
        df[f"{metric}_severity"] = sev.apply(lambda x: x[0])
        df[f"{metric}_severity_points"] = sev.apply(lambda x: x[1])

    df["n_leve"] = sum((df[f"{m}_severity"] == "Fatiga leve").astype(int) for m in OBJECTIVE_METRICS)
    df["n_mod"] = sum((df[f"{m}_severity"] == "Fatiga moderada").astype(int) for m in OBJECTIVE_METRICS)
    df["n_crit"] = sum((df[f"{m}_severity"] == "Fatiga crítica").astype(int) for m in OBJECTIVE_METRICS)

    df["objective_loss_score"] = df[[f"{m}_severity_points" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["objective_loss_mean_pct"] = df[[f"{m}_pct_vs_baseline" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["risk_label"] = df.apply(
        lambda r: classify_risk_from_counts(int(r["n_leve"]), int(r["n_mod"]), int(r["n_crit"])),
        axis=1
    )
    df["readiness_score"] = np.clip(100 - (df["objective_loss_score"] / 3.0) * 100, 0, 100)

    df["objective_loss_score_ma3"] = (
        df.groupby("Jugador")["objective_loss_score"]
          .transform(lambda s: s.rolling(window=3, min_periods=1).mean())
    )

    trend_slopes = []
    for _, g in df.groupby("Jugador"):
        vals = g["objective_loss_score"].tolist()
        local = []
        for i in range(len(vals)):
            local.append(slope_last_n(vals[: i + 1], n=3))
        trend_slopes.extend(local)
    df["objective_loss_slope_3"] = trend_slopes
    df["trend_label"] = df["objective_loss_slope_3"].apply(trend_label_from_slope)

    # =========================
    # MÉTRICAS CONTEXTUALES (EQUIPO)
    # =========================
    team_stats = df.groupby("Fecha")[OBJECTIVE_METRICS].agg(["mean", "std"]).reset_index()
    team_stats.columns = ["Fecha"] + [f"{m}_{stat}" for m, stat in team_stats.columns.tolist()[1:]]
    df = df.merge(team_stats, on="Fecha", how="left")

    for m in OBJECTIVE_METRICS:
        mean_col = f"{m}_mean"
        std_col = f"{m}_std"

        df[f"{m}_team_mean"] = pd.to_numeric(df[mean_col], errors="coerce")
        df[f"{m}_team_std"] = pd.to_numeric(df[std_col], errors="coerce").replace(0, np.nan)

        df[f"{m}_vs_team_pct"] = np.where(
            df[f"{m}_team_mean"].notna() & (df[f"{m}_team_mean"] != 0),
            (df[m] - df[f"{m}_team_mean"]) / df[f"{m}_team_mean"] * 100,
            np.nan,
        )

        # Z-score contextual respecto al equipo en esa fecha
        df[f"{m}_z"] = np.where(
            df[f"{m}_team_std"].notna(),
            (df[m] - df[f"{m}_team_mean"]) / df[f"{m}_team_std"],
            np.nan,
        )

        # Ranking contextual de la sesión
        df[f"{m}_team_rank"] = df.groupby("Fecha")[m].rank(method="min", ascending=True)

    df["objective_z_score"] = df[[f"{m}_z" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)

    # Rankings de loss/readiness en la sesión (contextuales, pero valores base siguen siendo individuales)
    for metric in ["objective_loss_score", "readiness_score"]:
        asc = metric != "readiness_score"
        df[f"{metric}_team_rank"] = df.groupby("Fecha")[metric].rank(method="min", ascending=asc)

    perc = {m: [] for m in OBJECTIVE_METRICS}
    for _, g in df.groupby("Jugador"):
        g = g.sort_values("Fecha")
        for _, r in g.iterrows():
            hist = g[g["Fecha"] <= r["Fecha"]]
            for m in OBJECTIVE_METRICS:
                perc[m].append(historical_percentile(hist, r[m], m))
    for m in OBJECTIVE_METRICS:
        df[f"{m}_historical_percentile"] = perc[m]

    # Limpieza de columnas auxiliares
    drop_aux = [f"{m}_mean" for m in OBJECTIVE_METRICS] + [f"{m}_std" for m in OBJECTIVE_METRICS]
    df = df.drop(columns=[c for c in drop_aux if c in df.columns])

    df = compute_pre_post_fields(df)
    return df.copy()
    sort_cols = ["Jugador","Fecha"] + (["Microciclo"] if "Microciclo" in df.columns else [])
    df = df.copy().sort_values(sort_cols).reset_index(drop=True)

    for metric in ALL_METRICS:
        df[f"{metric}_baseline"] = (
            df.groupby("Jugador", group_keys=False)
              .apply(lambda g: progressive_filtered_baseline(g, metric))
              .reset_index(level=0, drop=True)
        )

        df[f"{metric}_pct_vs_baseline"] = np.where(
            df[f"{metric}_baseline"].notna() & (df[f"{metric}_baseline"] != 0),
            (df[metric] - df[f"{metric}_baseline"]) / df[f"{metric}_baseline"] * 100,
            np.nan,
        )

        means, stds = [], []
        for _, g in df.groupby("Jugador")[metric]:
            m, s = zscore_prior_or_full(g)
            means.extend(m.tolist()); stds.extend(s.tolist())
        df[f"{metric}_z_mean_ref"] = means
        df[f"{metric}_z_std_ref"] = stds
        df[f"{metric}_z"] = np.where(
            pd.notna(df[f"{metric}_z_std_ref"]) & (df[f"{metric}_z_std_ref"] != 0),
            (df[metric] - df[f"{metric}_z_mean_ref"]) / df[f"{metric}_z_std_ref"],
            np.nan,
        )

        df[f"{metric}_ma3"] = (
            df.groupby("Jugador", group_keys=False)
              .apply(lambda g: progressive_ma3_by_cycle(g, metric))
              .reset_index(level=0, drop=True)
        )

    for metric in OBJECTIVE_METRICS:
        sev = df[f"{metric}_pct_vs_baseline"].apply(severity_from_pct)
        df[f"{metric}_severity"] = sev.apply(lambda x: x[0])
        df[f"{metric}_severity_points"] = sev.apply(lambda x: x[1])

    df["n_leve"] = sum((df[f"{m}_severity"] == "Fatiga leve").astype(int) for m in OBJECTIVE_METRICS)
    df["n_mod"] = sum((df[f"{m}_severity"] == "Fatiga moderada").astype(int) for m in OBJECTIVE_METRICS)
    df["n_crit"] = sum((df[f"{m}_severity"] == "Fatiga crítica").astype(int) for m in OBJECTIVE_METRICS)
    df["objective_loss_score"] = df[[f"{m}_severity_points" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["objective_loss_mean_pct"] = df[[f"{m}_pct_vs_baseline" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["risk_label"] = df.apply(lambda r: classify_risk_from_counts(int(r["n_leve"]), int(r["n_mod"]), int(r["n_crit"])), axis=1)
    df["objective_z_score"] = df[[f"{m}_z" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["readiness_score"] = np.clip(100 - (df["objective_loss_score"] / 3.0) * 100, 0, 100)
    df["objective_loss_score_ma3"] = df.groupby("Jugador")["objective_loss_score"].transform(lambda s: s.rolling(window=3, min_periods=1).mean())

    trend_slopes = []
    for _, g in df.groupby("Jugador"):
        vals = g["objective_loss_score"].tolist()
        local = []
        for i in range(len(vals)):
            local.append(slope_last_n(vals[: i + 1], n=3))
        trend_slopes.extend(local)
    df["objective_loss_slope_3"] = trend_slopes
    df["trend_label"] = df["objective_loss_slope_3"].apply(trend_label_from_slope)

    team = df.groupby("Fecha")[OBJECTIVE_METRICS].mean().reset_index().rename(columns={m: f"{m}_team_mean" for m in OBJECTIVE_METRICS})
    df = df.merge(team, on="Fecha", how="left")
    for m in OBJECTIVE_METRICS:
        df[f"{m}_vs_team_pct"] = np.where(
            df[f"{m}_team_mean"].notna() & (df[f"{m}_team_mean"] != 0),
            (df[m] - df[f"{m}_team_mean"]) / df[f"{m}_team_mean"] * 100,
            np.nan,
        )

    for metric in OBJECTIVE_METRICS + ["objective_loss_score","readiness_score"]:
        asc = metric != "readiness_score"
        df[f"{metric}_team_rank"] = df.groupby("Fecha")[metric].rank(method="min", ascending=asc)

    perc = {m: [] for m in OBJECTIVE_METRICS}
    for _, g in df.groupby("Jugador"):
        g = g.sort_values("Fecha")
        for _, r in g.iterrows():
            hist = g[g["Fecha"] <= r["Fecha"]]
            for m in OBJECTIVE_METRICS:
                perc[m].append(historical_percentile(hist, r[m], m))
    for m in OBJECTIVE_METRICS:
        df[f"{m}_historical_percentile"] = perc[m]
    df = compute_pre_post_fields(df)
    return df.copy()
    df = df.copy().sort_values(["Jugador","Fecha"]).reset_index(drop=True)

    for metric in ALL_METRICS:
        full_mean = df.groupby("Jugador")[metric].transform("mean")
        expanding_sum = df.groupby("Jugador")[metric].transform(lambda s: s.shift(1).expanding().sum())
        expanding_count = df.groupby("Jugador")[metric].transform(lambda s: s.shift(1).expanding().count())
        prior_mean = expanding_sum / expanding_count
        baseline = prior_mean.where(expanding_count > 0, full_mean)

        df[f"{metric}_baseline"] = baseline
        df[f"{metric}_pct_vs_baseline"] = np.where(
            df[f"{metric}_baseline"].notna() & (df[f"{metric}_baseline"] != 0),
            (df[metric] - df[f"{metric}_baseline"]) / df[f"{metric}_baseline"] * 100,
            np.nan,
        )

        means, stds = [], []
        for _, g in df.groupby("Jugador")[metric]:
            m, s = zscore_prior_or_full(g)
            means.extend(m.tolist()); stds.extend(s.tolist())
        df[f"{metric}_z_mean_ref"] = means
        df[f"{metric}_z_std_ref"] = stds
        df[f"{metric}_z"] = np.where(
            pd.notna(df[f"{metric}_z_std_ref"]) & (df[f"{metric}_z_std_ref"] != 0),
            (df[metric] - df[f"{metric}_z_mean_ref"]) / df[f"{metric}_z_std_ref"],
            np.nan,
        )

        df[f"{metric}_ma3"] = df.groupby("Jugador")[metric].transform(lambda s: s.rolling(window=3, min_periods=1).mean())

    for metric in OBJECTIVE_METRICS:
        sev = df[f"{metric}_pct_vs_baseline"].apply(severity_from_pct)
        df[f"{metric}_severity"] = sev.apply(lambda x: x[0])
        df[f"{metric}_severity_points"] = sev.apply(lambda x: x[1])

    df["n_leve"] = sum((df[f"{m}_severity"] == "Fatiga leve").astype(int) for m in OBJECTIVE_METRICS)
    df["n_mod"] = sum((df[f"{m}_severity"] == "Fatiga moderada").astype(int) for m in OBJECTIVE_METRICS)
    df["n_crit"] = sum((df[f"{m}_severity"] == "Fatiga crítica").astype(int) for m in OBJECTIVE_METRICS)
    df["objective_loss_score"] = df[[f"{m}_severity_points" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["objective_loss_mean_pct"] = df[[f"{m}_pct_vs_baseline" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["risk_label"] = df.apply(lambda r: classify_risk_from_counts(int(r["n_leve"]), int(r["n_mod"]), int(r["n_crit"])), axis=1)
    df["objective_z_score"] = df[[f"{m}_z" for m in OBJECTIVE_METRICS]].mean(axis=1, skipna=True)
    df["readiness_score"] = np.clip(100 - (df["objective_loss_score"] / 3.0) * 100, 0, 100)
    df["objective_loss_score_ma3"] = df.groupby("Jugador")["objective_loss_score"].transform(lambda s: s.rolling(window=3, min_periods=1).mean())

    trend_slopes = []
    for _, g in df.groupby("Jugador"):
        vals = g["objective_loss_score"].tolist()
        local = []
        for i in range(len(vals)):
            local.append(slope_last_n(vals[: i + 1], n=3))
        trend_slopes.extend(local)
    df["objective_loss_slope_3"] = trend_slopes
    df["trend_label"] = df["objective_loss_slope_3"].apply(trend_label_from_slope)

    team = df.groupby("Fecha")[OBJECTIVE_METRICS].mean().reset_index().rename(columns={m: f"{m}_team_mean" for m in OBJECTIVE_METRICS})
    df = df.merge(team, on="Fecha", how="left")
    for m in OBJECTIVE_METRICS:
        df[f"{m}_vs_team_pct"] = np.where(
            df[f"{m}_team_mean"].notna() & (df[f"{m}_team_mean"] != 0),
            (df[m] - df[f"{m}_team_mean"]) / df[f"{m}_team_mean"] * 100,
            np.nan,
        )

    for metric in OBJECTIVE_METRICS + ["objective_loss_score","readiness_score"]:
        asc = metric != "readiness_score"
        df[f"{metric}_team_rank"] = df.groupby("Fecha")[metric].rank(method="min", ascending=asc)

    perc = {m: [] for m in OBJECTIVE_METRICS}
    for _, g in df.groupby("Jugador"):
        g = g.sort_values("Fecha")
        for _, r in g.iterrows():
            hist = g[g["Fecha"] <= r["Fecha"]]
            for m in OBJECTIVE_METRICS:
                perc[m].append(historical_percentile(hist, r[m], m))
    for m in OBJECTIVE_METRICS:
        df[f"{m}_historical_percentile"] = perc[m]
    df = compute_pre_post_fields(df)
    return df

# =========================================================
# UI HELPERS
# =========================================================
def kpi(label, value, sub=""):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>', unsafe_allow_html=True)

def render_pills(row):
    html = ""
    for m in OBJECTIVE_METRICS:
        status = row.get(f"{m}_severity", "Sin referencia")
        color = SEVERITY_COLORS.get(status, "#94A3B8")
        html += f'<span class="pill" style="background:{color};">{LABELS[m]} · {status}</span>'
    return html

def recommendation_from_row(row):
    risk = row["risk_label"]; trend = row.get("trend_label", "Sin tendencia")
    if risk == "Fatiga crítica":
        return f"Reducir claramente la exigencia neuromuscular en esta sesión. Tendencia: {trend.lower()}."
    if risk in ["Fatiga moderada","Fatiga moderada-alta"]:
        return f"Conviene controlar volumen e intensidad y vigilar la respuesta en el calentamiento. Tendencia: {trend.lower()}."
    if risk in ["Fatiga leve","Fatiga leve-moderada"]:
        return f"Hay una pérdida objetiva leve/moderada; prioriza una sesión conservadora y sin estímulos residuales. Tendencia: {trend.lower()}."
    return f"Estado compatible con normalidad funcional para esta sesión. Tendencia: {trend.lower()}."

def player_comment(row):
    issues = []
    for metric in OBJECTIVE_METRICS:
        sev = row.get(f"{metric}_severity"); pct = row.get(f"{metric}_pct_vs_baseline")
        if sev not in [None, "Buen estado", "Sin referencia"] and pd.notna(pct):
            issues.append(f"{LABELS[metric]}: {sev.lower()} ({pct:.1f}%)")
    base = "Pérdida objetiva detectada en " + "; ".join(issues) + "." if issues else "No se observan pérdidas objetivas relevantes respecto a la línea base."
    return base + " " + recommendation_from_row(row)

def team_interpretation(df_last):
    if df_last.empty:
        return "No hay registros para interpretar."
    critical = (df_last["risk_label"] == "Fatiga crítica").sum()
    mod_or_worse = df_last["risk_label"].isin(["Fatiga moderada","Fatiga moderada-alta","Fatiga crítica"]).sum()
    mean_loss = df_last["objective_loss_score"].mean()
    if critical >= 2 or mean_loss >= 2.0:
        return "El grupo presenta una señal colectiva alta de pérdida de rendimiento en la sesión analizada. Conviene minimizar la carga neuromuscular y priorizar frescura."
    if mod_or_worse >= max(2, round(len(df_last) * 0.25)) or mean_loss >= 1.2:
        return "Existe una afectación grupal moderada. La sesión de MD-1 debería ser breve, controlada y con estímulos de activación muy medidos."
    if (df_last["risk_label"].isin(["Fatiga leve","Fatiga leve-moderada"])).sum() >= max(2, round(len(df_last) * 0.3)):
        return "El grupo está globalmente estable, pero aparecen varias señales leves que aconsejan una MD-1 prudente y bien dosificada."
    return "El estado global del grupo es compatible con una MD-1 estable, con pérdidas individuales puntuales y controlables."

# =========================================================
# PLOTS
# =========================================================
def improved_radar(row):
    labels = [LABELS[m] for m in OBJECTIVE_METRICS]
    scores = []
    for m in OBJECTIVE_METRICS:
        pct = row.get(f"{m}_pct_vs_baseline", np.nan)
        if pd.isna(pct): score = 50
        elif pct >= 0: score = 100
        elif pct >= -2.5: score = 85
        elif pct > -5: score = 65
        elif pct > -10: score = 40
        else: score = 15
        scores.append(score)
    labels_closed = labels + [labels[0]]
    scores_closed = scores + [scores[0]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=scores_closed, theta=labels_closed, fill="toself", line=dict(color="#1F4E79", width=3), fillcolor="rgba(31,78,121,0.28)", name="Actual"))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0,100], tickvals=[15,40,65,85,100], ticktext=["Crítica","Moderada","Leve","Óptimo","Máx"])), showlegend=False, title="Radar de estado neuromuscular", height=360, margin=dict(l=10,r=10,t=35,b=10))
    return fig

def radar_current_vs_baseline(row):
    labels = [LABELS[m] for m in OBJECTIVE_METRICS]
    current_scores, baseline_scores = [], []
    for m in OBJECTIVE_METRICS:
        pct = row.get(f"{m}_pct_vs_baseline", np.nan)
        if pd.isna(pct): score = 50
        elif pct >= 0: score = 100
        elif pct >= -2.5: score = 85
        elif pct > -5: score = 65
        elif pct > -10: score = 40
        else: score = 15
        current_scores.append(score)
        baseline_scores.append(85)
    labels_closed = labels + [labels[0]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=baseline_scores + [baseline_scores[0]], theta=labels_closed, fill="toself", line=dict(color="#98A2B3", width=2, dash="dash"), fillcolor="rgba(152,162,179,0.10)", name="Baseline visual"))
    fig.add_trace(go.Scatterpolar(r=current_scores + [current_scores[0]], theta=labels_closed, fill="toself", line=dict(color="#1F4E79", width=3), fillcolor="rgba(31,78,121,0.28)", name="Actual"))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0,100], tickvals=[15,40,65,85,100], ticktext=["Crítica","Moderada","Leve","Óptimo","Máx"])), title="Actual vs baseline visual", height=360, margin=dict(l=10,r=10,t=35,b=10))
    return fig

def radar_relative_loss(row):
    labels = [LABELS[m] for m in OBJECTIVE_METRICS]
    losses = []
    hover_txt = []
    for m in OBJECTIVE_METRICS:
        pct = row.get(f"{m}_pct_vs_baseline", np.nan)
        if pd.isna(pct):
            loss = 0
            hover_txt.append(f"{LABELS[m]}: sin referencia")
        else:
            loss = max(0, -float(pct))
            hover_txt.append(f"{LABELS[m]}: {pct:.1f}% vs baseline")
        losses.append(min(loss, 15))
    labels_closed = labels + [labels[0]]
    losses_closed = losses + [losses[0]]
    hover_closed = hover_txt + [hover_txt[0]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=[2.5, 2.5, 2.5, 2.5],
        theta=labels_closed,
        mode="lines",
        line=dict(color="rgba(22,163,74,0.55)", dash="dot", width=2),
        name="Umbral leve"
    ))
    fig.add_trace(go.Scatterpolar(
        r=[5, 5, 5, 5],
        theta=labels_closed,
        mode="lines",
        line=dict(color="rgba(227,160,8,0.60)", dash="dot", width=2),
        name="Umbral moderado"
    ))
    fig.add_trace(go.Scatterpolar(
        r=[10, 10, 10, 10],
        theta=labels_closed,
        mode="lines",
        line=dict(color="rgba(249,115,22,0.65)", dash="dot", width=2),
        name="Umbral crítico"
    ))
    fig.add_trace(go.Scatterpolar(
        r=losses_closed,
        theta=labels_closed,
        fill="toself",
        line=dict(color="#C62828", width=3),
        fillcolor="rgba(198,40,40,0.28)",
        name="Pérdida relativa",
        text=hover_closed,
        hovertemplate="%{text}<extra></extra>"
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 15],
                tickvals=[0, 2.5, 5, 10, 15],
                ticktext=["0", "2.5", "5", "10", "15+"]
            )
        ),
        title="Radar de pérdida relativa (%)",
        height=360,
        margin=dict(l=10, r=10, t=35, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0)
    )
    return fig


def build_visual_ma3_series(player_df, metric):
    vals = pd.to_numeric(player_df[metric], errors="coerce")
    return vals.rolling(window=3, min_periods=1).mean()

def build_visual_baseline_series(player_df, metric):
    dfv = player_df.copy().reset_index(drop=True)
    if "Microciclo" in dfv.columns:
        dfv["Microciclo"] = (
            dfv["Microciclo"]
            .fillna("MD-1")
            .astype(str)
            .str.strip()
            .replace({"NA": "MD-1", "N/A": "MD-1", "None": "MD-1", "": "MD-1"})
        )

    out = []
    has_micro = "Microciclo" in dfv.columns

    for i in range(len(dfv)):
        hist = dfv.iloc[: i + 1].copy()
        hist[metric] = pd.to_numeric(hist[metric], errors="coerce")

        if not has_micro:
            vals = hist[metric].dropna()
            out.append(vals.mean() if len(vals) > 0 else np.nan)
            continue

        hist = hist[hist["Microciclo"].isin(VALID_BASELINE_DAYS)].copy()
        if hist.empty:
            out.append(np.nan)
            continue

        md1_vals = hist.loc[hist["Microciclo"] == "MD-1", metric].dropna().tolist()

        if len(md1_vals) == 0:
            vals = hist[metric].dropna()
            out.append(vals.mean() if len(vals) > 0 else np.nan)
            continue

        included = md1_vals.copy()
        provisional = float(pd.Series(included).mean()) if len(included) > 0 else np.nan

        aux_days = hist[hist["Microciclo"].isin(["MD-4", "MD-3", "MD-2"])][metric].dropna().tolist()
        for v in aux_days:
            if pd.isna(provisional) or provisional == 0:
                pct_loss = np.nan
            else:
                pct_loss = ((v - provisional) / provisional) * 100
            if pd.notna(pct_loss) and pct_loss >= -5:
                included.append(v)
                provisional = float(pd.Series(included).mean())

        out.append(float(pd.Series(included).mean()) if len(included) > 0 else np.nan)

    return pd.Series(out, index=player_df.index)



def build_pre_post_visual_df(player_df, metric):
    """
    Construye una serie solo para visualización.
    - CMJ y RSI_mod: muestra PRE y POST cuando existe post.
    - Resto de métricas: mantiene un único punto por sesión.
    - Baseline y MA3 se mantienen calculadas sobre PRE.
    """
    rows = []
    dfv = player_df.copy().sort_values("Fecha").reset_index(drop=True)

    baseline_series = build_visual_baseline_series(dfv, metric)
    ma3_series = build_visual_ma3_series(dfv, metric)

    for i, r in dfv.iterrows():
        fecha = pd.to_datetime(r["Fecha"], errors="coerce")
        if pd.isna(fecha):
            continue

        baseline_val = baseline_series.iloc[i] if i < len(baseline_series) else np.nan
        ma3_val = ma3_series.iloc[i] if i < len(ma3_series) else np.nan
        pre_val = pd.to_numeric(pd.Series([r.get(metric, np.nan)]), errors="coerce").iloc[0]

        has_post = metric in ["CMJ", "RSI_mod"] and f"{metric}_post" in dfv.columns and pd.notna(r.get(f"{metric}_post", np.nan))
        date_txt = fecha.strftime("%d-%m-%Y")

        if has_post:
            post_val = pd.to_numeric(pd.Series([r.get(f"{metric}_post", np.nan)]), errors="coerce").iloc[0]
            rows.append({
                "Fecha": fecha,
                "x_label": f"{date_txt} PRE",
                "Valor": pre_val,
                "Baseline": baseline_val,
                "MA3": ma3_val,
                "Tipo": "PRE",
            })
            rows.append({
                "Fecha": fecha,
                "x_label": f"{date_txt} POST",
                "Valor": post_val,
                "Baseline": baseline_val,
                "MA3": np.nan,
                "Tipo": "POST",
            })
        else:
            rows.append({
                "Fecha": fecha,
                "x_label": date_txt,
                "Valor": pre_val,
                "Baseline": baseline_val,
                "MA3": ma3_val,
                "Tipo": "UNICO",
            })

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["Pct_vs_baseline"] = np.where(
        out["Baseline"].notna() & (out["Baseline"] != 0),
        (out["Valor"] - out["Baseline"]) / out["Baseline"] * 100,
        np.nan,
    )
    return out


def plot_metric_main(player_df, metric, selected_date):
    fig = go.Figure()

    if metric in ["CMJ", "RSI_mod"]:
        visual_df = build_pre_post_visual_df(player_df, metric)

        if visual_df.empty:
            fig.update_layout(
                title=f"{LABELS[metric]} · valor real, MA3 y baseline",
                height=300,
                margin=dict(l=10, r=10, t=35, b=10)
            )
            return fig

        fig.add_trace(go.Scatter(
            x=visual_df["x_label"], y=visual_df["Valor"],
            mode="lines+markers", name="Valor real",
            line=dict(color="#1F4E79", width=3),
            marker=dict(
                size=9,
                color=np.where(visual_df["Tipo"].eq("POST"), "#16A34A", "#1F4E79"),
                symbol=np.where(visual_df["Tipo"].eq("POST"), "diamond", "circle"),
            ),
            customdata=visual_df[["Tipo"]],
            hovertemplate="<b>%{x}</b><br>Tipo: %{customdata[0]}<br>Valor: %{y:.3f}<extra></extra>"
        ))

        fig.add_trace(go.Scatter(
            x=visual_df["x_label"], y=visual_df["MA3"],
            mode="lines", name="MA3",
            line=dict(color="#64748B", width=3, dash="dash"),
            connectgaps=False
        ))

        fig.add_trace(go.Scatter(
            x=visual_df["x_label"], y=visual_df["Baseline"],
            mode="lines", name="Baseline",
            line=dict(color="#0F766E", width=2, dash="dot")
        ))

        selected_mask = visual_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()
        sel = visual_df[selected_mask]
        if not sel.empty:
            fig.add_trace(go.Scatter(
                x=sel["x_label"], y=sel["Valor"],
                mode="markers", name="Fecha",
                marker=dict(size=12, color="#C62828", symbol="diamond")
            ))
    else:
        visual_real = pd.to_numeric(player_df[metric], errors="coerce")
        visual_ma3 = build_visual_ma3_series(player_df, metric)
        visual_baseline = build_visual_baseline_series(player_df, metric)

        fig.add_trace(go.Scatter(
            x=player_df["Fecha"], y=visual_real,
            mode="lines+markers", name="Valor real",
            line=dict(color="#1F4E79", width=3)
        ))
        fig.add_trace(go.Scatter(
            x=player_df["Fecha"], y=visual_ma3,
            mode="lines", name="MA3",
            line=dict(color="#64748B", width=3, dash="dash")
        ))
        fig.add_trace(go.Scatter(
            x=player_df["Fecha"], y=visual_baseline,
            mode="lines", name="Baseline",
            line=dict(color="#0F766E", width=2, dash="dot")
        ))

        sel = player_df[player_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()]
        if not sel.empty:
            fig.add_trace(go.Scatter(
                x=sel["Fecha"], y=sel[metric],
                mode="markers", name="Fecha",
                marker=dict(size=12, color="#C62828", symbol="diamond")
            ))

    fig.update_layout(
        title=f"{LABELS[metric]} · valor real, MA3 y baseline",
        height=300,
        margin=dict(l=10, r=10, t=35, b=10)
    )
    return fig

def plot_metric_pct(player_df, metric, selected_date):
    fig = go.Figure()

    if metric in ["CMJ", "RSI_mod"]:
        local_df = build_pre_post_visual_df(player_df, metric)

        if local_df.empty:
            fig.update_layout(
                title=f"{LABELS[metric]} · % vs baseline",
                height=300, margin=dict(l=10,r=10,t=35,b=10)
            )
            return fig

        fig.add_trace(go.Scatter(
            x=local_df["x_label"], y=local_df["Pct_vs_baseline"],
            mode="lines+markers", name="% vs baseline",
            line=dict(color="#1F4E79", width=3),
            marker=dict(
                size=9,
                color=np.where(local_df["Tipo"].eq("POST"), "#16A34A", "#1F4E79"),
                symbol=np.where(local_df["Tipo"].eq("POST"), "diamond", "circle"),
            ),
            customdata=local_df[["Tipo"]],
            hovertemplate="<b>%{x}</b><br>Tipo: %{customdata[0]}<br>% vs baseline: %{y:.1f}%<extra></extra>"
        ))

        selected_mask = local_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()
        sel = local_df[selected_mask]
        if not sel.empty:
            fig.add_trace(go.Scatter(
                x=sel["x_label"], y=sel["Pct_vs_baseline"],
                mode="markers", name="Fecha",
                marker=dict(size=12, color="#C62828", symbol="diamond")
            ))
    else:
        local_df = player_df.copy().sort_values("Fecha").reset_index(drop=True)
        local_df[f"{metric}_baseline_vis"] = progressive_filtered_baseline(local_df, metric)
        local_df[f"{metric}_pct_vs_baseline_vis"] = np.where(
            local_df[f"{metric}_baseline_vis"].notna() & (local_df[f"{metric}_baseline_vis"] != 0),
            (pd.to_numeric(local_df[metric], errors="coerce") - local_df[f"{metric}_baseline_vis"]) / local_df[f"{metric}_baseline_vis"] * 100,
            np.nan,
        )

        fig.add_trace(go.Scatter(
            x=local_df["Fecha"], y=local_df[f"{metric}_pct_vs_baseline_vis"],
            mode="lines+markers", name="% vs baseline",
            line=dict(color="#1F4E79", width=3)
        ))
        sel = local_df[local_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()]
        if not sel.empty:
            fig.add_trace(go.Scatter(
                x=sel["Fecha"], y=sel[f"{metric}_pct_vs_baseline_vis"],
                mode="markers", name="Fecha",
                marker=dict(size=12, color="#C62828", symbol="diamond")
            ))

    fig.add_hline(y=0, line_dash="dot")
    fig.add_hrect(y0=-2.5, y1=15, fillcolor="rgba(46,139,87,0.10)", line_width=0)
    fig.add_hrect(y0=-5, y1=-2.5, fillcolor="rgba(227,160,8,0.12)", line_width=0)
    fig.add_hrect(y0=-10, y1=-5, fillcolor="rgba(249,115,22,0.12)", line_width=0)
    fig.add_hrect(y0=-30, y1=-10, fillcolor="rgba(198,40,40,0.10)", line_width=0)
    fig.update_layout(
        title=f"{LABELS[metric]} · % vs baseline",
        height=300, margin=dict(l=10,r=10,t=35,b=10)
    )
    return fig

def plot_objective_timeline(player_df, selected_date):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(x=player_df["Fecha"], y=player_df["objective_loss_score"], mode="lines+markers", name="Loss score", line=dict(color="#C62828", width=3)), secondary_y=False)
    fig.add_trace(go.Scatter(x=player_df["Fecha"], y=player_df["objective_loss_score_ma3"], mode="lines", name="Loss MA3", line=dict(color="#111827", width=2, dash="dash")), secondary_y=False)
    fig.add_trace(go.Scatter(x=player_df["Fecha"], y=player_df["objective_z_score"], mode="lines+markers", name="Z-score objetivo", line=dict(color="#F97316", width=2)), secondary_y=False)
    fig.add_trace(go.Scatter(x=player_df["Fecha"], y=player_df["readiness_score"], mode="lines+markers", name="Readiness", line=dict(color="#0F766E", width=3)), secondary_y=True)
    sel = player_df[player_df["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()]
    if not sel.empty:
        fig.add_trace(go.Scatter(x=sel["Fecha"], y=sel["objective_loss_score"], mode="markers", marker=dict(size=12, color="#111827", symbol="diamond"), name="Fecha"), secondary_y=False)
    fig.update_layout(title="Timeline combinado: loss + readiness + z-score", height=340, margin=dict(l=10,r=10,t=35,b=10))
    fig.update_yaxes(title_text="Loss / Z", secondary_y=False)
    fig.update_yaxes(title_text="Readiness", secondary_y=True)
    return fig

def plot_player_snapshot_compare(row):
    labels = [LABELS[m] for m in OBJECTIVE_METRICS]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=[row.get(f"{m}_pct_vs_baseline", np.nan) for m in OBJECTIVE_METRICS], name="% vs baseline", marker_color="#1F4E79"))
    fig.add_trace(go.Bar(x=labels, y=[row.get(f"{m}_vs_team_pct", np.nan) for m in OBJECTIVE_METRICS], name="% vs equipo", marker_color="#0F766E"))
    fig.add_hline(y=-2.5, line_dash="dot"); fig.add_hline(y=-5, line_dash="dot"); fig.add_hline(y=-10, line_dash="dot")
    fig.update_layout(barmode="group", title="Snapshot de la sesión", height=320, margin=dict(l=10,r=10,t=35,b=10))
    return fig

def plot_team_heatmap(team_df):
    data = team_df.set_index("Jugador")[[f"{m}_pct_vs_baseline" for m in OBJECTIVE_METRICS]].copy()
    data.columns = [LABELS[m] for m in OBJECTIVE_METRICS]
    fig = px.imshow(data, color_continuous_scale=["#B91C1C","#F97316","#E3A008","#16A34A"], zmin=-15, zmax=5, text_auto=".1f", aspect="auto")
    fig.update_layout(title="Heatmap del equipo · % vs línea base", height=max(340, len(data) * 35 + 100), margin=dict(l=10,r=10,t=35,b=10))
    return fig

def plot_team_heatmap_post(team_df):
    temp = team_df.copy()

    temp["CMJ_post_pct_vs_baseline"] = np.where(
        temp["CMJ_post"].notna() & temp["CMJ_baseline"].notna() & (temp["CMJ_baseline"] != 0),
        (temp["CMJ_post"] - temp["CMJ_baseline"]) / temp["CMJ_baseline"] * 100,
        np.nan,
    ) if {"CMJ_post", "CMJ_baseline"}.issubset(temp.columns) else np.nan

    temp["RSI_mod_post_pct_vs_baseline"] = np.where(
        temp["RSI_mod_post"].notna() & temp["RSI_mod_baseline"].notna() & (temp["RSI_mod_baseline"] != 0),
        (temp["RSI_mod_post"] - temp["RSI_mod_baseline"]) / temp["RSI_mod_baseline"] * 100,
        np.nan,
    ) if {"RSI_mod_post", "RSI_mod_baseline"}.issubset(temp.columns) else np.nan

    cols = []
    labels = []
    if "CMJ_post_pct_vs_baseline" in temp.columns:
        cols.append("CMJ_post_pct_vs_baseline")
        labels.append("CMJ")
    if "RSI_mod_post_pct_vs_baseline" in temp.columns:
        cols.append("RSI_mod_post_pct_vs_baseline")
        labels.append("RSI mod")

    if not cols:
        fig = go.Figure()
        fig.update_layout(title="Heatmap POST del equipo · % vs línea base", height=340, margin=dict(l=10,r=10,t=35,b=10))
        return fig

    data = temp.set_index("Jugador")[cols].copy()
    data.columns = labels
    fig = px.imshow(data, color_continuous_scale=["#B91C1C","#F97316","#E3A008","#16A34A"], zmin=-15, zmax=5, text_auto=".1f", aspect="auto")
    fig.update_layout(title="Heatmap POST del equipo · % vs línea base", height=max(340, len(data) * 35 + 100), margin=dict(l=10,r=10,t=35,b=10))
    return fig


def plot_team_risk_distribution(team_df):
    temp = team_df["risk_label"].value_counts().reindex(RISK_ORDER, fill_value=0).reset_index()
    temp.columns = ["Estado","N"]
    temp = temp[temp["N"] > 0]
    fig = px.bar(
        temp, y="Estado", x="N", orientation="h", color="Estado",
        color_discrete_map=RISK_COLORS, title="Distribución del riesgo"
    )
    fig.update_layout(
        height=330, margin=dict(l=40,r=20,t=70,b=30), showlegend=False, title_x=0.5
    )
    fig.update_yaxes(automargin=True, title="")
    fig.update_xaxes(automargin=True, title="N")
    return fig

def plot_team_objective_bar(team_df):
    temp = team_df[["Jugador","objective_loss_score","objective_loss_mean_pct","risk_label"]].copy().sort_values(
        ["objective_loss_score","objective_loss_mean_pct"], ascending=[True, True]
    )
    fig = px.bar(
        temp, y="Jugador", x="objective_loss_score", orientation="h",
        color="risk_label", color_discrete_map=RISK_COLORS,
        text="objective_loss_score", title="Objective loss score por jugador",
        hover_data=["objective_loss_mean_pct"]
    )
    fig.update_traces(texttemplate="%{text:.2f}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        height=max(420, 24 * len(temp) + 160),
        margin=dict(l=90,r=30,t=70,b=30),
        showlegend=False, title_x=0.5
    )
    fig.update_yaxes(automargin=True, title="")
    fig.update_xaxes(automargin=True, title="objective_loss_score")
    return fig

def plot_team_objective_bar_post(team_df):
    temp = team_df.copy()

    # Comparación POST respecto al baseline individual del jugador
    temp["CMJ_post_pct_vs_baseline"] = np.where(
        temp["CMJ_post"].notna() & temp["CMJ_baseline"].notna() & (temp["CMJ_baseline"] != 0),
        (temp["CMJ_post"] - temp["CMJ_baseline"]) / temp["CMJ_baseline"] * 100,
        np.nan,
    ) if {"CMJ_post", "CMJ_baseline"}.issubset(temp.columns) else np.nan

    temp["RSI_post_pct_vs_baseline"] = np.where(
        temp["RSI_mod_post"].notna() & temp["RSI_mod_baseline"].notna() & (temp["RSI_mod_baseline"] != 0),
        (temp["RSI_mod_post"] - temp["RSI_mod_baseline"]) / temp["RSI_mod_baseline"] * 100,
        np.nan,
    ) if {"RSI_mod_post", "RSI_mod_baseline"}.issubset(temp.columns) else np.nan

    cmj_sev = temp["CMJ_post_pct_vs_baseline"].apply(severity_from_pct) if "CMJ_post_pct_vs_baseline" in temp.columns else pd.Series([(np.nan, np.nan)] * len(temp))
    rsi_sev = temp["RSI_post_pct_vs_baseline"].apply(severity_from_pct) if "RSI_post_pct_vs_baseline" in temp.columns else pd.Series([(np.nan, np.nan)] * len(temp))

    temp["CMJ_post_points"] = cmj_sev.apply(lambda x: x[1] if isinstance(x, tuple) else np.nan)
    temp["RSI_post_points"] = rsi_sev.apply(lambda x: x[1] if isinstance(x, tuple) else np.nan)

    temp["objective_loss_score_post"] = temp[["CMJ_post_points", "RSI_post_points"]].mean(axis=1, skipna=True)
    temp["objective_loss_mean_pct_post"] = temp[["CMJ_post_pct_vs_baseline", "RSI_post_pct_vs_baseline"]].mean(axis=1, skipna=True)

    temp["CMJ_post_severity"] = cmj_sev.apply(lambda x: x[0] if isinstance(x, tuple) else "Sin referencia")
    temp["RSI_post_severity"] = rsi_sev.apply(lambda x: x[0] if isinstance(x, tuple) else "Sin referencia")
    temp["n_leve_post"] = ((temp["CMJ_post_severity"] == "Fatiga leve").astype(int) + (temp["RSI_post_severity"] == "Fatiga leve").astype(int))
    temp["n_mod_post"] = ((temp["CMJ_post_severity"] == "Fatiga moderada").astype(int) + (temp["RSI_post_severity"] == "Fatiga moderada").astype(int))
    temp["n_crit_post"] = ((temp["CMJ_post_severity"] == "Fatiga crítica").astype(int) + (temp["RSI_post_severity"] == "Fatiga crítica").astype(int))
    temp["risk_label_post"] = temp.apply(
        lambda r: classify_risk_from_counts(int(r["n_leve_post"]), int(r["n_mod_post"]), int(r["n_crit_post"])),
        axis=1
    )

    temp = temp[["Jugador", "objective_loss_score_post", "objective_loss_mean_pct_post", "risk_label_post"]].copy()
    temp = temp.dropna(subset=["objective_loss_score_post"]).sort_values(
        ["objective_loss_score_post", "objective_loss_mean_pct_post"], ascending=[True, True]
    )

    fig = px.bar(
        temp, y="Jugador", x="objective_loss_score_post", orientation="h",
        color="risk_label_post", color_discrete_map=RISK_COLORS,
        text="objective_loss_score_post", title="Objective loss score POST por jugador",
        hover_data=["objective_loss_mean_pct_post"]
    )
    fig.update_traces(texttemplate="%{text:.2f}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        height=max(420, 24 * len(temp) + 160),
        margin=dict(l=90,r=30,t=70,b=30),
        showlegend=False, title_x=0.5
    )
    fig.update_yaxes(automargin=True, title="")
    fig.update_xaxes(automargin=True, title="objective_loss_score_post")
    return fig

def plot_team_score_trend(df):
    temp = df.groupby("Fecha").agg(
        objective_loss_score=("objective_loss_score", "mean"),
        readiness_score=("readiness_score", "mean"),
        objective_z_score=("objective_z_score", "mean"),
    ).reset_index().sort_values("Fecha")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=temp["Fecha"],
            y=temp["objective_loss_score"],
            mode="lines+markers",
            name="Loss equipo",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=temp["Fecha"],
            y=temp["readiness_score"],
            mode="lines+markers",
            name="Readiness equipo",
        ),
        secondary_y=True,
    )

    fig.update_layout(
        title="Evolución global del grupo",
        height=340,
        margin=dict(l=30, r=30, t=70, b=40),
        title_x=0.5,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_yaxes(title_text="Loss", secondary_y=False, automargin=True)
    fig.update_yaxes(title_text="Readiness", secondary_y=True, automargin=True)
    return fig

def plot_percentile_bars(row):
    temp = pd.DataFrame({"Métrica":[LABELS[m] for m in OBJECTIVE_METRICS], "Percentil histórico":[row.get(f"{m}_historical_percentile", np.nan) for m in OBJECTIVE_METRICS]})
    fig = px.bar(temp, x="Métrica", y="Percentil histórico", text="Percentil histórico", title="Percentil histórico individual")
    fig.update_traces(texttemplate="%{text:.0f}")
    fig.update_layout(height=280, margin=dict(l=10,r=10,t=35,b=10), showlegend=False)
    return fig

def plot_rank_vs_team(row):
    temp = pd.DataFrame({
        "Métrica":[LABELS[m] for m in OBJECTIVE_METRICS] + ["Loss score","Readiness"],
        "Ranking sesión":[
            row.get("CMJ_team_rank", np.nan),
            row.get("RSI_mod_team_rank", np.nan),
            row.get("VMP_team_rank", np.nan),
            row.get("objective_loss_score_team_rank", np.nan),
            row.get("readiness_score_team_rank", np.nan)
        ]
    })
    fig = px.bar(temp, x="Métrica", y="Ranking sesión", text="Ranking sesión", title="Posición relativa en la sesión")
    fig.update_traces(texttemplate="%{text:.0f}")
    fig.update_layout(height=280, margin=dict(l=10,r=10,t=35,b=10), showlegend=False)
    return fig

def plotly_html(fig):
    return fig.to_html(full_html=False, include_plotlyjs="cdn", config={"displayModeBar": False})

def fig_to_rl_image(fig, width_cm=16, height_cm=8.5):
    try:
        img_bytes = fig.to_image(format="png", scale=2)
        bio = io.BytesIO(img_bytes)
        return Image(bio, width=width_cm * cm, height=height_cm * cm)
    except Exception:
        return None

# =========================================================
# REPORT HTML / PDF
# =========================================================
def report_css():
    return """
    <style>
    body {font-family: Arial, sans-serif; margin: 24px; color: #111827; background: #F8FAFC;}
    .hero {background: linear-gradient(135deg, #0F172A 0%, #1F4E79 100%); color: white; border-radius: 20px; padding: 24px; margin-bottom: 16px;}
    .cards {display:grid; grid-template-columns: repeat(4,1fr); gap: 12px; margin-bottom: 16px;}
    .card {background:#fff; border:1px solid #E5E7EB; border-radius:16px; padding:14px 16px;}
    .label {font-size:12px; color:#667085;}
    .value {font-size:26px; font-weight:800; color:#101828; margin-top:4px;}
    .section {background:#fff; border:1px solid #E5E7EB; border-radius:16px; padding:16px 18px; margin-bottom:14px;}
    .title {font-size:18px; font-weight:800; margin-bottom:10px; color:#101828;}
    .grid2 {display:grid; grid-template-columns:1fr 1fr; gap:14px;}
    .grid1 {display:grid; grid-template-columns:1fr; gap:14px;}
    .badge {display:inline-block; padding:6px 10px; border-radius:999px; color:#fff; font-weight:700; font-size:12px;}
    ul {margin:8px 0 0 18px;}
    table.report-table {width:100%; border-collapse:collapse; font-size:13px;}
    table.report-table th, table.report-table td {border-bottom:1px solid #E5E7EB; padding:8px 10px; text-align:left;}
    table.report-table th {background:#F8FAFC;}
    .diag {font-size:14px; line-height:1.5;}
    .loss-wrap {background:#E5E7EB;border-radius:999px;height:14px;overflow:hidden;min-width:140px;}
    .loss-bar {height:14px;border-radius:999px;}
    .muted {color:#667085;font-size:12px;}
    </style>
    """

def html_risk_badge(label):
    color = RISK_COLORS.get(label, "#475467")
    return f'<span class="badge" style="background:{color};">{label}</span>'

def html_loss_bar(score):
    if pd.isna(score):
        return '<span class="muted">NA</span>'
    color = "#16A34A"
    if score >= 2.5:
        color = "#B91C1C"
    elif score >= 1.5:
        color = "#F97316"
    elif score >= 0.5:
        color = "#E3A008"
    width = max(2, min(100, float(score) / 3 * 100))
    return f'<div class="loss-wrap"><div class="loss-bar" style="width:{width}%;background:{color};"></div></div><div class="muted" style="margin-top:4px;">{score:.2f}</div>'

def coach_session_html(team_day, selected_date):
    rows = ""
    temp = team_day.copy().sort_values(["objective_loss_score","objective_loss_mean_pct"], ascending=[False, True])
    for _, r in temp.iterrows():
        rows += f"<tr><td>{r['Jugador']}</td><td>{html_risk_badge(r['risk_label'])}</td><td>{r['CMJ_pct_vs_baseline']:.1f}%</td><td>{r['RSI_mod_pct_vs_baseline']:.1f}%</td><td>{r['VMP_pct_vs_baseline']:.1f}%</td><td>{r['objective_loss_mean_pct']:.1f}%</td><td>{html_loss_bar(r['objective_loss_score'])}</td></tr>"
    bar_html = plotly_html(plot_team_objective_bar(team_day))
    risk_html = plotly_html(plot_team_risk_distribution(team_day))
    return f"""
    <html><head><meta charset="utf-8">{report_css()}</head><body>
    <div class="hero"><div style="font-size:12px;opacity:0.9;">Informe de sesión · MD-1</div><div style="font-size:32px;font-weight:900;line-height:1.15;">Estado neuromuscular del equipo</div><div style="font-size:15px;margin-top:6px;">Fecha analizada: {selected_date}</div></div>
    <div class="cards">
      <div class="card"><div class="label">Jugadores evaluados</div><div class="value">{team_day['Jugador'].nunique()}</div></div>
      <div class="card"><div class="label">Objective loss medio</div><div class="value">{team_day['objective_loss_score'].mean():.2f}</div></div>
      <div class="card"><div class="label">Pérdida media %</div><div class="value">{team_day['objective_loss_mean_pct'].mean():.1f}%</div></div>
      <div class="card"><div class="label">Readiness media</div><div class="value">{team_day['readiness_score'].mean():.0f}</div></div>
    </div>
    <div class="section"><div class="title">Lectura rápida para el entrenador</div><div class="diag">{team_interpretation(team_day)}</div></div>
    <div class="section"><div class="title">Panel visual</div><div class="grid2">{risk_html}{bar_html}</div></div>
    <div class="section"><div class="title">Resumen por jugador</div><table class="report-table"><thead><tr><th>Jugador</th><th>Riesgo</th><th>CMJ %</th><th>RSI mod %</th><th>VMP %</th><th>Pérdida media %</th><th>Loss score</th></tr></thead><tbody>{rows}</tbody></table></div>
    </body></html>
    """

def player_session_html(row, player_df, session_df):
    main, pattern, worst_metric, worst_value = infer_fatigue_profile(row)
    flags = flags_for_player(player_df, row)
    flags_html = "".join([f"<li>{f}</li>" for f in flags]) if flags else "<li>Sin flags adicionales</li>"

    rows = ""
    for m in OBJECTIVE_METRICS:
        z_val = row.get(f"{m}_z", np.nan)
        perc_val = row.get(f"{m}_historical_percentile", np.nan)
        z_txt = "NA" if pd.isna(z_val) else f"{z_val:.2f}"
        perc_txt = "NA" if pd.isna(perc_val) else f"{perc_val:.0f}"
        rows += f"<tr><td>{LABELS[m]}</td><td>{row.get(m, np.nan):.2f}</td><td>{row.get(f'{m}_baseline', np.nan):.2f}</td><td>{row.get(f'{m}_pct_vs_baseline', np.nan):.1f}%</td><td>{z_txt}</td><td>{row.get(f'{m}_severity', 'Sin referencia')}</td><td>{perc_txt}</td></tr>"

    rank_rows = ""
    for m in OBJECTIVE_METRICS:
        rk = row.get(f"{m}_team_rank", np.nan)
        rk_txt = "NA" if pd.isna(rk) else f"{rk:.0f}"
        rank_rows += f"<tr><td>{LABELS[m]}</td><td>{rk_txt}</td><td>{row.get(f'{m}_vs_team_pct', np.nan):.1f}%</td></tr>"

    radar_html = plotly_html(radar_current_vs_baseline(row))
    snapshot_html = plotly_html(radar_relative_loss(row))
    timeline_html = plotly_html(plot_objective_timeline(player_df, row['Fecha']))
    return f"""
    <html><head><meta charset="utf-8">{report_css()}</head><body>
    <div class="hero"><div style="font-size:12px;opacity:0.9;">Informe individual · Sesión específica</div><div style="font-size:32px;font-weight:900;line-height:1.15;">{row['Jugador']}</div><div style="font-size:15px;margin-top:6px;">Fecha: {pd.to_datetime(row['Fecha']).date()}</div></div>
    <div class="cards">
      <div class="card"><div class="label">Riesgo</div><div class="value" style="font-size:22px;">{row['risk_label']}</div></div>
      <div class="card"><div class="label">Loss score</div><div class="value">{row['objective_loss_score']:.2f}</div></div>
      <div class="card"><div class="label">Pérdida media %</div><div class="value">{row['objective_loss_mean_pct']:.1f}%</div></div>
      <div class="card"><div class="label">Readiness</div><div class="value">{row['readiness_score']:.0f}</div></div>
    </div>
    <div class="section"><div class="title">Diagnóstico staff</div><div class="diag"><p><b>Perfil principal:</b> {main}.</p><p><b>Patrón:</b> {pattern}.</p><p><b>Variable dominante:</b> {LABELS.get(worst_metric, 'NA')} ({'NA' if worst_value is None else f'{worst_value:.1f}%'}).</p><p>{player_comment(row)}</p></div></div>
    <div class="section"><div class="title">Flags automáticos</div><ul>{flags_html}</ul></div>
    <div class="section"><div class="title">Panel visual</div><div class="grid2">{radar_html}{snapshot_html}</div><div class="grid1">{timeline_html}</div></div>
    <div class="section"><div class="title">Detalle por variable</div><table class="report-table"><thead><tr><th>Métrica</th><th>Valor</th><th>Línea base</th><th>% vs baseline</th><th>Z-score</th><th>Estado</th><th>Percentil histórico</th></tr></thead><tbody>{rows}</tbody></table></div>
    <div class="section"><div class="title">Comparación vs equipo en la sesión</div><table class="report-table"><thead><tr><th>Métrica</th><th>Ranking sesión</th><th>% vs equipo</th></tr></thead><tbody>{rank_rows}</tbody></table></div>
    </body></html>
    """

def player_season_html(player_df, player):
    latest = player_df.iloc[-1]
    main, pattern, worst_metric, worst_value = infer_fatigue_profile(latest)
    flags = flags_for_player(player_df, latest)
    flags_html = "".join([f"<li>{f}</li>" for f in flags]) if flags else "<li>Sin flags adicionales</li>"
    summary = player_df[["Fecha","objective_loss_score","objective_loss_mean_pct","readiness_score","risk_label","trend_label"]].copy()
    summary["Fecha"] = summary["Fecha"].dt.strftime("%Y-%m-%d")
    rows = ""
    for _, r in summary.iterrows():
        rows += f"<tr><td>{r['Fecha']}</td><td>{r['objective_loss_score']:.2f}</td><td>{r['objective_loss_mean_pct']:.1f}%</td><td>{r['readiness_score']:.0f}</td><td>{r['risk_label']}</td><td>{r['trend_label']}</td></tr>"

    radar_html = plotly_html(radar_current_vs_baseline(latest))
    timeline_html = plotly_html(radar_relative_loss(latest))
    cmj_html = plotly_html(plot_metric_pct(player_df, "CMJ", latest["Fecha"]))
    rsi_html = plotly_html(plot_metric_pct(player_df, "RSI_mod", latest["Fecha"]))
    vmp_html = plotly_html(plot_metric_pct(player_df, "VMP", latest["Fecha"]))

    return f"""
    <html><head><meta charset="utf-8">{report_css()}</head><body>
    <div class="hero"><div style="font-size:12px;opacity:0.9;">Informe individual · Evolución anual</div><div style="font-size:32px;font-weight:900;line-height:1.15;">{player}</div><div style="font-size:15px;margin-top:6px;">Registros: {len(player_df)} · Última fecha: {pd.to_datetime(latest['Fecha']).date()}</div></div>
    <div class="cards">
      <div class="card"><div class="label">Riesgo actual</div><div class="value" style="font-size:22px;">{latest['risk_label']}</div></div>
      <div class="card"><div class="label">Loss score actual</div><div class="value">{latest['objective_loss_score']:.2f}</div></div>
      <div class="card"><div class="label">Readiness actual</div><div class="value">{latest['readiness_score']:.0f}</div></div>
      <div class="card"><div class="label">Tendencia actual</div><div class="value" style="font-size:22px;">{latest['trend_label']}</div></div>
    </div>
    <div class="section"><div class="title">Diagnóstico longitudinal</div><div class="diag"><p><b>Perfil principal actual:</b> {main}.</p><p><b>Patrón:</b> {pattern}.</p><p><b>Variable dominante:</b> {LABELS.get(worst_metric, 'NA')} ({'NA' if worst_value is None else f'{worst_value:.1f}%'}).</p><p>{player_comment(latest)}</p></div></div>
    <div class="section"><div class="title">Flags actuales</div><ul>{flags_html}</ul></div>
    <div class="section"><div class="title">Panel visual</div><div class="grid2">{radar_html}{timeline_html}</div><div class="grid2">{cmj_html}{rsi_html}</div><div class="grid1">{vmp_html}</div></div>
    <div class="section"><div class="title">Resumen longitudinal</div><table class="report-table"><thead><tr><th>Fecha</th><th>Loss</th><th>Pérdida %</th><th>Readiness</th><th>Riesgo</th><th>Tendencia</th></tr></thead><tbody>{rows}</tbody></table></div>
    </body></html>
    """

def report_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="SmallGrey", fontSize=9, textColor=colors.HexColor("#667085"), leading=11))
    styles.add(ParagraphStyle(name="TitleDark", fontSize=18, textColor=colors.HexColor("#0F172A"), leading=22, spaceAfter=8))
    styles.add(ParagraphStyle(name="SectionDark", fontSize=13, textColor=colors.HexColor("#0F172A"), leading=16, spaceAfter=6))
    return styles

def build_pdf_bytes_player_session(row, player_df):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.0*cm, rightMargin=1.0*cm, topMargin=1.0*cm, bottomMargin=1.0*cm)
    styles = report_styles()
    elems = []
    main, pattern, worst_metric, worst_value = infer_fatigue_profile(row)
    flags = flags_for_player(player_df, row)
    elems.append(Paragraph(f"Informe individual · {row['Jugador']}", styles["TitleDark"]))
    elems.append(Paragraph(f"Sesión: {pd.to_datetime(row['Fecha']).date()}", styles["SmallGrey"]))
    elems.append(Spacer(1, 0.2*cm))
    elems.append(Paragraph(player_comment(row), styles["BodyText"]))
    elems.append(Spacer(1, 0.25*cm))
    diag = [
        ["Riesgo", str(row["risk_label"]), "Readiness", f"{row['readiness_score']:.0f}"],
        ["Loss score", f"{row['objective_loss_score']:.2f}", "Pérdida media %", f"{row['objective_loss_mean_pct']:.1f}%"],
        ["Z-score objetivo", "NA" if pd.isna(row["objective_z_score"]) else f"{row['objective_z_score']:.2f}", "Tendencia", str(row["trend_label"])],
        ["Perfil", main, "Patrón", pattern],
        ["Variable dominante", f"{LABELS.get(worst_metric, 'NA')} ({'NA' if worst_value is None else f'{worst_value:.1f}%'})", "", ""],
    ]
    t = Table(diag, colWidths=[3.4*cm, 5.0*cm, 3.4*cm, 5.0*cm])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.whitesmoke),("GRID",(0,0),(-1,-1),0.3,colors.lightgrey),("FONTNAME",(0,0),(-1,-1),"Helvetica-Bold")]))
    elems.append(t)
    elems.append(Spacer(1, 0.25*cm))
    elems.append(Paragraph("Flags automáticos", styles["SectionDark"]))
    for f in (flags or ["Sin flags adicionales"]):
        elems.append(Paragraph(f"• {f}", styles["BodyText"]))
    elems.append(Spacer(1, 0.2*cm))
    for fig in [radar_current_vs_baseline(row), radar_relative_loss(row)]:
        rl_img = fig_to_rl_image(fig, width_cm=11.8, height_cm=6.8)
        if rl_img is not None:
            elems.append(rl_img)
    rl_img = fig_to_rl_image(plot_objective_timeline(player_df, row["Fecha"]), width_cm=24.0, height_cm=7.2)
    if rl_img is not None:
        elems.append(Spacer(1, 0.2*cm))
        elems.append(rl_img)
        elems.append(Spacer(1, 0.2*cm))
    data = [["Métrica","Valor","Baseline","% vs baseline","Z-score","Estado"]]
    for m in OBJECTIVE_METRICS:
        z_val = row.get(f"{m}_z", np.nan)
        z_txt = "NA" if pd.isna(z_val) else f"{z_val:.2f}"
        data.append([LABELS[m], f"{row.get(m, np.nan):.2f}", f"{row.get(f'{m}_baseline', np.nan):.2f}", f"{row.get(f'{m}_pct_vs_baseline', np.nan):.1f}%", z_txt, str(row.get(f"{m}_severity", "Sin referencia"))])
    t2 = Table(data, repeatRows=1)
    t2.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0F172A")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.3,colors.lightgrey),("FONTSIZE",(0,0),(-1,-1),8.4)]))
    elems.append(t2)
    doc.build(elems)
    buf.seek(0)
    return buf.getvalue()

def build_pdf_bytes_player_season(player_df, player):
    latest = player_df.iloc[-1]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.0*cm, rightMargin=1.0*cm, topMargin=1.0*cm, bottomMargin=1.0*cm)
    styles = report_styles()
    elems = []
    main, pattern, worst_metric, worst_value = infer_fatigue_profile(latest)
    flags = flags_for_player(player_df, latest)
    elems.append(Paragraph(f"Informe anual · {player}", styles["TitleDark"]))
    elems.append(Paragraph(f"Registros: {len(player_df)} · Última fecha: {pd.to_datetime(latest['Fecha']).date()}", styles["SmallGrey"]))
    elems.append(Spacer(1, 0.2*cm))
    diag = [
        ["Riesgo actual", str(latest["risk_label"]), "Readiness", f"{latest['readiness_score']:.0f}"],
        ["Loss score", f"{latest['objective_loss_score']:.2f}", "Pérdida media %", f"{latest['objective_loss_mean_pct']:.1f}%"],
        ["Z-score objetivo", "NA" if pd.isna(latest["objective_z_score"]) else f"{latest['objective_z_score']:.2f}", "Tendencia", str(latest["trend_label"])],
        ["Perfil", main, "Patrón", pattern],
        ["Variable dominante", f"{LABELS.get(worst_metric, 'NA')} ({'NA' if worst_value is None else f'{worst_value:.1f}%'})", "", ""],
    ]
    t = Table(diag, colWidths=[3.4*cm, 5.0*cm, 3.4*cm, 5.0*cm])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.whitesmoke),("GRID",(0,0),(-1,-1),0.3,colors.lightgrey),("FONTNAME",(0,0),(-1,-1),"Helvetica-Bold")]))
    elems.append(t)
    elems.append(Spacer(1, 0.2*cm))
    for f in (flags or ["Sin flags adicionales"]):
        elems.append(Paragraph(f"• {f}", styles["BodyText"]))
    elems.append(Spacer(1, 0.2*cm))
    for fig in [radar_current_vs_baseline(latest), radar_relative_loss(latest), plot_metric_pct(player_df, "CMJ", latest["Fecha"]), plot_metric_pct(player_df, "RSI_mod", latest["Fecha"]), plot_metric_pct(player_df, "VMP", latest["Fecha"])]:
        rl_img = fig_to_rl_image(fig, width_cm=11.8, height_cm=6.5)
        if rl_img is not None:
            elems.append(rl_img)
            elems.append(Spacer(1, 0.12*cm))
    data = [["Fecha","Loss","Pérdida %","Readiness","Riesgo","Tendencia"]]
    temp = player_df[["Fecha","objective_loss_score","objective_loss_mean_pct","readiness_score","risk_label","trend_label"]].copy()
    temp["Fecha"] = temp["Fecha"].dt.strftime("%Y-%m-%d")
    for _, r in temp.iterrows():
        data.append([str(r["Fecha"]), f"{r['objective_loss_score']:.2f}", f"{r['objective_loss_mean_pct']:.1f}%", f"{r['readiness_score']:.0f}", str(r["risk_label"]), str(r["trend_label"])])
    t2 = Table(data, repeatRows=1)
    t2.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0F172A")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.3,colors.lightgrey),("FONTSIZE",(0,0),(-1,-1),8.2)]))
    elems.append(t2)
    doc.build(elems)
    buf.seek(0)
    return buf.getvalue()

def build_pdf_bytes_team_session(team_day, selected_date):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.0*cm, rightMargin=1.0*cm, topMargin=1.0*cm, bottomMargin=1.0*cm)
    styles = report_styles()
    elems = []
    elems.append(Paragraph("Informe de sesión · MD-1", styles["TitleDark"]))
    elems.append(Paragraph(f"Fecha analizada: {selected_date}", styles["SmallGrey"]))
    elems.append(Spacer(1, 0.2*cm))
    elems.append(Paragraph(team_interpretation(team_day), styles["BodyText"]))
    elems.append(Spacer(1, 0.2*cm))
    for fig in [plot_team_risk_distribution(team_day), plot_team_objective_bar(team_day)]:
        rl_img = fig_to_rl_image(fig, width_cm=12.0, height_cm=7.0)
        if rl_img is not None:
            elems.append(rl_img)
            elems.append(Spacer(1, 0.15*cm))
    data = [["Jugador","Riesgo","CMJ %","RSI %","VMP %","Pérdida %","Loss score"]]
    temp = team_day.copy().sort_values(["objective_loss_score","objective_loss_mean_pct"], ascending=[False, True])
    for _, r in temp.iterrows():
        data.append([str(r["Jugador"]), str(r["risk_label"]), f"{r['CMJ_pct_vs_baseline']:.1f}%", f"{r['RSI_mod_pct_vs_baseline']:.1f}%", f"{r['VMP_pct_vs_baseline']:.1f}%", f"{r['objective_loss_mean_pct']:.1f}%", f"{r['objective_loss_score']:.2f}"])
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#0F172A")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.3,colors.lightgrey),("FONTSIZE",(0,0),(-1,-1),8.2)]))
    elems.append(t)
    doc.build(elems)
    buf.seek(0)
    return buf.getvalue()


# =========================================================
# TESTS DE PRETEMPORADA / TEMPORADA
# =========================================================
TEST_CONTEXTS = ["Profesional", "Semi-profesional", "Amateur"]
TEST_POSITIONS = ["Portero", "Central", "Lateral", "Mediocentro", "Delantero"]
TEST_BLOCKS = ["Salto", "Fuerza", "Aceleración", "Velocidad", "Capacidad intermitente", "RSA"]
TEST_DEFAULT_ELITE_SCORE = 9.5

TESTS_SQL = """
-- =========================================================
-- MÓDULO TESTS · Supabase SQL
-- Ejecuta este script en Supabase SQL Editor.
-- =========================================================
create extension if not exists pgcrypto;

create table if not exists public.test_sessions (
  id uuid primary key default gen_random_uuid(),
  fecha date not null,
  nombre_sesion text not null,
  contexto text not null check (contexto in ('Profesional','Semi-profesional','Amateur')),
  tests jsonb default '[]'::jsonb,
  notas text,
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now()
);

create table if not exists public.test_player_context (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.test_sessions(id) on delete cascade,
  jugador text not null,
  posicion text,
  edad double precision,
  peso double precision,
  sexo text,
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now(),
  unique(session_id, jugador)
);

create table if not exists public.test_results (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.test_sessions(id) on delete cascade,
  fecha date not null,
  jugador text not null,
  posicion text,
  contexto text not null,
  test_bloque text not null,
  variable text not null,
  valor double precision,
  unidad text,
  disponible boolean default true,
  peso_original double precision,
  peso_usado double precision,
  nota_variable double precision,
  clasificacion text,
  fuente text default 'app',
  updated_at timestamp with time zone default now(),
  unique(session_id, jugador, test_bloque, variable)
);

create table if not exists public.test_scores (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.test_sessions(id) on delete cascade,
  fecha date not null,
  jugador text not null,
  posicion text,
  contexto text not null,
  capacidad text not null,
  nota_final double precision,
  clasificacion text,
  variables_usadas integer,
  variables_esperadas integer,
  updated_at timestamp with time zone default now(),
  unique(session_id, jugador, capacidad)
);

create table if not exists public.elite_references (
  id bigint generated always as identity primary key,
  contexto text not null,
  capacidad text not null,
  variable text not null,
  unidad text,
  direction text not null,
  elite_value double precision,
  editable_notes text,
  updated_at timestamp with time zone default now(),
  unique(contexto, capacidad, variable)
);

alter table public.test_sessions enable row level security;
alter table public.test_player_context enable row level security;
alter table public.test_results enable row level security;
alter table public.test_scores enable row level security;
alter table public.elite_references enable row level security;

drop policy if exists "test_sessions_select" on public.test_sessions;
create policy "test_sessions_select" on public.test_sessions for select using (true);
drop policy if exists "test_sessions_insert" on public.test_sessions;
create policy "test_sessions_insert" on public.test_sessions for insert with check (true);
drop policy if exists "test_sessions_update" on public.test_sessions;
create policy "test_sessions_update" on public.test_sessions for update using (true) with check (true);
drop policy if exists "test_sessions_delete" on public.test_sessions;
create policy "test_sessions_delete" on public.test_sessions for delete using (true);

drop policy if exists "test_player_context_select" on public.test_player_context;
create policy "test_player_context_select" on public.test_player_context for select using (true);
drop policy if exists "test_player_context_insert" on public.test_player_context;
create policy "test_player_context_insert" on public.test_player_context for insert with check (true);
drop policy if exists "test_player_context_update" on public.test_player_context;
create policy "test_player_context_update" on public.test_player_context for update using (true) with check (true);
drop policy if exists "test_player_context_delete" on public.test_player_context;
create policy "test_player_context_delete" on public.test_player_context for delete using (true);

drop policy if exists "test_results_select" on public.test_results;
create policy "test_results_select" on public.test_results for select using (true);
drop policy if exists "test_results_insert" on public.test_results;
create policy "test_results_insert" on public.test_results for insert with check (true);
drop policy if exists "test_results_update" on public.test_results;
create policy "test_results_update" on public.test_results for update using (true) with check (true);
drop policy if exists "test_results_delete" on public.test_results;
create policy "test_results_delete" on public.test_results for delete using (true);

drop policy if exists "test_scores_select" on public.test_scores;
create policy "test_scores_select" on public.test_scores for select using (true);
drop policy if exists "test_scores_insert" on public.test_scores;
create policy "test_scores_insert" on public.test_scores for insert with check (true);
drop policy if exists "test_scores_update" on public.test_scores;
create policy "test_scores_update" on public.test_scores for update using (true) with check (true);
drop policy if exists "test_scores_delete" on public.test_scores;
create policy "test_scores_delete" on public.test_scores for delete using (true);

drop policy if exists "elite_references_select" on public.elite_references;
create policy "elite_references_select" on public.elite_references for select using (true);
drop policy if exists "elite_references_insert" on public.elite_references;
create policy "elite_references_insert" on public.elite_references for insert with check (true);
drop policy if exists "elite_references_update" on public.elite_references;
create policy "elite_references_update" on public.elite_references for update using (true) with check (true);
drop policy if exists "elite_references_delete" on public.elite_references;
create policy "elite_references_delete" on public.elite_references for delete using (true);

NOTIFY pgrst, 'reload schema';
"""

# direction: "higher" = más alto es mejor; "lower" = más bajo es mejor; "target" = valor objetivo/rango esperado.
TEST_VARIABLES = {
    "Salto": {
        "input_columns": ["CMJ altura", "RSI mod", "Potencia relativa CMJ"],
        "variables": {
            "CMJ altura": {"weight": 40, "unit": "cm", "direction": "higher"},
            "RSI mod": {"weight": 40, "unit": "u.a.", "direction": "higher"},
            "Potencia relativa CMJ": {"weight": 20, "unit": "W/kg", "direction": "higher"},
        },
    },
    "Fuerza": {
        "input_columns": ["1RM absoluta", "1RM relativa", "L0", "L0 relativa", "Área C-V", "V0 C-V"],
        "variables": {
            "1RM relativa": {"weight": 30, "unit": "kg/kg", "direction": "higher"},
            "L0 relativa": {"weight": 25, "unit": "kg/kg", "direction": "higher"},
            "Área C-V": {"weight": 25, "unit": "u.a.", "direction": "higher"},
            "V0 C-V": {"weight": 10, "unit": "m/s", "direction": "higher"},
            "1RM absoluta": {"weight": 10, "unit": "kg", "direction": "higher"},
        },
    },
    "Aceleración": {
        "input_columns": ["0-5 m", "0-10 m", "F0 rel.", "RFmax", "Pmax rel."],
        "variables": {
            "0-5 m": {"weight": 25, "unit": "s", "direction": "lower"},
            "0-10 m": {"weight": 30, "unit": "s", "direction": "lower"},
            "F0 rel.": {"weight": 20, "unit": "N/kg", "direction": "higher"},
            "RFmax": {"weight": 15, "unit": "%", "direction": "higher"},
            "Pmax rel.": {"weight": 10, "unit": "W/kg", "direction": "higher"},
        },
    },
    "Velocidad": {
        "input_columns": ["Velocidad máxima", "20 m", "30 m", "20-30 m", "V0", "0-30 m", "Pmax rel."],
        "variables": {
            "Velocidad máxima": {"weight": 35, "unit": "m/s", "direction": "higher"},
            "20-30 m": {"weight": 25, "unit": "s", "direction": "lower"},
            "V0": {"weight": 20, "unit": "m/s", "direction": "higher"},
            "0-30 m": {"weight": 10, "unit": "s", "direction": "lower"},
            "Pmax rel.": {"weight": 10, "unit": "W/kg", "direction": "higher"},
        },
    },
    "Capacidad intermitente": {
        "input_columns": ["VIFT", "VO2max estimado", "Distancia total 30-15", "FC recuperación 1'", "RPE final", "FC máxima alcanzada (%)"],
        "variables": {
            "VIFT": {"weight": 40, "unit": "km/h", "direction": "higher"},
            "VO2max estimado": {"weight": 20, "unit": "ml/kg/min", "direction": "higher"},
            "Distancia total 30-15": {"weight": 15, "unit": "m", "direction": "higher"},
            "FC recuperación 1'": {"weight": 15, "unit": "ppm", "direction": "higher"},
            "RPE final": {"weight": 5, "unit": "0-10", "direction": "target"},
            "FC máxima alcanzada (%)": {"weight": 5, "unit": "%", "direction": "higher"},
        },
    },
    "RSA": {
        "input_columns": ["RSA sprint 1", "RSA sprint 2", "RSA sprint 3", "RSA sprint 4", "RSA sprint 5", "RSA sprint 6", "Tiempo medio RSA", "% decremento RSA", "Mejor sprint RSA", "Peor sprint RSA", "Tiempo total RSA"],
        "variables": {
            "Tiempo medio RSA": {"weight": 35, "unit": "s", "direction": "lower"},
            "% decremento RSA": {"weight": 25, "unit": "%", "direction": "lower"},
            "Mejor sprint RSA": {"weight": 20, "unit": "s", "direction": "lower"},
            "Peor sprint RSA": {"weight": 10, "unit": "s", "direction": "lower"},
            "Tiempo total RSA": {"weight": 10, "unit": "s", "direction": "lower"},
        },
    },
}

# Valores por categoría: excellent, good, acceptable, low. La categoría bajo queda por debajo/encima de low según direction.
# Para higher: excellent >= e, good >= g, acceptable >= a, betterable >= l.
# Para lower: excellent <= e, good <= g, acceptable <= a, betterable <= l.
TEST_THRESHOLDS = {
    "Profesional": {
        "0-5 m": {"direction":"lower", "excellent":1.00, "good":1.05, "acceptable":1.10, "low":1.15},
        "0-10 m": {"direction":"lower", "excellent":1.72, "good":1.80, "acceptable":1.88, "low":1.95},
        "F0 rel.": {"direction":"higher", "excellent":8.6, "good":8.2, "acceptable":7.8, "low":7.4},
        "RFmax": {"direction":"higher", "excellent":48.0, "good":46.5, "acceptable":45.0, "low":43.5},
        "Pmax rel.": {"direction":"higher", "excellent":20.0, "good":18.8, "acceptable":17.8, "low":16.8},
        "Velocidad máxima": {"direction":"higher", "excellent":9.5, "good":9.1, "acceptable":8.7, "low":8.3},
        "20-30 m": {"direction":"lower", "excellent":1.08, "good":1.13, "acceptable":1.18, "low":1.24},
        "V0": {"direction":"higher", "excellent":9.5, "good":9.1, "acceptable":8.7, "low":8.3},
        "0-30 m": {"direction":"lower", "excellent":4.05, "good":4.20, "acceptable":4.35, "low":4.50},
        "CMJ altura": {"direction":"higher", "excellent":50.0, "good":45.0, "acceptable":40.0, "low":35.0},
        "RSI mod": {"direction":"higher", "excellent":0.80, "good":0.65, "acceptable":0.55, "low":0.47},
        "Potencia relativa CMJ": {"direction":"higher", "excellent":55.0, "good":50.0, "acceptable":45.0, "low":40.0},
        "1RM relativa": {"direction":"higher", "excellent":2.2, "good":1.9, "acceptable":1.6, "low":1.3},
        "L0 relativa": {"direction":"higher", "excellent":2.4, "good":2.1, "acceptable":1.8, "low":1.5},
        "Área C-V": {"direction":"higher", "excellent":220, "good":190, "acceptable":160, "low":130},
        "V0 C-V": {"direction":"higher", "excellent":2.8, "good":2.5, "acceptable":2.2, "low":1.9},
        "1RM absoluta": {"direction":"higher", "excellent":170, "good":145, "acceptable":120, "low":100},
        "VIFT": {"direction":"higher", "excellent":22.5, "good":21.5, "acceptable":20.5, "low":19.5},
        "VO2max estimado": {"direction":"higher", "excellent":60, "good":57, "acceptable":54, "low":50},
        "Distancia total 30-15": {"direction":"higher", "excellent":3800, "good":3400, "acceptable":3000, "low":2600},
        "FC recuperación 1'": {"direction":"higher", "excellent":35, "good":30, "acceptable":25, "low":20},
        "FC máxima alcanzada (%)": {"direction":"higher", "excellent":95, "good":90, "acceptable":88, "low":85},
        "Tiempo medio RSA": {"direction":"lower", "excellent":4.25, "good":4.40, "acceptable":4.55, "low":4.70},
        "% decremento RSA": {"direction":"lower", "excellent":3.0, "good":5.0, "acceptable":7.0, "low":9.0},
        "Mejor sprint RSA": {"direction":"lower", "excellent":4.10, "good":4.25, "acceptable":4.40, "low":4.55},
        "Peor sprint RSA": {"direction":"lower", "excellent":4.45, "good":4.65, "acceptable":4.85, "low":5.05},
        "Tiempo total RSA": {"direction":"lower", "excellent":25.5, "good":26.4, "acceptable":27.3, "low":28.2},
    },
    "Semi-profesional": {
        "0-5 m": {"direction":"lower", "excellent":1.05, "good":1.10, "acceptable":1.15, "low":1.20},
        "0-10 m": {"direction":"lower", "excellent":1.80, "good":1.88, "acceptable":1.96, "low":2.05},
        "F0 rel.": {"direction":"higher", "excellent":8.2, "good":7.8, "acceptable":7.4, "low":7.0},
        "RFmax": {"direction":"higher", "excellent":46.5, "good":45.0, "acceptable":43.5, "low":42.0},
        "Pmax rel.": {"direction":"higher", "excellent":18.8, "good":17.8, "acceptable":16.8, "low":15.8},
        "Velocidad máxima": {"direction":"higher", "excellent":9.1, "good":8.8, "acceptable":8.5, "low":8.2},
        "20-30 m": {"direction":"lower", "excellent":1.12, "good":1.18, "acceptable":1.24, "low":1.30},
        "V0": {"direction":"higher", "excellent":9.2, "good":8.9, "acceptable":8.6, "low":8.3},
        "0-30 m": {"direction":"lower", "excellent":4.20, "good":4.35, "acceptable":4.50, "low":4.65},
        "CMJ altura": {"direction":"higher", "excellent":45.0, "good":40.0, "acceptable":36.0, "low":32.0},
        "RSI mod": {"direction":"higher", "excellent":0.70, "good":0.60, "acceptable":0.50, "low":0.42},
        "Potencia relativa CMJ": {"direction":"higher", "excellent":50.0, "good":45.0, "acceptable":40.0, "low":35.0},
        "1RM relativa": {"direction":"higher", "excellent":1.9, "good":1.6, "acceptable":1.3, "low":1.1},
        "L0 relativa": {"direction":"higher", "excellent":2.1, "good":1.8, "acceptable":1.5, "low":1.3},
        "Área C-V": {"direction":"higher", "excellent":190, "good":160, "acceptable":130, "low":110},
        "V0 C-V": {"direction":"higher", "excellent":2.6, "good":2.3, "acceptable":2.0, "low":1.8},
        "1RM absoluta": {"direction":"higher", "excellent":145, "good":120, "acceptable":100, "low":80},
        "VIFT": {"direction":"higher", "excellent":21.5, "good":20.5, "acceptable":19.5, "low":18.5},
        "VO2max estimado": {"direction":"higher", "excellent":57, "good":54, "acceptable":51, "low":47},
        "Distancia total 30-15": {"direction":"higher", "excellent":3350, "good":3000, "acceptable":2650, "low":2300},
        "FC recuperación 1'": {"direction":"higher", "excellent":32, "good":27, "acceptable":22, "low":17},
        "FC máxima alcanzada (%)": {"direction":"higher", "excellent":95, "good":90, "acceptable":88, "low":85},
        "Tiempo medio RSA": {"direction":"lower", "excellent":4.40, "good":4.55, "acceptable":4.75, "low":4.95},
        "% decremento RSA": {"direction":"lower", "excellent":4.0, "good":6.0, "acceptable":8.0, "low":10.0},
        "Mejor sprint RSA": {"direction":"lower", "excellent":4.25, "good":4.40, "acceptable":4.60, "low":4.80},
        "Peor sprint RSA": {"direction":"lower", "excellent":4.65, "good":4.85, "acceptable":5.05, "low":5.25},
        "Tiempo total RSA": {"direction":"lower", "excellent":26.4, "good":27.3, "acceptable":28.5, "low":29.7},
    },
    "Amateur": {
        "0-5 m": {"direction":"lower", "excellent":1.10, "good":1.15, "acceptable":1.22, "low":1.28},
        "0-10 m": {"direction":"lower", "excellent":1.90, "good":2.00, "acceptable":2.10, "low":2.20},
        "F0 rel.": {"direction":"higher", "excellent":7.9, "good":7.5, "acceptable":7.1, "low":6.7},
        "RFmax": {"direction":"higher", "excellent":45.5, "good":44.0, "acceptable":42.5, "low":41.0},
        "Pmax rel.": {"direction":"higher", "excellent":17.6, "good":16.5, "acceptable":15.5, "low":14.5},
        "Velocidad máxima": {"direction":"higher", "excellent":8.8, "good":8.5, "acceptable":8.2, "low":7.9},
        "20-30 m": {"direction":"lower", "excellent":1.18, "good":1.24, "acceptable":1.31, "low":1.38},
        "V0": {"direction":"higher", "excellent":8.9, "good":8.6, "acceptable":8.3, "low":8.0},
        "0-30 m": {"direction":"lower", "excellent":4.35, "good":4.55, "acceptable":4.75, "low":4.95},
        "CMJ altura": {"direction":"higher", "excellent":40.0, "good":36.0, "acceptable":32.0, "low":28.0},
        "RSI mod": {"direction":"higher", "excellent":0.60, "good":0.50, "acceptable":0.42, "low":0.35},
        "Potencia relativa CMJ": {"direction":"higher", "excellent":45.0, "good":40.0, "acceptable":35.0, "low":30.0},
        "1RM relativa": {"direction":"higher", "excellent":1.6, "good":1.3, "acceptable":1.1, "low":0.9},
        "L0 relativa": {"direction":"higher", "excellent":1.8, "good":1.5, "acceptable":1.3, "low":1.1},
        "Área C-V": {"direction":"higher", "excellent":160, "good":130, "acceptable":110, "low":90},
        "V0 C-V": {"direction":"higher", "excellent":2.4, "good":2.1, "acceptable":1.8, "low":1.6},
        "1RM absoluta": {"direction":"higher", "excellent":120, "good":100, "acceptable":80, "low":60},
        "VIFT": {"direction":"higher", "excellent":20.5, "good":19.5, "acceptable":18.5, "low":17.5},
        "VO2max estimado": {"direction":"higher", "excellent":54, "good":51, "acceptable":48, "low":44},
        "Distancia total 30-15": {"direction":"higher", "excellent":3000, "good":2650, "acceptable":2300, "low":2000},
        "FC recuperación 1'": {"direction":"higher", "excellent":28, "good":23, "acceptable":18, "low":13},
        "FC máxima alcanzada (%)": {"direction":"higher", "excellent":93, "good":88, "acceptable":85, "low":80},
        "Tiempo medio RSA": {"direction":"lower", "excellent":4.60, "good":4.80, "acceptable":5.00, "low":5.20},
        "% decremento RSA": {"direction":"lower", "excellent":5.0, "good":7.0, "acceptable":9.0, "low":11.0},
        "Mejor sprint RSA": {"direction":"lower", "excellent":4.40, "good":4.60, "acceptable":4.80, "low":5.00},
        "Peor sprint RSA": {"direction":"lower", "excellent":4.90, "good":5.10, "acceptable":5.35, "low":5.60},
        "Tiempo total RSA": {"direction":"lower", "excellent":27.6, "good":28.8, "acceptable":30.0, "low":31.2},
    }
}

TEST_COLUMN_ALIASES = {
    "Jugador": ["jugador", "nombre", "player", "name"],
    "Posicion": ["posicion", "posición", "position"],
    "Edad": ["edad", "age"],
    "Peso": ["peso", "peso corporal", "peso_corporal", "weight"],
    "Sexo": ["sexo", "sex", "genero", "género"],
    "CMJ altura": ["cmj", "cmj altura", "altura cmj", "salto"],
    "RSI mod": ["rsi", "rsi mod", "rsi_mod", "rsimod", "rsi modificado"],
    "Potencia relativa CMJ": ["potencia relativa cmj", "pot rel cmj", "potencia relativa", "w/kg cmj"],
    "1RM absoluta": ["1rm", "1rm absoluta", "1rm estimada", "1rm sentadilla"],
    "1RM relativa": ["1rm relativa", "1rm rel", "1rm kg/kg"],
    "L0": ["l0", "l0 absoluta"],
    "L0 relativa": ["l0 relativa", "l0 rel", "l0 kg/kg"],
    "Área C-V": ["area c-v", "área c-v", "area cv", "área cv", "auc", "area bajo la pendiente"],
    "V0 C-V": ["v0 c-v", "v0 cv", "v0 sentadilla"],
    "0-5 m": ["0-5", "0-5 m", "t5", "5m", "tiempo 5m"],
    "0-10 m": ["0-10", "0-10 m", "t10", "10m", "tiempo 10m"],
    "20 m": ["20m", "20 m", "t20", "0-20 m"],
    "30 m": ["30m", "30 m", "t30", "0-30 m"],
    "0-30 m": ["0-30", "0-30 m", "t30", "30m", "30 m"],
    "20-30 m": ["20-30", "20-30 m", "tramo 20-30"],
    "Velocidad máxima": ["velocidad maxima", "velocidad máxima", "vmax", "max speed", "vel max"],
    "V0": ["v0", "v0 horizontal"],
    "F0 rel.": ["f0", "f0 rel", "f0 rel.", "f0 horizontal", "f0 n/kg"],
    "RFmax": ["rfmax", "rf max", "rfmax %"],
    "Pmax rel.": ["pmax", "pmax rel", "pmax w/kg", "potencia max sprint"],
    "VIFT": ["vift", "vift 30-15", "30-15 vift"],
    "VO2max estimado": ["vo2max", "vo2 max", "vo2max estimado", "vo2 estimado"],
    "Distancia total 30-15": ["distancia total 30-15", "distancia total", "distancia 30-15"],
    "FC recuperación 1'": ["fc recuperacion 1", "fc recuperación 1", "fc rec 1", "recuperacion 1", "recuperación 1"],
    "RPE final": ["rpe final", "rpe", "rpe 30-15"],
    "FC máxima alcanzada (%)": ["fc maxima", "fc máxima", "fc max", "fc max %", "fc máxima alcanzada (%)"],
    "RSA sprint 1": ["rsa sprint 1", "sprint 1", "rsa1", "s1"],
    "RSA sprint 2": ["rsa sprint 2", "sprint 2", "rsa2", "s2"],
    "RSA sprint 3": ["rsa sprint 3", "sprint 3", "rsa3", "s3"],
    "RSA sprint 4": ["rsa sprint 4", "sprint 4", "rsa4", "s4"],
    "RSA sprint 5": ["rsa sprint 5", "sprint 5", "rsa5", "s5"],
    "RSA sprint 6": ["rsa sprint 6", "sprint 6", "rsa6", "s6"],
}


def test_norm_col(c):
    s = str(c).strip().lower()
    s = s.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")
    s = re.sub(r"[^a-z0-9%]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize_tests_dataframe_columns(df):
    if df is None or df.empty:
        return df
    lookup = {}
    for canonical, aliases in TEST_COLUMN_ALIASES.items():
        for alias in aliases + [canonical]:
            lookup[test_norm_col(alias)] = canonical
    ren = {}
    for c in df.columns:
        n = test_norm_col(c)
        if n in lookup:
            ren[c] = lookup[n]
    return df.rename(columns=ren)


def test_float(x):
    if pd.isna(x):
        return np.nan
    s = str(x).strip().replace("%", "").replace(",", ".")
    if s == "" or s.lower() in ["nan", "none", "-", "—"]:
        return np.nan
    try:
        return float(s)
    except Exception:
        return np.nan


def test_classification_from_score(score):
    if pd.isna(score):
        return "Sin dato"
    if score >= 9:
        return "Excelente"
    if score >= 7:
        return "Bueno"
    if score >= 5:
        return "Aceptable"
    if score >= 3:
        return "Mejorable"
    return "Bajo"


def _interp_score(v, x0, x1, y0, y1):
    if x0 == x1:
        return y1
    t = (v - x0) / (x1 - x0)
    t = float(np.clip(t, 0, 1))
    return y0 + t * (y1 - y0)


def score_rpe_final(value):
    v = test_float(value)
    if pd.isna(v):
        return np.nan
    if v < 0:
        return np.nan
    # En un test máximo, una RPE 8-10 valida mejor el esfuerzo. No se interpreta como mejor forma física.
    if 8 <= v <= 10:
        return float(np.clip(7 + (v - 8) / 2 * 3, 7, 10))
    if 6 <= v < 8:
        return float(_interp_score(v, 6, 8, 5, 7))
    if 4 <= v < 6:
        return float(_interp_score(v, 4, 6, 3, 5))
    return 2.0


def score_variable_test(value, contexto, variable):
    v = test_float(value)
    if pd.isna(v):
        return np.nan
    if variable == "RPE final":
        return score_rpe_final(v)
    th = TEST_THRESHOLDS.get(contexto, TEST_THRESHOLDS["Semi-profesional"]).get(variable)
    if not th:
        return np.nan
    direction = th.get("direction", "higher")
    e, g, a, l = th["excellent"], th["good"], th["acceptable"], th["low"]
    if direction == "higher":
        if v >= e:
            width = max(abs(e - g), 1e-9)
            return float(np.clip(9 + (v - e) / width, 9, 10))
        if v >= g:
            return float(_interp_score(v, g, e, 7, 8.9))
        if v >= a:
            return float(_interp_score(v, a, g, 5, 6.9))
        if v >= l:
            return float(_interp_score(v, l, a, 3, 4.9))
        width = max(abs(a - l), 1e-9)
        return float(np.clip(2.9 - (l - v) / width * 1.9, 1, 2.9))
    else:
        if v <= e:
            width = max(abs(g - e), 1e-9)
            return float(np.clip(9 + (e - v) / width, 9, 10))
        if v <= g:
            return float(_interp_score(v, e, g, 8.9, 7))
        if v <= a:
            return float(_interp_score(v, g, a, 6.9, 5))
        if v <= l:
            return float(_interp_score(v, a, l, 4.9, 3))
        width = max(abs(l - a), 1e-9)
        return float(np.clip(2.9 - (v - l) / width * 1.9, 1, 2.9))


def estimate_vo2max_3015(vift, age, weight, sex):
    vift = test_float(vift); age = test_float(age); weight = test_float(weight)
    if pd.isna(vift) or pd.isna(age) or pd.isna(weight):
        return np.nan
    s = str(sex).strip().lower() if not pd.isna(sex) else ""
    if s in ["hombre", "masculino", "varon", "varón", "m", "male", "1"]:
        g = 1
    elif s in ["mujer", "femenino", "f", "female", "2"]:
        g = 2
    else:
        return np.nan
    return float(28.3 - 2.15*g - 0.741*age - 0.0357*weight + 0.0586*(age*vift) + 1.03*vift)


def derive_test_variables(row):
    r = dict(row)
    peso = test_float(r.get("Peso"))
    # Fuerza: derivadas relativas y área si no se introducen.
    one_rm = test_float(r.get("1RM absoluta"))
    if pd.isna(test_float(r.get("1RM relativa"))) and pd.notna(one_rm) and pd.notna(peso) and peso > 0:
        r["1RM relativa"] = one_rm / peso
    l0 = test_float(r.get("L0"))
    if pd.isna(test_float(r.get("L0 relativa"))) and pd.notna(l0) and pd.notna(peso) and peso > 0:
        r["L0 relativa"] = l0 / peso
    v0cv = test_float(r.get("V0 C-V"))
    if pd.isna(test_float(r.get("Área C-V"))) and pd.notna(l0) and pd.notna(v0cv):
        r["Área C-V"] = (l0 * v0cv) / 2.0
    # Velocidad: 20-30 y 0-30 si vienen tiempos acumulados.
    t20 = test_float(r.get("20 m")); t30 = test_float(r.get("30 m"))
    if pd.isna(test_float(r.get("20-30 m"))) and pd.notna(t20) and pd.notna(t30):
        r["20-30 m"] = t30 - t20
    if pd.isna(test_float(r.get("0-30 m"))) and pd.notna(t30):
        r["0-30 m"] = t30
    # 30-15: VO2max estimado si falta.
    if pd.isna(test_float(r.get("VO2max estimado"))):
        r["VO2max estimado"] = estimate_vo2max_3015(r.get("VIFT"), r.get("Edad"), r.get("Peso"), r.get("Sexo"))
    # RSA: derivadas desde 6 sprints.
    sprints = [test_float(r.get(f"RSA sprint {i}")) for i in range(1, 7)]
    valid_sprints = [x for x in sprints if pd.notna(x) and x > 0]
    if len(valid_sprints) == 6:
        best = min(valid_sprints); worst = max(valid_sprints); total = sum(valid_sprints); mean = total / 6.0
        if pd.isna(test_float(r.get("Mejor sprint RSA"))):
            r["Mejor sprint RSA"] = best
        if pd.isna(test_float(r.get("Peor sprint RSA"))):
            r["Peor sprint RSA"] = worst
        if pd.isna(test_float(r.get("Tiempo total RSA"))):
            r["Tiempo total RSA"] = total
        if pd.isna(test_float(r.get("Tiempo medio RSA"))):
            r["Tiempo medio RSA"] = mean
        if pd.isna(test_float(r.get("% decremento RSA"))):
            r["% decremento RSA"] = ((total / (best * 6.0)) - 1.0) * 100.0 if best > 0 else np.nan
    return r


def compute_player_test_scores(input_df, session, selected_blocks, available_variables_by_block):
    if input_df is None or input_df.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    contexto = session.get("contexto", "Semi-profesional")
    fecha = pd.to_datetime(session.get("fecha", pd.Timestamp.today())).date()
    rows_results, rows_scores, rows_context = [], [], []
    for _, row in input_df.iterrows():
        derived = derive_test_variables(row)
        jugador = str(derived.get("Jugador", "")).strip()
        if not jugador or jugador.lower() in ["nan", "none"]:
            continue
        posicion = str(derived.get("Posicion", derived.get("Posición", ""))).strip()
        if posicion.lower() in ["nan", "none"]:
            posicion = None
        rows_context.append({
            "session_id": session["id"], "jugador": jugador, "posicion": posicion,
            "edad": None if pd.isna(test_float(derived.get("Edad"))) else float(test_float(derived.get("Edad"))),
            "peso": None if pd.isna(test_float(derived.get("Peso"))) else float(test_float(derived.get("Peso"))),
            "sexo": None if pd.isna(derived.get("Sexo")) else str(derived.get("Sexo")),
            "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        })
        for block in selected_blocks:
            block_conf = TEST_VARIABLES.get(block, {})
            variables_conf = block_conf.get("variables", {})
            selected_vars = available_variables_by_block.get(block, list(variables_conf.keys()))
            scored = []
            total_original_weight = sum(variables_conf[v]["weight"] for v in selected_vars if v in variables_conf and pd.notna(test_float(derived.get(v))))
            for var in selected_vars:
                if var not in variables_conf:
                    continue
                value = test_float(derived.get(var))
                if pd.isna(value):
                    continue
                original_weight = float(variables_conf[var]["weight"])
                used_weight = original_weight / total_original_weight * 100.0 if total_original_weight > 0 else np.nan
                note = score_variable_test(value, contexto, var)
                cls = test_classification_from_score(note)
                scored.append((note, used_weight))
                rows_results.append({
                    "session_id": session["id"], "fecha": str(fecha), "jugador": jugador, "posicion": posicion,
                    "contexto": contexto, "test_bloque": block, "variable": var, "valor": float(value),
                    "unidad": variables_conf[var].get("unit"), "disponible": True,
                    "peso_original": original_weight, "peso_usado": None if pd.isna(used_weight) else float(used_weight),
                    "nota_variable": None if pd.isna(note) else float(note), "clasificacion": cls,
                    "fuente": "app", "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                })
            if scored:
                final_note = float(np.nansum([n * (w/100.0) for n, w in scored if pd.notna(n) and pd.notna(w)]))
                rows_scores.append({
                    "session_id": session["id"], "fecha": str(fecha), "jugador": jugador, "posicion": posicion,
                    "contexto": contexto, "capacidad": block, "nota_final": final_note,
                    "clasificacion": test_classification_from_score(final_note),
                    "variables_usadas": len(scored), "variables_esperadas": len(selected_vars),
                    "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                })
    return pd.DataFrame(rows_results), pd.DataFrame(rows_scores), pd.DataFrame(rows_context)


def load_test_sessions():
    try:
        res = get_supabase().table("test_sessions").select("*").order("fecha", desc=False).execute()
        data = res.data if getattr(res, "data", None) else []
        df = pd.DataFrame(data)
        if df.empty:
            return pd.DataFrame(columns=["id", "fecha", "nombre_sesion", "contexto", "tests", "notas"]), None
        df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
        return df, None
    except Exception as e:
        return pd.DataFrame(columns=["id", "fecha", "nombre_sesion", "contexto", "tests", "notas"]), str(e)


def upsert_test_session(fecha, nombre_sesion, contexto, tests, notas, session_id=None):
    supabase = get_supabase()
    sid = session_id or str(uuid.uuid4())
    row = {
        "id": sid,
        "fecha": str(pd.to_datetime(fecha).date()),
        "nombre_sesion": str(nombre_sesion).strip() or f"Tests {pd.to_datetime(fecha).strftime('%d-%m-%Y')}",
        "contexto": contexto,
        "tests": tests,
        "notas": notas,
        "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
    }
    supabase.table("test_sessions").upsert(row, on_conflict="id").execute()
    return sid


def delete_test_session(session_id):
    get_supabase().table("test_sessions").delete().eq("id", session_id).execute()


def load_test_table(table_name):
    try:
        res = get_supabase().table(table_name).select("*").execute()
        data = res.data if getattr(res, "data", None) else []
        return pd.DataFrame(data), None
    except Exception as e:
        return pd.DataFrame(), str(e)


def load_test_results(session_id=None):
    try:
        q = get_supabase().table("test_results").select("*")
        if session_id:
            q = q.eq("session_id", session_id)
        res = q.execute()
        df = pd.DataFrame(res.data if getattr(res, "data", None) else [])
        return df, None
    except Exception as e:
        return pd.DataFrame(), str(e)


def load_test_scores(session_id=None):
    try:
        q = get_supabase().table("test_scores").select("*")
        if session_id:
            q = q.eq("session_id", session_id)
        res = q.execute()
        df = pd.DataFrame(res.data if getattr(res, "data", None) else [])
        return df, None
    except Exception as e:
        return pd.DataFrame(), str(e)


def upsert_test_rows(results_df, scores_df, context_df):
    supabase = get_supabase()
    if context_df is not None and not context_df.empty:
        supabase.table("test_player_context").upsert(context_df.to_dict("records"), on_conflict="session_id,jugador").execute()
    if results_df is not None and not results_df.empty:
        supabase.table("test_results").upsert(results_df.to_dict("records"), on_conflict="session_id,jugador,test_bloque,variable").execute()
    if scores_df is not None and not scores_df.empty:
        supabase.table("test_scores").upsert(scores_df.to_dict("records"), on_conflict="session_id,jugador,capacidad").execute()


def default_elite_references_df():
    rows = []
    for ctx, vals in TEST_THRESHOLDS.items():
        for block, conf in TEST_VARIABLES.items():
            for var, vconf in conf["variables"].items():
                th = vals.get(var, {})
                elite_value = th.get("excellent", np.nan)
                rows.append({
                    "contexto": ctx, "capacidad": block, "variable": var, "unidad": vconf.get("unit"),
                    "direction": vconf.get("direction", th.get("direction", "higher")),
                    "elite_value": None if pd.isna(elite_value) else float(elite_value),
                    "editable_notes": "Valor élite predeterminado según baremos internos de la app.",
                    "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                })
    return pd.DataFrame(rows)


def load_elite_references():
    try:
        res = get_supabase().table("elite_references").select("*").execute()
        data = res.data if getattr(res, "data", None) else []
        return pd.DataFrame(data), None
    except Exception as e:
        return pd.DataFrame(), str(e)


def upsert_elite_references(df):
    if df is None or df.empty:
        return
    rows = []
    for _, r in df.iterrows():
        rows.append({
            "contexto": str(r.get("contexto")), "capacidad": str(r.get("capacidad")), "variable": str(r.get("variable")),
            "unidad": None if pd.isna(r.get("unidad")) else str(r.get("unidad")),
            "direction": str(r.get("direction", "higher")),
            "elite_value": None if pd.isna(test_float(r.get("elite_value"))) else float(test_float(r.get("elite_value"))),
            "editable_notes": None if pd.isna(r.get("editable_notes")) else str(r.get("editable_notes")),
            "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        })
    get_supabase().table("elite_references").upsert(rows, on_conflict="contexto,capacidad,variable").execute()


def get_roster_for_tests(base_df):
    if base_df is None or base_df.empty or "Jugador" not in base_df.columns:
        return pd.DataFrame(columns=["Jugador", "Posicion"])
    cols = ["Jugador"] + (["Posicion"] if "Posicion" in base_df.columns else [])
    roster = base_df[cols].copy().dropna(subset=["Jugador"])
    roster["Jugador"] = roster["Jugador"].astype(str).str.strip()
    if "Posicion" not in roster.columns:
        roster["Posicion"] = np.nan
    roster = roster.sort_values(["Jugador"]).drop_duplicates("Jugador", keep="last").reset_index(drop=True)
    return roster


def build_tests_input_template(roster, selected_blocks=None):
    selected_blocks = selected_blocks or TEST_BLOCKS
    if roster is None or roster.empty:
        roster = pd.DataFrame({"Jugador": ["Jugador 1"], "Posicion": ["Mediocentro"]})
    df = roster.copy()
    if "Posicion" not in df.columns:
        df["Posicion"] = ""
    df["Edad"] = np.nan
    df["Peso"] = np.nan
    df["Sexo"] = "Hombre"
    input_cols = []
    for block in selected_blocks:
        for c in TEST_VARIABLES.get(block, {}).get("input_columns", []):
            if c not in input_cols:
                input_cols.append(c)
    for c in input_cols:
        if c not in df.columns:
            df[c] = np.nan
    base_cols = ["Jugador", "Posicion", "Edad", "Peso", "Sexo"]
    return df[base_cols + input_cols]


def tests_template_excel_bytes(roster, selected_blocks=None):
    df = build_tests_input_template(roster, selected_blocks)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="RESULTADOS_TESTS")
        refs = default_elite_references_df()
        refs.to_excel(writer, index=False, sheet_name="REFERENCIAS_DEFECTO")
        weights = []
        for block, conf in TEST_VARIABLES.items():
            for var, vc in conf["variables"].items():
                weights.append({"Capacidad": block, "Variable": var, "Peso original (%)": vc["weight"], "Unidad": vc.get("unit"), "Dirección": vc.get("direction")})
        pd.DataFrame(weights).to_excel(writer, index=False, sheet_name="PESOS_VARIABLES")
    buf.seek(0)
    return buf.getvalue()


def parse_tests_upload(uploaded):
    if uploaded is None:
        return pd.DataFrame()
    name = getattr(uploaded, "name", "").lower()
    if name.endswith(".csv"):
        df = pd.read_csv(uploaded)
    else:
        df = pd.read_excel(uploaded, sheet_name=0)
    df = normalize_tests_dataframe_columns(df)
    for c in df.columns:
        if c not in ["Jugador", "Posicion", "Sexo"]:
            df[c] = df[c].apply(test_float)
    if "Jugador" in df.columns:
        df["Jugador"] = df["Jugador"].astype(str).str.strip()
    return df


def session_label_tests(row):
    f = pd.to_datetime(row.get("fecha"), errors="coerce")
    fecha_txt = f.strftime("%d-%m-%Y") if pd.notna(f) else "Sin fecha"
    return f"{fecha_txt} · {row.get('nombre_sesion','Tests')} · {row.get('contexto','') }"


def select_test_session_ui(sessions_df, key="test_session"):
    if sessions_df.empty:
        st.info("Todavía no hay sesiones de tests creadas.")
        return None
    temp = sessions_df.copy()
    temp["label"] = temp.apply(session_label_tests, axis=1)
    label = st.selectbox("Sesión de tests", temp["label"].tolist(), index=len(temp)-1, key=key)
    return temp[temp["label"] == label].iloc[-1].to_dict()


def plot_tests_radar(scores_df, player, session_id, position=None):
    caps = TEST_BLOCKS
    fig = go.Figure()
    if scores_df is None or scores_df.empty:
        fig.update_layout(height=520, title="Radar de tests")
        return fig
    cur = scores_df[(scores_df["session_id"] == session_id) & (scores_df["jugador"] == player)].copy()
    cur_values = [float(cur[cur["capacidad"] == c]["nota_final"].mean()) if not cur[cur["capacidad"] == c].empty else np.nan for c in caps]
    fig.add_trace(go.Scatterpolar(r=cur_values + [cur_values[0]], theta=caps + [caps[0]], fill="toself", name=player))

    same_session = scores_df[scores_df["session_id"] == session_id].copy()
    team_values = [float(same_session[same_session["capacidad"] == c]["nota_final"].mean()) if not same_session[same_session["capacidad"] == c].empty else np.nan for c in caps]
    fig.add_trace(go.Scatterpolar(r=team_values + [team_values[0]], theta=caps + [caps[0]], name="Promedio equipo"))

    if position and "posicion" in same_session.columns:
        pos_df = same_session[same_session["posicion"].fillna("").astype(str) == str(position)].copy()
        if not pos_df.empty:
            pos_values = [float(pos_df[pos_df["capacidad"] == c]["nota_final"].mean()) if not pos_df[pos_df["capacidad"] == c].empty else np.nan for c in caps]
            fig.add_trace(go.Scatterpolar(r=pos_values + [pos_values[0]], theta=caps + [caps[0]], name=f"Promedio posición · {position}"))

    elite_values = [TEST_DEFAULT_ELITE_SCORE for _ in caps]
    fig.add_trace(go.Scatterpolar(r=elite_values + [elite_values[0]], theta=caps + [caps[0]], name="Referencia élite", line=dict(dash="dash")))

    player_hist = scores_df[scores_df["jugador"] == player].copy()
    if not player_hist.empty and "fecha" in player_hist.columns:
        player_hist["fecha_dt"] = pd.to_datetime(player_hist["fecha"], errors="coerce")
        cur_date = pd.to_datetime(cur["fecha"].iloc[0], errors="coerce") if not cur.empty else pd.NaT
        prev_sessions = player_hist[player_hist["fecha_dt"] < cur_date]["session_id"].drop_duplicates().tolist() if pd.notna(cur_date) else []
        if prev_sessions:
            prev_sid = prev_sessions[-1]
            prev = player_hist[player_hist["session_id"] == prev_sid]
            prev_values = [float(prev[prev["capacidad"] == c]["nota_final"].mean()) if not prev[prev["capacidad"] == c].empty else np.nan for c in caps]
            fig.add_trace(go.Scatterpolar(r=prev_values + [prev_values[0]], theta=caps + [caps[0]], name="Sesión anterior"))

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 10], tickvals=[0,2,4,6,8,10])),
        height=560,
        margin=dict(l=20, r=20, t=60, b=20),
        title="Radar global · capacidades 1-10"
    )
    return fig


def plot_tests_variable_radar(results_df, player, session_id, block):
    fig = go.Figure()
    sub = results_df[(results_df["session_id"] == session_id) & (results_df["jugador"] == player) & (results_df["test_bloque"] == block)].copy()
    if sub.empty:
        fig.update_layout(height=430, title=f"Detalle {block}")
        return fig
    theta = sub["variable"].tolist()
    vals = pd.to_numeric(sub["nota_variable"], errors="coerce").tolist()
    fig.add_trace(go.Scatterpolar(r=vals + [vals[0]], theta=theta + [theta[0]], fill="toself", name=player))
    elite = [TEST_DEFAULT_ELITE_SCORE] * len(theta)
    fig.add_trace(go.Scatterpolar(r=elite + [elite[0]], theta=theta + [theta[0]], name="Referencia élite", line=dict(dash="dash")))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 10])), height=460, title=f"Radar específico · {block}")
    return fig


def plot_test_evolution(scores_df, player):
    fig = go.Figure()
    if scores_df is None or scores_df.empty:
        fig.update_layout(height=390, title="Evolución")
        return fig
    dfp = scores_df[scores_df["jugador"] == player].copy()
    if dfp.empty:
        fig.update_layout(height=390, title="Evolución")
        return fig
    dfp["fecha_dt"] = pd.to_datetime(dfp["fecha"], errors="coerce")
    for cap in TEST_BLOCKS:
        sub = dfp[dfp["capacidad"] == cap].sort_values("fecha_dt")
        if not sub.empty:
            fig.add_trace(go.Scatter(x=sub["fecha_dt"], y=sub["nota_final"], mode="lines+markers", name=cap))
    fig.update_yaxes(range=[0, 10], title="Nota 1-10")
    fig.update_layout(height=420, title=f"Evolución entre sesiones · {player}")
    return fig


def page_tests(base_df):
    st.markdown('<div class="hero"><div style="font-size:0.92rem; opacity:0.9;">Módulo de valoración física</div><div style="font-size:2.05rem; font-weight:900; margin-top:0.15rem;">TESTS</div><div style="font-size:1rem; opacity:0.92; margin-top:0.4rem;">Pretemporada y temporada · perfil global por jugador, contexto competitivo y radar comparativo.</div></div>', unsafe_allow_html=True)

    sessions_df, sess_err = load_test_sessions()
    roster = get_roster_for_tests(base_df)
    tab_create, tab_input, tab_radar, tab_refs, tab_template = st.tabs(["Crear sesión", "Introducir resultados", "Radar jugador", "Referencias élite", "Plantilla / SQL"])

    with tab_create:
        st.markdown("### Crear o administrar sesión de tests")
        if sess_err:
            st.warning("Las tablas del módulo TESTS todavía no están disponibles o no se pueden leer. Ejecuta el SQL del último apartado.")
            st.code(TESTS_SQL, language="sql")
        c1, c2, c3 = st.columns([1, 1.2, 1])
        with c1:
            fecha = st.date_input("Fecha", value=pd.Timestamp.today().date(), format="DD/MM/YYYY", key="test_fecha_create")
        with c2:
            nombre = st.text_input("Nombre de la sesión", value="Pretemporada 1", key="test_nombre_create")
        with c3:
            contexto = st.selectbox("Contexto competitivo", TEST_CONTEXTS, index=1, key="test_context_create")
        tests_selected = st.multiselect("Tests que puede incluir esta sesión", TEST_BLOCKS, default=TEST_BLOCKS, key="test_blocks_create")
        notas = st.text_area("Notas", value="", key="test_notes_create")
        if st.button("Crear sesión de tests", type="primary"):
            try:
                upsert_test_session(fecha, nombre, contexto, tests_selected, notas)
                st.success("Sesión de tests creada correctamente.")
                st.rerun()
            except Exception as e:
                st.error(f"No se pudo crear la sesión. Revisa Supabase y el SQL del módulo TESTS. Error: {e}")

        st.divider()
        if not sessions_df.empty:
            st.markdown("### Sesiones existentes")
            view = sessions_df.copy()
            view["label"] = view.apply(session_label_tests, axis=1)
            st.dataframe(view[["label", "contexto", "tests", "notas"]], use_container_width=True, hide_index=True)
            session_to_delete = select_test_session_ui(sessions_df, key="delete_test_session")
            if session_to_delete and st.button("Eliminar sesión de tests seleccionada", type="secondary"):
                try:
                    delete_test_session(session_to_delete["id"])
                    st.success("Sesión de tests eliminada.")
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo eliminar: {e}")

    with tab_input:
        st.markdown("### Introducir resultados")
        session = select_test_session_ui(sessions_df, key="input_test_session")
        if session is not None:
            try:
                blocks_session = session.get("tests", TEST_BLOCKS)
                if isinstance(blocks_session, str):
                    try:
                        blocks_session = json.loads(blocks_session)
                    except Exception:
                        blocks_session = TEST_BLOCKS
                blocks_session = [b for b in blocks_session if b in TEST_BLOCKS] or TEST_BLOCKS
            except Exception:
                blocks_session = TEST_BLOCKS
            selected_blocks = st.multiselect("Tests/capacidades a calcular", TEST_BLOCKS, default=blocks_session, key="selected_blocks_input")
            available = {}
            with st.expander("Seleccionar variables disponibles por test", expanded=True):
                for block in selected_blocks:
                    vars_block = list(TEST_VARIABLES[block]["variables"].keys())
                    available[block] = st.multiselect(f"{block}", vars_block, default=vars_block, key=f"available_{block}")
            st.caption("Puedes rellenar la tabla manualmente o subir una plantilla Excel. Las variables derivadas se calculan automáticamente cuando existan los datos necesarios.")
            uploaded = st.file_uploader("Subir Excel/CSV de resultados de tests", type=["xlsx", "xls", "csv"], key="upload_tests_results")
            if uploaded is not None:
                try:
                    default_df = parse_tests_upload(uploaded)
                    if default_df.empty:
                        default_df = build_tests_input_template(roster, selected_blocks)
                    st.success("Archivo de tests leído correctamente.")
                except Exception as e:
                    st.error(f"No se pudo leer el archivo. Se muestra plantilla vacía. Error: {e}")
                    default_df = build_tests_input_template(roster, selected_blocks)
            else:
                default_df = build_tests_input_template(roster, selected_blocks)

            col_cfg = {
                "Jugador": st.column_config.TextColumn("Jugador", disabled=False),
                "Posicion": st.column_config.SelectboxColumn("Posición", options=TEST_POSITIONS),
                "Sexo": st.column_config.SelectboxColumn("Sexo", options=["Hombre", "Mujer"]),
            }
            numeric_cols = [c for c in default_df.columns if c not in ["Jugador", "Posicion", "Sexo"]]
            for c in numeric_cols:
                col_cfg[c] = st.column_config.NumberColumn(c, step=0.01, format="%.3f")
            edited = st.data_editor(default_df, use_container_width=True, hide_index=True, num_rows="dynamic", column_config=col_cfg, key="tests_results_editor")
            results_df, scores_df, context_df = compute_player_test_scores(edited, session, selected_blocks, available)

            st.markdown("### Previsualización del cálculo")
            if scores_df.empty:
                st.info("Introduce datos válidos para calcular las notas.")
            else:
                c1, c2, c3 = st.columns(3)
                with c1: kpi("Jugadores calculados", scores_df["jugador"].nunique(), "con al menos una capacidad")
                with c2: kpi("Notas generadas", len(scores_df), "capacidades")
                with c3: kpi("Promedio global", f"{scores_df['nota_final'].mean():.1f}", "1-10")
                st.dataframe(scores_df[["jugador", "posicion", "capacidad", "nota_final", "clasificacion", "variables_usadas", "variables_esperadas"]].round(2), use_container_width=True, hide_index=True)
                with st.expander("Detalle por variable"):
                    st.dataframe(results_df[["jugador", "test_bloque", "variable", "valor", "unidad", "peso_usado", "nota_variable", "clasificacion"]].round(3), use_container_width=True, hide_index=True)
                if st.button("Guardar resultados de tests en Supabase", type="primary"):
                    try:
                        upsert_test_rows(results_df, scores_df, context_df)
                        st.success("Resultados guardados correctamente.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"No se pudieron guardar los resultados: {e}")

    with tab_radar:
        st.markdown("### Radar individual y comparaciones")
        scores_all, scores_err = load_test_scores()
        results_all, results_err = load_test_results()
        if scores_err or results_err:
            st.warning("No se pudieron leer resultados de tests. Revisa que las tablas estén creadas en Supabase.")
            if scores_err: st.caption(scores_err)
            if results_err: st.caption(results_err)
        if scores_all.empty:
            st.info("Todavía no hay resultados guardados.")
        else:
            scores_all["fecha"] = pd.to_datetime(scores_all["fecha"], errors="coerce")
            sess = select_test_session_ui(sessions_df, key="radar_test_session")
            if sess is not None:
                sid = sess["id"]
                players = sorted(scores_all[scores_all["session_id"] == sid]["jugador"].dropna().astype(str).unique().tolist())
                if players:
                    player = st.selectbox("Jugador", players, key="radar_player")
                    pos = None
                    subp = scores_all[(scores_all["session_id"] == sid) & (scores_all["jugador"] == player)]
                    if not subp.empty and "posicion" in subp.columns:
                        pos = subp["posicion"].dropna().astype(str).iloc[0] if subp["posicion"].notna().any() else None
                    st.plotly_chart(plot_tests_radar(scores_all, player, sid, pos), use_container_width=True)
                    c1, c2 = st.columns([1,1])
                    with c1:
                        st.plotly_chart(plot_test_evolution(scores_all, player), use_container_width=True)
                    with c2:
                        block = st.selectbox("Radar específico por test", TEST_BLOCKS, key="radar_block_detail")
                        st.plotly_chart(plot_tests_variable_radar(results_all, player, sid, block), use_container_width=True)
                    st.markdown("### Tabla del jugador")
                    st.dataframe(subp[["capacidad", "nota_final", "clasificacion", "variables_usadas", "variables_esperadas"]].round(2), use_container_width=True, hide_index=True)
                else:
                    st.info("No hay jugadores con resultados en esta sesión.")

    with tab_refs:
        st.markdown("### Referencias élite editables")
        refs, refs_err = load_elite_references()
        if refs_err:
            st.warning("No se pudo leer la tabla elite_references. Ejecuta el SQL del módulo TESTS.")
            st.code(TESTS_SQL, language="sql")
        if refs.empty:
            refs = default_elite_references_df()
            st.info("Se muestran valores élite predeterminados. Pulsa guardar para cargarlos en Supabase.")
        edited_refs = st.data_editor(
            refs[["contexto", "capacidad", "variable", "unidad", "direction", "elite_value", "editable_notes"]],
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic",
            column_config={
                "contexto": st.column_config.SelectboxColumn("Contexto", options=TEST_CONTEXTS),
                "capacidad": st.column_config.SelectboxColumn("Capacidad", options=TEST_BLOCKS),
                "direction": st.column_config.SelectboxColumn("Dirección", options=["higher", "lower", "target"]),
                "elite_value": st.column_config.NumberColumn("Valor élite", step=0.01, format="%.3f"),
            },
            key="elite_refs_editor"
        )
        if st.button("Guardar referencias élite", type="primary"):
            try:
                upsert_elite_references(edited_refs)
                st.success("Referencias guardadas correctamente.")
                st.rerun()
            except Exception as e:
                st.error(f"No se pudieron guardar las referencias: {e}")
        st.caption("Estas referencias sirven como tabla editable para tus valores élite. El cálculo 1-10 usa los baremos internos por contexto; puedes modificar este apartado para afinar comparativas y futuras versiones.")

    with tab_template:
        st.markdown("### Plantilla Excel y SQL")
        selected_blocks_tpl = st.multiselect("Tests incluidos en la plantilla", TEST_BLOCKS, default=TEST_BLOCKS, key="tpl_blocks")
        st.download_button(
            "Descargar plantilla Excel de tests",
            data=tests_template_excel_bytes(roster, selected_blocks_tpl),
            file_name="plantilla_tests_pretemporada.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.markdown("### SQL de Supabase para el módulo TESTS")
        st.code(TESTS_SQL, language="sql")
        st.info("Ejecuta este SQL una vez en Supabase. Después recarga la app y ya podrás crear sesiones, introducir resultados y guardar radares.")


# =========================================================
# PAGES
# =========================================================
def page_cargar():
    st.markdown("### CARGAR SESIÓN")
    c1, c2 = st.columns(2)
    with c1:
        fecha_sesion = st.date_input(
            "Selecciona la fecha a la que corresponde el archivo",
            value=pd.Timestamp.today().date(),
            format="DD/MM/YYYY"
        )
    with c2:
        md_label = st.selectbox("Selecciona el día del microciclo", MICROCYCLE_OPTIONS, index=MICROCYCLE_OPTIONS.index("MD-1"))

    st.caption("MD+1 y MD+2 se guardan y analizan, pero no cuentan para el baseline funcional. El baseline se construye con MD-4 a MD-1. Si tu Excel incluye columnas PRE y POST de CMJ y RSI mod, ambas se guardarán dentro de la misma sesión.")
    uploaded = st.file_uploader("Sube tu Excel/CSV de la sesión", type=["xlsx","xls","csv"])

    if uploaded is not None:
        try:
            parsed = parse_uploaded(uploaded, forced_date=fecha_sesion)
            parsed["Microciclo"] = md_label
            if md_label != "MD-1":
                parsed["VMP"] = np.nan
            st.success(
                f"Archivo interpretado correctamente: {parsed['Jugador'].nunique()} jugadores · "
                f"fecha asignada: {pd.to_datetime(fecha_sesion).strftime('%Y-%m-%d')} · "
                f"microciclo: {md_label}"
            )
            st.dataframe(parsed, use_container_width=True, hide_index=True)
            if st.button("Guardar en base de datos", type="primary"):
                try:
                    upsert_monitoring(parsed)
                    st.success("Datos guardados correctamente.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error al guardar en Supabase: {e}")
        except Exception as e:
            st.error(f"No se pudo interpretar el archivo: {e}")


def format_session_label(fecha, micro):
    fecha_txt = pd.to_datetime(fecha, errors="coerce")
    fecha_txt = fecha_txt.strftime("%d-%m-%Y") if pd.notna(fecha_txt) else "Sin fecha"
    micro_txt = str(micro).strip() if pd.notna(micro) and str(micro).strip() != "" else "MD-1"
    if micro_txt.upper() in ["NA", "N/A", "NONE"]:
        micro_txt = "MD-1"
    return f"{fecha_txt} {micro_txt}"


def page_equipo(metrics_df):
    if metrics_df.empty:
        st.info("No hay datos disponibles.")
        return

    st.markdown('<div class="hero"><div style="font-size:0.92rem; opacity:0.9;">Monitorización neuromuscular MD-1</div><div style="font-size:2.05rem; font-weight:900; margin-top:0.15rem;">Equipo</div><div style="font-size:1rem; opacity:0.92; margin-top:0.4rem;">Lectura global del estado del grupo en MD-1.</div></div>', unsafe_allow_html=True)

    metrics_df = metrics_df.copy()
    if "Microciclo" in metrics_df.columns:
        metrics_df["Microciclo"] = (
            metrics_df["Microciclo"]
            .fillna("MD-1")
            .astype(str)
            .str.strip()
            .replace({"NA": "MD-1", "N/A": "MD-1", "None": "MD-1", "NONE": "MD-1", "": "MD-1"})
        )

    sessions = (
        metrics_df[["Fecha", "Microciclo"]]
        .dropna(subset=["Fecha"])
        .drop_duplicates()
        .sort_values(["Fecha", "Microciclo"])
        .reset_index(drop=True)
    )
    sessions["session_label"] = sessions.apply(lambda r: format_session_label(r["Fecha"], r.get("Microciclo", np.nan)), axis=1)
    selected_label = st.selectbox("Fecha de análisis", sessions["session_label"].tolist(), index=len(sessions)-1)
    session_row = sessions[sessions["session_label"] == selected_label].iloc[-1]
    selected_date = pd.to_datetime(session_row["Fecha"])
    selected_micro = session_row.get("Microciclo", np.nan)

    team_day = metrics_df[
        (metrics_df["Fecha"].dt.normalize() == selected_date.normalize()) &
        ((metrics_df["Microciclo"] == selected_micro) if "Microciclo" in metrics_df.columns else True)
    ].copy()

    c1,c2,c3,c4,c5,c6,c7 = st.columns(7)
    with c1: kpi("Fecha", selected_date.strftime("%Y-%m-%d"), f"{team_day['Jugador'].nunique()} jugadores · {selected_micro if pd.notna(selected_micro) else 'NA'}")
    with c2: kpi("Readiness media", f"{team_day['readiness_score'].mean():.1f}", "0-100")
    with c3: kpi("Objective loss medio", f"{team_day['objective_loss_score'].mean():.2f}", "0-3")
    with c4: kpi("Pérdida media %", f"{team_day['objective_loss_mean_pct'].mean():.1f}%", "grupo")
    with c5:
        z_mean = team_day["objective_z_score"].mean() if "objective_z_score" in team_day.columns else np.nan
        kpi("Z-score objetivo", "NA" if pd.isna(z_mean) else f"{z_mean:.2f}", "media grupo")
    with c6: kpi("Moderada o peor", int(team_day["risk_label"].isin(["Fatiga moderada","Fatiga moderada-alta","Fatiga crítica"]).sum()), "requieren atención")
    with c7: kpi("Casos críticos", int((team_day["risk_label"] == "Fatiga crítica").sum()), "prioridad")

    st.success(team_interpretation(team_day))

    a,b = st.columns(2)
    with a: st.plotly_chart(plot_team_risk_distribution(team_day), use_container_width=True)
    with b: st.plotly_chart(plot_team_score_trend(metrics_df), use_container_width=True)
    st.markdown("### Estado del equipo al empezar la sesión")
    c,d = st.columns(2)
    with c: st.plotly_chart(plot_team_heatmap(team_day), use_container_width=True)
    with d: st.plotly_chart(plot_team_objective_bar(team_day), use_container_width=True)

    st.markdown("### Estado del equipo al terminar la sesión")
    e,f = st.columns(2)
    with e: st.plotly_chart(plot_team_heatmap_post(team_day), use_container_width=True)
    with f: st.plotly_chart(plot_team_objective_bar_post(team_day), use_container_width=True)

    st.markdown("### Respuesta intra-sesión · PRE vs POST")
    p1,p2,p3,p4 = st.columns(4)
    with p1: kpi("CMJ Δ medio", "NA" if team_day["CMJ_delta_pct"].dropna().empty else f"{team_day['CMJ_delta_pct'].mean():+.1f}%", "post vs pre")
    with p2: kpi("RSI Δ medio", "NA" if team_day["RSI_mod_delta_pct"].dropna().empty else f"{team_day['RSI_mod_delta_pct'].mean():+.1f}%", "post vs pre")
    with p3: kpi("CMJ post disponibles", int(team_day["CMJ_post"].notna().sum()) if "CMJ_post" in team_day.columns else 0, "jugadores")
    with p4: kpi("RSI post disponibles", int(team_day["RSI_mod_post"].notna().sum()) if "RSI_mod_post" in team_day.columns else 0, "jugadores")
    st.plotly_chart(plot_team_pre_post_delta(team_day), use_container_width=True)

    table = team_day[["Jugador","CMJ_pct_vs_baseline","RSI_mod_pct_vs_baseline","VMP_pct_vs_baseline","CMJ_delta_pct","RSI_mod_delta_pct","objective_loss_mean_pct","objective_loss_score","objective_z_score","readiness_score","risk_label","trend_label"]].copy()
    table.columns = ["Jugador","CMJ %","RSI mod %","VMP %","CMJ Δ post-pre %","RSI Δ post-pre %","Pérdida media %","Loss score","Z-score objetivo","Readiness","Riesgo","Tendencia"]
    for col in ["CMJ %","RSI mod %","VMP %","CMJ Δ post-pre %","RSI Δ post-pre %","Pérdida media %","Loss score","Z-score objetivo","Readiness"]:
        table[col] = table[col].round(2)
    st.dataframe(table.sort_values(["Loss score","Pérdida media %"], ascending=[False, True]), use_container_width=True, hide_index=True)

def player_results_reference(player_df, metric):
    vals = pd.to_numeric(player_df[metric], errors="coerce").dropna()
    if vals.empty:
        return {"current": np.nan, "baseline": np.nan, "initial": np.nan, "best": np.nan}
    current = vals.iloc[-1]
    baseline_col = f"{metric}_baseline"
    baseline = pd.to_numeric(player_df[baseline_col], errors="coerce").iloc[-1] if baseline_col in player_df.columns else np.nan
    initial = vals.iloc[0]
    best = vals.max()
    return {"current": current, "baseline": baseline, "initial": initial, "best": best}

def pct_change_safe(current, ref):
    if pd.isna(current) or pd.isna(ref) or ref == 0:
        return np.nan
    return (current - ref) / ref * 100.0

def trend_class(pct):
    if pd.isna(pct):
        return "result-neutral", "Sin referencia"
    if pct > 1.0:
        return "result-up", f"+{pct:.1f}%"
    if pct < -1.0:
        return "result-down", f"{pct:.1f}%"
    return "result-neutral", f"{pct:.1f}%"

def build_same_microcycle_summary(player_df, row):
    micro = row.get("Microciclo", np.nan)
    out = []
    if pd.isna(micro) or "Microciclo" not in player_df.columns:
        return pd.DataFrame(columns=["Metrica", "Actual", "Pct_global", "Ref_micro", "Pct_micro", "N_hist", "Microciclo"])

    ref_pool = player_df[
        (player_df["Microciclo"] == micro) &
        (pd.to_datetime(player_df["Fecha"], errors="coerce") < pd.to_datetime(row.get("Fecha"), errors="coerce"))
    ].copy()

    for metric in OBJECTIVE_METRICS:
        actual = pd.to_numeric(pd.Series([row.get(metric, np.nan)]), errors="coerce").iloc[0]
        pct_global = pd.to_numeric(pd.Series([row.get(f"{metric}_pct_vs_baseline", np.nan)]), errors="coerce").iloc[0]
        hist_vals = pd.to_numeric(ref_pool.get(metric, pd.Series(dtype=float)), errors="coerce").dropna()

        ref_micro = hist_vals.mean() if len(hist_vals) > 0 else np.nan
        pct_micro = pct_change_safe(actual, ref_micro)

        out.append({
            "Metrica": metric,
            "Actual": actual,
            "Pct_global": pct_global,
            "Ref_micro": ref_micro,
            "Pct_micro": pct_micro,
            "N_hist": int(len(hist_vals)),
            "Microciclo": micro,
        })
    return pd.DataFrame(out)

def render_same_microcycle_cards(summary_df):
    if summary_df.empty:
        st.info("No hay referencia suficiente para comparar esta sesión con el mismo día del microciclo.")
        return

    decimals = {"CMJ": 1, "RSI_mod": 3, "VMP": 3}
    suffix = {"CMJ": " cm", "RSI_mod": "", "VMP": " m/s"}

    cards = []
    for _, r in summary_df.iterrows():
        metric = r["Metrica"]
        css_g, txt_g = trend_class(r["Pct_global"])
        css_m, txt_m = trend_class(r["Pct_micro"])

        actual_txt = "—" if pd.isna(r["Actual"]) else f'{r["Actual"]:.{decimals.get(metric, 2)}f}{suffix.get(metric, "")}'
        ref_txt = "—" if pd.isna(r["Ref_micro"]) else f'{r["Ref_micro"]:.{decimals.get(metric, 2)}f}{suffix.get(metric, "")}'
        n_txt = f'{int(r["N_hist"])}'

        cards.append(
            f'<div class="result-card">'
            f'<div class="lab">{LABELS.get(metric, metric)}</div>'
            f'<div class="big">{actual_txt}</div>'
            f'<div class="mini"><span class="{css_g}">{txt_g} vs baseline global</span></div>'
            f'<div class="mini"><span class="{css_m}">{txt_m} vs su histórico {r["Microciclo"]}</span></div>'
            f'<div class="mini">ref. {r["Microciclo"]}: <b>{ref_txt}</b> · n = <b>{n_txt}</b></div>'
            f'</div>'
        )

    html = '<div class="results-grid">' + ''.join(cards) + '</div>'
    st.markdown(html, unsafe_allow_html=True)

def plot_same_microcycle_compare(summary_df):
    fig = go.Figure()
    if summary_df.empty:
        fig.update_layout(
            title="Comparación vs baseline global y vs mismo día del microciclo",
            height=320, margin=dict(l=10, r=10, t=40, b=10)
        )
        return fig

    x = [LABELS.get(m, m) for m in summary_df["Metrica"]]
    y_global = pd.to_numeric(summary_df["Pct_global"], errors="coerce")
    y_micro = pd.to_numeric(summary_df["Pct_micro"], errors="coerce")

    fig.add_trace(go.Bar(x=x, y=y_global, name="% vs baseline global"))
    fig.add_trace(go.Bar(x=x, y=y_micro, name="% vs mismo día microciclo"))

    all_vals = pd.concat([y_global, y_micro]).dropna()
    if not all_vals.empty:
        y_min = float(all_vals.min())
        y_max = float(all_vals.max())
        margin = (y_max - y_min) * 0.25 if y_max != y_min else max(abs(y_max) * 0.10, 1.0)
        fig.update_yaxes(range=[min(y_min - margin, -1), max(y_max + margin, 1)])

    fig.add_hline(y=0, line_dash="dot", line_color="#111827")
    fig.update_layout(
        barmode="group",
        title="Comparación vs baseline global y vs mismo día del microciclo",
        height=320,
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig

def player_estimated_1rm_series(player_df, load_kg):
    ser = player_df["VMP"].apply(lambda x: estimate_1rm_from_load_vmp(load_kg, x))
    return pd.to_numeric(ser, errors="coerce")

def render_results_cards(player_df, row, load_kg, body_mass=np.nan):
    refs = {}
    for metric in OBJECTIVE_METRICS:
        vals_pre = pd.to_numeric(player_df[metric], errors="coerce").dropna() if metric in player_df.columns else pd.Series(dtype=float)
        best_series = vals_pre.copy()

        post_col = f"{metric}_post"
        if post_col in player_df.columns:
            vals_post = pd.to_numeric(player_df[post_col], errors="coerce").dropna()
            if not vals_post.empty:
                best_series = pd.concat([best_series, vals_post], ignore_index=True)

        refs[metric] = {
            "current": pd.to_numeric(pd.Series([row.get(metric, np.nan)]), errors="coerce").iloc[0],
            "baseline": pd.to_numeric(pd.Series([row.get(f"{metric}_baseline", np.nan)]), errors="coerce").iloc[0],
            "initial": vals_pre.iloc[0] if not vals_pre.empty else np.nan,
            "best": best_series.max() if not best_series.empty else np.nan,
        }

    if pd.notna(load_kg):
        est_series = player_estimated_1rm_series(player_df, load_kg)
        current_est = estimate_1rm_from_load_vmp(load_kg, row.get("VMP", np.nan))
        est_hist = est_series.dropna()
        refs["1RM_est"] = {
            "current": current_est if pd.notna(current_est) else (est_hist.iloc[-1] if not est_hist.empty else np.nan),
            "baseline": est_hist.expanding().mean().shift(1).iloc[-1] if len(est_hist) > 1 else (est_hist.mean() if not est_hist.empty else np.nan),
            "initial": est_hist.iloc[0] if not est_hist.empty else np.nan,
            "best": est_hist.max() if not est_hist.empty else np.nan,
        }

        if pd.notna(body_mass) and body_mass > 0:
            rel_series = est_series / body_mass
            rel_hist = rel_series.dropna()
            current_rel = current_est / body_mass if pd.notna(current_est) else np.nan
            refs["1RM_rel"] = {
                "current": current_rel if pd.notna(current_rel) else (rel_hist.iloc[-1] if not rel_hist.empty else np.nan),
                "baseline": rel_hist.expanding().mean().shift(1).iloc[-1] if len(rel_hist) > 1 else (rel_hist.mean() if not rel_hist.empty else np.nan),
                "initial": rel_hist.iloc[0] if not rel_hist.empty else np.nan,
                "best": rel_hist.max() if not rel_hist.empty else np.nan,
            }
        else:
            refs["1RM_rel"] = {"current": np.nan, "baseline": np.nan, "initial": np.nan, "best": np.nan}
    else:
        refs["1RM_est"] = {"current": np.nan, "baseline": np.nan, "initial": np.nan, "best": np.nan}
        refs["1RM_rel"] = {"current": np.nan, "baseline": np.nan, "initial": np.nan, "best": np.nan}

    order = [("CMJ","cm"), ("RSI_mod",""), ("VMP"," m/s"), ("1RM_est"," kg"), ("1RM_rel"," kg/kg")]
    labels = {"CMJ":"CMJ", "RSI_mod":"RSI mod", "VMP":"VMP", "1RM_est":"1RM estimada", "1RM_rel":"1RM relativa"}
    decimals = {"CMJ":1, "RSI_mod":3, "VMP":3, "1RM_est":1, "1RM_rel":2}

    cards = []
    for key, suffix in order:
        ref = refs[key]
        current = ref["current"]
        vs_base = pct_change_safe(current, ref["baseline"])
        vs_initial = pct_change_safe(current, ref["initial"])
        css_class, txt = trend_class(vs_base)
        dist_best = pct_change_safe(current, ref["best"])

        best_text = "—" if pd.isna(ref["best"]) else f"{ref['best']:.{decimals[key]}f}{suffix}"
        current_text = "—" if pd.isna(current) else f"{current:.{decimals[key]}f}{suffix}"
        init_text = "—" if pd.isna(vs_initial) else f"{vs_initial:+.1f}%"
        best_gap = "—" if pd.isna(dist_best) else f"{dist_best:+.1f}%"

        card_html = (
            f'<div class="result-card">'
            f'<div class="lab">{labels[key]}</div>'
            f'<div class="big">{current_text}</div>'
            f'<div class="mini"><span class="{css_class}">{txt} vs baseline</span></div>'
            f'<div class="mini">vs inicio: <b>{init_text}</b></div>'
            f'<div class="mini">mejor marca: <b>{best_text}</b> · distancia: <b>{best_gap}</b></div>'
            f'</div>'
        )
        cards.append(card_html)

    html = '<div class="results-grid">' + ''.join(cards) + '</div>'
    st.markdown(html, unsafe_allow_html=True)

def results_summary_text(player_df, row, load_kg=None, body_mass=np.nan):
    msgs = []
    for metric in OBJECTIVE_METRICS:
        current = row.get(metric, np.nan)
        baseline = row.get(f"{metric}_baseline", np.nan)
        pct = pct_change_safe(current, baseline)
        if pd.notna(pct):
            msgs.append((metric, pct))
    if pd.notna(load_kg):
        current_est = estimate_1rm_from_load_vmp(load_kg, row.get("VMP", np.nan))
        est_series = player_estimated_1rm_series(player_df, load_kg).dropna()
        est_base = est_series.expanding().mean().shift(1).iloc[-1] if len(est_series) > 1 else (est_series.mean() if not est_series.empty else np.nan)
        pct = pct_change_safe(current_est, est_base)
        if pd.notna(pct):
            msgs.append(("1RM_est", pct))
        if pd.notna(body_mass) and body_mass > 0:
            current_rel = current_est / body_mass if pd.notna(current_est) else np.nan
            rel_series = (player_estimated_1rm_series(player_df, load_kg) / body_mass).dropna()
            rel_base = rel_series.expanding().mean().shift(1).iloc[-1] if len(rel_series) > 1 else (rel_series.mean() if not rel_series.empty else np.nan)
            pct_rel = pct_change_safe(current_rel, rel_base)
            if pd.notna(pct_rel):
                msgs.append(("1RM_rel", pct_rel))
    if not msgs:
        return "Sin datos suficientes para resumir la evolución del jugador."
    msgs_sorted = sorted(msgs, key=lambda x: x[1], reverse=True)
    best_metric, best_pct = msgs_sorted[0]
    worst_metric, worst_pct = msgs_sorted[-1]
    metric_name = lambda m: {"1RM_est":"1RM estimada","1RM_rel":"1RM relativa"}.get(m, LABELS.get(m,m))
    return f"Evolución global del jugador: la señal más positiva aparece en {metric_name(best_metric)} ({best_pct:+.1f}% vs baseline). La variable más rezagada es {metric_name(worst_metric)} ({worst_pct:+.1f}% vs baseline)."


def plot_session_candlestick(player_df, metric, selected_date):
    post_col = f"{metric}_post"
    fig = go.Figure()

    if metric not in player_df.columns or post_col not in player_df.columns:
        fig.update_layout(
            title=f"{LABELS.get(metric, metric)} · histórico sesión a sesión (PRE→POST)",
            height=340,
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis_rangeslider_visible=False,
        )
        return fig

    cols = ["Fecha", metric, post_col]
    baseline_col = f"{metric}_baseline"
    if baseline_col in player_df.columns:
        cols.append(baseline_col)

    temp = player_df[cols].copy()
    temp = temp.dropna(subset=[metric, post_col], how="any")

    if temp.empty:
        fig.update_layout(
            title=f"{LABELS.get(metric, metric)} · histórico sesión a sesión (PRE→POST)",
            height=340,
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis_rangeslider_visible=False,
        )
        return fig

    temp["open"] = pd.to_numeric(temp[metric], errors="coerce")
    temp["close"] = pd.to_numeric(temp[post_col], errors="coerce")
    temp["high"] = temp[["open", "close"]].max(axis=1)
    temp["low"] = temp[["open", "close"]].min(axis=1)
    temp["x_label"] = pd.to_datetime(temp["Fecha"]).dt.strftime("%d-%m-%Y")

    fig.add_trace(go.Candlestick(
        x=temp["x_label"],
        open=temp["open"],
        high=temp["high"],
        low=temp["low"],
        close=temp["close"],
        name="Sesión",
        increasing_line_color="#16A34A",
        decreasing_line_color="#DC2626",
        increasing_fillcolor="rgba(22,163,74,0.35)",
        decreasing_fillcolor="rgba(220,38,38,0.35)",
    ))

    if baseline_col in temp.columns:
        baseline_vals = pd.to_numeric(temp[baseline_col], errors="coerce")
        if baseline_vals.notna().any():
            fig.add_trace(go.Scatter(
                x=temp["x_label"],
                y=baseline_vals,
                mode="lines+markers",
                name="Baseline PRE",
                line=dict(color="#111827", width=4, dash="dash"),
            ))

    y_values = pd.concat([temp["open"], temp["close"]]).dropna()
    if not y_values.empty:
        y_min = float(y_values.min())
        y_max = float(y_values.max())
        margin = (y_max - y_min) * 0.35 if y_max != y_min else 0.05
        fig.update_yaxes(range=[y_min - margin, y_max + margin])

    fig.update_layout(height=340)
    return fig

    cols = ["Fecha", metric, post_col]
    baseline_col = f"{metric}_baseline"
    if baseline_col in player_df.columns:
        cols.append(baseline_col)

    temp = player_df[cols].copy()
    temp = temp.dropna(subset=[metric, post_col], how="any")

    if temp.empty:
        fig.update_layout(
            title=f"{LABELS.get(metric, metric)} · histórico sesión a sesión (PRE→POST)",
            height=320,
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis_rangeslider_visible=False,
        )
        return fig

    temp["open"] = pd.to_numeric(temp[metric], errors="coerce")
    temp["close"] = pd.to_numeric(temp[post_col], errors="coerce")
    temp["high"] = temp[["open", "close"]].max(axis=1)
    temp["low"] = temp[["open", "close"]].min(axis=1)

    fig.add_trace(go.Candlestick(
        x=temp["Fecha"],
        open=temp["open"],
        high=temp["high"],
        low=temp["low"],
        close=temp["close"],
        name="Sesión",
        increasing_line_color="#16A34A",
        decreasing_line_color="#DC2626",
        increasing_fillcolor="rgba(22,163,74,0.35)",
        decreasing_fillcolor="rgba(220,38,38,0.35)",
        whiskerwidth=0.4,
    ))

    if baseline_col in temp.columns:
        baseline_vals = pd.to_numeric(temp[baseline_col], errors="coerce")
        if baseline_vals.notna().any():
            fig.add_trace(go.Scatter(
                x=temp["Fecha"],
                y=baseline_vals,
                mode="lines",
                name="Baseline PRE",
                line=dict(color="#0F766E", width=2, dash="dot")
            ))

    sel = temp[temp["Fecha"].dt.normalize() == pd.to_datetime(selected_date).normalize()]
    if not sel.empty:
        fig.add_trace(go.Scatter(
            x=[sel["Fecha"].iloc[-1]],
            y=[sel["high"].iloc[-1]],
            mode="markers",
            name="Fecha",
            marker=dict(size=10, color="#1D4ED8", symbol="diamond")
        ))

    fig.update_layout(
        title=f"{LABELS.get(metric, metric)} · histórico sesión a sesión (PRE→POST)",
        height=320,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis_rangeslider_visible=False,
    )
    return fig


def page_jugador(metrics_df):
    if metrics_df.empty:
        st.info("No hay datos disponibles.")
        return
    st.markdown('<div class="section-title">Jugador</div>', unsafe_allow_html=True)
    players = sorted(metrics_df["Jugador"].dropna().unique().tolist())
    player = st.selectbox("Selecciona jugador", players)
    player_df = metrics_df[metrics_df["Jugador"] == player].copy().sort_values(["Fecha", "Microciclo"])
    player_sessions = (
        player_df[["Fecha", "Microciclo"]]
        .dropna(subset=["Fecha"])
        .drop_duplicates()
        .sort_values(["Fecha", "Microciclo"])
        .reset_index(drop=True)
    )
    player_sessions["session_label"] = player_sessions.apply(lambda r: format_session_label(r["Fecha"], r.get("Microciclo", np.nan)), axis=1)
    selected_label = st.selectbox("Fecha del jugador", player_sessions["session_label"].tolist(), index=len(player_sessions)-1)
    session_row = player_sessions[player_sessions["session_label"] == selected_label].iloc[-1]
    selected_date = pd.to_datetime(session_row["Fecha"])
    selected_micro = session_row.get("Microciclo", np.nan)
    current = player_df[
        (player_df["Fecha"].dt.normalize() == selected_date.normalize()) &
        ((player_df["Microciclo"] == selected_micro) if "Microciclo" in player_df.columns else True)
    ]
    row = current.iloc[-1] if not current.empty else player_df.iloc[-1]

    profiles_df, _profiles_err = load_player_profiles()
    load_kg = np.nan
    body_mass = np.nan
    if not profiles_df.empty and player in profiles_df["Jugador"].values:
        prof_row = profiles_df[profiles_df["Jugador"] == player].iloc[0]
        load_kg = pd.to_numeric(prof_row.get("Carga_sentadilla"), errors="coerce")
        body_mass = pd.to_numeric(prof_row.get("Peso_corporal"), errors="coerce")

    risk_color = RISK_COLORS.get(row["risk_label"], "#475467")
    st.markdown(f'<div class="card"><div style="font-size:1.7rem; font-weight:900; color:#101828;">{player}</div><div style="margin-top:0.35rem;">{render_pills(row)}</div><div style="margin-top:0.55rem;"><span class="pill" style="background:{risk_color};">{row["risk_label"]}</span></div><div style="margin-top:0.7rem; color:#475467;">{player_comment(row)}</div></div>', unsafe_allow_html=True)

    main, pattern_txt, worst_metric, worst_value = infer_fatigue_profile(row)
    flags = flags_for_player(player_df, row)
    if flags:
        st.warning(" | ".join(flags))
    st.markdown(f"**Diagnóstico:** {main}, con {pattern_txt}. Variable dominante: {LABELS.get(worst_metric, 'NA')} ({'NA' if worst_value is None else f'{worst_value:.1f}%'}).")

    c1,c2,c3,c4,c5,c6 = st.columns(6)
    with c1: kpi("Fecha", selected_date.strftime("%Y-%m-%d"), f"{row.get('Microciclo', 'NA')}")
    with c2: kpi("Loss score", f"{row['objective_loss_score']:.2f}", "0-3")
    with c3: kpi("Pérdida media %", f"{row['objective_loss_mean_pct']:.1f}%", "CMJ + RSI + VMP")
    with c4: kpi("Readiness", f"{row['readiness_score']:.0f}", "ese mismo día")
    with c5: kpi("Riesgo", row["risk_label"], "clasificación")
    with c6: kpi("Z-score objetivo", "NA" if pd.isna(row["objective_z_score"]) else f"{row['objective_z_score']:.2f}", "apoyo")

    a,b = st.columns(2)
    with a: st.plotly_chart(radar_relative_loss(row), use_container_width=True)
    with b: st.plotly_chart(radar_current_vs_baseline(row), use_container_width=True)
    c,d = st.columns(2)
    with c: st.plotly_chart(plot_player_snapshot_compare(row), use_container_width=True)
    with d: st.plotly_chart(plot_objective_timeline(player_df, selected_date), use_container_width=True)

    st.markdown("### Resultados")
    render_results_cards(player_df, row, load_kg, body_mass=body_mass)
    st.markdown(f'<div class="soft-note">{results_summary_text(player_df, row, load_kg, body_mass=body_mass)}</div>', unsafe_allow_html=True)

    st.markdown("### Comparación específica del mismo día del microciclo")
    same_micro_df = build_same_microcycle_summary(player_df, row)
    render_same_microcycle_cards(same_micro_df)
    if not same_micro_df.empty:
        micro_name = same_micro_df["Microciclo"].iloc[0]
        valid_n = int(same_micro_df["N_hist"].max())
        st.markdown(
            f'<div class="soft-note">Lectura específica del día: la sesión seleccionada se compara, además de con su baseline global, con el histórico previo del jugador en <b>{micro_name}</b>. Referencias disponibles: <b>{valid_n}</b>.</div>',
            unsafe_allow_html=True
        )
        st.plotly_chart(plot_same_microcycle_compare(same_micro_df), use_container_width=True)
    else:
        st.info("Aún no hay suficientes sesiones previas de este mismo día del microciclo para construir esa referencia.")

    st.markdown("### Respuesta intra-sesión · PRE vs POST")
    render_pre_post_cards(row)
    cmj_delta_txt = "NA" if pd.isna(row.get("CMJ_delta_pct")) else f"{row.get('CMJ_delta_pct'):+.1f}%"
    rsi_delta_txt = "NA" if pd.isna(row.get("RSI_mod_delta_pct")) else f"{row.get('RSI_mod_delta_pct'):+.1f}%"
    x1, x2 = st.columns(2)
    with x1:
        st.plotly_chart(plot_pre_post_current(row), use_container_width=True)
    with x2:
        st.markdown(f'<div class="soft-note">CMJ post-pre: {cmj_delta_txt} · RSI post-pre: {rsi_delta_txt}.</div>', unsafe_allow_html=True)
        st.plotly_chart(plot_delta_timeline(player_df, "CMJ", selected_date), use_container_width=True)
        st.plotly_chart(plot_delta_timeline(player_df, "RSI_mod", selected_date), use_container_width=True)

    st.markdown("### Histórico sesión a sesión · gráfico de velas")
    y1, y2 = st.columns(2)
    with y1:
        st.plotly_chart(plot_session_candlestick(player_df, "CMJ", selected_date), use_container_width=True)
    with y2:
        st.plotly_chart(plot_session_candlestick(player_df, "RSI_mod", selected_date), use_container_width=True)

    st.markdown("### Gráficas principales por variable")
    for m in OBJECTIVE_METRICS:
        l, r = st.columns(2)
        with l: st.plotly_chart(plot_metric_main(player_df, m, selected_date), use_container_width=True)
        with r: st.plotly_chart(plot_metric_pct(player_df, m, selected_date), use_container_width=True)

def page_comparador(metrics_df):
    if metrics_df.empty:
        st.info("No hay datos disponibles.")
        return
    players = sorted(metrics_df["Jugador"].dropna().unique().tolist())
    c1,c2 = st.columns(2)
    with c1: p1 = st.selectbox("Jugador A", players, index=0)
    with c2: p2 = st.selectbox("Jugador B", players, index=min(1, len(players)-1))
    if p1 == p2:
        st.warning("Selecciona dos jugadores distintos.")
        return
    metric = st.selectbox("Métrica", OBJECTIVE_METRICS, format_func=lambda x: LABELS[x])
    a = metrics_df[metrics_df["Jugador"] == p1].sort_values("Fecha")
    b = metrics_df[metrics_df["Jugador"] == p2].sort_values("Fecha")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=a["Fecha"], y=a[f"{metric}_pct_vs_baseline"], mode="lines+markers", name=p1))
    fig.add_trace(go.Scatter(x=b["Fecha"], y=b[f"{metric}_pct_vs_baseline"], mode="lines+markers", name=p2))
    fig.add_hline(y=-2.5, line_dash="dot"); fig.add_hline(y=-5, line_dash="dot"); fig.add_hline(y=-10, line_dash="dot")
    fig.update_layout(title=f"Comparación · {LABELS[metric]} (% vs línea base)", height=360)
    st.plotly_chart(fig, use_container_width=True)

def page_informes(metrics_df):
    if metrics_df.empty:
        st.info("No hay datos disponibles.")
        return
    st.markdown('<div class="section-title">Informes descargables</div>', unsafe_allow_html=True)
    tab1,tab2,tab3 = st.tabs(["Informe individual anual","Informe individual por sesión","Informe entrenador sesión"])

    with tab1:
        players = sorted(metrics_df["Jugador"].dropna().unique().tolist())
        player = st.selectbox("Jugador · informe anual", players, key="yr")
        player_df = metrics_df[metrics_df["Jugador"] == player].copy().sort_values("Fecha")
        latest = player_df.iloc[-1]
        st.markdown(f"**Resumen actual:** {latest['risk_label']} · loss {latest['objective_loss_score']:.2f} · readiness {latest['readiness_score']:.0f}")
        html = player_season_html(player_df, player)
        st.download_button("Descargar HTML anual", data=html.encode("utf-8"), file_name=f"informe_anual_{player.replace(' ','_')}.html", mime="text/html")
        st.download_button("Descargar PDF anual", data=build_pdf_bytes_player_season(player_df, player), file_name=f"informe_anual_{player.replace(' ','_')}.pdf", mime="application/pdf")

    with tab2:
        players = sorted(metrics_df["Jugador"].dropna().unique().tolist())
        player = st.selectbox("Jugador · informe sesión", players, key="ses")
        player_df = metrics_df[metrics_df["Jugador"] == player].copy().sort_values("Fecha")
        dates = [pd.to_datetime(d).strftime("%Y-%m-%d") for d in player_df["Fecha"].dropna().unique()]
        sel_date = st.selectbox("Fecha", dates, key="sesd")
        row = player_df[player_df["Fecha"].dt.strftime("%Y-%m-%d") == sel_date].iloc[-1]
        session_df = metrics_df[metrics_df["Fecha"].dt.strftime("%Y-%m-%d") == sel_date].copy()
        st.markdown(f"**Resumen:** {row['risk_label']} · pérdida media {row['objective_loss_mean_pct']:.1f}% · readiness {row['readiness_score']:.0f} · tendencia {row['trend_label']}")
        html = player_session_html(row, player_df, session_df)
        st.download_button("Descargar HTML sesión", data=html.encode("utf-8"), file_name=f"informe_sesion_{player.replace(' ','_')}_{sel_date}.html", mime="text/html")
        st.download_button("Descargar PDF sesión", data=build_pdf_bytes_player_session(row, player_df), file_name=f"informe_sesion_{player.replace(' ','_')}_{sel_date}.pdf", mime="application/pdf")

    with tab3:
        dates = sorted(metrics_df["Fecha"].dropna().unique())
        opts = [pd.to_datetime(d).strftime("%Y-%m-%d") for d in dates]
        sel_date = st.selectbox("Fecha de sesión", opts, key="teamr")
        team_day = metrics_df[metrics_df["Fecha"].dt.strftime("%Y-%m-%d") == sel_date].copy()
        st.markdown(f"**Lectura rápida:** {team_interpretation(team_day)}")
        html = coach_session_html(team_day, sel_date)
        st.download_button("Descargar HTML entrenador", data=html.encode("utf-8"), file_name=f"informe_equipo_md1_{sel_date}.html", mime="text/html")
        st.download_button("Descargar PDF entrenador", data=build_pdf_bytes_team_session(team_day, sel_date), file_name=f"informe_equipo_md1_{sel_date}.pdf", mime="application/pdf")

def delete_session_by_date(date_str, micro=None):
    supabase = get_supabase()
    q = supabase.table("monitoring").delete().eq("Fecha", date_str)
    if micro is not None and str(micro).strip() != "" and str(micro).strip().upper() not in ["NA", "N/A", "NONE"]:
        q = q.eq("Microciclo", micro)
    q.execute()


def page_admin(base_df):
    st.markdown('<div class="section-title">Administración</div>', unsafe_allow_html=True)

    st.markdown("### Pesos corporales y cargas de sentadilla")
    players = sorted(base_df["Jugador"].dropna().astype(str).unique().tolist()) if not base_df.empty else []
    profiles_df, profiles_err = load_player_profiles()

    roster = pd.DataFrame({"Jugador": players})
    if not profiles_df.empty:
        roster = roster.merge(profiles_df[["Jugador","Peso_corporal","Carga_sentadilla"]], on="Jugador", how="left")
    else:
        roster["Peso_corporal"] = np.nan
        roster["Carga_sentadilla"] = np.nan

    st.caption("Introduce o modifica manualmente el peso corporal y la carga fija usada en sentadilla para estimar la 1RM relativa de cada jugador.")
    edited_profiles = st.data_editor(
        roster,
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        key="profiles_editor",
        column_config={
            "Jugador": st.column_config.TextColumn("Jugador", disabled=True),
            "Peso_corporal": st.column_config.NumberColumn("Peso corporal (kg)", min_value=40.0, max_value=130.0, step=0.1, format="%.1f"),
            "Carga_sentadilla": st.column_config.NumberColumn("Carga sentadilla (kg)", min_value=20.0, max_value=200.0, step=2.5, format="%.1f"),
        },
    )
    c_save1, c_save2 = st.columns([1,1])
    with c_save1:
        if st.button("Guardar pesos y cargas", type="primary"):
            try:
                upsert_player_profiles(edited_profiles)
                st.success("Pesos y cargas guardados correctamente.")
                st.rerun()
            except Exception as e:
                st.error(f"No se pudieron guardar los pesos/cargas: {e}")
    with c_save2:
        st.download_button(
            "Descargar plantilla de pesos/cargas",
            data=roster.to_csv(index=False).encode("utf-8"),
            file_name="plantilla_pesos_cargas.csv",
            mime="text/csv",
        )

    if profiles_err:
        st.warning("La tabla de perfiles aún no existe en Supabase. Créala con este SQL y recarga la app.")
        st.code(PLAYER_PROFILES_SQL, language="sql")

    st.divider()

    if base_df.empty:
        st.info("La base está vacía.")
        return

    c1,c2,c3 = st.columns(3)
    with c1: kpi("Registros", len(base_df), "total")
    with c2: kpi("Jugadores", base_df["Jugador"].nunique(), "únicos")
    with c3: kpi("Fechas", base_df["Fecha"].nunique(), "controles")
    st.download_button("Descargar base CSV", data=base_df.to_csv(index=False).encode("utf-8"), file_name="md1_staff_elite_definitiva_v2.csv", mime="text/csv")
    st.markdown("### Eliminar una sesión")
    session_opts = (
        base_df[["Fecha", "Microciclo"]]
        .dropna(subset=["Fecha"])
        .drop_duplicates()
        .sort_values(["Fecha", "Microciclo"])
        .reset_index(drop=True)
    )
    if not session_opts.empty:
        session_opts["session_label"] = session_opts.apply(
            lambda r: format_session_label(r["Fecha"], r.get("Microciclo", np.nan)),
            axis=1
        )
        selected_delete = st.selectbox("Selecciona la sesión/fecha a eliminar", session_opts["session_label"].tolist())
        selected_row = session_opts[session_opts["session_label"] == selected_delete].iloc[-1]
        selected_delete_date = pd.to_datetime(selected_row["Fecha"]).strftime("%Y-%m-%d")
        selected_delete_micro = selected_row.get("Microciclo", np.nan)
        if st.button("Eliminar sesión seleccionada", type="secondary"):
            delete_session_by_date(selected_delete_date, selected_delete_micro)
            st.success(f"Sesión {selected_delete} eliminada.")
            st.rerun()
    else:
        st.info("No hay sesiones para eliminar.")


def main():
    init_db()
    st.sidebar.markdown("## Filtros")
    base_df = load_monitoring()
    if not base_df.empty and "Posicion" in base_df.columns and base_df["Posicion"].notna().any():
        options = sorted([x for x in base_df["Posicion"].dropna().astype(str).unique().tolist() if x.strip() != ""])
        positions = st.sidebar.multiselect("Posición", options=options)
        if positions:
            base_df = base_df[base_df["Posicion"].isin(positions)].copy()

    metrics_df = compute_metrics(base_df) if not base_df.empty else base_df.copy()
    menu = st.sidebar.radio("Sección", ["CARGAR SESIÓN","Equipo","Perfil F-R","Jugador","Comparador","Informes","TESTS","Administración"])

    if menu == "CARGAR SESIÓN":
        page_cargar()
    elif menu == "Equipo":
        page_equipo(metrics_df)
    elif menu == "Perfil F-R":
        page_force_reactivity(metrics_df)
    elif menu == "Jugador":
        page_jugador(metrics_df)
    elif menu == "Comparador":
        page_comparador(metrics_df)
    elif menu == "Informes":
        page_informes(metrics_df)
    elif menu == "TESTS":
        page_tests(base_df)
    else:
        page_admin(base_df)

if __name__ == "__main__":
    main()