"""
ClinicalFlow — Workflow d'Orientation Clinique Simulée
Frontend Streamlit — Design System médical professionnel v2.1 (responsive mobile / tablette)
"""

import os
from datetime import datetime
import requests
import streamlit as st
import streamlit.components.v1 as components

from app_helpers import CLINICAL_QUESTIONS_STATIC, esc, block_text, format_report_html

# ─── Config ───────────────────────────────────────────────────────────────────

API_BASE = os.getenv("API_BASE_URL", "http://backend:8000")

st.set_page_config(
    page_title="ClinicalFlow",
    page_icon="⚕",
    layout="wide",
    # "auto" : ouverte sur ordinateur (comme avant), repliée sur smartphone
    initial_sidebar_state="auto",
)

# ─── Design System CSS ────────────────────────────────────────────────────────

CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');

  html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; color: #0f172a; }
  html { -webkit-text-size-adjust: 100%; }

  /* Chrome Streamlit : on masque le menu / déploiement / barre d'état, mais on GARDE le header
     (transparent, hauteur 0) car il contient le bouton d'ouverture de la sidebar, indispensable sur mobile. */
  #MainMenu, footer, .stDeployButton, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }
  header[data-testid="stHeader"] { background: transparent !important; height: 0 !important; min-height: 0 !important; pointer-events: none; }
  .stApp { background-color: #f1f5f9; }

  /* Bouton d'ouverture de la sidebar (apparaît quand elle est repliée) */
  [data-testid="collapsedControl"] {
    position: fixed; top: 12px; left: 12px; z-index: 999990; pointer-events: auto;
    width: 44px; height: 44px; display: flex; align-items: center; justify-content: center;
    background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.10); margin: 0 !important; padding: 0 !important;
  }
  [data-testid="collapsedControl"] button, [data-testid="collapsedControl"] svg { color: #1d4ed8; }

  section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e2e8f0; }
  h1, h2, h3 { font-family: 'DM Sans', sans-serif; font-weight: 600; color: #0f172a; }
  .main .block-container { padding: 1.5rem 2rem 3rem; max-width: 100% !important; }
  section.main { overflow-x: hidden; }
  .main p, .main div, .main span, .main li { overflow-wrap: break-word; }

  /* Composants Streamlit génériques : jamais plus larges que l'écran */
  .main img, .main svg, .main canvas, .main video { max-width: 100%; }
  [data-testid="stTable"], [data-testid="stDataFrame"], [data-testid="stPlotlyChart"], [data-testid="stVegaLiteChart"], [data-testid="stImage"] { max-width: 100%; overflow-x: auto; }
  .main pre, .main code { overflow-x: auto; max-width: 100%; }

  /* Iframe utilitaire (script de repli de la sidebar) : invisible et sans espace */
  .element-container:has(> iframe[height="0"]) { position: absolute; width: 0; height: 0; overflow: hidden; margin: 0; padding: 0; }

  /* Logo */
  .cf-logo { display:flex; align-items:center; gap:10px; padding:22px 20px 18px; border-bottom:1px solid #e2e8f0; margin-bottom:8px; }
  .cf-logo-icon { width:36px; height:36px; background:#1d4ed8; border-radius:8px; display:flex; align-items:center; justify-content:center; font-size:18px; flex-shrink:0; }
  .cf-logo-text { font-size:17px; font-weight:700; color:#0f172a; letter-spacing:-0.3px; }
  .cf-logo-sub  { font-size:11px; color:#64748b; font-weight:400; margin-top:-1px; }

  /* Nav */
  .nav-section-label { font-size:10px; font-weight:600; letter-spacing:0.08em; color:#94a3b8; text-transform:uppercase; padding:16px 20px 6px; margin:0; }
  .nav-item { display:flex; align-items:center; gap:10px; padding:9px 20px; font-size:14px; font-weight:500; color:#475569; border-left:3px solid transparent; margin:1px 0; }
  .nav-item.active { color:#1d4ed8; background:#eff6ff; border-left-color:#1d4ed8; font-weight:600; }
  .nav-item.done { color:#16a34a; }
  .nav-item.disabled { color:#cbd5e1; }
  .nav-icon { font-size:15px; width:18px; text-align:center; }
  .nav-badge { margin-left:auto; font-size:10px; font-weight:600; padding:2px 7px; border-radius:999px; }
  .nav-badge.done { background:#dcfce7; color:#16a34a; }
  .nav-badge.active { background:#dbeafe; color:#1d4ed8; }
  .hist-row { font-size:12px; padding:4px 0; border-bottom:1px solid #f1f5f9; }
  .hist-row code { font-family:'DM Mono',monospace; font-size:11px; background:#f1f5f9; padding:1px 5px; border-radius:4px; }

  /* Page header */
  .page-header { background:#ffffff; border-bottom:1px solid #e2e8f0; padding:16px 28px; display:flex; align-items:center; justify-content:space-between; gap:12px; margin:-1rem -1rem 2rem; }
  .page-header h2 { font-size:20px; font-weight:600; margin:0; color:#0f172a; }
  .page-header p { font-size:13px; color:#64748b; margin:2px 0 0; }
  .ph-text { min-width:0; }
  .ph-right { display:flex; align-items:center; gap:12px; flex-shrink:0; }
  .ph-meta { font-size:13px; color:#64748b; white-space:nowrap; }
  .avatar { width:36px; height:36px; border-radius:50%; background:#1d4ed8; color:#fff; display:flex; align-items:center; justify-content:center; font-size:14px; font-weight:600; flex-shrink:0; }
  /* sidebar repliée sur grand écran : on libère la place du bouton d'ouverture */
  [data-testid="stAppViewContainer"]:has(section[data-testid="stSidebar"][aria-expanded="false"]) .page-header { padding-left: 72px; }

  /* Stepper */
  .stepper { display:flex; align-items:center; background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:18px 28px; margin-bottom:24px; gap:0; overflow-x:auto; }
  .step-item { display:flex; align-items:center; gap:12px; flex:1; min-width:0; }
  .step-circle { width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:700; flex-shrink:0; }
  .step-circle.done { background:#16a34a; color:#fff; }
  .step-circle.active { background:#1d4ed8; color:#fff; }
  .step-circle.pending { background:#f1f5f9; color:#94a3b8; border:2px solid #e2e8f0; }
  .step-text { display:flex; flex-direction:column; min-width:0; }
  .step-name { font-size:14px; font-weight:600; }
  .step-name.active { color:#1d4ed8; }
  .step-name.done { color:#16a34a; }
  .step-name.pending { color:#94a3b8; }
  .step-sub { font-size:11px; color:#94a3b8; margin-top:1px; }
  .step-sub.active { color:#1d4ed8; }
  .step-sub.done { color:#16a34a; }
  .step-connector { flex:0 0 40px; height:2px; margin:0 4px; background:#e2e8f0; }
  .step-connector.done { background:#16a34a; }

  /* Progress */
  .cf-progress-wrap { background:#e2e8f0; border-radius:999px; height:6px; margin:10px 0 6px; overflow:hidden; }
  .cf-progress-fill { height:6px; border-radius:999px; background:linear-gradient(90deg,#1d4ed8,#3b82f6); transition:width 0.5s ease; }

  /* Cards (HTML pur) */
  .cf-card { background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:24px; margin-bottom:16px; }
  .cf-card-sm { padding:16px; }
  .cf-card-label { font-size:10px; font-weight:600; letter-spacing:0.08em; text-transform:uppercase; color:#94a3b8; margin-bottom:8px; }
  .cf-card-title { display:flex; align-items:center; gap:8px; margin-bottom:14px; font-size:16px; font-weight:600; color:#0f172a; }

  /* Cards contenant des widgets : un conteneur Streamlit repéré par un marqueur .cf-card-mark
     (avant, la carte HTML se refermait avant le champ de saisie et restait vide). */
  .cf-card-mark, .cf-row-keep, .cf-actions-first { display:none; }
  .element-container:has(> .stMarkdown .cf-mobile-only) { display:none; }
  .element-container:has(> .stMarkdown .cf-card-mark), .element-container:has(> .stMarkdown .cf-row-keep) { display:none; }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] > .element-container:first-child .cf-card-mark) {
    background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:24px; margin-bottom:0;
  }

  /* Question */
  .question-card { background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:28px 32px; margin-bottom:20px; box-shadow:0 1px 3px rgba(0,0,0,0.05); }
  .question-number { display:inline-flex; align-items:center; justify-content:center; width:30px; height:30px; border-radius:8px; background:#1d4ed8; color:#fff; font-size:13px; font-weight:700; margin-bottom:14px; }
  .question-text { font-size:21px; font-weight:600; color:#0f172a; line-height:1.4; margin:0; }
  .question-hint { font-size:13px; color:#64748b; margin-top:8px; }

  /* History */
  .history-item { border-left:2px solid #e2e8f0; padding-left:18px; margin-bottom:20px; }
  .history-item:last-child { margin-bottom:0; }
  .history-head { display:flex; align-items:center; gap:8px; margin-bottom:4px; flex-wrap:wrap; }
  .history-qn { background:#f1f5f9; border-radius:4px; padding:2px 8px; font-size:11px; font-family:'DM Mono',monospace; }
  .history-q-text { font-size:14px; color:#0f172a; font-weight:500; margin-bottom:4px; }
  .history-a { background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 14px; font-size:14px; color:#334155; margin-top:6px; white-space:pre-wrap; }
  .done-badge { display:inline-flex; align-items:center; gap:4px; background:#dcfce7; color:#16a34a; border-radius:999px; font-size:11px; font-weight:600; padding:3px 10px; }

  /* Dossier */
  .dossier-section { margin-bottom:16px; }
  .dossier-label { font-size:10px; font-weight:600; letter-spacing:0.08em; text-transform:uppercase; color:#94a3b8; margin-bottom:5px; }
  .dossier-value { font-size:14px; color:#0f172a; font-weight:500; line-height:1.5; }
  .dossier-value.small { font-size:13px; color:#475569; }
  .answer-mini-q { font-size:11px; font-weight:600; color:#94a3b8; text-transform:uppercase; letter-spacing:0.05em; }
  .answer-mini-a { font-size:13px; color:#334155; background:#f8fafc; border-radius:6px; padding:8px 10px; margin-top:4px; }
  .status-pill { display:inline-flex; align-items:center; gap:5px; padding:4px 12px; border-radius:999px; font-size:12px; font-weight:600; white-space:nowrap; }
  .status-pill.active { background:#dbeafe; color:#1d4ed8; }
  .status-pill.done { background:#dcfce7; color:#16a34a; }
  .status-pill.waiting { background:#fef3c7; color:#d97706; }

  /* Q guide */
  .q-guide-item { display:flex; align-items:center; gap:10px; padding:8px 0; font-size:13px; color:#64748b; border-bottom:1px solid #f1f5f9; }
  .q-guide-item.done { color:#16a34a; }
  .q-guide-item.active { color:#1d4ed8; font-weight:600; background:#eff6ff; border-radius:6px; padding:8px 10px; margin:0 -10px; border-bottom:none; }
  .q-guide-num { width:22px; height:22px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:11px; font-weight:700; flex-shrink:0; background:#f1f5f9; color:#94a3b8; }
  .q-guide-num.done { background:#dcfce7; color:#16a34a; }
  .q-guide-num.active { background:#1d4ed8; color:#fff; }

  /* Summary / recommandation */
  .summary-card { background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:20px; font-size:13px; line-height:1.7; color:#334155; white-space:pre-wrap; overflow-wrap:anywhere; font-family:'DM Mono',monospace; max-height:260px; overflow-y:auto; }
  .rec-card { background:#f0fdf4; border:1px solid #bbf7d0; border-radius:10px; padding:20px; font-size:13px; line-height:1.7; color:#166534; white-space:pre-wrap; overflow-wrap:anywhere; font-family:'DM Mono',monospace; max-height:260px; overflow-y:auto; }

  /* Rapport final (mise en forme structurée, remplace le bloc monospace brut) */
  .report-doc { font-size:14px; line-height:1.7; color:#1e293b; }
  .report-doc .rp-title { font-size:18px; font-weight:700; color:#0f172a; letter-spacing:-0.2px; padding-bottom:10px; margin-bottom:14px; border-bottom:2px solid #1d4ed8; }
  .report-doc .rp-h2 { font-size:15px; font-weight:700; color:#1d4ed8; margin:26px 0 10px; padding-bottom:6px; border-bottom:1px solid #e2e8f0; }
  .report-doc .rp-h3 { font-size:11px; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:#64748b; margin:16px 0 6px; }
  .report-doc .rp-p { margin:0 0 10px; }
  .report-doc .rp-note { background:#fffbeb; border:1px solid #fde68a; border-radius:8px; padding:10px 14px; color:#92400e; font-size:13px; margin-top:16px; }
  .report-doc .rp-kv { border:1px solid #e2e8f0; border-radius:10px; overflow:hidden; margin:0 0 12px; }
  .report-doc .rp-kv-row { display:flex; gap:14px; padding:8px 14px; border-bottom:1px solid #f1f5f9; }
  .report-doc .rp-kv-row:last-child { border-bottom:none; }
  .report-doc .rp-k { flex:0 0 150px; font-size:12px; font-weight:600; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; padding-top:2px; }
  .report-doc .rp-v { flex:1; min-width:0; }
  .report-doc .rp-qr { margin:0 0 12px; }
  .report-doc .rp-q { font-weight:600; color:#0f172a; margin-top:12px; }
  .report-doc .rp-a { background:#eff6ff; border-left:3px solid #1d4ed8; border-radius:6px; padding:8px 12px; margin-top:6px; color:#1e3a8a; }
  .report-doc .rp-chip { display:inline-block; font-family:'DM Mono',monospace; font-size:11px; font-weight:500; background:#f1f5f9; color:#475569; border-radius:4px; padding:1px 7px; margin-right:8px; }
  .report-doc .rp-chip-a { background:#dbeafe; color:#1d4ed8; }
  .report-doc .rp-list { margin:0 0 12px; padding-left:22px; }
  .report-doc .rp-list li { margin-bottom:4px; }
  .report-doc .rp-table-wrap { overflow-x:auto; margin:0 0 14px; border:1px solid #e2e8f0; border-radius:10px; -webkit-overflow-scrolling:touch; }
  .report-doc .rp-table { border-collapse:collapse; width:100%; min-width:420px; font-size:13px; }
  .report-doc .rp-table th { background:#f8fafc; text-align:left; font-weight:600; color:#475569; }
  .report-doc .rp-table th, .report-doc .rp-table td { padding:8px 12px; border-bottom:1px solid #f1f5f9; vertical-align:top; }
  .report-doc code { font-family:'DM Mono',monospace; font-size:12px; background:#f1f5f9; padding:1px 5px; border-radius:4px; }

  /* Form elements */
  .stTextArea textarea { font-family:'DM Sans',sans-serif !important; font-size:15px !important; border:1.5px solid #e2e8f0 !important; border-radius:10px !important; padding:14px !important; color:#0f172a !important; background:#ffffff !important; line-height:1.6 !important; }
  .stTextArea textarea:focus { border-color:#1d4ed8 !important; box-shadow:0 0 0 3px rgba(29,78,216,0.1) !important; outline:none !important; }
  .stTextInput input { font-family:'DM Sans',sans-serif !important; font-size:15px !important; border:1.5px solid #e2e8f0 !important; border-radius:10px !important; padding:11px 14px !important; }
  .stTextInput input:focus { border-color:#1d4ed8 !important; box-shadow:0 0 0 3px rgba(29,78,216,0.1) !important; }

  /* Buttons */
  .stButton > button[kind="primary"] { background:#1d4ed8 !important; color:#fff !important; border:none !important; border-radius:10px !important; font-family:'DM Sans',sans-serif !important; font-size:15px !important; font-weight:600 !important; padding:12px 28px !important; }
  .stButton > button[kind="primary"]:hover, .stButton > button[kind="primary"]:focus, .stButton > button[kind="primary"]:active { background:#1e40af !important; color:#fff !important; }
  .stButton > button[kind="primary"]:hover p, .stButton > button[kind="primary"] p { color:#fff !important; }
  .stButton > button, .stDownloadButton > button { font-family:'DM Sans',sans-serif !important; font-size:14px !important; font-weight:500 !important; border-radius:10px !important; border:1.5px solid #e2e8f0 !important; color:#475569 !important; background:#fff !important; padding:10px 14px !important; }
  .stButton > button:hover, .stDownloadButton > button:hover { border-color:#1d4ed8 !important; color:#1d4ed8 !important; }
  .stButton > button[kind="primary"] { border:none !important; }
  .stButton > button p, .stDownloadButton > button p { white-space:normal; }

  /* Misc */
  .stAlert { border-radius:10px !important; font-size:14px !important; }
  .session-box { background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:12px 14px; margin:12px 0; }
  .session-label { font-size:10px; color:#94a3b8; font-weight:600; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:4px; }
  .session-id { font-family:'DM Mono',monospace; font-size:12px; color:#1d4ed8; word-break:break-all; }
  .session-sub { font-size:11px; color:#94a3b8; margin-top:3px; }
  .status-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:5px; vertical-align:middle; }
  .status-dot.ok { background:#22c55e; }
  .status-dot.err { background:#ef4444; }
  .cf-warning { background:#fffbeb; border:1px solid #fde68a; border-radius:8px; padding:12px 16px; font-size:12px; color:#92400e; margin-top:16px; }
  .cf-success { background:#f0fdf4; border:1px solid #bbf7d0; border-radius:10px; padding:14px 20px; margin-bottom:20px; display:flex; align-items:center; gap:10px; }
  .cf-thread { font-family:'DM Mono',monospace; font-size:11px; color:#94a3b8; word-break:break-all; }
  .cf-hint { font-size:12px; color:#94a3b8; margin:-6px 0 10px; line-height:1.4; }
  .cf-counter { text-align:right; font-size:12px; margin-top:4px; }

  /* ═════════════ TABLETTES & PETITS ÉCRANS (≤ 992px) ═════════════ */
  @media (max-width: 992px) {
    .main .block-container { padding: 0.75rem 1rem 3rem !important; }

    /* Sidebar : panneau superposé (et non plus 336px qui écrasent le contenu) */
    section[data-testid="stSidebar"] { position: fixed !important; top: 0; left: 0; bottom: 0; height: 100% !important; z-index: 999991; width: min(320px, 86vw) !important; min-width: 0 !important; max-width: 86vw !important; }
    section[data-testid="stSidebar"][aria-expanded="true"] { box-shadow: 0 0 48px rgba(15,23,42,0.30); }
    section[data-testid="stSidebar"] > div { width: 100% !important; }
    div[data-testid="stSidebarResizeHandle"], .resize-handle { display: none !important; }

    /* Colonnes empilées (Streamlit ne le fait qu'à ≤ 640px) */
    div[data-testid="stHorizontalBlock"]:not(:has(> div[data-testid="column"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] > .element-container .cf-row-keep)) { flex-wrap: wrap !important; row-gap: 1rem !important; }
    div[data-testid="stHorizontalBlock"]:not(:has(> div[data-testid="column"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] > .element-container .cf-row-keep)) > div[data-testid="column"] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; }

    /* Ordre : sur mobile l'essentiel d'abord */
    div[data-testid="column"]:has(.cf-actions-first) { order: -1; }
    .element-container:has(> .stMarkdown .cf-desktop-only) { display: none; }
    .element-container:has(> .stMarkdown .cf-mobile-only) { display: block; }
    .element-container:has(.cf-history-card) { order: 30; }

    /* Bouton menu centré dans l'en-tête de page */
    [data-testid="collapsedControl"] { top: 22px; left: 22px; width: 42px; height: 42px; }

    /* En-tête de page : place pour le bouton menu */
    .page-header { margin: 0 0 1rem; padding: 12px 14px 12px 74px; border: 1px solid #e2e8f0; border-radius: 12px; min-height: 68px; }
    .page-header h2 { font-size: 18px; line-height: 1.25; }
    .page-header p { font-size: 12px; }
    .ph-right { gap: 8px; }

    /* Stepper compact */
    .stepper { padding: 14px 16px; margin-bottom: 16px; }
    .step-circle { width: 30px; height: 30px; font-size: 12px; }
    .step-sub { display: none; }
    .step-name { font-size: 13px; }
    .step-connector { flex: 1 1 12px; min-width: 10px; }
    .step-item { flex: 0 1 auto; gap: 8px; }
    .step-item.pending .step-text, .step-item.done .step-text { display: none; }

    /* Cartes */
    .cf-card { margin-bottom: 12px; }
    .cf-card, div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] > .element-container:first-child .cf-card-mark) { padding: 16px !important; margin-bottom: 12px; }
    .question-card { padding: 20px 18px; }
    .question-text { font-size: 18px; }
    .report-doc .rp-k { flex-basis: 120px; }

    /* Formulaires : 16px évite le zoom automatique d'iOS au focus */
    .stTextArea textarea, .stTextInput input { font-size: 16px !important; }
    .stButton > button, .stDownloadButton > button { min-height: 46px; }
    .stButton > button p, .stDownloadButton > button p { line-height: 1.3; }
  }

  /* ═════════════ TÉLÉPHONES (≤ 640px) ═════════════ */
  @media (max-width: 640px) {
    .main .block-container { padding: 0.6rem 0.75rem 3rem !important; }
    .page-header { padding: 10px 12px 10px 72px; }
    [data-testid="collapsedControl"] { top: 20px; left: 20px; }
    .page-header h2 { font-size: 16px; }
    .page-header p { display: none; }
    .avatar { width: 30px; height: 30px; font-size: 12px; }
    .ph-meta { font-size: 12px; }
    .stepper { padding: 12px; }
    .step-item.active .step-name { font-size: 12.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .step-item.active { flex: 1 1 auto; min-width: 0; }
    .step-connector { flex: 0 0 12px; min-width: 8px; margin: 0 3px; }
    .step-item.active .step-text { min-width: 0; overflow: hidden; }
    .summary-card, .rec-card { max-height: none; font-size: 12.5px; padding: 14px; }
    .history-item { padding-left: 12px; }
    .report-doc { font-size: 13.5px; }
    .report-doc .rp-title { font-size: 16px; }
    .report-doc .rp-kv-row { flex-direction: column; gap: 2px; padding: 8px 12px; }
    .report-doc .rp-k { flex-basis: auto; }
    /* boutons d'action : pleine largeur, empilés */
    div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] > .element-container .cf-row-keep) { flex-wrap: wrap !important; }
    div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] > .element-container .cf-row-keep) > div[data-testid="column"] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; }
    .stButton > button[kind="primary"] { padding: 12px 16px !important; }
  }

  @media (max-width: 380px) {
    .main .block-container { padding-left: 0.5rem !important; padding-right: 0.5rem !important; }
    .cf-card, div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] > .element-container:first-child .cf-card-mark) { padding: 12px !important; }
    .question-text { font-size: 17px; }
    .step-circle { width: 28px; height: 28px; }
  }
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

# ─── API Helpers ──────────────────────────────────────────────────────────────

def api_post(endpoint, payload, timeout=180):
    try:
        r = requests.post(f"{API_BASE}{endpoint}", json=payload, timeout=timeout)
        if r.status_code >= 400:
            try: detail = r.json().get("detail", r.text)
            except: detail = r.text
            st.error(f"Erreur API {r.status_code} : {detail}")
            return None
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error(f"Backend inaccessible ({API_BASE}). Vérifiez que Docker tourne.")
        return None
    except requests.exceptions.Timeout:
        st.error("Timeout — le backend met trop de temps.")
        return None
    except Exception as e:
        st.error(f"Erreur : {e}")
        return None

def api_get(endpoint, timeout=30):
    try:
        r = requests.get(f"{API_BASE}{endpoint}", timeout=timeout)
        return r.json() if r.status_code < 400 else None
    except: return None

def get_pdf_bytes(thread_id):
    try:
        r = requests.get(f"{API_BASE}/consultation/{thread_id}/report/pdf", timeout=30)
        return r.content if r.status_code == 200 else None
    except: return None

# ─── UI helpers ───────────────────────────────────────────────────────────────

def card_mark():
    """Marqueur invisible : le conteneur Streamlit qui le contient devient une 'carte' (cf. CSS)."""
    st.markdown('<span class="cf-card-mark"></span>', unsafe_allow_html=True)

def page_header(title, subtitle, right_html=""):
    st.markdown(
        f'<div class="page-header"><div class="ph-text"><h2>{title}</h2><p>{subtitle}</p></div>'
        f'<div class="ph-right">{right_html}<div class="avatar">Dr</div></div></div>',
        unsafe_allow_html=True,
    )

def collapse_sidebar_on_small_screens():
    """
    Replie la sidebar si l'écran fait ≤ 992px (téléphone / tablette en portrait).
    Streamlit ne le fait pas seul au-dessus de 768px et la sidebar masquait alors tout le contenu.
    Script volontairement tolérant : en cas d'échec, il ne se passe rien.
    """
    components.html(
        """<script>
        (function () {
          var tries = 0;
          function go() {
            try {
              var d = window.parent.document;
              if (window.parent.innerWidth > 992) return;
              var sb = d.querySelector('section[data-testid="stSidebar"]');
              if (!sb) { if (tries++ < 20) setTimeout(go, 150); return; }
              if (sb.getAttribute('aria-expanded') !== 'true') return;
              var btn = d.querySelector('[data-testid="stSidebarCollapseButton"] button');
              if (btn) btn.click(); else if (tries++ < 20) setTimeout(go, 150);
            } catch (e) { /* ignore */ }
          }
          go();
        })();
        </script>""",
        height=0,
    )

# ─── Session state ────────────────────────────────────────────────────────────

DEFAULTS = {
    "screen": "home", "thread_id": None, "patient_name": "Anonyme",
    "patient_case": "", "pending_case": "", "current_question": None,
    "question_index": 0, "questions_asked": [], "answers_given": [],
    "preliminary_summary": "", "intermediate_recommendation": "",
    "final_report": "", "workflow_status": "", "consultation_date": "",
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

SCREENS = [("home","Informations patient","👤"),("questioning","Questionnaire","📋"),("physician","Validation médicale","🩺"),("report","Rapport final","📄")]
SCREEN_ORDER = [s[0] for s in SCREENS]
current_idx = SCREEN_ORDER.index(st.session_state.screen)

# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown('<div class="cf-logo"><div class="cf-logo-icon">⚕</div><div><div class="cf-logo-text">ClinicalFlow</div><div class="cf-logo-sub">Orientation Clinique Simulée</div></div></div>', unsafe_allow_html=True)
    st.markdown('<p class="nav-section-label">Navigation</p>', unsafe_allow_html=True)

    for i, (key, label, icon) in enumerate(SCREENS):
        if i < current_idx:
            badge = '<span class="nav-badge done">✓</span>'; cls = "done"
        elif i == current_idx:
            badge = f'<span class="nav-badge active">{i+1}/4</span>'; cls = "active"
        else:
            badge = ""; cls = "disabled"
        st.markdown(f'<div class="nav-item {cls}"><span class="nav-icon">{icon}</span>{label}{badge}</div>', unsafe_allow_html=True)

    st.markdown('<hr style="margin:16px 0">', unsafe_allow_html=True)
    st.markdown('<p class="nav-section-label">Outils</p>', unsafe_allow_html=True)
    st.markdown('<div class="nav-item"><span class="nav-icon">📖</span>Guide des questions</div>', unsafe_allow_html=True)
    st.markdown('<div class="nav-item"><span class="nav-icon">🔗</span>Protocoles médicaux</div>', unsafe_allow_html=True)

    if st.session_state.thread_id:
        st.markdown('<hr style="margin:16px 0">', unsafe_allow_html=True)
        st.markdown('<p class="nav-section-label">Session active</p>', unsafe_allow_html=True)
        answered_sb = len(st.session_state.answers_given)
        st.markdown(f'<div class="session-box"><div class="session-label">Thread ID</div><div class="session-id">{esc(st.session_state.thread_id[:28])}…</div><div class="session-sub">Question {answered_sb} sur 5</div></div>', unsafe_allow_html=True)

    st.markdown('<hr style="margin:16px 0">', unsafe_allow_html=True)
    health = api_get("/health", timeout=4)
    dot_cls = "ok" if health else "err"
    dot_txt = "Backend connecté" if health else "Backend hors ligne"
    dot_color = "#64748b" if health else "#ef4444"
    st.markdown(f'<div style="font-size:13px;color:{dot_color};padding:0 20px"><span class="status-dot {dot_cls}"></span>{dot_txt}</div>', unsafe_allow_html=True)

    st.markdown('<hr style="margin:12px 0">', unsafe_allow_html=True)
    with st.expander("Historique des consultations"):
        hist = api_get("/consultations/history")
        if hist and hist.get("consultations"):
            for c in hist["consultations"][-6:]:
                color = "#16a34a" if "complet" in c.get("status","").lower() else "#64748b"
                st.markdown(f'<div class="hist-row" style="color:{color}"><code>{esc(c["thread_id"][:8])}…</code> — {esc(c.get("status","?"))}</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div style="font-size:12px;color:#94a3b8">Aucune session.</div>', unsafe_allow_html=True)

    st.markdown('<hr style="margin:12px 0">', unsafe_allow_html=True)
    if st.button("＋ Nouvelle consultation", use_container_width=True):
        for k in list(st.session_state.keys()): del st.session_state[k]
        st.rerun()
    st.markdown('<div style="font-size:11px;color:#cbd5e1;padding:12px 20px;line-height:1.5">© 2025 ClinicalFlow · v2.1<br>Usage académique uniquement</div>', unsafe_allow_html=True)

# Repli automatique de la sidebar sur petits écrans (au 1er affichage et après « Nouvelle consultation »)
if not st.session_state.get("_sb_init"):
    st.session_state["_sb_init"] = True
    collapse_sidebar_on_small_screens()

# ─── Stepper ─────────────────────────────────────────────────────────────────

def render_stepper():
    meta = [
        ("Informations patient","Complétée" if current_idx>0 else "En cours"),
        ("Questionnaire","Complétée" if current_idx>1 else ("En cours" if current_idx==1 else "En attente")),
        ("Validation médicale","Complétée" if current_idx>2 else ("En cours" if current_idx==2 else "En attente")),
        ("Rapport final","Complétée" if current_idx>3 else ("En cours" if current_idx==3 else "En attente")),
    ]
    parts = []
    for i,(name,sub) in enumerate(meta):
        if i > 0:
            conn_cls = "done" if i<=current_idx else ""
            parts.append(f'<div class="step-connector {conn_cls}"></div>')
        c_cls = "done" if i<current_idx else ("active" if i==current_idx else "pending")
        icon = "✓" if i<current_idx else str(i+1)
        parts.append(f'<div class="step-item {c_cls}"><div class="step-circle {c_cls}">{icon}</div><div class="step-text"><span class="step-name {c_cls}">{name}</span><span class="step-sub {c_cls}">{sub}</span></div></div>')
    st.markdown(f'<div class="stepper">{"".join(parts)}</div>', unsafe_allow_html=True)

Q_LABELS = ["Durée des symptômes","Fièvre","Douleur thoracique","Difficultés respiratoires","Médicaments actuels"]
HINTS = ["Précisez depuis combien de jours ou semaines.","Indiquez la température si connue.","Mentionnez l'intensité et la localisation.","Précisez si au repos, à l'effort ou les deux.","Listez les médicaments avec posologie si possible."]

# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 1 — Informations patient
# ═══════════════════════════════════════════════════════════════════════════════

if st.session_state.screen == "home":
    page_header("Nouvelle consultation", "Étape 1 sur 4 — Saisie des informations patient")
    render_stepper()

    col_main, col_side = st.columns([2, 1], gap="large")
    EXAMPLES = [
        ("🌡️","Syndrome grippal","Patient de 45 ans avec fièvre 38.8°C depuis 2 jours, toux sèche et fatigue intense."),
        ("🩹","Douleur abdominale","Femme de 30 ans, douleur abdominale droite depuis 24h, nausées, pas de fièvre."),
        ("🧠","Céphalées intenses","Homme de 60 ans, céphalées intenses, photophobie, légère raideur de la nuque."),
    ]

    with col_main:
        with st.container():
            card_mark()
            st.markdown('<div class="cf-card-label">Identité du patient</div>', unsafe_allow_html=True)
            patient_name = st.text_input("Nom patient", value=st.session_state.get("patient_name",""), placeholder="ex: Patient A, M. Dupont…", label_visibility="collapsed")

        with st.container():
            card_mark()
            st.markdown('<div class="cf-card-label">Motif de consultation</div><p style="font-size:15px;color:#475569;margin-bottom:12px">Décrivez le cas clinique avec précision — symptômes, durée, contexte, antécédents pertinents.</p>', unsafe_allow_html=True)
            patient_case = st.text_area("Cas", value=st.session_state.pending_case, placeholder="Ex : Patient de 45 ans présentant une fièvre à 38.8°C depuis 2 jours, accompagnée d'une toux sèche et d'une fatigue intense...", height=200, label_visibility="collapsed")
            ct = len(patient_case or "")
            ct_color = "#16a34a" if ct >= 20 else "#94a3b8"
            st.markdown(f'<div class="cf-counter" style="color:{ct_color}">{ct} caractères</div>', unsafe_allow_html=True)

        if st.button("Démarrer la consultation →", type="primary", use_container_width=True):
            case_to_use = (patient_case or st.session_state.pending_case).strip()
            if len(case_to_use) < 10:
                st.warning("Veuillez décrire le cas patient (minimum 10 caractères).")
            else:
                with st.spinner("Initialisation de la consultation…"):
                    sr = api_post("/sessions/start", {"patient_name": patient_name or "Anonyme"})
                    if not sr: st.stop()
                    tid = sr["thread_id"]
                    cr = api_post("/consultation/start", {"thread_id": tid, "patient_initial_case": case_to_use})
                    if not cr: st.stop()
                st.session_state.thread_id = tid
                st.session_state.patient_name = patient_name or "Anonyme"
                st.session_state.patient_case = case_to_use
                st.session_state.pending_case = ""
                st.session_state.current_question = cr.get("current_question") or f"[Question 1/5] {CLINICAL_QUESTIONS_STATIC[0]}"
                st.session_state.question_index = 0
                st.session_state.questions_asked = []
                st.session_state.answers_given = []
                st.session_state.consultation_date = datetime.now().strftime("%d %b %Y à %H:%M")
                st.session_state.screen = "questioning"
                st.rerun()

    with col_side:
        with st.container():
            card_mark()
            st.markdown('<div class="cf-card-label">Exemples de cas cliniques</div>', unsafe_allow_html=True)
            for icon, title, text in EXAMPLES:
                if st.button(f"{icon}  {title}", key=f"ex_{title}", use_container_width=True):
                    st.session_state.pending_case = text
                    st.rerun()
                st.markdown(f'<div class="cf-hint">{esc(text[:70])}…</div>', unsafe_allow_html=True)
        st.markdown('<div class="cf-card cf-card-sm"><div class="cf-card-label">Protocole de collecte</div><div style="font-size:13px;color:#475569;line-height:1.7">Le Diagnostic Agent posera <strong>5 questions ciblées</strong> pour qualifier le tableau clinique. La synthèse est générée automatiquement.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="cf-warning">⚠️ Système académique · Usage éducatif uniquement · Urgences → 15 / 112</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 2 — Questionnaire clinique
# ═══════════════════════════════════════════════════════════════════════════════

elif st.session_state.screen == "questioning":
    answered = len(st.session_state.answers_given)
    page_header("Questionnaire clinique", "Étape 2 sur 4 — Collecte des informations patient", f'<span class="ph-meta">{answered}/5 réponses</span>')
    render_stepper()

    col_main, col_side = st.columns([2, 1], gap="large")

    with col_main:
        pct = int((answered / 5) * 100)
        st.markdown(f'<div class="cf-card cf-card-sm" style="margin-bottom:20px"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px"><span style="font-size:14px;font-weight:600;color:#0f172a">Progression du questionnaire</span><span style="font-size:14px;font-weight:700;color:#1d4ed8;white-space:nowrap">{pct}% ({answered}/5)</span></div><div class="cf-progress-wrap"><div class="cf-progress-fill" style="width:{pct}%"></div></div></div>', unsafe_allow_html=True)

        if st.session_state.questions_asked:
            items = []
            for i,(q,a) in enumerate(zip(st.session_state.questions_asked, st.session_state.answers_given)):
                items.append(f'<div class="history-item"><div class="history-head"><span class="history-qn">Q{i+1}</span><span class="done-badge">✓ Répondu</span></div><div class="history-q-text">{esc(q)}</div><div class="history-a">{esc(a)}</div></div>')
            st.markdown(f'<div class="cf-card cf-history-card"><div class="cf-card-label">Questions et réponses</div>{"".join(items)}</div>', unsafe_allow_html=True)

        if answered >= 5:
            state_resp = api_get(f"/consultation/{st.session_state.thread_id}")
            if state_resp:
                ws = state_resp.get("workflow_status","")
                if ws in ("awaiting_physician","generating_report","completed") or state_resp.get("preliminary_summary"):
                    st.session_state.preliminary_summary = state_resp.get("preliminary_summary","")
                    st.session_state.intermediate_recommendation = state_resp.get("intermediate_recommendation","")
                    st.session_state.screen = "physician"
                    st.rerun()
            st.info("⏳ Génération de la synthèse en cours… Cela peut prendre 10 à 30 secondes.")
            if st.button("🔄 Vérifier si la synthèse est prête"):
                st.rerun()
        else:
            current_q = st.session_state.current_question
            if not current_q:
                sr = api_get(f"/consultation/{st.session_state.thread_id}")
                if sr and sr.get("workflow_status") == "awaiting_physician":
                    st.session_state.preliminary_summary = sr.get("preliminary_summary","")
                    st.session_state.intermediate_recommendation = sr.get("intermediate_recommendation","")
                    st.session_state.screen = "physician"
                    st.rerun()
                if answered < len(CLINICAL_QUESTIONS_STATIC):
                    current_q = f"[Question {answered+1}/5] {CLINICAL_QUESTIONS_STATIC[answered]}"
                    st.session_state.current_question = current_q

            if current_q:
                display_q = current_q.split("]",1)[-1].strip() if "]" in current_q else current_q
                q_num = answered + 1
                hint = HINTS[answered] if answered < len(HINTS) else ""
                hint_html = f'<p class="question-hint">💡 {hint}</p>' if hint else ""

                st.markdown(f'<div class="question-card"><div class="question-number">{q_num}</div><p class="question-text">{esc(display_q)}</p>{hint_html}</div>', unsafe_allow_html=True)

                answer = st.text_area("Réponse", placeholder="Saisissez la réponse du patient avec précision…", height=130, key=f"ans_{answered}", label_visibility="collapsed")
                ct2 = len(answer) if answer else 0
                st.markdown(f'<div class="cf-counter" style="color:#94a3b8;margin-top:2px">{ct2} / 1000</div>', unsafe_allow_html=True)

                is_last = (answered == 4)
                btn_label = "Terminer le questionnaire →" if is_last else "Question suivante →"
                if st.button(btn_label, type="primary", use_container_width=True):
                    if not answer or not answer.strip():
                        st.warning("Veuillez saisir une réponse avant de continuer.")
                    else:
                        spinner_msg = "Génération de la synthèse clinique par le Diagnostic Agent…" if is_last else "Enregistrement de la réponse…"
                        with st.spinner(spinner_msg):
                            resp = api_post("/consultation/resume", {"thread_id": st.session_state.thread_id, "action": "answer", "patient_answer": answer.strip()}, timeout=180)
                        if resp:
                            st.session_state.questions_asked.append(display_q)
                            st.session_state.answers_given.append(answer.strip())
                            status = resp.get("status","")
                            if status == "awaiting_physician":
                                st.session_state.preliminary_summary = resp.get("preliminary_summary","")
                                st.session_state.intermediate_recommendation = resp.get("intermediate_recommendation","")
                                st.session_state.screen = "physician"
                            else:
                                nq = resp.get("current_question")
                                if not nq:
                                    ni = len(st.session_state.answers_given)
                                    if ni < len(CLINICAL_QUESTIONS_STATIC):
                                        nq = f"[Question {ni+1}/5] {CLINICAL_QUESTIONS_STATIC[ni]}"
                                st.session_state.current_question = nq
                                st.session_state.question_index = resp.get("question_index", answered+1)
                            st.rerun()
            else:
                st.info("Chargement de la question en cours…")
                if st.button("🔄 Rafraîchir"): st.rerun()

    with col_side:
        pn = esc(st.session_state.get("patient_name","Anonyme"))
        case_full = st.session_state.patient_case
        case_preview = esc((case_full[:110]+"…") if len(case_full)>110 else case_full)
        cd = esc(st.session_state.get("consultation_date","—"))
        st.markdown(
            '<div class="cf-card"><div class="cf-card-title"><span>👤</span><span style="font-size:15px">Dossier patient</span></div>'
            f'<div class="dossier-section"><div class="dossier-label">Patient</div><div class="dossier-value">{pn}</div></div>'
            f'<div class="dossier-section"><div class="dossier-label">Date de consultation</div><div class="dossier-value">{cd}</div></div>'
            f'<div class="dossier-section"><div class="dossier-label">Motif de consultation</div><div class="dossier-value small">{case_preview}</div></div>'
            '<div class="dossier-section"><div class="dossier-label">Statut</div><span class="status-pill active">● En cours</span></div>'
            f'<div class="dossier-section" style="margin-bottom:0"><div class="dossier-label">Progression</div><div class="dossier-value">Question {min(answered+1,5)} sur 5</div></div></div>',
            unsafe_allow_html=True)

        guide = []
        for i,label in enumerate(Q_LABELS):
            if i < answered: cls="done"; num_cls="done"; icon="✓"
            elif i == answered: cls="active"; num_cls="active"; icon=str(i+1)
            else: cls=""; num_cls=""; icon=str(i+1)
            guide.append(f'<div class="q-guide-item {cls}"><div class="q-guide-num {num_cls}">{icon}</div><span>{label}</span></div>')
        st.markdown(f'<div class="cf-card"><div class="cf-card-title" style="margin-bottom:10px"><span>📋</span><span style="font-size:15px">Guide des questions</span></div>{"".join(guide)}</div>', unsafe_allow_html=True)

        st.markdown('<div class="cf-card cf-card-sm"><div style="font-size:13px;font-weight:600;color:#0f172a;margin-bottom:6px">💡 Aide rapide</div><div style="font-size:13px;color:#475569;line-height:1.6">Répondez avec précision. Toutes les informations collectées alimentent la synthèse clinique IA.</div></div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 3 — Validation médicale
# ═══════════════════════════════════════════════════════════════════════════════

elif st.session_state.screen == "physician":
    page_header("Validation médicale", "Étape 3 sur 4 — Revue et validation par le médecin (Human-in-the-Loop)", '<span class="status-pill waiting">⏳ En attente</span>')
    render_stepper()

    if not st.session_state.preliminary_summary:
        with st.spinner("Chargement de la synthèse clinique…"):
            sr2 = api_get(f"/consultation/{st.session_state.thread_id}")
        if sr2:
            st.session_state.preliminary_summary = sr2.get("preliminary_summary","")
            st.session_state.intermediate_recommendation = sr2.get("intermediate_recommendation","")

    col_main, col_side = st.columns([3, 2], gap="large")

    with col_main:
        summary_html = block_text(st.session_state.preliminary_summary) if st.session_state.preliminary_summary else "Chargement…"
        st.markdown(f'<div class="cf-card"><div class="cf-card-title"><span>🤖</span><span>Synthèse clinique — Diagnostic Agent</span></div><div class="summary-card">{summary_html}</div></div>', unsafe_allow_html=True)

        reco_html = block_text(st.session_state.intermediate_recommendation) if st.session_state.intermediate_recommendation else "Chargement…"
        st.markdown(f'<div class="cf-card"><div class="cf-card-title"><span>📊</span><span>Recommandation clinique intermédiaire</span></div><div class="rec-card">{reco_html}</div></div>', unsafe_allow_html=True)

        with st.container():
            card_mark()
            st.markdown('<div class="cf-card-title" style="margin-bottom:18px"><span>✍️</span><span>Formulaire de validation médicale</span></div>', unsafe_allow_html=True)
            st.markdown('<div class="cf-card-label">Traitement proposé</div>', unsafe_allow_html=True)
            treatment = st.text_area("Traitement", placeholder="Ex : Paracétamol 1g × 3/jour pendant 5 jours, repos strict 48h…", height=100, label_visibility="collapsed", key="treatment_field")
            st.markdown('<div class="cf-card-label" style="margin-top:14px">Conduite à tenir</div>', unsafe_allow_html=True)
            conduct = st.text_area("Conduite", placeholder="Ex : Surveillance à 48h, bilan NFS-CRP si persistance…", height=100, label_visibility="collapsed", key="conduct_field")
            st.markdown('<div class="cf-card-label" style="margin-top:14px">Validation et commentaires <span style="color:#ef4444">*</span></div><div style="font-size:12px;color:#94a3b8;margin-bottom:6px">Champ obligatoire pour générer le rapport.</div>', unsafe_allow_html=True)
            validation_note = st.text_area("Validation", placeholder="Ex : Tableau grippal sans signe de gravité. Prise en charge ambulatoire.", height=130, label_visibility="collapsed", key="validation_field")
            st.markdown('<hr style="margin:20px 0">', unsafe_allow_html=True)

            c1, c2 = st.columns([2,1])
            with c1:
                st.markdown('<span class="cf-row-keep"></span>', unsafe_allow_html=True)
                if st.button("✅ Valider et générer le rapport", type="primary", use_container_width=True):
                    if not validation_note or not validation_note.strip():
                        st.warning("Le champ 'Validation et commentaires' est obligatoire.")
                    else:
                        with st.spinner("Génération du rapport final par le Report Agent…"):
                            resp2 = api_post("/consultation/resume", {"thread_id": st.session_state.thread_id, "action": "physician_review", "treatment": (treatment or "").strip(), "conduct_to_hold": (conduct or "").strip(), "validation": validation_note.strip()}, timeout=180)
                        if resp2:
                            st.session_state.final_report = resp2.get("final_report","")
                            st.session_state.screen = "report"
                            st.rerun()
            with c2:
                if st.button("↩ Retour", use_container_width=True):
                    st.session_state.screen = "questioning"; st.rerun()

    with col_side:
        pn = esc(st.session_state.get("patient_name","Anonyme"))
        cd = esc(st.session_state.get("consultation_date","—"))
        mini = []
        for i,(q,a) in enumerate(zip(st.session_state.questions_asked, st.session_state.answers_given)):
            short_q = Q_LABELS[i] if i < len(Q_LABELS) else f"Q{i+1}"
            mini.append(f'<div style="margin-bottom:12px"><div class="answer-mini-q">{short_q}</div><div class="answer-mini-a">{esc(a[:80])}{"…" if len(a)>80 else ""}</div></div>')
        mini_html = f'<div class="cf-card-label" style="margin-top:16px">Synthèse des réponses</div>{"".join(mini)}' if mini else ""
        st.markdown(
            '<div class="cf-card"><div class="cf-card-title" style="margin-bottom:16px"><span>👤</span><span style="font-size:15px">Résumé du dossier</span></div>'
            f'<div class="dossier-section"><div class="dossier-label">Patient</div><div class="dossier-value">{pn}</div></div>'
            f'<div class="dossier-section"><div class="dossier-label">Date</div><div class="dossier-value">{cd}</div></div>'
            '<div class="dossier-section"><div class="dossier-label">Réponses collectées</div><div class="dossier-value">5 / 5 <span class="done-badge" style="margin-left:6px">✓ Complètes</span></div></div>'
            f'{mini_html}</div>', unsafe_allow_html=True)
        st.markdown('<div class="cf-warning">⚠️ Cette validation est requise avant la génération du rapport final.</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# ÉCRAN 4 — Rapport final
# ═══════════════════════════════════════════════════════════════════════════════

elif st.session_state.screen == "report":
    page_header("Rapport final", "Étape 4 sur 4 — Rapport d'orientation clinique généré", '<span class="status-pill done">✓ Consultation terminée</span>')
    render_stepper()

    if not st.session_state.final_report:
        with st.spinner("Chargement du rapport…"):
            rr = api_get(f"/consultation/{st.session_state.thread_id}/report")
        if rr: st.session_state.final_report = rr.get("final_report","")

    if st.session_state.final_report:
        st.markdown('<div class="cf-success"><span style="font-size:18px">✅</span><div><div style="font-size:14px;font-weight:600;color:#166534">Rapport généré avec succès</div><div style="font-size:13px;color:#16a34a">Disponible en téléchargement ci-dessous.</div></div></div>', unsafe_allow_html=True)
        pn = esc(st.session_state.get("patient_name","Anonyme"))
        cd = esc(st.session_state.get("consultation_date","—"))
        info_card = (
            '<div class="cf-card __CLS__">'
            f'<div class="dossier-section"><div class="dossier-label">Patient</div><div class="dossier-value">{pn}</div></div>'
            f'<div class="dossier-section"><div class="dossier-label">Consultation</div><div class="dossier-value">{cd}</div></div>'
            f'<div class="dossier-section" style="margin-bottom:0"><div class="dossier-label">Thread ID</div><div class="cf-thread">{esc(st.session_state.thread_id)}</div></div></div>')
        warn_card = '<div class="cf-warning __CLS__">⚠️ Rapport généré dans le cadre d\'un projet académique. Ne constitue pas un diagnostic médical.</div>'
        col_main, col_side = st.columns([10, 3], gap="large")
        with col_main:
            st.markdown(f'<div class="cf-card"><div class="cf-card-label">Rapport d\'orientation clinique simulée</div><div class="report-doc">{format_report_html(st.session_state.final_report)}</div></div>', unsafe_allow_html=True)
            # mobile / tablette : infos du dossier sous le rapport (la colonne latérale passe au-dessus)
            st.markdown(info_card.replace("__CLS__", "cf-mobile-only"), unsafe_allow_html=True)
            st.markdown(warn_card.replace("__CLS__", "cf-mobile-only"), unsafe_allow_html=True)

        with col_side:
            with st.container():
                card_mark()
                st.markdown('<span class="cf-actions-first"></span><div class="cf-card-label">Actions</div>', unsafe_allow_html=True)
                st.download_button("📥 Télécharger (.txt)", data=st.session_state.final_report.encode("utf-8"), file_name=f"rapport_{st.session_state.thread_id[:8]}.txt", mime="text/plain", use_container_width=True)
                # le PDF est généré une seule fois par consultation (et non à chaque rafraîchissement de l'écran)
                pdf_key = f"_pdf_{st.session_state.thread_id}"
                if not st.session_state.get(pdf_key):
                    st.session_state[pdf_key] = get_pdf_bytes(st.session_state.thread_id)
                pdf = st.session_state.get(pdf_key)
                if pdf:
                    st.download_button("📄 Télécharger (.pdf)", data=pdf, file_name=f"rapport_{st.session_state.thread_id[:8]}.pdf", mime="application/pdf", use_container_width=True)
                st.markdown('<hr style="margin:14px 0">', unsafe_allow_html=True)
                if st.button("＋ Nouvelle consultation", use_container_width=True, type="primary"):
                    for k in list(st.session_state.keys()): del st.session_state[k]
                    st.rerun()

            st.markdown(info_card.replace("__CLS__", "cf-desktop-only"), unsafe_allow_html=True)
            st.markdown(warn_card.replace("__CLS__", "cf-desktop-only"), unsafe_allow_html=True)
    else:
        st.warning("Rapport non disponible.")
        if st.button("🔄 Rafraîchir"): st.rerun()
