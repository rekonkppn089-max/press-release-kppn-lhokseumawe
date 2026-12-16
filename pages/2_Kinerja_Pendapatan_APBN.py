import base64
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from datetime import datetime
from html import escape as _esc_html
from pathlib import Path

from utils import (
    tampilkan_header, tampilkan_sidebar, display_pendapatan_infographic, get_data,
    parse_value, format_otomatis
)

# Konfigurasi Halaman
st.set_page_config(
    layout="wide",
    page_title="Kinerja Pendapatan APBN",
    page_icon=None
)

SHEET_PENDAPATAN = "KINERJA PENDAPATAN APBN"
REPORT_YEAR = 2026

BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
    "Agustus", "September", "Oktober", "November", "Desember"
]

# Custom CSS (latar & sidebar disamakan dengan Home)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');
    .stApp { background: #F2F5F9; }

    [data-testid="stSidebar"] { background: #082F50; }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] strong,
    [data-testid="stSidebar"] a,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] li { color: #F7FBFF !important; }

    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.2); }

    .main-title {
        text-align: center;
        color: #2b5876;
        font-size: 2.8rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        background: linear-gradient(to right, #2b5876, #4e4376);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .sub-header {
        text-align: center;
        color: #4a6fa5;
        font-size: 1.8rem;
        margin-top: 0 !important;
        margin-bottom: 0.5rem;
        font-weight: 500;
    }

    .period {
        text-align: center;
        color: #6b7280;
        font-size: 2rem;
        margin-bottom: 1.5rem;
    }

    .back-button {
        display: flex;
        justify-content: center;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }

    .divider {
        margin: 1.5rem 0;
        border: 0;
        height: 1px;
        background-image: linear-gradient(to right, rgba(0,0,0,0), rgba(75, 85, 99, 0.5), rgba(0,0,0,0));
    }

    /* Bagian baru: grafik, penjelasan, filter */
    .sec-title { color: #153B5B; font-size: 18px; font-weight: 800; margin: 18px 0 4px; }
    .sec-help { color: #718295; font-size: 12px; margin-bottom: 10px; }

    .st-key-filterbar {
        background: white;
        border: 1px solid #E1E8EF;
        border-radius: 14px;
        padding: 12px 16px 4px;
        margin-bottom: 14px;
    }

    .st-key-grafik {
        background: white;
        border: 1px solid #E1E8EF;
        border-radius: 14px;
        padding: 14px 16px 6px;
        box-shadow: 0 3px 10px rgba(20,50,75,.04);
    }

    .ringkas {
        background: white;
        border: 1px solid #E1E8EF;
        border-left: 5px solid #1687C9;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 3px 10px rgba(20,50,75,.04);
        color: #334155;
        font-size: 14px;
        line-height: 1.65;
    }
    .ringkas h4 { margin: 0 0 8px; color: #082F50; font-size: 16px; }
    .ringkas ul { margin: 6px 0 0 18px; padding: 0; }
    .ringkas li { margin-bottom: 6px; }
    .ringkas b { color: #082F50; }

    .legenda { font-size: 12px; color: #52697D; margin: 2px 0 8px; }
    .legenda i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin: 0 5px 0 12px; vertical-align: -1px; }


/* ===== Tampilan profesional ===== */
.block-container{max-width:1240px;}
.hero-p{background:linear-gradient(120deg,#082F50 0%,#0E5A8F 60%,#1687C9 100%);color:#fff;
  border-radius:18px;padding:24px 28px;display:flex;justify-content:space-between;align-items:center;
  gap:16px;flex-wrap:wrap;box-shadow:0 8px 22px rgba(8,47,80,.18);margin:6px 0 18px;}
.hero-p-kicker{font-size:.72rem;letter-spacing:.09em;font-weight:700;opacity:.8;margin-bottom:6px;}
.hero-p-title{font-size:2rem;font-weight:800;line-height:1.15;}
.hero-p-sub{font-size:.9rem;opacity:.85;margin-top:6px;}
.hero-p-chip{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.3);
  padding:8px 16px;border-radius:999px;font-weight:700;font-size:.88rem;white-space:nowrap;}
.sec-title{display:flex;align-items:center;gap:10px;font-size:1.1rem !important;margin:26px 0 6px !important;}
.sec-title:before{content:"";width:5px;height:20px;border-radius:3px;background:#1687C9;display:inline-block;}
.st-key-filterbar [data-baseweb="select"]>div{border-radius:10px;}
.st-key-filterbar label p{font-weight:700 !important;color:#153B5B !important;font-size:.82rem !important;}
.foot-p{background:#fff;border:1px solid #E1E8EF;border-radius:12px;padding:12px 16px;
  color:#5B6B7C;font-size:.8rem;line-height:1.6;margin-top:6px;}
.foot-p b{color:#082F50;}


.rk-wrap{background:#fff;border:1px solid #E1E8EF;border-radius:14px;padding:6px 14px;box-shadow:0 3px 10px rgba(20,50,75,.04);overflow-x:auto;}
table.rk{width:100%;border-collapse:collapse;font-size:.88rem;}
table.rk th{text-align:left;color:#5B6B7C;font-size:.74rem;text-transform:uppercase;letter-spacing:.04em;padding:10px 8px;border-bottom:2px solid #EDF1F5;}
table.rk td{padding:11px 8px;border-bottom:1px solid #F0F3F7;color:#334155;vertical-align:middle;}
table.rk tr:last-child td{border-bottom:none;}
.rk-no{width:34px;font-weight:800;color:#1687C9;} .rk-nama{font-weight:700;color:#082F50;}
.rk-num{white-space:nowrap;} .rk-bar{min-width:190px;} .rk-bar b{color:#082F50;margin-left:8px;}
.rk-track{display:inline-block;vertical-align:middle;width:110px;height:8px;background:#EDF1F5;border-radius:999px;overflow:hidden;}
.rk-track>div{height:100%;border-radius:999px;}


/* Perbaiki perataan kolom (header logo di utils membuat semua kolom rata bawah) */
.stTabs [data-testid="stHorizontalBlock"], .st-key-filterbar [data-testid="stHorizontalBlock"]{align-items:stretch !important;}
.stTabs [data-testid="column"]:nth-of-type(n), .stTabs [data-testid="stColumn"]:nth-of-type(n),
.st-key-filterbar [data-testid="column"]:nth-of-type(n), .st-key-filterbar [data-testid="stColumn"]:nth-of-type(n){align-self:stretch !important;padding-bottom:0 !important;}
.stTabs .ringkas{height:100%;}
/* Ringkasan angka utama */
.kpi-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:4px 0 18px;}
.kpi{background:#fff;border:1px solid #E1E8EF;border-left:6px solid var(--k);border-radius:14px;
  padding:14px 18px;box-shadow:0 3px 10px rgba(20,50,75,.05);}
.kpi-top{display:flex;align-items:center;gap:8px;color:#5B6B7C;font-weight:700;font-size:.82rem;}
.kpi-ico{font-size:1.1rem;}
.kpi-nilai{font-size:1.9rem;font-weight:800;color:#082F50;line-height:1.2;margin:4px 0 6px;}
.kpi-bawah{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:.76rem;color:#7A8896;}
.kpi-chip{background:#E6F3FB;color:#082F50;font-weight:700;padding:2px 9px;border-radius:999px;}
.kpi-chip.naik{background:#E3F6EA;color:#13783A;} .kpi-chip.turun{background:#FDE8E8;color:#B42318;}
.fb-judul{font-weight:800;color:#153B5B;font-size:.95rem;margin-bottom:2px;}
.notis{background:#FFF8E6;border:1px solid #F6E0A8;color:#7A5B0E;border-radius:10px;
  padding:8px 12px;font-size:.8rem;margin:-4px 0 14px;}
/* Tab */
.stTabs [data-baseweb="tab-list"]{gap:6px;border-bottom:2px solid #E1E8EF;}
.stTabs [data-baseweb="tab"]{height:44px;padding:0 16px;border-radius:10px 10px 0 0;font-weight:700;color:#5B6B7C;}
.stTabs [aria-selected="true"]{color:#082F50 !important;background:#fff;}
.stTabs [data-baseweb="tab-highlight"]{background:#1687C9 !important;height:3px;}
.stTabs [data-baseweb="tab-panel"]{padding-top:14px;}
@media(max-width:800px){.kpi-grid{grid-template-columns:1fr;}}

/* ===== Rincian Penerimaan ===== */
.rc-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px;}
.rc-card{background:#fff;border:1px solid #E3E9F0;border-radius:16px;padding:18px 20px;
  box-shadow:0 2px 10px rgba(8,47,80,.05);border-top:5px solid var(--w);}
.rc-head{display:flex;align-items:center;gap:12px;margin-bottom:6px;}
.rc-ico{width:44px;height:44px;border-radius:12px;display:flex;align-items:center;
  justify-content:center;font-size:22px;background:var(--w2);}
.rc-judul{font-size:.9rem;color:#5B6B7C;font-weight:600;}
.rc-nilai{font-size:1.7rem;font-weight:800;color:#082F50;line-height:1.1;}
.rc-meta{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 12px;}
.rc-chip{font-size:.74rem;font-weight:700;padding:3px 10px;border-radius:999px;background:var(--w2);color:#082F50;}
.rc-chip.naik{background:#E3F6EA;color:#13783A;} .rc-chip.turun{background:#FDE8E8;color:#B42318;}
.rc-bar{height:8px;background:#EDF1F5;border-radius:999px;overflow:hidden;margin-bottom:4px;}
.rc-bar>div{height:100%;border-radius:999px;background:var(--w);}
.rc-bar-ket{font-size:.72rem;color:#7A8896;margin-bottom:12px;}
.rc-sub{display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-top:1px dashed #E3E9F0;}
.rc-sub span{font-size:.86rem;color:#334155;} .rc-sub b{font-size:.92rem;color:#082F50;}
.rc-sub small{display:block;font-size:.7rem;color:#7A8896;font-weight:500;text-align:right;}
.rc-total{background:linear-gradient(135deg,#082F50,#1687C9);color:#fff;border-radius:16px;
  padding:18px 22px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;}
.rc-total .t1{font-size:.85rem;opacity:.85;font-weight:600;} .rc-total .t2{font-size:1.9rem;font-weight:800;}
.rc-total .t3{font-size:.8rem;opacity:.9;text-align:right;}
@media(max-width:800px){.rc-grid{grid-template-columns:1fr;}}

/* ===== TAMPILAN FORMAL (seragam dengan Home) ===== */
:root{--garis:#DDE5EC;--teks:#0F2A43;--teks2:#5B6F82;--navy:#0B3A5C;--bayang:0 1px 2px rgba(15,42,67,.05);}
html,body,.stApp,.stApp p,.stApp label,.stApp button,.stApp input,.stApp div,.stApp span:not([data-testid="stIconMaterial"]){font-family:'Inter','Segoe UI',sans-serif;}
[data-testid="stAppDeployButton"],#MainMenu,footer{display:none !important;}
header[data-testid="stHeader"]{background:transparent;height:2.5rem;}
.stApp{background:#F4F6F9;}
.block-container{max-width:1240px !important;padding:.5rem 32px 32px !important;}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:12px;}

.hero-p{background:#fff !important;color:var(--teks) !important;border:1px solid var(--garis);border-left:4px solid var(--navy);
  border-radius:10px !important;padding:16px 20px !important;box-shadow:var(--bayang) !important;margin:0 0 4px !important;}
.hero-p-kicker{font-size:11px !important;letter-spacing:.7px;color:var(--teks2) !important;opacity:1 !important;margin-bottom:4px !important;}
.hero-p-title{font-size:22px !important;font-weight:700 !important;color:var(--teks);letter-spacing:-.3px;}
.hero-p-sub{font-size:13px !important;color:var(--teks2);opacity:1 !important;margin-top:4px !important;}
.hero-p-chip{background:#EEF2F6 !important;border:1px solid var(--garis) !important;color:var(--teks) !important;font-size:12.5px !important;font-weight:600 !important;padding:6px 14px !important;}

.st-key-filterbar{border-radius:10px !important;border:1px solid var(--garis) !important;padding:12px 16px 6px !important;box-shadow:var(--bayang);margin-bottom:0 !important;}
.fb-judul{font-size:11px !important;font-weight:700 !important;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2) !important;margin-bottom:6px !important;}
.st-key-filterbar label p{font-size:12px !important;font-weight:600 !important;color:var(--teks2) !important;}
.st-key-filterbar [data-baseweb="select"]>div{border-radius:8px !important;min-height:38px;font-size:13px;}

.kpi-grid{gap:16px !important;margin:0 !important;}
.kpi{border:1px solid var(--garis) !important;border-top:3px solid var(--k) !important;border-left:1px solid var(--garis) !important;border-radius:10px !important;box-shadow:var(--bayang) !important;padding:14px 18px !important;}
.kpi-top{font-size:11px !important;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2) !important;}
.kpi-nilai{font-size:24px !important;font-weight:700 !important;letter-spacing:-.4px;color:var(--teks) !important;margin:6px 0 4px !important;}
.kpi-bawah{font-size:12px !important;color:var(--teks2) !important;}
.kpi-chip{background:#EEF2F6 !important;color:var(--teks) !important;font-weight:600 !important;border-radius:6px !important;}
.kpi-chip.naik{background:#E3F6EA !important;color:#13783A !important;} .kpi-chip.turun{background:#FDE8E8 !important;color:#B42318 !important;}

.stTabs [data-baseweb="tab-list"]{gap:4px !important;border-bottom:1px solid var(--garis) !important;}
.stTabs [data-baseweb="tab"]{height:40px !important;padding:0 16px !important;border-radius:8px 8px 0 0 !important;font-weight:600 !important;font-size:13.5px !important;}
.stTabs [aria-selected="true"]{color:var(--navy) !important;background:#fff !important;}
.stTabs [data-baseweb="tab-highlight"]{background:var(--navy) !important;height:2px !important;}
.stTabs [data-baseweb="tab-panel"]{padding-top:12px !important;}
.sec-help{font-size:12.5px !important;color:var(--teks2) !important;}

.st-key-grafik,.ringkas,.rk-wrap,.rc-card{border:1px solid var(--garis) !important;border-radius:10px !important;box-shadow:var(--bayang) !important;}
.ringkas{border-left:1px solid var(--garis) !important;border-top:3px solid var(--navy) !important;font-size:13.5px !important;line-height:1.6 !important;color:var(--teks) !important;}
.ringkas h4{font-size:14px !important;text-transform:uppercase;letter-spacing:.6px;color:var(--teks2) !important;}
.legenda{font-size:12px !important;color:var(--teks2) !important;}

table.rk th{font-size:11px !important;letter-spacing:.6px !important;color:var(--teks2) !important;border-bottom:1px solid var(--garis) !important;}
.rk-no{color:var(--navy) !important;font-weight:700 !important;}

.rc-grid{gap:16px !important;}
.rc-card{padding:16px 20px !important;border-top:3px solid var(--w) !important;}
.rc-ico{display:none !important;}
.rc-judul{font-size:11px !important;text-transform:uppercase;letter-spacing:.7px;font-weight:700 !important;color:var(--teks2) !important;}
.rc-nilai{font-size:24px !important;font-weight:700 !important;color:var(--teks) !important;letter-spacing:-.4px;}
.rc-chip{border-radius:6px !important;font-weight:600 !important;background:#EEF2F6 !important;color:var(--teks) !important;}
.rc-chip.naik{background:#E3F6EA !important;color:#13783A !important;} .rc-chip.turun{background:#FDE8E8 !important;color:#B42318 !important;}
.rc-bar{height:5px !important;background:#E6ECF2 !important;}
.rc-sub{border-top:1px solid #EDF1F5 !important;}

.notis{background:#F7F9FB !important;border:1px solid var(--garis) !important;color:var(--teks2) !important;border-radius:8px !important;font-size:12.5px !important;margin:0 !important;}
.foot-p{border-radius:8px !important;font-size:12px !important;color:var(--teks2) !important;border:1px solid var(--garis) !important;}
button[kind="secondary"]{border-radius:8px !important;border:1px solid var(--garis) !important;font-weight:600 !important;font-size:13px !important;}
[data-testid="stSidebar"] a{font-size:13.5px;}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{background-color:#0B3A5C !important;}
.stTabs [data-baseweb="tab-border"]{background-color:#DDE5EC !important;}
.stTabs [aria-selected="true"] p{color:#0B3A5C !important;}
.stTabs [data-baseweb="tab-list"] > div[aria-hidden="true"], .stTabs [data-baseweb="tab-highlight"]{background:#0B3A5C !important;background-color:#0B3A5C !important;border-color:#0B3A5C !important;}

/* ===== Sidebar disamakan dengan Home ===== */
[data-testid="stSidebarNav"] { display: none !important; }
[data-testid="stSidebar"] { background: #082F50; border-right: 1px solid rgba(255,255,255,.06); }
[data-testid="stSidebar"] a { border-radius: 6px !important; padding: 7px 10px !important; font-weight: 500; font-size: 13.5px; }
[data-testid="stSidebar"] a:hover { background: #174D73 !important; }
[data-testid="stSidebar"] p strong { font-size: 11px; letter-spacing: .8px; opacity: .75; }
[data-testid="stSidebarUserContent"] { margin-top: -24px; }
/* ===== Navbar atas ala SINTESA/SIPANTAS: putih, selebar layar, menempel saat scroll ===== */
header[data-testid="stHeader"]{background:transparent !important;height:3.5rem !important;}
[data-testid="stMain"]{overflow-x:hidden !important;}
[data-testid="stMainBlockContainer"],.block-container{padding-top:0 !important;}
.stElementContainer:has(.hdr-logo){position:sticky;top:0;z-index:990;}
.stElementContainer:has(.hdr-logo) [data-testid="stMarkdownContainer"]{margin-bottom:0 !important;}
.stElementContainer:has(.hdr-logo)::before{content:"";position:absolute;top:0;bottom:0;left:-100vw;right:-100vw;
  background:#fff;border-bottom:1px solid var(--garis);box-shadow:0 1px 3px rgba(15,42,67,.04);z-index:-1;}
.hdr-logo{background:transparent !important;border:0 !important;box-shadow:none !important;padding:0 !important;
  min-height:3.5rem !important;margin:0 !important;justify-content:flex-start !important;gap:14px !important;align-items:center !important;flex-wrap:nowrap !important;}
.hdr-logo .kiri{order:1;background:transparent;border:0;padding:0;box-shadow:none;}
.hdr-logo .kanan{order:3;margin-left:auto;background:transparent;border:0;padding:0;box-shadow:none;}
.hdr-logo .kiri img{height:32px !important;}
.hdr-logo .kanan img{height:24px !important;}
@media(max-width:900px){.hdr-logo{padding-left:36px !important;}}
@media(max-width:560px){.hdr-logo{gap:8px !important;}
  .hdr-logo .kiri img{height:24px !important;}.hdr-logo .kanan img{height:18px !important;}}
.hero-p{margin-top:14px !important;}
[data-testid="stMainBlockContainer"] .stElementContainer:has(~ .stElementContainer .hdr-logo){display:none !important;}
/* ukuran kolom dan menu samping disamakan dengan Home */
@media (min-width:769px) and (max-width:1400px){[data-testid="stSidebar"]:not([data-collapsed="true"]):not([aria-expanded="false"]){min-width:290px !important;max-width:290px !important;}}
.block-container{max-width:1280px !important;padding-left:32px !important;padding-right:32px !important;}
/* ===== Gaya ala SIPANTAS/SINTESA (hanya tampilan; data tidak berubah) ===== */
:root{--garis:#DDE5EC;--teks:#0F2A43;--teks2:#5B6F82;--navy:#0B3A5C;--bayang:0 1px 2px rgba(15,42,67,.05),0 6px 16px rgba(15,42,67,.04);}
html,body,.stApp,.stApp p,.stApp label,.stApp button,.stApp input,.stApp div,.stApp span:not([data-testid="stIconMaterial"]){font-family:'Plus Jakarta Sans','Inter','Segoe UI',sans-serif;}
[data-testid="stSidebar"]{background:#082F50 !important;border-right:1px solid rgba(255,255,255,.06) !important;}
[data-testid="stSidebar"] p strong{font-size:10.5px !important;letter-spacing:1.3px !important;opacity:.5 !important;font-weight:700 !important;}
[data-testid="stSidebar"] a{border-radius:10px !important;padding:9px 12px !important;font-weight:500 !important;}
[data-testid="stSidebar"] a:hover{background:rgba(255,255,255,.07) !important;}
[data-testid="stSidebar"] div[style*="rgb(36, 87, 125)"]{background:#1687C9 !important;border-radius:10px !important;padding:10px 12px !important;
  font-weight:600 !important;box-shadow:0 2px 10px rgba(22,135,201,.35);}
[data-testid="stSidebar"] .st-key-kartu_admin div[style*="rgba(255, 255, 255, 0.07)"]{background:rgba(255,255,255,.07) !important;border:1px solid rgba(255,255,255,.10) !important;border-radius:12px !important;}
.hero-p{background:transparent !important;border:0 !important;border-radius:0 !important;box-shadow:none !important;padding:8px 0 8px !important;margin-top:18px !important;}
.hero-p-kicker{display:flex;align-items:center;gap:8px;color:#1687C9 !important;font-size:11px !important;font-weight:700;letter-spacing:1px !important;}
.hero-p-kicker::before{content:"";width:6px;height:6px;border-radius:50%;background:#1687C9;flex:none;}
.hero-p-title{font-size:30px !important;font-weight:800 !important;letter-spacing:-.7px !important;color:#0F2A43 !important;line-height:1.15;}
.hero-p-sub{font-size:13.5px !important;color:#5B6F82 !important;}
.hero-p-chip{background:#0B3A5C !important;color:#fff !important;border:0 !important;border-radius:10px !important;font-weight:600 !important;padding:10px 18px !important;}
.st-key-filterbar,.st-key-grafik,.ringkas,.rk-wrap,.rc-card,.kpi,.notis,.foot-p{border-radius:14px !important;}
.st-key-filterbar,.st-key-grafik,.ringkas,.rk-wrap,.rc-card,.kpi{box-shadow:var(--bayang) !important;}
.ringkas{border-top:1px solid var(--garis) !important;padding:18px 20px !important;}
.ringkas h4{text-transform:none !important;letter-spacing:-.2px !important;font-size:16px !important;font-weight:700 !important;color:#0F2A43 !important;}
.fb-judul{letter-spacing:1px !important;}
.kpi{border-top:1px solid var(--garis) !important;padding:18px 20px !important;}
.kpi-top{justify-content:space-between;letter-spacing:.9px !important;}
.kpi-top::after{content:"";width:9px;height:9px;border-radius:50%;background:var(--k);flex:none;}
.stApp .kpi-nilai{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:26px !important;font-weight:700 !important;color:#082F50 !important;letter-spacing:-.5px !important;margin:10px 0 8px !important;}
.kpi-chip{border-radius:8px !important;}
.rc-card{border-top:1px solid var(--garis) !important;padding:18px 20px !important;}
.rc-judul{display:flex;align-items:center;gap:8px;letter-spacing:.9px !important;}
.rc-judul::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--w);flex:none;}
.stApp .rc-nilai{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:26px !important;font-weight:700 !important;color:#082F50 !important;letter-spacing:-.5px !important;}
.rc-chip{border-radius:8px !important;}
.rc-bar{height:6px !important;}
.stApp .rk-num,.stApp .rk-bar b{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:12.5px;}
table.rk th{background:#F8FAFC !important;}
.stTabs [data-baseweb="tab"]{border-radius:10px 10px 0 0 !important;}
/* ===== Rapi: menu samping, jarak, dan tampilan HP (seragam di semua halaman) ===== */
[data-testid="stSidebar"] a{min-height:42px;display:flex !important;align-items:center;margin:2px 0 !important;}
[data-testid="stSidebar"] a p,[data-testid="stSidebar"] a span:not([data-testid="stIconMaterial"]){font-size:14px !important;font-weight:500 !important;line-height:1.35 !important;letter-spacing:.1px;white-space:normal !important;}
[data-testid="stSidebar"] div[style*="rgb(36, 87, 125)"]{font-size:14px !important;line-height:1.35 !important;min-height:42px;display:flex;align-items:center;margin:2px 0 11px !important;box-sizing:border-box;}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:16px !important;}
@media(max-width:768px){
  .block-container{padding:3.25rem 14px 24px !important;}
  [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:12px !important;}
  .ph,.hero-p{margin-top:8px !important;gap:10px !important;}
  .ph-t,.hero-p-title{font-size:24px !important;}
  .ph-s,.hero-p-sub{font-size:13px !important;}
  .ph-chip,.hero-p-chip{padding:8px 14px !important;font-size:12px !important;}
  .stApp .kk-v,.stApp .kpi-nilai,.stApp .pc-v,.stApp .rc-nilai{font-size:22px !important;white-space:normal !important;overflow-wrap:anywhere;}
  .kk,.kpi,.pc,.rc-card,.cerita,.ringkas{padding:14px 16px !important;}
  .rt-wrap,.rk-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;}
  .sj{font-size:16px !important;}
}
@media(max-width:560px){
  .kg,.pf{grid-template-columns:1fr !important;}
  .stApp .kk-v,.stApp .kpi-nilai,.stApp .pc-v,.stApp .rc-nilai{font-size:20px !important;}
}
/* penanda halaman aktif di menu samping: sama dengan Home */
.nav-aktif{background:#1687C9 !important;border-radius:10px !important;box-shadow:0 2px 10px rgba(22,135,201,.35) !important;margin:2px 0 11px !important;font-size:14px !important;font-weight:600 !important;}
.stApp section[data-testid="stSidebar"] .nav-aktif{background:linear-gradient(135deg,#1D9BE0 0%,#1687C9 55%,#1273B3 100%) !important;}
/* ===== Sentuhan premium: gradien, kedalaman, animasi halus (hanya tampilan; ukuran, data, dan warna dasar biru tetap) ===== */
::selection{background:#1687C9;color:#fff;}
html{scroll-behavior:smooth;}
.stApp{background:
  radial-gradient(1100px 380px at 78% -60px,rgba(22,135,201,.13),transparent 70%),
  radial-gradient(900px 320px at 0% 0%,rgba(11,58,92,.07),transparent 70%),
  linear-gradient(180deg,#EAF0F8 0,#F3F5F8 460px,#F3F5F8 100%) !important;}
.stApp section[data-testid="stSidebar"]{background:
  radial-gradient(420px 260px at 0% 0%,rgba(22,135,201,.28),transparent 70%),
  linear-gradient(180deg,#0B4070 0%,#082F50 42%,#051E36 100%) !important;
  box-shadow:inset -1px 0 0 rgba(255,255,255,.06),6px 0 24px -12px rgba(5,30,54,.45);}
.stApp section[data-testid="stSidebar"] div[style*="rgb(36, 87, 125)"]{background:linear-gradient(135deg,#1D9BE0 0%,#1687C9 55%,#1273B3 100%) !important;}
.stElementContainer:has(.hdr-logo)::before{box-shadow:0 1px 0 rgba(15,42,67,.04),0 8px 22px -14px rgba(15,42,67,.28) !important;}
.stElementContainer:has(.hdr-logo)::after{content:"";position:absolute;left:-100vw;right:-100vw;bottom:0;height:2px;z-index:-1;
  background:linear-gradient(90deg,rgba(22,135,201,0) 0%,rgba(22,135,201,.55) 30%,rgba(11,58,92,.55) 70%,rgba(11,58,92,0) 100%);}
/* judul halaman */
.stApp .hero-p-title{background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .hero-p-chip{background:linear-gradient(135deg,#0B3A5C 0%,#1273B3 100%) !important;box-shadow:0 10px 20px -12px rgba(11,58,92,.8);}
/* judul seksi */
.stApp .sec-title:before{background:linear-gradient(180deg,#1D9BE0 0%,#0B3A5C 100%) !important;}
/* panel filter, grafik, ringkasan, tabel, kartu: kaca putih bergradien + kedalaman */
.stApp .st-key-filterbar,.stApp .st-key-grafik,.stApp .ringkas,.stApp .rk-wrap,.stApp .foot-p{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
.stApp .kpi,.stApp .rc-card{position:relative;overflow:hidden;
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 30px -18px rgba(15,42,67,.34) !important;
  transition:transform .18s ease,box-shadow .18s ease;}
.stApp .kpi:hover,.stApp .rc-card:hover{transform:translateY(-2px);box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .kpi::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--k) 0%,var(--k) 38%,rgba(255,255,255,0) 100%);}
.stApp .rc-card::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--w) 0%,var(--w) 38%,rgba(255,255,255,0) 100%);}
.stApp .kpi-nilai{background:linear-gradient(180deg,#0B3A5C 20%,#1687C9 130%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .rc-nilai{background:linear-gradient(180deg,#0B3A5C 20%,#1687C9 130%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .rc-bar>div{background:linear-gradient(90deg,var(--w) 0%,color-mix(in srgb,var(--w) 62%,#ffffff) 100%) !important;}
/* kartu total: gradien biru bertingkat */
.stApp .rc-total{background:
  radial-gradient(520px 220px at 100% 0%,rgba(76,141,255,.35),transparent 62%),
  linear-gradient(135deg,#071A3D 0%,#0E2A5A 45%,#1273B3 100%) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 18px 38px -18px rgba(8,25,60,.65);}
.stApp .rc-total .t2{background:linear-gradient(180deg,#FFFFFF 35%,#B9D4FF 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
/* tab */
.stApp .stTabs [aria-selected="true"]{background:linear-gradient(180deg,#FFFFFF 0%,#F1F6FB 100%) !important;box-shadow:0 -6px 14px -10px rgba(15,42,67,.3);}
.stApp .stTabs [data-baseweb="tab-highlight"]{background:linear-gradient(90deg,#1687C9,#0B3A5C) !important;}
.stApp .stTabs [data-baseweb="tab"]{transition:background .2s ease,color .2s ease;}
/* tombol dan input */
.stApp button[kind="secondary"],.stApp div[data-testid="stPopover"] button,.stApp div[data-testid="stDownloadButton"] button{
  background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover,.stApp div[data-testid="stDownloadButton"] button:hover{
  background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp button[kind="primary"]{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 8px 18px -10px rgba(22,135,201,.8);}
.stApp [data-baseweb="select"]>div:focus-within,.stApp input:focus{box-shadow:0 0 0 3px rgba(22,135,201,.18) !important;border-color:#1687C9 !important;}
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
/* animasi masuk */
@keyframes naikMasuk{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes munculHalus{from{opacity:0;}to{opacity:1;}}
@keyframes isiBar{from{transform:scaleX(0);}to{transform:scaleX(1);}}
@keyframes garisMasuk{from{opacity:0;transform:translateX(-10px);}to{opacity:1;transform:none;}}
.hero-p{animation:naikMasuk .5s ease backwards;}
.st-key-filterbar{animation:naikMasuk .5s ease .06s backwards;}
.stApp .kpi{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
.kpi-grid .kpi:nth-child(1){animation-delay:.10s;} .kpi-grid .kpi:nth-child(2){animation-delay:.20s;} .kpi-grid .kpi:nth-child(3){animation-delay:.30s;}
.stApp .rc-card{animation:naikMasuk .55s cubic-bezier(.22,.8,.3,1) backwards;}
.rc-grid .rc-card:nth-child(2){animation-delay:.1s;} .rc-grid .rc-card:nth-child(3){animation-delay:.2s;} .rc-grid .rc-card:nth-child(4){animation-delay:.3s;}
.rc-total{animation:naikMasuk .6s ease .2s backwards;}
.st-key-grafik,.ringkas,.rk-wrap{animation:naikMasuk .6s ease .12s backwards;}
.rc-bar>div,.sum-bar>div{transform-origin:left center;animation:isiBar 1.1s cubic-bezier(.22,.8,.3,1) .4s backwards;}
.rk-track>div{transform-origin:left center;animation:isiBar 1s cubic-bezier(.22,.8,.3,1) .4s backwards;}
.sec-title{animation:garisMasuk .5s ease backwards;}
.foot-p{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .hero-p,.st-key-filterbar,.stApp .kpi,.stApp .rc-card,.rc-total,.st-key-grafik,.ringkas,.rk-wrap,.rc-bar>div,.rk-track>div,.sec-title,.foot-p{animation:none !important;}
}
/* ===== Animasi memuat data: Bouncing Dots + Indeterminate Bar (hanya tampilan) ===== */
@keyframes muatMuncul{from{opacity:0;}to{opacity:1;}}
@keyframes muatLompat{0%,70%,100%{transform:translateY(0);opacity:.55;}35%{transform:translateY(-14px);opacity:1;}}
@keyframes muatGeser{0%{left:-40%;}100%{left:100%;}}
.muat-lapis{position:fixed;inset:0;z-index:999990;display:flex;align-items:center;justify-content:center;pointer-events:none;
  background:radial-gradient(700px 320px at 70% 0%,rgba(22,135,201,.18),transparent 70%),linear-gradient(180deg,rgba(234,240,248,.96),rgba(243,245,248,.97));
  backdrop-filter:blur(6px);animation:muatMuncul .35s ease .3s both;}
.muat-kartu{display:flex;flex-direction:column;align-items:center;gap:14px;padding:30px 44px;border-radius:20px;background:linear-gradient(180deg,#FFFFFF,#F8FAFD);
  border:1px solid #DDE5EC;box-shadow:0 1px 2px rgba(15,42,67,.05),0 24px 48px -24px rgba(15,42,67,.40);}
.muat-merek{font-size:20px;font-weight:800;letter-spacing:1px;background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.muat-titik{display:flex;gap:10px;height:30px;align-items:flex-end;}
.muat-titik i{width:14px;height:14px;border-radius:50%;background:linear-gradient(135deg,#1D9BE0,#0B3A5C);animation:muatLompat 1.1s ease-in-out infinite;}
.muat-titik i:nth-child(2){animation-delay:.15s;} .muat-titik i:nth-child(3){animation-delay:.3s;}
.muat-bar{position:relative;width:190px;height:5px;border-radius:999px;background:#E3EAF1;overflow:hidden;}
.muat-bar::after{content:"";position:absolute;top:0;bottom:0;width:40%;border-radius:999px;background:linear-gradient(90deg,#1687C9,#0B3A5C);animation:muatGeser 1.4s ease-in-out infinite;}
.muat-teks{font-size:13px;font-weight:600;color:#5B6F82;letter-spacing:.2px;}
@media (prefers-reduced-motion:reduce){.muat-titik i,.muat-bar::after{animation:none !important;}.muat-bar::after{left:0;width:60%;}}
/* ===== Animasi pembuka saat halaman dimuat/di-refresh (hanya tampilan) ===== */
@keyframes splashMasuk{from{opacity:0;transform:translateY(16px) scale(.97);}to{opacity:1;transform:none;}}
@keyframes splashHilang{to{opacity:0;visibility:hidden;transform:scale(1.02);}}
@keyframes splashLompat{0%,70%,100%{transform:translateY(0);opacity:.55;}35%{transform:translateY(-14px);opacity:1;}}
@keyframes splashIsi{from{transform:scaleX(0);}to{transform:scaleX(1);}}
.splash-s{position:fixed;inset:0;z-index:2000000;display:flex;align-items:center;justify-content:center;pointer-events:none;
  background:radial-gradient(760px 320px at 85% 0%,rgba(76,141,255,.32),transparent 62%),radial-gradient(560px 260px at 0% 100%,rgba(22,135,201,.28),transparent 64%),linear-gradient(135deg,#071A3D 0%,#0E2A5A 52%,#0A2B6A 100%);
  animation:splashHilang .55s ease 1.5s forwards;}
.splash-k{display:flex;flex-direction:column;align-items:center;gap:14px;padding:0 18px;animation:splashMasuk .6s cubic-bezier(.22,.8,.3,1) both;}
.splash-m{font-size:40px;font-weight:800;letter-spacing:4px;line-height:1.1;color:#FFFFFF;text-align:center;
  background:linear-gradient(180deg,#FFFFFF 40%,#BFD9F5 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.splash-m::before{content:"";display:block;width:56px;height:3px;border-radius:3px;margin:0 auto 16px;background:linear-gradient(90deg,#F2C14E,#C9971C);}
.splash-f{font-size:13px;font-weight:500;color:#A9C4DA;letter-spacing:.4px;text-align:center;line-height:1.4;}
.splash-t{display:flex;gap:10px;height:26px;align-items:flex-end;margin-top:6px;}
.splash-t i{width:12px;height:12px;border-radius:50%;background:linear-gradient(135deg,#F2C14E,#C9971C);animation:splashLompat 1s ease-in-out infinite;}
.splash-t i:nth-child(2){animation-delay:.15s;} .splash-t i:nth-child(3){animation-delay:.3s;}
.splash-b{position:relative;width:200px;max-width:70vw;height:4px;border-radius:999px;background:rgba(255,255,255,.16);overflow:hidden;}
.splash-b::after{content:"";position:absolute;inset:0;border-radius:999px;background:linear-gradient(90deg,#1687C9,#F2C14E);transform-origin:left center;animation:splashIsi 1.5s cubic-bezier(.22,.8,.3,1) both;}
@media(max-width:560px){.splash-m{font-size:32px;letter-spacing:3px;}.splash-f{font-size:12px;}}
@media (prefers-reduced-motion:reduce){.splash-s{display:none !important;}}
</style>
""", unsafe_allow_html=True)

# Header dengan logo, lalu menu samping yang sama dengan Home
tampilkan_header()
tampilkan_sidebar("Kinerja Pendapatan APBN")

# Animasi pembuka: tampil sebentar setiap kali halaman dimuat atau di-refresh (CSS saja; hilang sendiri)
st.markdown(
    '<div class="splash-s" aria-hidden="true"><div class="splash-k">'
    '<div class="splash-m">SIPANDA</div>'
    '<div class="splash-f">Sistem Informasi Pemantauan Anggaran dan Data</div>'
    '<div class="splash-t"><i></i><i></i><i></i></div><div class="splash-b"></div>'
    '</div></div>',
    unsafe_allow_html=True
)

# --- KONTEN HALAMAN ---
st.markdown(f"""
<div class="hero-p">
  <div>
    <div class="hero-p-kicker">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="hero-p-title">Kinerja Pendapatan APBN</div>
    <div class="hero-p-sub">Penerimaan perpajakan dan PNBP lingkup wilayah kerja KPPN Lhokseumawe</div>
  </div>
  <div class="hero-p-chip">Januari – November {REPORT_YEAR}</div>
</div>
""", unsafe_allow_html=True)

# =========================================================
# FUNGSI BANTU
# =========================================================
def cari_kolom(df, kandidat):
    """Cari kolom: cocok persis dulu (tanpa beda huruf), baru mengandung."""
    peta = {str(c).strip().lower(): c for c in df.columns}
    for nama in kandidat:
        if nama.lower() in peta:
            return peta[nama.lower()]
    for c in df.columns:
        for nama in kandidat:
            if nama.lower() in str(c).strip().lower():
                return c
    return None


def angka_atau_nan(v):
    """Sel kosong / '-' dianggap tidak ada data (bukan 0)."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if str(v).strip() in ("", "-", "none", "None", "nan"):
        return np.nan
    return parse_value(v)


def persen_id(v):
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + "%"


def tanda_id(v):
    teks = f"{abs(v):.2f}".replace(".", ",")
    return f"+{teks}%" if v > 0 else (f"-{teks}%" if v < 0 else "0,00%")


def kelompok(nama):
    n = str(nama).lower()
    return "PNBP" if ("pnbp" in n or "bukan pajak" in n or "blu" in n) else "Pajak"


WARNA = {"Pajak": "#1687C9", "PNBP": "#F59E0B"}


def tampilkan_grafik(fig):
    """Grafik selebar kolom; aman untuk Streamlit lama maupun baru."""
    try:
        versi = tuple(int(x) for x in st.__version__.split(".")[:2])
    except ValueError:
        versi = (0, 0)

    if versi >= (1, 50):
        st.plotly_chart(fig, width="stretch")
    else:
        st.plotly_chart(fig, use_container_width=True)

# =========================================================
# DATA
# =========================================================
# Sheet lama (KINERJA PENDAPATAN APBN) tetap dipakai halaman/Home/infografik.
# Filter memakai sheet rincian baru: PENDAPATAN DETAIL (lihat template CSV).
# Kolom: Tahun | Bulan | Wilayah | kategori | Realisasi (Rp) | Target (Rp) |
#        Realisasi Tahun Lalu (Rp)      -> nilai KUMULATIF s.d. bulan tsb.
# Kolom Wilayah (bila ada) tidak dipakai: seluruh baris per kategori dijumlahkan.
SHEET_DETAIL = "PENDAPATAN DETAIL"

_muat = st.empty()
_muat.markdown(
    '<div class="muat-lapis"><div class="muat-kartu"><div class="muat-merek">SIPANDA</div>'
    '<div class="muat-titik"><i></i><i></i><i></i></div><div class="muat-bar"></div>'
    '<div class="muat-teks">Memuat data pendapatan APBN...</div></div></div>',
    unsafe_allow_html=True
)

df_utama = get_data(SHEET_PENDAPATAN)
df_utama = df_utama if df_utama is not None else pd.DataFrame()

df_det = get_data(SHEET_DETAIL)
df_det = df_det if df_det is not None else pd.DataFrame()

# Cadangan: bila sheet Google belum ada, baca file lokal data/PENDAPATAN_DETAIL.csv
# (format kolom sama dengan template). Berguna untuk mencoba filter lebih dulu.
def _punya_kolom_waktu(df):
    kol = [str(c).strip().lower() for c in df.columns]
    return "tahun" in kol and "bulan" in kol

if df_det.empty or not _punya_kolom_waktu(df_det):
    for _lokasi in (Path(__file__).resolve().parent.parent / "data" / "PENDAPATAN_DETAIL.csv",
                    Path("data") / "PENDAPATAN_DETAIL.csv"):
        if _lokasi.is_file():
            try:
                _lokal = pd.read_csv(_lokasi, encoding="utf-8-sig")
                _lokal.columns = _lokal.columns.str.strip()
                _lokal = _lokal.dropna(how="all")
                # buang baris template yang nilainya masih kosong
                _kolnilai = [c for c in _lokal.columns if "realisasi (rp)" == c.lower()]
                if _kolnilai:
                    _lokal = _lokal.dropna(subset=_kolnilai)
                if not _lokal.empty and _punya_kolom_waktu(_lokal):
                    df_det = _lokal
                    break
            except Exception:
                pass

# Catatan: Google mengembalikan sheet PERTAMA bila nama sheet tidak ada,
# jadi sheet rincian dianggap ada hanya jika kolom Tahun & Bulan ditemukan.
# Cadangan: bila PENDAPATAN DETAIL belum ada, pakai sheet KINERJA PENDAPATAN APBN.
# Jika sheet itu tidak punya kolom Tahun/Bulan, dianggap data tahun laporan s.d. bulan terakhir
# (supaya filter tetap aktif dan halaman tidak kosong).
BULAN_DATA_UTAMA = "November"
_det_ok = (not df_det.empty and _punya_kolom_waktu(df_det)
           and cari_kolom(df_det, ["kategori"]) is not None
           and cari_kolom(df_det, ["realisasi (Rp)", "anggaran (Rp)"]) is not None)
if not _det_ok and not df_utama.empty \
        and cari_kolom(df_utama, ["kategori"]) is not None \
        and cari_kolom(df_utama, ["anggaran (Rp)", "realisasi (Rp)"]) is not None:
    df_det = df_utama.copy()
    df_det.columns = [str(c).strip() for c in df_det.columns]
    if not _punya_kolom_waktu(df_det):
        df_det["Tahun"] = REPORT_YEAR
        df_det["Bulan"] = BULAN_DATA_UTAMA
kd = {}
if not df_det.empty:
    kd = {
        "kategori": cari_kolom(df_det, ["kategori"]),
        "nilai": cari_kolom(df_det, ["realisasi (Rp)", "anggaran (Rp)"]),
        "target": cari_kolom(df_det, ["target (Rp)", "target", "pagu (Rp)"]),
        "lalu": cari_kolom(df_det, ["realisasi tahun lalu (Rp)", "tahun lalu"]),
        "yoy": cari_kolom(df_det, ["% yoy", "yoy"]),
        "tahun": cari_kolom(df_det, ["tahun"]),
        "bulan": cari_kolom(df_det, ["bulan"]),
    }

punya_detail = bool(kd and kd["kategori"] and kd["nilai"] and kd["tahun"] and kd["bulan"])

NO_BULAN = {b.lower(): i + 1 for i, b in enumerate(BULAN)}

if punya_detail:
    dd = df_det.copy()
    dd["_kat"] = dd[kd["kategori"]].astype(str).str.strip()
    dd["_nilai"] = dd[kd["nilai"]].apply(parse_value)
    dd["_target"] = dd[kd["target"]].apply(angka_atau_nan) if kd["target"] else np.nan
    dd["_lalu"] = dd[kd["lalu"]].apply(angka_atau_nan) if kd["lalu"] else np.nan
    dd["_yoyc"] = dd[kd["yoy"]].apply(angka_atau_nan) if kd["yoy"] else np.nan
    dd["_tahun"] = dd[kd["tahun"]].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    dd["_bln"] = dd[kd["bulan"]].astype(str).str.strip().str.lower().map(NO_BULAN)
    dd = dd.dropna(subset=["_bln"])
    dd = dd[dd["_kat"] != ""]
    # Bila realisasi tahun lalu kosong tetapi % YoY terisi, nilai tahun lalu diturunkan dari % YoY pada baris itu.
    # Dengan begitu YoY gabungan dihitung dari nilai (bukan menjumlahkan persentase antar baris).
    _turun = dd["_lalu"].isna() & dd["_yoyc"].notna() & (dd["_yoyc"] > -100)
    dd.loc[_turun, "_lalu"] = dd.loc[_turun, "_nilai"] / (1 + dd.loc[_turun, "_yoyc"] / 100)

# =========================================================
# FILTER (Tahun, Periode, Bulan)
# =========================================================
with st.container(key="filterbar"):
    st.markdown('<div class="fb-judul">Filter Data</div>', unsafe_allow_html=True)
    f1, f2, f3 = st.columns(3, gap="small")

    TW_AKHIR = {3: "TW I (s.d. Maret)", 6: "TW II (s.d. Juni)",
                9: "TW III (s.d. September)", 12: "TW IV (s.d. Desember)"}

    opsi_tahun = ["Semua"]
    ada_bln = set()
    if punya_detail:
        opsi_tahun += sorted(dd["_tahun"].unique(), reverse=True)
        ada_bln = set(dd["_bln"].astype(int))

    with f1:
        pil_tahun = st.selectbox("Tahun", opsi_tahun, disabled=not punya_detail, key="pend_tahun")
    with f2:
        pil_periode = st.selectbox(
            "Periode", ["Bulanan", "Triwulan", "Tahunan"],
            disabled=not punya_detail, key="pend_periode",
            help="Bulanan: pilih bulan. Triwulan: pilih TW I–IV. Tahunan: posisi akhir tahun (Desember)."
        )
    with f3:
        if pil_periode == "Triwulan":
            peta_opsi = {TW_AKHIR[m]: m for m in (3, 6, 9, 12) if m in ada_bln}
            label_f3 = "Triwulan"
        else:
            peta_opsi = {BULAN[m - 1]: m for m in sorted(ada_bln)}
            label_f3 = "Bulan"
        pil_bulan = st.selectbox(
            label_f3, ["Terbaru"] + list(peta_opsi.keys()),
            disabled=(not punya_detail) or pil_periode == "Tahunan",
            key=f"pend_bulan_{pil_periode}"
        )

# =========================================================
# OLAH DATA GRAFIK
# =========================================================
keterangan_data = ""

if punya_detail:
    d1 = dd.copy()

    tahun_pakai = pil_tahun if pil_tahun != "Semua" else max(d1["_tahun"].unique(), key=lambda t: (len(t), t))
    d1 = d1[d1["_tahun"] == tahun_pakai]

    # Tentukan bulan acuan (data kumulatif s.d. bulan tsb)
    if pil_periode == "Tahunan":
        d1 = d1[d1["_bln"] == 12]
    elif pil_periode == "Triwulan":
        d1 = d1[d1["_bln"].isin({3, 6, 9, 12})]
    if pil_bulan != "Terbaru" and pil_periode != "Tahunan":
        d1 = d1[d1["_bln"] == peta_opsi[pil_bulan]]
    elif not d1.empty:
        d1 = d1[d1["_bln"] == d1["_bln"].max()]   # data terbaru yang tersedia

    if d1.empty:
        d = pd.DataFrame()
    else:
        bulan_acuan = int(d1["_bln"].iloc[0])
        keterangan_data = f"Data kumulatif s.d. {BULAN[bulan_acuan - 1]} {tahun_pakai}"
        jml = lambda s: s.sum(min_count=1)
        # pembanding YoY hanya dari baris yang punya data tahun lalu (agar nilai dan pembanding sebanding)
        d1["_nilai_p"] = d1["_nilai"].where(d1["_lalu"].notna())
        d = d1.groupby("_kat", as_index=False, sort=False).agg(
            _nilai=("_nilai", jml), _target=("_target", jml), _lalu=("_lalu", jml),
            _nilai_p=("_nilai_p", jml)
        )
        d["_capaian"] = np.where(d["_target"] > 0, d["_nilai"] / d["_target"] * 100, np.nan)
        d["_yoy"] = np.where(d["_lalu"] > 0, (d["_nilai_p"] - d["_lalu"]) / d["_lalu"] * 100, np.nan)
else:
    kol_u = {
        "kategori": cari_kolom(df_utama, ["kategori"]) if not df_utama.empty else None,
        "nilai": cari_kolom(df_utama, ["anggaran (Rp)", "realisasi (Rp)"]) if not df_utama.empty else None,
        "yoy": cari_kolom(df_utama, ["% yoy", "yoy"]) if not df_utama.empty else None,
    }
    if kol_u["kategori"] and kol_u["nilai"]:
        d = df_utama.copy()
        d["_kat"] = d[kol_u["kategori"]].astype(str).str.strip()
        d["_nilai"] = d[kol_u["nilai"]].apply(parse_value)
        d["_yoy"] = d[kol_u["yoy"]].apply(angka_atau_nan) if kol_u["yoy"] else np.nan
        d["_target"] = np.nan
        d["_capaian"] = np.nan
    else:
        d = pd.DataFrame()
    st.markdown(
        f'<div class="notis">Data belum terbaca: pastikan sheet <b>{SHEET_PENDAPATAN}</b> atau '
        f'<b>{SHEET_DETAIL}</b> punya kolom <b>kategori</b> dan <b>anggaran (Rp)</b>.</div>', unsafe_allow_html=True)

data_ok = not d.empty

_muat.empty()   # data sudah terbaca: animasi memuat dihilangkan

# =========================================================
# RINGKASAN ANGKA UTAMA (KPI)
# =========================================================
def _nk(nama):
    if not data_ok:
        return None
    r = d[d["_kat"].str.lower() == nama.lower()]
    return None if r.empty else r.iloc[0]

def kpi(ikon, judul, r, warna, catatan=""):
    if r is None or pd.isna(r["_nilai"]):
        return ""
    chip = ""
    if pd.notna(r.get("_capaian")):
        chip = f'<span class="kpi-chip">Capaian {persen_id(r["_capaian"])}</span>'
    elif pd.notna(r.get("_yoy")):
        chip = f'<span class="kpi-chip {"naik" if r["_yoy"] >= 0 else "turun"}">YoY {tanda_id(r["_yoy"])}</span>'
    return (f'<div class="kpi" style="--k:{warna}"><div class="kpi-top">'
            f'<span class="kpi-judul">{judul}</span></div><div class="kpi-nilai">{format_otomatis(r["_nilai"])}</div>'
            f'<div class="kpi-bawah">{chip}<span class="kpi-cat">{catatan}</span></div></div>')

if data_ok:
    r_tot, r_pj, r_pn = _nk("Penerimaan Dalam Negeri"), _nk("Penerimaan Perpajakan"), _nk("Penerimaan Negara Bukan Pajak")
    tot_n = None if r_tot is None else r_tot["_nilai"]
    def _porsi(r):
        return "" if (r is None or not tot_n or pd.isna(tot_n)) else f"{persen_id(r['_nilai'] / tot_n * 100)} dari total"
    st.markdown(
        '<div class="kpi-grid">'
        + kpi("", "Penerimaan Dalam Negeri", r_tot, "#082F50", keterangan_data.replace("Data kumulatif ", ""))
        + kpi("", "Penerimaan Perpajakan", r_pj, "#1687C9", _porsi(r_pj))
        + kpi("", "PNBP", r_pn, "#F59E0B", _porsi(r_pn))
        + '</div>', unsafe_allow_html=True
    )

# =========================================================
# ISI HALAMAN (tab agar tidak terlalu panjang)
# =========================================================
tab_grafik, tab_peringkat, tab_rincian = st.tabs(
    ["Grafik & Ringkasan", "Peringkat Capaian", "Rincian Penerimaan"]
)

with tab_grafik:
    st.markdown(
        '<div class="sec-help">Batang = nilai penerimaan · garis = tren '
        '(capaian terhadap target bila ada, selain itu pertumbuhan YoY) · urut dari yang terbaik.'
        + (f' <b>{keterangan_data}.</b>' if keterangan_data else '') + '</div>',
        unsafe_allow_html=True
    )

    if not data_ok:
        st.info("Belum ada data yang dapat ditampilkan untuk filter ini. Coba ubah Bulan atau Periode.")
    else:
        ada_target = bool(d["_capaian"].notna().any())

        # Baris total dipisah agar tidak menutupi komponen di grafik
        baris_total = d[d["_kat"].str.lower() == "penerimaan dalam negeri"]
        komponen = d[d["_kat"].str.lower() != "penerimaan dalam negeri"].copy()

        # Urutkan dari capaian terbaik; bila tidak ada target, dari nilai terbesar
        kunci_urut = "_capaian" if ada_target else "_nilai"
        komponen = komponen.sort_values(kunci_urut, ascending=False, na_position="last")
        komponen["_grup"] = komponen["_kat"].apply(kelompok)

        kiri, kanan = st.columns([5, 3], gap="medium")

        def gambar_grafik(komponen, tinggi):
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            def bungkus(t):
                kata = str(t).replace("<", "").replace(">", "").split()
                return "<br>".join(kata) if len(kata) > 1 else t
            x = komponen["_kat"].tolist()
            xl = [bungkus(t) for t in x]

            if ada_target:
                fig.add_trace(go.Bar(
                    x=xl, y=komponen["_target"], name="Target",
                    marker_color="#C5D3DF", showlegend=False
                ), secondary_y=False)
                fig.add_trace(go.Bar(
                    x=xl, y=komponen["_nilai"], name="Realisasi",
                    marker_color=[WARNA[g] for g in komponen["_grup"]],
                    text=komponen["_nilai"].apply(format_otomatis),
                    textposition="outside", showlegend=False
                ), secondary_y=False)
                garis_y, garis_nama = komponen["_capaian"], "Capaian (%)"
            else:
                fig.add_trace(go.Bar(
                    x=xl, y=komponen["_nilai"], name="Penerimaan",
                    marker_color=[WARNA[g] for g in komponen["_grup"]],
                    text=komponen["_nilai"].apply(format_otomatis),
                    textposition="outside", showlegend=False
                ), secondary_y=False)
                garis_y, garis_nama = komponen["_yoy"], "Pertumbuhan YoY (%)"

            fig.add_trace(go.Scatter(
                x=xl, y=garis_y, name=garis_nama, mode="lines+markers+text",
                line=dict(color="#082F50", width=3), marker=dict(size=8),
                showlegend=False,
                text=[("" if pd.isna(v) else f"{v:.1f}%") for v in garis_y],
                textposition="top center",
                textfont=dict(color="#082F50", size=11),
                cliponaxis=False
            ), secondary_y=True)

            fig.update_layout(
                barmode="group", height=tinggi, template="plotly_white",
                margin=dict(l=10, r=10, t=30, b=10),
                showlegend=False, autosize=True,
                uniformtext_minsize=8, uniformtext_mode="hide",
                font=dict(family="Source Sans Pro, Arial", size=12, color="#334155"),
                bargap=0.28, bargroupgap=0.06, plot_bgcolor="white"
            )
            # Pisahkan jalur: batang di bagian bawah, garis % di bagian atas,
            # supaya label nilai (mis. 279 M) tidak bertumpuk dengan label persen.
            nilai_batang = pd.concat([komponen["_nilai"], komponen["_target"]]) if ada_target else komponen["_nilai"]
            maks_batang = nilai_batang.max()
            maks_batang = maks_batang if pd.notna(maks_batang) and maks_batang > 0 else 1
            g = pd.Series(garis_y).dropna()
            g_min, g_max = (min(0, g.min()), g.max()) if not g.empty else (0, 1)
            rentang = (g_max - g_min) or 1
            f0, f1 = 0.66, 0.90                      # pita garis: 66%-90% tinggi grafik
            R = rentang / (f1 - f0)
            lo = g_min - f0 * R
            fig.update_xaxes(tickangle=0, tickfont=dict(size=10), showline=True, linecolor="#CBD5E1")
            fig.update_yaxes(title_text=None, secondary_y=False, gridcolor="#EDF1F5", zeroline=False,
                             range=[0, maks_batang * 1.8])
            fig.update_yaxes(title_text=None, secondary_y=True, showgrid=False, range=[lo, lo + R],
                             showticklabels=False, zeroline=False)

            if ada_target:
                teks_legenda = (
                    '<i style="background:#C5D3DF"></i>Target'
                    '<i style="background:#1687C9"></i>Realisasi Perpajakan'
                    '<i style="background:#F59E0B"></i>Realisasi PNBP'
                    '<i style="background:#082F50"></i>Garis: Capaian (%)'
                )
            else:
                teks_legenda = (
                    '<i style="background:#1687C9"></i>Perpajakan'
                    '<i style="background:#F59E0B"></i>PNBP'
                    '<i style="background:#082F50"></i>Garis: Pertumbuhan YoY (%)'
                )

            st.markdown(f'<div class="legenda">{teks_legenda}</div>', unsafe_allow_html=True)
            tampilkan_grafik(fig)

        # Grafik global (Perpajakan dan PNBP) dipisah dari grafik rincian agar tidak tercampur.
        _GLOBAL = {"penerimaan perpajakan", "penerimaan negara bukan pajak"}
        _komp_global = komponen[komponen["_kat"].str.lower().isin(_GLOBAL)]
        _komp_rinci = komponen[~komponen["_kat"].str.lower().isin(_GLOBAL)]

        with kiri:
            with st.container(key="grafik"):
                if not _komp_global.empty:
                    st.markdown('<div class="sec-help"><b>Penerimaan global</b>: Penerimaan Perpajakan dan PNBP.</div>',
                                unsafe_allow_html=True)
                    gambar_grafik(_komp_global, 330)
                if not _komp_rinci.empty:
                    st.markdown('<div class="sec-help"><b>Rincian penerimaan</b>: Pajak Dalam Negeri dan Pajak Perdagangan '
                                'Internasional (Perpajakan); Pendapatan BLU dan PNBP Lainnya (PNBP).</div>', unsafe_allow_html=True)
                    gambar_grafik(_komp_rinci, 400)

        # ---------- Penjelasan singkat (otomatis dari data) ----------
        def nilai_baris(nama, kolom):
            b = d[d["_kat"].str.lower() == nama.lower()]
            return np.nan if b.empty else b.iloc[0][kolom]

        total = nilai_baris("Penerimaan Dalam Negeri", "_nilai")
        pajak = nilai_baris("Penerimaan Perpajakan", "_nilai")
        pnbp = nilai_baris("Penerimaan Negara Bukan Pajak", "_nilai")
        yoy_t = nilai_baris("Penerimaan Dalam Negeri", "_yoy")
        yoy_p = nilai_baris("Penerimaan Perpajakan", "_yoy")
        yoy_n = nilai_baris("Penerimaan Negara Bukan Pajak", "_yoy")
        cap_p = nilai_baris("Penerimaan Perpajakan", "_capaian")
        cap_n = nilai_baris("Penerimaan Negara Bukan Pajak", "_capaian")

        poin = []

        if pd.notna(total):
            kalimat = f"Penerimaan dalam negeri tercatat <b>{format_otomatis(total)}</b>"
            if pd.notna(yoy_t):
                kalimat += f", {'naik' if yoy_t >= 0 else 'turun'} <b>{tanda_id(yoy_t)}</b> dibanding tahun lalu"
            poin.append(kalimat + ".")

        if pd.notna(pajak):
            k = f"<b>Penerimaan perpajakan</b> sebesar <b>{format_otomatis(pajak)}</b>"
            if pd.notna(total) and total > 0:
                k += f" ({persen_id(pajak / total * 100)} dari total)"
            if pd.notna(cap_p):
                k += f", capaian <b>{persen_id(cap_p)}</b> dari target"
            elif pd.notna(yoy_p):
                k += f", YoY <b>{tanda_id(yoy_p)}</b>"
            poin.append(k + ".")

        if pd.notna(pnbp):
            k = f"<b>PNBP</b> sebesar <b>{format_otomatis(pnbp)}</b>"
            if pd.notna(total) and total > 0:
                k += f" ({persen_id(pnbp / total * 100)} dari total)"
            if pd.notna(cap_n):
                k += f", capaian <b>{persen_id(cap_n)}</b> dari target"
            elif pd.notna(yoy_n):
                k += f", YoY <b>{tanda_id(yoy_n)}</b>"
            poin.append(k + ".")

        if len(komponen) >= 2:
            terbaik, terendah = komponen.iloc[0], komponen.iloc[-1]
            ukuran = "capaian" if ada_target else "nilai"
            poin.append(
                f"Komponen dengan {ukuran} tertinggi: <b>{_esc_html(terbaik['_kat'])}</b>; "
                f"terendah: <b>{_esc_html(terendah['_kat'])}</b>."
            )

        if not ada_target and komponen["_yoy"].notna().any():
            naik = komponen[komponen["_yoy"] > 0]["_kat"].tolist()
            turun = komponen[komponen["_yoy"] < 0]["_kat"].tolist()
            if turun:
                poin.append("Komponen yang menurun dibanding tahun lalu: " + ", ".join(f"<b>{_esc_html(t)}</b>" for t in turun) + ".")
            elif naik:
                poin.append("Seluruh komponen tumbuh positif dibanding tahun lalu.")

        with kanan:
            isi = "".join(f"<li>{p}</li>" for p in poin) or "<li>Data belum cukup untuk dirangkum.</li>"
            st.markdown(
                f'<div class="ringkas"><h4>Penjelasan Singkat</h4><ul>{isi}</ul></div>',
                unsafe_allow_html=True
            )


with tab_peringkat:
    # =========================================================
    # PERINGKAT CAPAIAN (terbaik -> terendah)
    # =========================================================
    if data_ok:
        rk = d[d["_kat"].str.lower() != "penerimaan dalam negeri"].copy()
        ada_cap = bool(rk["_capaian"].notna().any())
        # Urutan hierarkis: induk (angka) diikuti rinciannya (huruf).
        STRUKTUR = [("penerimaan perpajakan", "1", False), ("pajak dalam negeri", "a", True),
                    ("pajak perdagangan internasional", "b", True),
                    ("penerimaan negara bukan pajak", "2", False), ("pendapatan blu", "a", True), ("pnbp lainnya", "b", True)]
        urut_rk, dipakai = [], set()
        for nm, no, anak in STRUKTUR:
            cocok = rk[rk["_kat"].str.lower() == nm]
            if not cocok.empty:
                urut_rk.append((no, anak, cocok.iloc[0]))
                dipakai.add(nm)
        sisa = rk[~rk["_kat"].str.lower().isin(dipakai)]
        sisa = sisa.sort_values("_capaian" if ada_cap else "_nilai", ascending=False, na_position="last")
        for k, (_, r) in enumerate(sisa.iterrows(), start=3):
            urut_rk.append((str(k), False, r))
        baris = ""
        for no, anak, r in urut_rk:
            cap = r["_capaian"]
            lebar = 0 if pd.isna(cap) else min(max(cap, 0), 100)
            warna = WARNA[kelompok(r["_kat"])]
            teks_cap = "–" if pd.isna(cap) else persen_id(cap)
            tgt = "–" if pd.isna(r["_target"]) else format_otomatis(r["_target"])
            yoy = "–" if pd.isna(r["_yoy"]) else tanda_id(r["_yoy"])
            gaya_nama = ' style="padding-left:30px;font-weight:500"' if anak else ""
            baris += (
                f'<tr><td class="rk-no">{no}.</td><td class="rk-nama"{gaya_nama}>{_esc_html(r["_kat"])}</td>'
                f'<td class="rk-num">{format_otomatis(r["_nilai"])}</td><td class="rk-num">{tgt}</td>'
                f'<td class="rk-bar"><div class="rk-track"><div style="width:{lebar:.1f}%;background:{warna}"></div></div>'
                f'<b>{teks_cap}</b></td><td class="rk-num">{yoy}</td></tr>'
            )
        st.markdown(
            '<div class="rk-wrap"><table class="rk"><thead><tr><th>No</th><th>Komponen</th>'
            '<th>Realisasi</th><th>Target</th><th>Capaian</th><th>YoY</th></tr></thead>'
            f'<tbody>{baris}</tbody></table></div>', unsafe_allow_html=True
        )
        if not ada_cap:
            st.caption("Capaian tampil setelah kolom 'Target (Rp)' terisi di sheet PENDAPATAN DETAIL; "
                       "sementara diurutkan berdasarkan nilai realisasi.")


with tab_rincian:

    def _nilai_kat(nama):
        if not data_ok:
            return None
        r = d[d["_kat"].str.lower() == nama.lower()]
        return None if r.empty else r.iloc[0]

    def _chip(teks, kelas=""):
        return f'<span class="rc-chip {kelas}">{teks}</span>'

    def kartu_rincian(ikon, judul, induk, anak, warna, warna2, total_nilai):
        r = _nilai_kat(induk)
        if r is None or pd.isna(r["_nilai"]):
            return ""
        chips = []
        if pd.notna(r.get("_capaian")):
            chips.append(_chip(f"Capaian {persen_id(r['_capaian'])}"))
        if pd.notna(r.get("_yoy")):
            chips.append(_chip(f"YoY {tanda_id(r['_yoy'])}", "naik" if r["_yoy"] >= 0 else "turun"))
        porsi = (r["_nilai"] / total_nilai * 100) if total_nilai else 0
        html = (
            f'<div class="rc-card" style="--w:{warna};--w2:{warna2}">'
            f'<div class="rc-head"><div class="rc-ico">{ikon}</div>'
            f'<div><div class="rc-judul">{judul}</div>'
            f'<div class="rc-nilai">{format_otomatis(r["_nilai"])}</div></div></div>'
            f'<div class="rc-meta">{"".join(chips)}</div>'
            f'<div class="rc-bar"><div style="width:{min(max(porsi,0),100):.1f}%"></div></div>'
            f'<div class="rc-bar-ket">{persen_id(porsi)} dari total penerimaan dalam negeri</div>'
        )
        for nama in anak:
            a = _nilai_kat(nama)
            if a is None or pd.isna(a["_nilai"]):
                continue
            ket = []
            if pd.notna(a.get("_capaian")):
                ket.append(f"capaian {persen_id(a['_capaian'])}")
            if pd.notna(a.get("_yoy")):
                ket.append(f"YoY {tanda_id(a['_yoy'])}")
            html += (f'<div class="rc-sub"><span>{nama}</span>'
                     f'<b>{format_otomatis(a["_nilai"])}'
                     f'<small>{" · ".join(ket)}</small></b></div>')
        return html + '</div>'

    if data_ok:
        tot = _nilai_kat("Penerimaan Dalam Negeri")
        total_nilai = None if tot is None else tot["_nilai"]
        if total_nilai is None or pd.isna(total_nilai):
            # bila baris total tidak ada, jumlahkan dua kelompok utama
            pj, pn = _nilai_kat("Penerimaan Perpajakan"), _nilai_kat("Penerimaan Negara Bukan Pajak")
            total_nilai = sum(x["_nilai"] for x in (pj, pn) if x is not None and pd.notna(x["_nilai"]))

        k1 = kartu_rincian("", "Penerimaan Perpajakan", "Penerimaan Perpajakan",
                           ["Pajak Dalam Negeri", "Pajak Perdagangan Internasional"],
                           "#1687C9", "#E6F3FB", total_nilai)
        k2 = kartu_rincian("", "Penerimaan Negara Bukan Pajak", "Penerimaan Negara Bukan Pajak",
                           ["PNBP Lainnya", "Pendapatan BLU"],
                           "#F59E0B", "#FEF3DC", total_nilai)
        st.markdown(f'<div class="rc-grid">{k1}{k2}</div>', unsafe_allow_html=True)

    else:
        with st.container():
            display_pendapatan_infographic()


# Tombol kembali ke home
st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

# Catatan kaki
st.markdown("""
<div class="foot-p"><b>Catatan</b><br>
• <b>Sumber:</b> OMSPAN November 2026<br>
• Data yang disajikan adalah per tanggal 30 November 2026
</div>
""", unsafe_allow_html=True)
