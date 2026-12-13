import base64
import calendar
import html
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path

from utils import tampilkan_header, get_data, parse_value, format_otomatis

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    layout="wide",
    page_title="Capaian Digitalisasi Pembayaran | KPPN Lhokseumawe",
    page_icon=None,
    initial_sidebar_state="auto",
)

SHEET_DIGI = "CAPAIAN DIGITALISASI PEMBAYARAN"
REPORT_YEAR = 2026

# kunci sheet -> nama tampil, warna
PLATFORM = {
    "CMS": ("Cash Management System (CMS)", "#0B5394"),
    "KKP": ("Kartu Kredit Pemerintah (KKP)", "#0F766E"),
    "digipay": ("Digipay", "#B45309"),
}

# =====================================================
# 2. TAMPILAN (seragam dengan halaman lain)
# =====================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');
:root{--garis:#DDE5EC;--teks:#0F2A43;--teks2:#5B6F82;--navy:#0B3A5C;--bayang:0 1px 2px rgba(15,42,67,.05);}
html,body,.stApp,.stApp p,.stApp label,.stApp button,.stApp div,.stApp span:not([data-testid="stIconMaterial"]){font-family:'Inter','Segoe UI',sans-serif;}
[data-testid="stAppDeployButton"],#MainMenu,footer{display:none !important;}
header[data-testid="stHeader"]{background:transparent;height:2.5rem;}
.stApp{background:#F4F6F9;}
[data-testid="stSidebar"]{background:#082F50;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] span,[data-testid="stSidebar"] strong,
[data-testid="stSidebar"] a,[data-testid="stSidebar"] label,[data-testid="stSidebar"] li{color:#F7FBFF !important;}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.2);}
.block-container{max-width:1240px !important;padding:.5rem 32px 32px !important;}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:12px;}

.ph{background:#fff;border:1px solid var(--garis);border-left:4px solid var(--navy);border-radius:10px;
  padding:16px 20px;box-shadow:var(--bayang);display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;}
.ph-k{font-size:11px;letter-spacing:.7px;font-weight:700;color:var(--teks2);margin-bottom:4px;}
.ph-t{font-size:22px;font-weight:700;color:var(--teks);letter-spacing:-.3px;}
.ph-s{font-size:13px;color:var(--teks2);margin-top:4px;}
.ph-chip{background:#EEF2F6;border:1px solid var(--garis);color:var(--teks);font-size:12.5px;font-weight:600;padding:6px 14px;border-radius:999px;white-space:nowrap;}

.sj{margin:12px 0 8px;padding-bottom:6px;border-bottom:1px solid var(--garis);font-size:13px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);}
.sh{font-size:12.5px;color:var(--teks2);margin:0 0 4px;}

.kg{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;}
.kk{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.kk-t{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.kk-v{font-size:24px;font-weight:700;letter-spacing:-.4px;color:var(--teks);margin:6px 0 4px;white-space:nowrap;font-variant-numeric:tabular-nums;}
.kk-s{font-size:12px;color:var(--teks2);}
@media(max-width:900px){.kg{grid-template-columns:1fr 1fr;}}

.dua{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px;}
@media(max-width:900px){.dua{grid-template-columns:1fr;}}
.pn{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 20px 8px;}
.pn-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:4px;}
.pn-h b{font-size:14px;color:var(--teks);} .pn-h span{font-size:12px;color:var(--teks2);}
.br{display:grid;grid-template-columns:150px 1fr;gap:14px;align-items:center;padding:11px 0;border-top:1px solid #EDF1F5;}
.br:first-of-type{border-top:0;}
.br-n{font-weight:600;font-size:13px;color:var(--teks);line-height:1.3;}
.br-n small{display:block;font-weight:400;font-size:11.5px;color:var(--teks2);margin-top:2px;}
.br-r{position:relative;height:22px;background:#F1F4F7;border-radius:4px;}
.br-r>div{height:100%;background:var(--a);border-radius:4px;}
.br-r span{position:absolute;top:50%;transform:translateY(-50%);font-size:11.5px;font-weight:600;color:var(--teks);white-space:nowrap;}

.cerita{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--navy);border-radius:10px;box-shadow:var(--bayang);
  padding:16px 20px;color:var(--teks);font-size:13.5px;line-height:1.6;}
.cerita h4{margin:0 0 8px;font-size:12px;text-transform:uppercase;letter-spacing:.6px;color:var(--teks2);}
.cerita ul{margin:6px 0 0 18px;padding:0;} .cerita li{margin-bottom:8px;}

.rt-wrap{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);overflow-x:auto;}
table.rt{width:100%;border-collapse:collapse;font-size:13px;}
table.rt th{text-align:left;font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);padding:12px 16px;border-bottom:1px solid var(--garis);background:#F7F9FB;white-space:nowrap;}
table.rt th.n,table.rt td.n{text-align:right;}
table.rt td{padding:12px 16px;border-bottom:1px solid #EDF1F5;color:#334155;}
table.rt tr:last-child td{border-bottom:0;}
table.rt td.nm{font-weight:600;color:var(--teks);}
table.rt td.n{white-space:nowrap;font-variant-numeric:tabular-nums;color:var(--teks);}
table.rt tr.tot td{background:#F7F9FB;font-weight:700;}
table.rt th.u,table.rt td.u{border-left:1px solid #EDF1F5;}

.notis{background:#F7F9FB;border:1px solid var(--garis);color:var(--teks2);border-radius:8px;padding:10px 14px;font-size:12.5px;}
.foot-p{background:#fff;border:1px solid var(--garis);border-radius:8px;padding:12px 16px;color:var(--teks2);font-size:12px;line-height:1.6;}
.foot-p b{color:var(--teks);}
button[kind="secondary"],button[kind="primary"]{border-radius:8px !important;font-weight:600 !important;font-size:13px !important;border:1px solid var(--garis) !important;}

.st-key-grafik{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px 8px;}
.pt{font-size:14px;font-weight:700;color:var(--teks);} .pst{font-size:12px;color:var(--teks2);margin-bottom:2px;}
.st-key-blok_atas [data-testid="stHorizontalBlock"]{align-items:stretch !important;}
.st-key-blok_atas [data-testid="stColumn"],.st-key-blok_atas [data-testid="column"]{align-self:stretch !important;padding-bottom:0 !important;}
.cerita{height:100%;}
.pf{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;}
@media(max-width:900px){.pf{grid-template-columns:1fr;}}
.pc{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.pc-h{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;min-height:40px;}
.pc-h b{font-size:12px;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.pc-v{font-size:24px;font-weight:700;letter-spacing:-.4px;color:var(--teks);margin:6px 0 2px;white-space:nowrap;}
.pc-m{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px;padding-top:10px;border-top:1px solid #EDF1F5;}
.pc-m span{display:block;font-size:10.5px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);}
.pc-m b{font-size:15px;color:var(--teks);font-variant-numeric:tabular-nums;}
.yp{display:inline-block;white-space:nowrap;font-size:12px;font-weight:700;padding:2px 8px;border-radius:6px;}
.yp.up{background:#E3F6EA;color:#13783A;} .yp.dn{background:#FDE8E8;color:#B42318;} .yp.nl{background:#EEF2F6;color:#5B6F82;}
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
.ph{margin-top:14px !important;}
[data-testid="stMainBlockContainer"] .stElementContainer:has(~ .stElementContainer .hdr-logo){display:none !important;}
/* ukuran kolom dan menu samping disamakan dengan Home */
@media (min-width:769px) and (max-width:1400px){[data-testid="stSidebar"]{min-width:290px !important;max-width:290px !important;}}
.block-container{max-width:1280px !important;padding-left:32px !important;padding-right:32px !important;}
/* ===== Gaya ala SIPANTAS/SINTESA (hanya tampilan; data tidak berubah) ===== */
:root{--bayang:0 1px 2px rgba(15,42,67,.05),0 6px 16px rgba(15,42,67,.04);}
html,body,.stApp,.stApp p,.stApp label,.stApp button,.stApp input,.stApp div,.stApp span:not([data-testid="stIconMaterial"]){font-family:'Plus Jakarta Sans','Inter','Segoe UI',sans-serif;}
[data-testid="stSidebar"]{background:#082F50 !important;border-right:1px solid rgba(255,255,255,.06) !important;}
[data-testid="stSidebar"] p strong{font-size:10.5px !important;letter-spacing:1.3px !important;opacity:.5 !important;font-weight:700 !important;}
[data-testid="stSidebar"] a{border-radius:10px !important;padding:9px 12px !important;font-weight:500 !important;}
[data-testid="stSidebar"] a:hover{background:rgba(255,255,255,.07) !important;}
[data-testid="stSidebar"] div[style*="rgb(36, 87, 125)"]{background:#1687C9 !important;border-radius:10px !important;padding:10px 12px !important;
  font-weight:600 !important;box-shadow:0 2px 10px rgba(22,135,201,.35);}
[data-testid="stSidebar"] .st-key-kartu_admin div[style*="rgba(255, 255, 255, 0.07)"]{background:rgba(255,255,255,.07) !important;border:1px solid rgba(255,255,255,.10) !important;border-radius:12px !important;}
.ph{background:transparent !important;border:0 !important;border-radius:0 !important;box-shadow:none !important;padding:8px 0 8px !important;margin-top:18px !important;}
.ph-k{display:flex;align-items:center;gap:8px;color:#1687C9 !important;font-size:11px;font-weight:700;letter-spacing:1px;}
.ph-k::before{content:"";width:6px;height:6px;border-radius:50%;background:#1687C9;flex:none;}
.ph-t{font-size:30px !important;font-weight:800 !important;letter-spacing:-.7px !important;color:#0F2A43 !important;line-height:1.15;}
.ph-s{font-size:13.5px !important;color:#5B6F82 !important;}
.ph-chip{background:#0B3A5C !important;color:#fff !important;border:0 !important;border-radius:10px !important;font-weight:600 !important;padding:10px 18px !important;}
.st-key-grafik,.rt-wrap,.cerita,.pc,.notis,.foot-p{border-radius:14px !important;}
.st-key-grafik,.rt-wrap,.cerita,.pc{box-shadow:var(--bayang) !important;}
.cerita{border-top:1px solid var(--garis) !important;padding:18px 20px !important;}
.cerita h4{text-transform:none !important;letter-spacing:-.2px !important;font-size:16px !important;font-weight:700 !important;color:#0F2A43 !important;}
.pc{border-top:1px solid var(--garis) !important;padding:18px 20px !important;}
.pc-h b{display:flex;align-items:center;gap:8px;letter-spacing:.9px !important;}
.pc-h b::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--a);flex:none;}
.stApp .pc-v{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:26px !important;font-weight:700 !important;color:#082F50 !important;letter-spacing:-.5px !important;margin:10px 0 6px !important;}
.stApp .pc-m b{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:14px;}
.yp{border-radius:8px !important;}
.kk-s{color:#5B6F82 !important;font-size:12.5px !important;}
.sj{text-transform:none !important;letter-spacing:-.2px !important;font-size:17px !important;font-weight:700 !important;color:#0F2A43 !important;border-bottom:0 !important;margin:18px 0 6px !important;padding-bottom:0 !important;}
.pt{font-size:15px !important;font-weight:700 !important;color:#0F2A43 !important;}
table.rt th{background:#F8FAFC !important;}
/* ===== Kartu platform dirapikan: tinggi sama, judul dua baris, metrik tiga kolom ===== */
.pf{align-items:stretch;}
.pc{display:flex;flex-direction:column;}
.pc-h{align-items:center;min-height:0;}
.pc-h b{font-size:12px;}
.pc-n{margin-top:8px;font-size:13px;line-height:1.35;color:var(--teks2);min-height:18px;}
.pc-v{margin:8px 0 2px !important;}
.pc .kk-s{margin-bottom:16px;}
.pc-m{display:block;margin-top:auto;padding-top:0;border-top:1px solid #EDF1F5;}
.pc-m>div{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:9px 0;border-top:1px solid #F1F4F7;}
.pc-m>div:first-child{border-top:0;}
.pc-m span{display:inline;margin:0;white-space:nowrap;}
.stApp .pc-m b{font-size:13px;line-height:1.3;text-align:right;white-space:nowrap;}
/* ===== Sentuhan premium: gradien, kedalaman, animasi halus (hanya tampilan; ukuran, data, dan warna dasar biru tetap) ===== */
::selection{background:#1687C9;color:#fff;}
html{scroll-behavior:smooth;}
.stApp{background:
  radial-gradient(1100px 380px at 78% -60px,rgba(22,135,201,.13),transparent 70%),
  radial-gradient(900px 320px at 0% 0%,rgba(11,58,92,.07),transparent 70%),
  linear-gradient(180deg,#EAF0F8 0,#F4F6F9 460px,#F4F6F9 100%) !important;}
.stApp section[data-testid="stSidebar"]{background:
  radial-gradient(420px 260px at 0% 0%,rgba(22,135,201,.28),transparent 70%),
  linear-gradient(180deg,#0B4070 0%,#082F50 42%,#051E36 100%) !important;
  box-shadow:inset -1px 0 0 rgba(255,255,255,.06),6px 0 24px -12px rgba(5,30,54,.45);}
.stApp section[data-testid="stSidebar"] div[style*="rgb(36, 87, 125)"]{background:linear-gradient(135deg,#1D9BE0 0%,#1687C9 55%,#1273B3 100%) !important;}
.stElementContainer:has(.hdr-logo)::before{box-shadow:0 1px 0 rgba(15,42,67,.04),0 8px 22px -14px rgba(15,42,67,.28) !important;}
.stElementContainer:has(.hdr-logo)::after{content:"";position:absolute;left:-100vw;right:-100vw;bottom:0;height:2px;z-index:-1;
  background:linear-gradient(90deg,rgba(22,135,201,0) 0%,rgba(22,135,201,.55) 30%,rgba(11,58,92,.55) 70%,rgba(11,58,92,0) 100%);}
/* judul halaman */
.stApp .ph-t{background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .ph-k::before{background:linear-gradient(135deg,#1D9BE0,#0B3A5C);}
.stApp .ph-chip{background:linear-gradient(135deg,#0B3A5C 0%,#1273B3 100%) !important;box-shadow:0 10px 20px -12px rgba(11,58,92,.8);}
/* judul bagian */
.stApp .sj::after{content:"";display:block;width:44px;height:2px;margin-top:5px;border-radius:2px;background:linear-gradient(90deg,#1687C9,#0B3A5C);}
/* kartu platform */
.stApp .pc{position:relative;overflow:hidden;transition:transform .18s ease,box-shadow .18s ease;}
.stApp .pc:hover{transform:translateY(-2px);box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .pc::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--a) 0%,var(--a) 38%,rgba(255,255,255,0) 100%);}
.stApp .pc-h b::before{background:linear-gradient(135deg,var(--a),color-mix(in srgb,var(--a) 55%,#ffffff));}
.stApp .pc-v{background:linear-gradient(180deg,#082F50 25%,#1687C9 150%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent !important;}
/* panel: kaca putih bergradien + kedalaman */
.stApp .pc,.stApp .cerita,.stApp .rt-wrap,.stApp .foot-p,.stApp .notis,.stApp .st-key-grafik,.stApp .st-key-filterbar{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
.stApp .st-key-grafik,.stApp .st-key-filterbar{position:relative;}
.stApp .st-key-grafik::before,.stApp .st-key-filterbar::before{content:"";position:absolute;left:14px;right:14px;top:0;height:3px;border-radius:0 0 3px 3px;background:linear-gradient(90deg,#1687C9,#0B3A5C 60%,rgba(11,58,92,0));}
.stApp .st-key-filterbar [data-baseweb="select"]>div{background:linear-gradient(180deg,#FFFFFF,#F1F6FB) !important;transition:border-color .2s,box-shadow .2s;}
.stApp .st-key-filterbar [data-baseweb="select"]>div:focus-within,.stApp .st-key-filterbar [data-baseweb="select"]>div:hover{border-color:#8DBDE3 !important;box-shadow:0 0 0 3px rgba(22,135,201,.15);}
.stApp .cerita{position:relative;border-left:4px solid #1687C9 !important;}
.stApp table.rt th{background:linear-gradient(180deg,#F8FAFC 0%,#EFF4F9 100%) !important;}
.stApp table.rt tr.tot td{background:linear-gradient(180deg,#F4F8FC 0%,#E8F0F8 100%) !important;}
.stApp table.rt tbody tr{transition:background .15s;}
.stApp table.rt tbody tr:hover td{background:#F2F8FD;}
.stApp table.rt tr.tot:hover td{background:linear-gradient(180deg,#F4F8FC 0%,#E8F0F8 100%) !important;}
/* tombol */
.stApp button[kind="secondary"]{background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover{background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp button[kind="primary"]{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 8px 18px -10px rgba(22,135,201,.8);}
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
/* animasi masuk */
@keyframes naikMasuk{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes munculHalus{from{opacity:0;}to{opacity:1;}}
.ph{animation:naikMasuk .5s ease backwards;}
.stApp .pc{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
.pf .pc:nth-child(1){animation-delay:.10s;} .pf .pc:nth-child(2){animation-delay:.20s;} .pf .pc:nth-child(3){animation-delay:.30s;}
.cerita{animation:naikMasuk .6s ease .1s backwards;}
.st-key-grafik{animation:munculHalus .8s ease .15s backwards;}
.rt-wrap{animation:munculHalus .7s ease .1s backwards;}
.foot-p{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .ph,.stApp .pc,.cerita,.st-key-grafik,.rt-wrap,.foot-p{animation:none !important;}
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. SIDEBAR
# =====================================================
with st.sidebar:

    st.markdown("""
    <style>[data-testid="stSidebarUserContent"]{padding-bottom:16px !important;}[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]{gap:clamp(.25rem,.7vh,.5rem);}[data-testid="stSidebarContent"]{overflow-x:hidden;}@media (min-width:769px){.stApp section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{margin-top:-48px !important;}}@media (max-width:768px){[data-testid="stSidebarUserContent"]{margin-top:0 !important;padding-top:8px !important;}}</style>
    """, unsafe_allow_html=True)
    # Merek SIPANDA + logo (berdiri sendiri; tidak bergantung pada versi utils.py)
    @st.cache_data(show_spinner=False)
    def _logo_sipanda_b64(path_str):
        try:
            from PIL import Image
            import io
            im = Image.open(path_str).convert("RGBA")
            rgb = Image.new("RGB", im.size, (255, 255, 255))
            rgb.paste(im, mask=im.getchannel("A"))
            kotak = Image.eval(rgb.convert("L"), lambda v: 255 if v < 245 else 0).getbbox()
            if kotak:
                im = im.crop(kotak)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True)
            return base64.b64encode(buf.getvalue()).decode()
        except Exception:
            return base64.b64encode(Path(path_str).read_bytes()).decode()

    _lg = None
    _akar_logo = Path(__file__).resolve().parent.parent
    for _fd in (_akar_logo, _akar_logo / "logo", _akar_logo / "assets", _akar_logo / "data"):
        try:
            for _fl in (sorted(_fd.glob("*")) if _fd.is_dir() else []):
                if _fl.is_file() and _fl.name.lower() in ("sipanda.png", "sipanda.jpg", "sipanda.jpeg", "sipanda.webp"):
                    _lg = _logo_sipanda_b64(str(_fl))
                    break
        except Exception:
            _lg = None
        if _lg:
            break
    _img_logo = (
        '<div style="flex:none;width:46px;height:46px;border-radius:11px;background:#FFFFFF;display:flex;'
        'align-items:center;justify-content:center;box-shadow:0 1px 4px rgba(0,0,0,.25);">'
        f'<img src="data:image/png;base64,{_lg}" alt="SIPANDA" style="width:34px;height:34px;object-fit:contain;display:block;"></div>'
        if _lg else ""
    )
    st.markdown(
        '<div style="padding:8px 2px 10px;display:flex;align-items:center;gap:12px;">' + _img_logo +
        '<div style="min-width:0;">'
        '<div style="font-size:18px;font-weight:700;color:#FFFFFF;letter-spacing:.5px;line-height:1.25;">SIPANDA</div>'
        '<div style="font-size:13px;font-weight:500;color:#A9C4DA;margin-top:4px;letter-spacing:.2px;">Dashboard Kinerja APBN</div>'
        '</div></div>',
        unsafe_allow_html=True
    )

    st.divider()
    st.markdown("**NAVIGASI DASHBOARD**")

    st.page_link("Home.py", label="Home")

    MENU_NAV = [
        ("Kinerja Pendapatan APBN", "pages/2_Kinerja_Pendapatan_APBN.py"),
        ("Realisasi Belanja K/L", "pages/3_Realisasi_Belanja_KL.py"),
        ("Capaian Penyaluran TKD", "pages/4_Capaian_Penyaluran_TKD.py"),
        ("Realisasi Belanja Negara", "pages/5_Realisasi_Belanja_Negara.py"),
        ("Penyaluran UMi & KUR", "pages/6_Penyaluran_Pembiayaan_UMi_KUR.py"),
        ("Monitoring KOPDES dan MBG", "pages/7_Monitoring_KOPDES_dan_MBG.py"),
        ("Digitalisasi Pembayaran", "pages/8_Capaian_Digitalisasi_Pembayaran.py"),
        ("Press Release", "pages/9_Press_Release.py"),
        ("Anti Korupsi", "pages/10_Anti_Korupsi.py"),
    ]
    HALAMAN_INI = "Digitalisasi Pembayaran"

    for _label, _page in MENU_NAV:
        if _label == HALAMAN_INI:
            # halaman aktif: kotak penanda seperti "Home" di halaman utama
            st.markdown(f"""
            <div style="background:#24577D;padding:9px 11px;border-radius:8px;color:white;
                        font-size:13px;font-weight:750;margin:2px 0;">{_label}</div>
            """, unsafe_allow_html=True)
        else:
            st.page_link(_page, label=_label)

    st.divider()

    # --- Akun admin (sama dengan Home; foto opsional: data/admin.png) ---
    ADMIN_NAMA = "Administrator"
    ADMIN_PERAN = "Admin Dashboard"
    _foto = None
    _akar = Path(__file__).resolve().parent.parent
    for _folder in (_akar / "data", _akar / "assets", _akar):
        for _ext, _mime in ((".png", "image/png"), (".jpg", "image/jpeg"), (".jpeg", "image/jpeg"), (".webp", "image/webp")):
            _f = _folder / ("admin" + _ext)
            if _foto is None and _f.is_file():
                _foto = f"data:{_mime};base64," + base64.b64encode(_f.read_bytes()).decode()
    _avatar = (
        f'<img src="{_foto}" style="width:100%;height:100%;object-fit:cover;">'
        if _foto else ADMIN_NAMA[:1].upper()
    )
    _kartu_admin = f"""
    <div style="display:flex;align-items:center;gap:10px;padding:10px;border-radius:8px;
                background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.10);">
        <div style="width:36px;height:36px;border-radius:50%;flex:none;background:#1E5A86;color:#fff;
                    font-weight:700;font-size:15px;display:flex;align-items:center;justify-content:center;
                    overflow:hidden;">{_avatar}</div>
        <div>
            <div style="font-size:13px;font-weight:600;color:#fff;line-height:1.25;">{ADMIN_NAMA}</div>
            <div style="font-size:11px;color:rgba(255,255,255,.6);">{ADMIN_PERAN}</div>
        </div>
    </div>
    """
    st.markdown("""<style>
    .st-key-kartu_admin{position:relative;}
    .st-key-kartu_admin .stElementContainer:has([data-testid="stPageLink"]){position:absolute;inset:0;z-index:2;}
    .st-key-kartu_admin [data-testid="stPageLink"],.st-key-kartu_admin [data-testid="stPageLink"] a{height:100%;width:100%;opacity:0;cursor:pointer;}
    .st-key-kartu_admin:hover > div > .stElementContainer:first-child > div{filter:brightness(1.25);}
    </style>""", unsafe_allow_html=True)
    with st.container(key="kartu_admin"):
        st.markdown(_kartu_admin, unsafe_allow_html=True)
        st.page_link("pages/11_Admin_Unggah_Data.py", label="Akun admin")


# =====================================================
# 4. FUNGSI BANTU
# =====================================================
def esc(t):
    return html.escape(str(t))


def angka_id(v):
    return f"{int(round(v)):,}".replace(",", ".")


def persen_id(v, desimal=1):
    if pd.isna(v):
        return "-"
    return f"{v:,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".") + "%"


def yoy_html(v):
    if pd.isna(v):
        return '<span class="yp nl">YoY -</span>'
    if v > 0:
        return f'<span class="yp up">▲ {persen_id(v)} YoY</span>'
    if v < 0:
        return f'<span class="yp dn">▼ {persen_id(abs(v))} YoY</span>'
    return '<span class="yp nl">0,0% YoY</span>'


def cari_kolom(df, kandidat):
    peta = {str(c).strip().lower(): c for c in df.columns}
    for k in kandidat:
        if k.lower() in peta:
            return peta[k.lower()]
    for c in df.columns:
        for k in kandidat:
            if k.lower() in str(c).strip().lower():
                return c
    return None


def tampilkan_grafik(fig):
    try:
        versi = tuple(int(x) for x in st.__version__.split(".")[:2])
    except ValueError:
        versi = (0, 0)
    if versi >= (1, 50):
        st.plotly_chart(fig, width="stretch")
    else:
        st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 5. HEADER
# =====================================================
tampilkan_header()

# =====================================================
# 5B. DATA DAN PILIHAN BULAN
# =====================================================
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]

st.markdown("""
<style>
.st-key-filterbar{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:14px 18px 10px !important;margin-top:14px;}
.st-key-filterbar [data-testid="stVerticalBlock"]{gap:6px;}
.fb-t{font-size:11px;font-weight:700;letter-spacing:.8px;text-transform:uppercase;color:var(--teks2);}
.fb-s{font-size:12.5px;color:var(--teks2);margin:2px 0 10px;}
.st-key-filterbar [data-baseweb="select"]>div{min-height:40px;border-radius:10px;background:#F6F9FC;border:1px solid #E1E8EF;font-size:14px;font-weight:600;color:#0F2A43;}
.dl{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap;}
.dl.up{background:#E6F5EE;color:#0F5C42;} .dl.dn{background:#FDECEC;color:#8F2323;} .dl.nol{background:#EEF2F6;color:#5B6F82;}
.kk-d{margin-top:6px;margin-bottom:12px;font-size:12px;color:var(--teks2);display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
table.rt td.cmp,table.rt th.cmp{color:#5B6F82;background:#FAFBFD;}
table.rt td.n.cmp{color:#5B6F82;}
.cerita{border-left:4px solid #1687C9;}
</style>
""", unsafe_allow_html=True)


def nomor_bulan(v):
    t = str(v).strip().lower()
    for i, n in enumerate(BULAN, 1):
        if t == n.lower():
            return i
    try:
        n = int(float(t))
        return n if 1 <= n <= 12 else 0
    except (ValueError, TypeError):
        return 0


def kolom_persis(d, nama):
    for c in d.columns:
        if str(c).strip().lower() == nama:
            return c
    return None


def label_periode(kunci):
    th, bl = kunci // 100, kunci % 100
    if bl and th:
        return f"{BULAN[bl - 1]} {th}"
    if th:
        return str(th)
    return "Tanpa periode"


df = get_data(SHEET_DIGI)
df = df if df is not None else pd.DataFrame()

kunci_ini = 0
kunci_pb = None
df_pb = pd.DataFrame()
if not df.empty:
    _kt, _kb = kolom_persis(df, "tahun"), kolom_persis(df, "bulan")
    if _kt or _kb:
        _th = pd.to_numeric(df[_kt], errors="coerce").fillna(0).astype(int) if _kt else 0
        _bl = df[_kb].map(nomor_bulan).astype(int) if _kb else 0
        _kunci = _th * 100 + _bl
        _daftar = sorted({int(k) for k in _kunci}, reverse=True)
        if any(k > 0 for k in _daftar):
            with st.container(key="filterbar"):
                st.markdown('<div class="fb-t">Periode data</div>'
                            '<div class="fb-s">Pilih bulan yang ditampilkan. Bawaan: bulan terbaru di data.</div>',
                            unsafe_allow_html=True)
                _f1, _f2, _f3 = st.columns([1.2, 1.2, 1.6], gap="medium")
                with _f1:
                    kunci_ini = st.selectbox("Periode", _daftar, index=0, key="dg_periode",
                                             format_func=label_periode, label_visibility="collapsed")
                _lain = [k for k in _daftar if k != kunci_ini]
                with _f2:
                    _pilihan_pb = [None] + _lain
                    _lebih_lama = [k for k in _lain if k < kunci_ini]   # bawaan: periode tepat sebelumnya
                    kunci_pb = st.selectbox("Bandingkan dengan", _pilihan_pb,
                                            index=_pilihan_pb.index(_lebih_lama[0]) if _lebih_lama else 0,
                                            key=f"dg_banding_{kunci_ini}", disabled=not _lain, label_visibility="collapsed",
                                            format_func=lambda k: "Tanpa pembanding" if k is None else label_periode(k))
                with _f3:
                    st.markdown(
                        '<div class="fb-s" style="margin:6px 0 0">'
                        + ("" if _lain else "Belum ada periode lain untuk dibandingkan. Unggah data bulan lain lewat halaman admin.")
                        + ("" if not _lain else (f"Menampilkan <b>{label_periode(kunci_ini)}</b>"
                           + (f" dibandingkan dengan <b>{label_periode(kunci_pb)}</b>." if kunci_pb is not None else ".")))
                        + '</div>', unsafe_allow_html=True)
            if kunci_pb is not None:
                df_pb = df[_kunci == kunci_pb].reset_index(drop=True)
            df = df[_kunci == kunci_ini].reset_index(drop=True)

lab_pb = label_periode(kunci_pb) if kunci_pb is not None else ""

_th_p, _bl_p = kunci_ini // 100, kunci_ini % 100
if _th_p and _bl_p:
    chip_periode = ("Januari" if _bl_p == 1 else f"Januari – {BULAN[_bl_p - 1]}") + f" {_th_p}"
    tgl_data = f"{calendar.monthrange(_th_p, _bl_p)[1]} {BULAN[_bl_p - 1]} {_th_p}"
else:
    chip_periode, tgl_data = f"Januari – November {REPORT_YEAR}", f"30 November {REPORT_YEAR}"

st.markdown(f"""
<div class="ph">
  <div>
    <div class="ph-k">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="ph-t">Capaian Digitalisasi Pembayaran</div>
    <div class="ph-s">Transaksi CMS, Kartu Kredit Pemerintah (KKP), dan Digipay lingkup KPPN Lhokseumawe</div>
  </div>
  <div class="ph-chip">{esc(chip_periode)}</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 6. DATA
# =====================================================
kol = ({"platform": cari_kolom(df, ["Platform"]),
        "metrik": cari_kolom(df, ["Metrik Utama"]),
        "nilai": cari_kolom(df, ["Nilai Transaksi (Rp)", "Nilai Transaksi"]),
        "jumlah": cari_kolom(df, ["Jumlah Transaksi"]),
        "yoy": cari_kolom(df, ["Pertumbuhan YoY (%)", "yoy"])} if not df.empty else {})

if not (kol and kol["platform"] and kol["nilai"]):
    st.markdown(
        f'<div class="notis">Data belum dapat dibaca dari sheet <b>{esc(SHEET_DIGI)}</b>. '
        'Pastikan kolom <b>Platform</b>, <b>Metrik Utama</b>, <b>Nilai Transaksi (Rp)</b>, '
        '<b>Jumlah Transaksi</b>, dan <b>Pertumbuhan YoY (%)</b> tersedia dan file dapat diakses publik.</div>',
        unsafe_allow_html=True)
    st.stop()

baris_data = []
for kunci, (nama, warna) in PLATFORM.items():
    sub = df[df[kol["platform"]].astype(str).str.strip().str.lower() == kunci.lower()]
    if sub.empty:
        continue
    r = sub.iloc[0]
    angka = [int(x) for x in re.findall(r"\d+", str(r[kol["metrik"]]))] if kol["metrik"] else []
    yoy_raw = r[kol["yoy"]] if kol["yoy"] else None
    yoy = np.nan if yoy_raw is None or str(yoy_raw).strip().lower() in ("", "none", "nan", "-") else parse_value(yoy_raw)
    baris_data.append({
        "kunci": kunci, "nama": nama, "warna": warna,
        "nilai": parse_value(r[kol["nilai"]]),
        "jumlah": parse_value(r[kol["jumlah"]]) if kol["jumlah"] else 0.0,
        "yoy": yoy, "angka": angka,
    })

if not baris_data:
    st.markdown('<div class="notis">Tidak ada baris untuk platform CMS, KKP, atau digipay pada kolom Platform.</div>',
                unsafe_allow_html=True)
    st.stop()

p = pd.DataFrame(baris_data)

# periode pembanding: nilai dan jumlah transaksi per platform (kosong bila tidak ada)
p["nilai_p"] = np.nan
p["jumlah_p"] = np.nan
if kunci_pb is not None and not df_pb.empty:
    _kp = {"platform": cari_kolom(df_pb, ["Platform"]), "nilai": cari_kolom(df_pb, ["Nilai Transaksi (Rp)", "Nilai Transaksi"]),
           "jumlah": cari_kolom(df_pb, ["Jumlah Transaksi"])}
    if _kp["platform"] and _kp["nilai"]:
        for _i, _r in p.iterrows():
            _s = df_pb[df_pb[_kp["platform"]].astype(str).str.strip().str.lower() == _r["kunci"].lower()]
            if not _s.empty:
                p.at[_i, "nilai_p"] = parse_value(_s.iloc[0][_kp["nilai"]])
                if _kp["jumlah"]:
                    p.at[_i, "jumlah_p"] = parse_value(_s.iloc[0][_kp["jumlah"]])
ada_pb = bool(kunci_pb is not None and p["nilai_p"].notna().any())
total_nilai_p = p["nilai_p"].sum() if ada_pb else np.nan


def selisih_pct(now, prev):
    """Penanda perubahan persen terhadap pembanding (hijau naik, merah turun)."""
    if not ada_pb or pd.isna(now) or pd.isna(prev) or prev == 0:
        return ""
    d = (now - prev) / prev * 100
    if abs(d) < 0.05:
        return '<span class="dl nol">▬ tetap</span>'
    teks = f"{abs(d):,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f'<span class="dl {"up" if d > 0 else "dn"}">{"▲ +" if d > 0 else "▼ −"}{teks}%</span>'


total_nilai = p["nilai"].sum()
p["porsi"] = np.where(total_nilai > 0, p["nilai"] / total_nilai * 100, np.nan)

# =====================================================
# 7. KOTAK RINGKASAN TIAP PLATFORM
# =====================================================
kartu = ""
for _, r in p.iterrows():
    a = r["angka"]
    if r["kunci"] == "digipay":
        m1 = ("Satker", angka_id(a[0])) if len(a) >= 1 else ("Satker", "-")
        m2 = ("Vendor", angka_id(a[1])) if len(a) >= 2 else ("Vendor", "-")
        m3 = ("Transaksi", angka_id(r["jumlah"])) if r["jumlah"] else ("Transaksi", "-")
        metrik = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in (m1, m2, m3))
    else:
        if len(a) >= 2 and a[1] > 0:
            pakai = f"{a[0]} dari {a[1]}"
            persen_pakai = persen_id(a[0] / a[1] * 100)
        else:
            pakai, persen_pakai = "-", "-"
        metrik = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in (
            ("Satker", pakai), ("Pengguna", persen_pakai),
            ("Transaksi", angka_id(r["jumlah"]) if r["jumlah"] else "-")))
    singkat = r["nama"].split(" (")[-1].rstrip(")") if " (" in r["nama"] else r["nama"]
    panjang = r["nama"].split(" (")[0] if " (" in r["nama"] else ""
    kartu += (f'<div class="pc" style="--a:{r["warna"]}"><div class="pc-h"><b>{esc(singkat)}</b>{yoy_html(r["yoy"])}</div>'
              f'<div class="pc-n">{esc(panjang) if panjang else "&nbsp;"}</div>'
              f'<div class="pc-v">{esc(format_otomatis(r["nilai"]))}</div>'
              f'<div class="kk-s">nilai transaksi</div>'
              + (f'<div class="kk-d">{selisih_pct(r["nilai"], r["nilai_p"])} <span>vs {esc(lab_pb)}</span></div>'
                 if ada_pb and pd.notna(r["nilai_p"]) and selisih_pct(r["nilai"], r["nilai_p"]) else "")
              + f'<div class="pc-m">{metrik}</div></div>')
st.markdown(f'<div class="pf">{kartu}</div>', unsafe_allow_html=True)

# =====================================================
# 8. GRAFIK TRANSAKSI DIGITAL + PENJELASAN SINGKAT
# =====================================================
st.markdown('<div class="sj">Grafik transaksi digital</div>', unsafe_allow_html=True)

with st.container(key="blok_atas"):
    kiri, kanan = st.columns([5, 3], gap="medium")

    with kiri:
        with st.container(key="grafik"):
            st.markdown('<div class="pt">Nilai transaksi per platform</div>'
                        '<div class="pst">Label di atas batang: nilai transaksi dan pertumbuhan YoY.</div>',
                        unsafe_allow_html=True)
            urut = p.sort_values("nilai", ascending=False)
            lab_ini_g = label_periode(kunci_ini) if kunci_ini else "Periode ini"
            if urut["nilai"].max() >= 1e12:
                satuan, bagi = "T", 1e12
            else:
                satuan, bagi = "M", 1e9
            label = [f"{format_otomatis(v)}" + ("" if pd.isna(y) else f"<br>{'▲' if y > 0 else ('▼' if y < 0 else '')} {persen_id(abs(y))} YoY")
                     for v, y in zip(urut["nilai"], urut["yoy"])]
            nama_x = [n.split(" (")[0] for n in urut["nama"]]
            fig = go.Figure(go.Bar(
                x=nama_x, y=urut["nilai"] / bagi, name=lab_ini_g,
                marker_color=list(urut["warna"]), text=label, textposition="outside",
                textfont=dict(size=11, color="#0F2A43"), cliponaxis=False,
                width=0.34 if ada_pb else 0.5, offsetgroup="ini"))
            maks_y = float((urut["nilai"] / bagi).max())
            if ada_pb:
                fig.add_trace(go.Bar(
                    x=nama_x, y=urut["nilai_p"].fillna(0) / bagi, name=lab_pb, marker_color="#B8C4D0",
                    text=[format_otomatis(v) if pd.notna(v) else "" for v in urut["nilai_p"]], textposition="outside",
                    textfont=dict(size=10, color="#5B6F82"), cliponaxis=False, width=0.34, offsetgroup="pb"))
                maks_y = max(maks_y, float((urut["nilai_p"].fillna(0) / bagi).max()))
            fig.update_layout(
                height=400, template="plotly_white", margin=dict(l=10, r=10, t=36, b=10), plot_bgcolor="white",
                showlegend=ada_pb, barmode="group", legend=dict(orientation="h", y=1.12, x=0),
                font=dict(family="Inter, Arial", size=12, color="#334155"),
                yaxis=dict(title=f"Rp {satuan}", title_font=dict(size=11), gridcolor="#EDF1F5", zeroline=False,
                           range=[0, maks_y * 1.3]),
                xaxis=dict(tickfont=dict(size=11), showline=True, linecolor="#CBD5E1"))
            tampilkan_grafik(fig)

    # ---------- penjelasan singkat (otomatis dari data) ----------
    poin = [f"Total nilai transaksi digital <b>{esc(format_otomatis(total_nilai))}</b> melalui "
            f"<b>{len(p)}</b> platform."]
    ter = p.sort_values("nilai", ascending=False).iloc[0]
    poin.append(f"Terbesar: <b>{esc(ter['nama'])}</b> sebesar <b>{esc(format_otomatis(ter['nilai']))}</b> "
                f"({persen_id(ter['porsi'])} dari total).")
    for _, r in p.iterrows():
        a = r["angka"]
        if r["kunci"] == "digipay" and len(a) >= 2:
            poin.append(f"<b>Digipay</b> digunakan <b>{angka_id(a[0])}</b> satker dengan <b>{angka_id(a[1])}</b> vendor"
                        + (f" dan <b>{angka_id(r['jumlah'])}</b> transaksi." if r["jumlah"] else "."))
        elif r["kunci"] != "digipay" and len(a) >= 2 and a[1] > 0:
            poin.append(f"<b>{esc(r['nama'].split(' (')[-1].rstrip(')'))}</b> digunakan <b>{a[0]}</b> dari {a[1]} satker "
                        f"({persen_id(a[0] / a[1] * 100)}).")
    if ada_pb and pd.notna(total_nilai_p) and total_nilai_p > 0:
        d_tot = total_nilai - total_nilai_p
        arah = "naik" if d_tot > 0 else ("turun" if d_tot < 0 else "tetap")
        poin.append(f"Dibanding <b>{esc(lab_pb)}</b>, total nilai transaksi <b>{arah}"
                    + ("" if d_tot == 0 else f" {esc(format_otomatis(abs(d_tot)))} ({persen_id(abs(d_tot) / total_nilai_p * 100)})")
                    + f"</b> (dari {esc(format_otomatis(total_nilai_p))} menjadi {esc(format_otomatis(total_nilai))}).")
        _pp = p[p["nilai_p"].notna() & (p["nilai_p"] > 0)].copy()
        if not _pp.empty:
            _pp["d"] = (_pp["nilai"] - _pp["nilai_p"]) / _pp["nilai_p"] * 100
            _t = _pp.loc[_pp["d"].abs().idxmax()]
            if abs(_t["d"]) >= 0.05:
                poin.append(f"Perubahan terbesar ada pada <b>{esc(_t['nama'].split(' (')[0])}</b>: "
                            f"{'naik' if _t['d'] > 0 else 'turun'} {persen_id(abs(_t['d']))} dibanding {esc(lab_pb)}.")
    naik = p[p["yoy"] > 0]["nama"].tolist()
    turun = p[p["yoy"] < 0]["nama"].tolist()
    if naik:
        poin.append("Nilai transaksi tumbuh dibanding tahun lalu pada: " + ", ".join(f"<b>{esc(n.split(' (')[0])}</b>" for n in naik) + ".")
    if turun:
        poin.append("Nilai transaksi turun dibanding tahun lalu pada: " + ", ".join(f"<b>{esc(n.split(' (')[0])}</b>" for n in turun) + ".")
    with kanan:
        st.markdown('<div class="cerita"><h4>Penjelasan singkat</h4><ul>'
                    + "".join(f"<li>{x}</li>" for x in poin) + '</ul></div>', unsafe_allow_html=True)

# =====================================================
# 9. TABEL RINCIAN
# =====================================================
st.markdown('<div class="sj">Tabel rincian per platform</div>', unsafe_allow_html=True)

baris = ""
for _, r in p.sort_values("nilai", ascending=False).iterrows():
    a = r["angka"]
    if r["kunci"] == "digipay":
        pengguna = f"{angka_id(a[0])} satker · {angka_id(a[1])} vendor" if len(a) >= 2 else "-"
    else:
        pengguna = f"{a[0]} dari {a[1]} satker" if len(a) >= 2 else "-"
    baris += (f'<tr><td class="nm">{esc(r["nama"])}</td><td>{pengguna}</td>'
              f'<td class="n">{angka_id(r["jumlah"]) if r["jumlah"] else "-"}</td>'
              f'<td class="n">{esc(format_otomatis(r["nilai"]))}</td>'
              + (f'<td class="n cmp">{esc(format_otomatis(r["nilai_p"])) if pd.notna(r["nilai_p"]) else "-"}</td>'
                 f'<td class="n">{selisih_pct(r["nilai"], r["nilai_p"]) or "-"}</td>' if ada_pb else '')
              + f'<td class="n">{yoy_html(r["yoy"])}</td></tr>')
baris += (f'<tr class="tot"><td class="nm">Total</td><td></td>'
          f'<td class="n">{angka_id(p["jumlah"].sum()) if p["jumlah"].sum() else "-"}</td>'
          f'<td class="n">{esc(format_otomatis(total_nilai))}</td>'
          + (f'<td class="n cmp">{esc(format_otomatis(total_nilai_p))}</td>'
             f'<td class="n">{selisih_pct(total_nilai, total_nilai_p) or "-"}</td>' if ada_pb else '')
          + '<td></td></tr>')
st.markdown(
    '<div class="rt-wrap"><table class="rt"><thead><tr><th>Platform</th><th>Pengguna</th>'
    '<th class="n">Jumlah transaksi</th><th class="n">Nilai transaksi</th>'
    + (f'<th class="n cmp">Nilai {esc(lab_pb)}</th><th class="n">Perubahan</th>' if ada_pb else '')
    + '<th class="n">Pertumbuhan YoY</th></tr></thead>'
    f'<tbody>{baris}</tbody></table></div>', unsafe_allow_html=True)

# =====================================================
# 10. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

st.markdown(f"""
<div class="foot-p"><b>Catatan</b><br>
• <b>Sumber:</b> Live Dashboard BSI<br>
• Data yang disajikan adalah per tanggal {esc(tgl_data)}<br>
• Full Digital: pembayaran melalui KKP/CMS/DigiPay (100% elektronik)<br>
• Proses Manual: transaksi yang masih melibatkan verifikasi fisik/dokumen kertas
</div>
""", unsafe_allow_html=True)
