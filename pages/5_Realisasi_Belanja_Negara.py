import base64
import html
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path
from plotly.subplots import make_subplots

from utils import tampilkan_header, get_data, parse_value, format_otomatis

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    layout="wide",
    page_title="Realisasi Belanja Negara | KPPN Lhokseumawe",
    page_icon=None,
    initial_sidebar_state="auto",
)

SHEET_BELANJA_NEGARA = "REALISASI BELANJA NEGARA"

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

.kg{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;}
.kk{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.kk-t{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.kk-v{font-size:24px;font-weight:700;letter-spacing:-.4px;color:var(--teks);margin:6px 0 4px;white-space:nowrap;font-variant-numeric:tabular-nums;}
.kk-s{font-size:12px;color:var(--teks2);}
.kk-bar{height:5px;background:#E6ECF2;border-radius:3px;overflow:hidden;margin:8px 0 2px;}
.kk-bar>div{height:100%;background:var(--a);border-radius:3px;}
@media(max-width:900px){.kg{grid-template-columns:1fr 1fr;}}

.st-key-grafik{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px 8px;}
.pt{font-size:14px;font-weight:700;color:var(--teks);}
.pst{font-size:12px;color:var(--teks2);margin-bottom:2px;}
.legenda{font-size:12px;color:var(--teks2);margin:2px 0 4px;}
.legenda i{display:inline-block;width:11px;height:11px;border-radius:3px;margin:0 5px 0 14px;vertical-align:-1px;}
.legenda i:first-child{margin-left:0;}

.rt-wrap{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);overflow-x:auto;}
table.rt{width:100%;border-collapse:collapse;font-size:13px;}
table.rt th{text-align:left;font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);padding:12px 16px;border-bottom:1px solid var(--garis);background:#F7F9FB;white-space:nowrap;}
table.rt th.n,table.rt td.n{text-align:right;}
table.rt td{padding:13px 16px;border-bottom:1px solid #EDF1F5;color:#334155;vertical-align:top;}
table.rt tr:last-child td{border-bottom:0;}
table.rt td.nm{font-weight:600;color:var(--teks);min-width:150px;}
table.rt td.ds{min-width:280px;line-height:1.5;color:var(--teks2);font-size:12.5px;}
table.rt td.n{white-space:nowrap;font-variant-numeric:tabular-nums;color:var(--teks);}
table.rt tr.tot td{background:#F7F9FB;font-weight:700;}
.cp{display:flex;align-items:center;gap:8px;justify-content:flex-end;}
.cp-t{display:inline-block;width:70px;height:6px;background:#E6ECF2;border-radius:3px;overflow:hidden;}
.cp-t>div{height:100%;background:#0F766E;border-radius:3px;}

.notis{background:#F7F9FB;border:1px solid var(--garis);color:var(--teks2);border-radius:8px;padding:10px 14px;font-size:12.5px;}
.foot-p{background:#fff;border:1px solid var(--garis);border-radius:8px;padding:12px 16px;color:var(--teks2);font-size:12px;line-height:1.6;}
.foot-p b{color:var(--teks);}
button[kind="secondary"],button[kind="primary"]{border-radius:8px !important;font-weight:600 !important;font-size:13px !important;border:1px solid var(--garis) !important;}

/* Timpa CSS header logo di utils yang membuat kolom rata bawah */
.st-key-grafik [data-testid="stHorizontalBlock"]{align-items:stretch !important;}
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
:root{--garis:#DDE5EC;--teks:#0F2A43;--teks2:#5B6F82;--navy:#0B3A5C;--bayang:0 1px 2px rgba(15,42,67,.05),0 6px 16px rgba(15,42,67,.04);}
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
.st-key-grafik,.rt-wrap,.notis,.foot-p{border-radius:14px !important;}
.st-key-grafik,.rt-wrap{box-shadow:var(--bayang) !important;}
.kk{border:1px solid var(--garis) !important;border-radius:14px !important;padding:18px 20px !important;box-shadow:var(--bayang) !important;}
.kk-t{display:flex;justify-content:space-between;align-items:center;color:#5B6F82 !important;letter-spacing:.9px !important;}
.kk-t::after{content:"";width:9px;height:9px;border-radius:50%;background:var(--a);flex:none;}
.stApp .kk-v{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:26px !important;font-weight:700 !important;color:#082F50 !important;letter-spacing:-.5px !important;margin:10px 0 8px !important;}
.kk-bar{height:6px !important;border-radius:999px !important;} .kk-bar>div{border-radius:999px !important;}
.kk-s{color:#5B6F82 !important;font-size:12.5px !important;}
.sj{text-transform:none !important;letter-spacing:-.2px !important;font-size:17px !important;font-weight:700 !important;color:#0F2A43 !important;border-bottom:0 !important;margin:18px 0 6px !important;padding-bottom:0 !important;}
.pt{font-size:15px !important;font-weight:700 !important;color:#0F2A43 !important;}
table.rt th{background:#F8FAFC !important;}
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
/* kartu angka dan kartu kategori */
.stApp .kk,.stApp .kt{position:relative;overflow:hidden;transition:transform .18s ease,box-shadow .18s ease;}
.stApp .kk:hover,.stApp .kt:hover,.stApp .dn-card:hover{transform:translateY(-2px);}
.stApp .kk:hover,.stApp .kt:hover{box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .dn-card{transition:transform .18s ease;}
.stApp .kk::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--a) 0%,var(--a) 38%,rgba(255,255,255,0) 100%);}
.stApp .kt::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--c) 0%,var(--c) 38%,rgba(255,255,255,0) 100%);}
.stApp .kk-v{background:linear-gradient(180deg,#082F50 25%,#1687C9 150%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .kk-bar,.stApp .kt-bar,.stApp .cp-t{box-shadow:inset 0 1px 2px rgba(15,42,67,.08);}
.stApp .kk-bar>div{background:linear-gradient(90deg,var(--a) 0%,color-mix(in srgb,var(--a) 62%,#ffffff) 100%) !important;}
.stApp .kt-bar>div{background:linear-gradient(90deg,var(--c) 0%,color-mix(in srgb,var(--c) 62%,#ffffff) 100%) !important;}
.stApp .cp-t>div{background:linear-gradient(90deg,#0F766E 0%,#2BB3A6 100%) !important;}
/* panel: kaca putih bergradien + kedalaman */
.stApp .kk,.stApp .kt,.stApp .dn-card,.stApp .cerita,.stApp .rt-wrap,.stApp .foot-p,.stApp .notis,
.stApp .st-key-filterbar,.stApp .st-key-grafik{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
.stApp table.rt th{background:linear-gradient(180deg,#F8FAFC 0%,#EFF4F9 100%) !important;}
.stApp table.rt tr.tot td{background:linear-gradient(180deg,#F4F8FC 0%,#E8F0F8 100%) !important;}
.stApp table.rt tbody tr{transition:background .15s;}
.stApp table.rt tbody tr:hover td{background:#F2F8FD;}
.stApp .dn-badge{background:linear-gradient(180deg,#F1F8FE 0%,#E3F0FB 100%) !important;}
/* tombol dan input */
.stApp button[kind="secondary"],.stApp div[data-testid="stPopover"] button{
  background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover{background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp button[kind="primary"]{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 8px 18px -10px rgba(22,135,201,.8);}
.stApp .st-key-filterbar [data-baseweb="select"]>div{background:linear-gradient(180deg,#FFFFFF 0%,#F2F7FC 100%) !important;}
.stApp [data-baseweb="select"]>div:focus-within,.stApp input:focus{box-shadow:0 0 0 3px rgba(22,135,201,.18) !important;border-color:#1687C9 !important;}
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
/* animasi masuk (grafik dan tabel hanya memudar) */
@keyframes naikMasuk{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes munculHalus{from{opacity:0;}to{opacity:1;}}
@keyframes isiBar{from{transform:scaleX(0);}to{transform:scaleX(1);}}
.ph{animation:naikMasuk .5s ease backwards;}
.st-key-filterbar{animation:naikMasuk .5s ease .06s backwards;}
.stApp .kk{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
.kg .kk:nth-child(1){animation-delay:.10s;} .kg .kk:nth-child(2){animation-delay:.18s;} .kg .kk:nth-child(3){animation-delay:.26s;} .kg .kk:nth-child(4){animation-delay:.34s;}
.stApp .kt{animation:naikMasuk .55s cubic-bezier(.22,.8,.3,1) backwards;}
.kt-grid .kt:nth-child(1){animation-delay:.08s;} .kt-grid .kt:nth-child(2){animation-delay:.14s;} .kt-grid .kt:nth-child(3){animation-delay:.20s;}
.kt-grid .kt:nth-child(4){animation-delay:.26s;} .kt-grid .kt:nth-child(5){animation-delay:.32s;} .kt-grid .kt:nth-child(n+6){animation-delay:.38s;}
.kk-bar>div,.kt-bar>div,.cp-t>div{transform-origin:left center;animation:isiBar 1.1s cubic-bezier(.22,.8,.3,1) .4s backwards;}
.cerita,.dn-card{animation:naikMasuk .6s ease .1s backwards;}
.st-key-grafik,.rt-wrap{animation:munculHalus .7s ease .1s backwards;}
.foot-p{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .ph,.st-key-filterbar,.stApp .kk,.stApp .kt,.kk-bar>div,.kt-bar>div,.cp-t>div,.cerita,.dn-card,.st-key-grafik,.rt-wrap,.foot-p{animation:none !important;}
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
    HALAMAN_INI = "Realisasi Belanja Negara"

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
# (kata kunci, penjelasan)  -> urutan penting: yang lebih spesifik lebih dulu
PENJELASAN = [
    ("non k/l", "Belanja pemerintah pusat yang tidak melalui kementerian/lembaga, misalnya pembayaran bunga utang, subsidi, dan belanja lain-lain."),
    ("pemerintah pusat", "Belanja yang dikelola pemerintah pusat, yaitu belanja K/L dan belanja non-K/L."),
    ("k/l", "Belanja Kementerian/Lembaga: belanja pegawai, barang, modal, dan bantuan sosial yang dikelola satuan kerja kementerian/lembaga."),
    ("transfer", "Transfer ke Daerah: dana yang disalurkan ke pemerintah daerah, antara lain DAU, DAK, Dana Bagi Hasil, Dana Desa, dan Dana Insentif Daerah."),
    ("dana desa", "Dana yang bersumber dari APBN untuk desa, ditransfer lewat APBD kabupaten/kota."),
    ("pegawai", "Belanja Pegawai: gaji, tunjangan, dan honor pegawai."),
    ("barang", "Belanja Barang: operasional kantor, jasa, pemeliharaan, dan perjalanan dinas."),
    ("modal", "Belanja Modal: pembelian atau pembangunan aset tetap seperti gedung, jalan, dan peralatan."),
    ("sosial", "Belanja Bantuan Sosial: bantuan kepada masyarakat untuk melindungi dari risiko sosial."),
    ("belanja negara", "Total belanja negara yang dikelola, yaitu gabungan seluruh kategori di bawahnya."),
]


def penjelasan(nama):
    n = str(nama).lower()
    for kunci, teks in PENJELASAN:
        if kunci in n:
            return teks
    return "Kategori belanja sesuai klasifikasi pada sumber data."


def esc(t):
    return html.escape(str(t))


def persen_id(v):
    if pd.isna(v):
        return "-"
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + "%"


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


def bungkus(t, maks=14):
    kata, baris, cur = str(t).split(), [], ""
    for k in kata:
        if cur and len(cur) + len(k) + 1 > maks:
            baris.append(cur)
            cur = k
        else:
            cur = f"{cur} {k}".strip()
    if cur:
        baris.append(cur)
    return "<br>".join(baris)


# =====================================================
# 4b. FUNGSI BANTU PERIODE, PERUBAHAN, DONAT
# =====================================================
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]
WARNA_DONAT = ["#0B3A5C", "#F59E0B", "#2F8FD8", "#0F766E", "#5B4BB5", "#9AA9BA"]   # donat Porsi Pagu: navy, emas, ...
WARNA_DONAT_REAL = ["#0F766E", "#38BDF8", "#5B4BB5", "#B45309", "#2F8FD8", "#9AA9BA"]   # donat Porsi Realisasi: tosca, biru muda, ...

st.markdown("""
<style>
.st-key-filterbar{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:14px 18px 10px !important;}
.st-key-filterbar [data-testid="stVerticalBlock"]{gap:6px;}
.fb-t{font-size:11px;font-weight:700;letter-spacing:.8px;text-transform:uppercase;color:var(--teks2);}
.fb-s{font-size:12.5px;color:var(--teks2);margin:2px 0 10px;}
.st-key-filterbar [data-baseweb="select"]>div{min-height:40px;border-radius:10px;background:#F6F9FC;border:1px solid #E1E8EF;font-size:14px;font-weight:600;color:#0F2A43;}
.dl{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap;}
.dl.up{background:#E6F5EE;color:#0F5C42;} .dl.dn{background:#FDECEC;color:#8F2323;} .dl.nol{background:#EEF2F6;color:#5B6F82;}
.kk-d{margin-top:6px;font-size:12px;color:var(--teks2);display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
.kk{min-height:140px;}
.cerita{background:#fff;border:1px solid var(--garis);border-left:4px solid #1687C9;border-radius:14px;box-shadow:var(--bayang);padding:14px 20px;margin-top:16px;}
.cerita h4{margin:0 0 6px;font-size:11px;letter-spacing:.9px;text-transform:uppercase;color:var(--teks2);font-weight:700;}
.cerita ul{margin:0;padding-left:20px;font-size:13.5px;color:#334155;line-height:1.7;}
/* kartu per kategori */
.kt-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;}
.kt{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:16px 18px;}
.kt-n{font-size:14px;font-weight:800;letter-spacing:.2px;text-transform:uppercase;color:#0F2A43;margin-bottom:10px;}
.kt-r{display:flex;justify-content:space-between;font-size:13px;color:var(--teks2);margin:4px 0;}
.kt-r b{color:#0F2A43;font-family:'JetBrains Mono',ui-monospace,Consolas,monospace;font-size:12.5px;font-weight:700;}
.kt-s{display:flex;justify-content:space-between;align-items:baseline;margin-top:12px;font-size:13px;color:var(--teks2);}
.kt-s b{font-size:18px;font-weight:800;color:var(--c);}
.kt-bar{height:7px;background:#E6ECF2;border-radius:999px;overflow:hidden;margin:6px 0 8px;}
.kt-bar>div{height:100%;background:var(--c);border-radius:999px;}
.kt-p{font-size:12px;color:var(--teks2);display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;}
/* donat */
.dn-wrap{display:grid;grid-template-columns:1fr 1fr;gap:16px;}
@media(max-width:900px){.dn-wrap{grid-template-columns:1fr;}}
.dn-card{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:18px 20px 16px;}
.dn-h{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;border-bottom:1px solid var(--garis);padding-bottom:10px;margin-bottom:6px;}
.dn-h b{font-size:15px;color:#0F2A43;display:block;} .dn-h span.s{font-size:12.5px;color:var(--teks2);}
.dn-badge{font-size:11.5px;font-weight:700;color:#1C5FA8;background:#EAF3FC;border:1px solid #CFE2F5;border-radius:999px;padding:3px 10px;white-space:nowrap;}
.dn-svg{display:block;margin:6px auto 4px;max-width:260px;width:100%;height:auto;}
.dn-leg{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:8px;}
.dn-leg span{font-size:12px;font-weight:600;color:#33485C;background:#F6F9FC;border:1px solid #E1E8EF;border-radius:999px;padding:4px 11px;display:inline-flex;align-items:center;gap:6px;}
.dn-leg i{width:8px;height:8px;border-radius:50%;display:inline-block;}
table.rt td.cmp,table.rt th.cmp{color:#5B6F82;background:#FAFBFD;}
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


def label_periode(kunci):
    th, bl = kunci // 100, kunci % 100
    if bl and th:
        return f"{BULAN[bl - 1]} {th}"
    return str(th) if th else "Data terbaru"


def kolom_persis(df, nama):
    for c in df.columns:
        if str(c).strip().lower() == nama:
            return c
    return None


def desimal_id(v, desimal=2):
    return f"{abs(v):,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def rp_penuh(v):
    """Rupiah penuh tanpa pembulatan, mis. Rp 5.273.095.197.417."""
    if not isinstance(v, (int, float, np.integer, np.floating)) or pd.isna(v):
        return "Rp 0"
    n = int(round(float(v)))
    return ("−" if n < 0 else "") + "Rp " + f"{abs(n):,}".replace(",", ".")


def chip_rp(now, prev):
    """Selisih rupiah antara dua nilai; hijau bila naik."""
    if prev is None or pd.isna(now) or pd.isna(prev):
        return ""
    d = now - prev
    if abs(d) < 1:
        return '<span class="dl nol">▬ tetap</span>'
    return f'<span class="dl {"up" if d > 0 else "dn"}">{"▲ +" if d > 0 else "▼ −"}{esc(rp_penuh(abs(d)))}</span>'


def chip_pp(now, prev):
    """Selisih capaian dalam poin persentase."""
    if prev is None or pd.isna(now) or pd.isna(prev):
        return ""
    d = now - prev
    if abs(d) < 0.005:
        return '<span class="dl nol">▬ tetap</span>'
    return f'<span class="dl {"up" if d > 0 else "dn"}">{"▲ +" if d > 0 else "▼ −"}{desimal_id(d)} poin</span>'


def donat(bagian, tengah_besar, tengah_kecil, maks=6, palet=None):
    palet = palet or WARNA_DONAT
    bagian = [(n, float(v)) for n, v in bagian if pd.notna(v) and v > 0]
    if not bagian:
        return '<div class="sh" style="padding:24px 0;text-align:center">Belum ada data.</div>'
    bagian.sort(key=lambda x: -x[1])
    if len(bagian) > maks:
        sisa = sum(v for _, v in bagian[maks - 1:])
        bagian = bagian[:maks - 1] + [(f"Lainnya ({len(bagian) - maks + 1} kategori)", sisa)]
    total = sum(v for _, v in bagian)
    r, tebal, keliling = 80, 34, 2 * 3.14159265 * 80
    busur, awal = "", 0.0
    for i, (n, v) in enumerate(bagian):
        panjang = v / total * keliling
        busur += (f'<circle cx="110" cy="110" r="{r}" fill="none" stroke="{palet[i % len(palet)]}" '
                  f'stroke-width="{tebal}" stroke-dasharray="{max(panjang - 1.5, 0):.2f} {keliling:.2f}" '
                  f'stroke-dashoffset="{-awal:.2f}" transform="rotate(-90 110 110)"><title>{esc(n)}: {persen_id(v / total * 100)}</title></circle>')
        awal += panjang
    svg = (f'<svg class="dn-svg" viewBox="0 0 220 220">{busur}'
           f'<text x="110" y="108" text-anchor="middle" font-size="20" font-weight="800" fill="#0F2A43">{esc(tengah_besar)}</text>'
           f'<text x="110" y="128" text-anchor="middle" font-size="11" fill="#5B6F82">{esc(tengah_kecil)}</text></svg>')
    leg = "".join(f'<span><i style="background:{palet[i % len(palet)]}"></i>{esc(n)}: {persen_id(v / total * 100)}</span>'
                  for i, (n, v) in enumerate(bagian))
    return svg + f'<div class="dn-leg">{leg}</div>'


def siapkan(sub):
    """Hitung sisa dan capaian; baris total 'Belanja Negara' pertama, lalu Belanja K/L dan Transfer ke Daerah."""
    sub = sub.copy()
    sub["sisa"] = sub["pagu"] - sub["real"]
    sub["capaian"] = np.where(sub["pagu"] > 0, sub["real"] / sub["pagu"] * 100, np.nan)
    tot = sub["nama"].str.lower() == "belanja negara"
    # urutan baku: Belanja Negara, Belanja K/L, Transfer ke Daerah; kategori lain menurut pagu terbesar
    urut = ["belanja k/l", "transfer ke daerah"]
    sisa_ = sub[~tot].copy()
    sisa_["_u"] = sisa_["nama"].str.strip().str.lower().map(lambda x: urut.index(x) if x in urut else len(urut))
    sisa_ = sisa_.sort_values(["_u", "pagu"], ascending=[True, False]).drop(columns="_u")
    return pd.concat([sub[tot], sisa_]).reset_index(drop=True)


def ringkas_total(sub):
    tot = sub[sub["nama"].str.lower() == "belanja negara"]
    if not tot.empty:
        t = tot.iloc[0]
        return float(t["pagu"]), float(t["real"]), t["blokir"]
    return float(sub["pagu"].sum()), float(sub["real"].sum()), sub["blokir"].sum(min_count=1)


# =====================================================
# 5. HEADER
# =====================================================
tampilkan_header()

# =====================================================
# 6. DATA
# =====================================================
_muat = st.empty()
_muat.markdown(
    '<div class="muat-lapis"><div class="muat-kartu"><div class="muat-merek">SIPANDA</div>'
    '<div class="muat-titik"><i></i><i></i><i></i></div><div class="muat-bar"></div>'
    '<div class="muat-teks">Memuat data belanja negara...</div></div></div>',
    unsafe_allow_html=True
)
df = get_data(SHEET_BELANJA_NEGARA)
df = df if df is not None else pd.DataFrame()

kol = ({"nama": cari_kolom(df, ["Kategori", "Jenis Belanja"]),
        "pagu": cari_kolom(df, ["Pagu (Rp)", "Pagu"]),
        "real": cari_kolom(df, ["Realisasi (Rp)", "Realisasi"]),
        "blokir": cari_kolom(df, ["Pagu Blokir", "Blokir"])} if not df.empty else {})

_muat.empty()   # data sudah terbaca: animasi memuat dihilangkan

if not (kol and kol["nama"] and kol["pagu"] and kol["real"]):
    st.markdown(
        f'<div class="notis">Data belum dapat dibaca dari sheet <b>{esc(SHEET_BELANJA_NEGARA)}</b>. '
        'Pastikan kolom <b>Kategori</b>, <b>Pagu (Rp)</b>, dan <b>Realisasi (Rp)</b> tersedia '
        'dan file dapat diakses publik.</div>', unsafe_allow_html=True)
    st.stop()

semua = pd.DataFrame({
    "nama": df[kol["nama"]].astype(str).str.strip(),
    "pagu": df[kol["pagu"]].apply(parse_value),
    "real": df[kol["real"]].apply(parse_value),
})
semua["blokir"] = df[kol["blokir"]].apply(parse_value) if kol["blokir"] else np.nan
_kt, _kb = kolom_persis(df, "tahun"), kolom_persis(df, "bulan")
_th = pd.to_numeric(df[_kt], errors="coerce").fillna(0).astype(int) if _kt else 0
_bl = df[_kb].map(nomor_bulan).astype(int) if _kb else 0
semua["kunci"] = _th * 100 + _bl
semua = semua[semua["nama"] != ""].copy()

semua_kunci = sorted(set(semua["kunci"]), reverse=True) or [0]

with st.container(key="filterbar"):
    st.markdown('<div class="fb-t">Periode data</div>'
                '<div class="fb-s">Pilih periode yang ditampilkan, lalu bandingkan dengan periode lain.</div>',
                unsafe_allow_html=True)
    f1, f2, f3 = st.columns([1.2, 1.2, 1.6], gap="medium")
    with f1:
        kunci_ini = st.selectbox("Periode ditampilkan", semua_kunci, index=0, key="bn_periode",
                                 format_func=label_periode, label_visibility="collapsed")
    lain = [k for k in semua_kunci if k != kunci_ini]
    with f2:
        pilihan_pb = [None] + lain
        lebih_lama = [k for k in lain if k < kunci_ini]
        idx_pb = pilihan_pb.index(lebih_lama[0]) if lebih_lama else 0
        kunci_pb = st.selectbox("Bandingkan dengan", pilihan_pb, index=idx_pb, key=f"bn_banding_{kunci_ini}",
                                format_func=lambda k: "Tanpa pembanding" if k is None else label_periode(k),
                                label_visibility="collapsed", disabled=not lain)
    with f3:
        st.markdown(
            f'<div class="fb-s" style="margin:6px 0 0">Menampilkan <b>{label_periode(kunci_ini)}</b>'
            + (f' dibandingkan dengan <b>{label_periode(kunci_pb)}</b>.' if kunci_pb is not None else '.')
            + ('' if lain else ' Belum ada periode lain untuk dibandingkan. Unggah data periode lain lewat halaman admin.')
            + '</div>', unsafe_allow_html=True)

lab_ini = label_periode(kunci_ini)
lab_pb = label_periode(kunci_pb) if kunci_pb is not None else ""

d = siapkan(semua[semua["kunci"] == kunci_ini].drop_duplicates("nama", keep="last"))
dp = siapkan(semua[semua["kunci"] == kunci_pb].drop_duplicates("nama", keep="last")) if kunci_pb is not None else None
ada_pb = dp is not None and not dp.empty
adalah_total = d["nama"].str.lower() == "belanja negara"

t_pagu, t_real, t_blokir = ringkas_total(d)
t_sisa = t_pagu - t_real
t_cap = t_real / t_pagu * 100 if t_pagu > 0 else 0.0
if ada_pb:
    p_pagu, p_real, _ = ringkas_total(dp)
    p_sisa = p_pagu - p_real
    p_cap = p_real / p_pagu * 100 if p_pagu > 0 else np.nan
else:
    p_pagu = p_real = p_sisa = p_cap = None
pb = dp.set_index("nama") if ada_pb else None

st.markdown(f"""
<div class="ph">
  <div>
    <div class="ph-k">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="ph-t">Realisasi Belanja Negara</div>
    <div class="ph-s">Pagu, realisasi, dan sisa belanja negara lingkup KPPN Lhokseumawe</div>
  </div>
  <div class="ph-chip">{esc(lab_ini)}</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 7. EMPAT KOTAK ATAS
# =====================================================
if pd.notna(t_blokir) and t_blokir > 0:
    ket_pagu = f"Pagu blokir {esc(rp_penuh(t_blokir))}"
else:
    ket_pagu = f"{len(d) - (1 if adalah_total.any() else 0)} kategori belanja"


def kd(chip):
    return f'<div class="kk-d">{chip} <span>vs {esc(lab_pb)}</span></div>' if chip else ""


st.markdown(f"""
<div class="kg">
  <div class="kk" style="--a:#5B4BB5">
    <div class="kk-t">Pagu</div>
    <div class="kk-v" style="font-size:16px !important;letter-spacing:-.3px !important">{esc(rp_penuh(t_pagu))}</div>
    <div class="kk-s">{ket_pagu}</div>{kd(chip_rp(t_pagu, p_pagu)) if ada_pb else ""}
  </div>
  <div class="kk" style="--a:#0F766E">
    <div class="kk-t">Realisasi</div>
    <div class="kk-v" style="font-size:16px !important;letter-spacing:-.3px !important">{esc(rp_penuh(t_real))}</div>
    <div class="kk-s">{persen_id(t_cap)} dari pagu</div>{kd(chip_rp(t_real, p_real)) if ada_pb else ""}
  </div>
  <div class="kk" style="--a:#B45309">
    <div class="kk-t">Sisa pagu</div>
    <div class="kk-v" style="font-size:16px !important;letter-spacing:-.3px !important">{esc(rp_penuh(t_sisa))}</div>
    <div class="kk-s">{persen_id(100 - t_cap) if t_pagu > 0 else "-"} dari pagu</div>{kd(chip_rp(t_sisa, p_sisa).replace("up", "TMP").replace("dn", "up").replace("TMP", "dn")) if ada_pb else ""}
  </div>
  <div class="kk" style="--a:#0B5394">
    <div class="kk-t">Tingkat realisasi</div>
    <div class="kk-v">{persen_id(t_cap)}</div>
    <div class="kk-bar"><div style="width:{min(max(t_cap, 0), 100):.2f}%"></div></div>
    <div class="kk-s">realisasi terhadap pagu</div>{kd(chip_pp(t_cap, p_cap)) if ada_pb else ""}
  </div>
</div>
""", unsafe_allow_html=True)

if ada_pb:
    poin = [f"Realisasi belanja negara <b>{'naik' if t_real >= p_real else 'turun'} {esc(rp_penuh(abs(t_real - p_real)))}</b> "
            f"dibanding {esc(lab_pb)}, dari {esc(rp_penuh(p_real))} menjadi {esc(rp_penuh(t_real))}.",
            f"Tingkat realisasi terhadap pagu menjadi <b>{persen_id(t_cap)}</b> (sebelumnya {persen_id(p_cap)})."]
    m = d[~adalah_total].merge(dp[["nama", "capaian"]], on="nama", suffixes=("", "_p"))
    m = m.dropna(subset=["capaian", "capaian_p"])
    if not m.empty:
        m["dc"] = m["capaian"] - m["capaian_p"]
        a, b = m.loc[m["dc"].idxmax()], m.loc[m["dc"].idxmin()]
        if a["dc"] > 0:
            poin.append(f"Kenaikan capaian terbesar: <b>{esc(a['nama'])}</b> (+{desimal_id(a['dc'])} poin).")
        if b["dc"] < 0 and b["nama"] != a["nama"]:
            poin.append(f"Penurunan capaian terbesar: <b>{esc(b['nama'])}</b> (−{desimal_id(b['dc'])} poin).")
    st.markdown('<div class="cerita"><h4>Ringkasan perubahan</h4><ul>' + "".join(f"<li>{p}</li>" for p in poin) + '</ul></div>',
                unsafe_allow_html=True)

# =====================================================
# 8. KARTU PER KATEGORI
# =====================================================
st.markdown('<div class="sj">Rincian pagu dan realisasi per kategori</div>', unsafe_allow_html=True)
WARNA_KARTU = ["#1E5FAE", "#0F766E", "#5B4BB5", "#B45309", "#2F8FD8", "#9A3412"]
kartu = ""
for i, (_, r) in enumerate(d[~adalah_total].iterrows()):
    w = WARNA_KARTU[i % len(WARNA_KARTU)]
    lebar = 0 if pd.isna(r["capaian"]) else min(max(r["capaian"], 0), 100)
    kecil = ""
    if ada_pb:
        if r["nama"] in pb.index:
            rp_ = pb.loc[r["nama"]]
            kecil = (f'<div class="kt-p"><span>{esc(lab_pb)}: {persen_id(rp_["capaian"])}</span>'
                     f'{chip_pp(r["capaian"], rp_["capaian"])}</div>')
        else:
            kecil = f'<div class="kt-p"><span>{esc(lab_pb)}: belum ada data</span></div>'
    kartu += (f'<div class="kt" style="--c:{w}"><div class="kt-n">{esc(r["nama"])}</div>'
              f'<div class="kt-r"><span>Pagu</span><b>{esc(rp_penuh(r["pagu"]))}</b></div>'
              f'<div class="kt-r"><span>Realisasi</span><b>{esc(rp_penuh(r["real"]))}</b></div>'
              f'<div class="kt-r"><span>Sisa</span><b>{esc(rp_penuh(r["sisa"]))}</b></div>'
              f'<div class="kt-s"><span>Capaian</span><b>{persen_id(r["capaian"])}</b></div>'
              f'<div class="kt-bar"><div style="width:{lebar:.1f}%"></div></div>{kecil}</div>')
if kartu:
    st.markdown(f'<div class="kt-grid">{kartu}</div>', unsafe_allow_html=True)

# =====================================================
# 9. DONAT PORSI
# =====================================================
isi = d[~adalah_total]
st.markdown('<div class="sj">Porsi per kategori</div>', unsafe_allow_html=True)
dn1 = ('<div class="dn-card"><div class="dn-h"><div><b>Porsi Pagu (per kategori)</b>'
       f'<span class="s">Total pagu: {esc(rp_penuh(t_pagu))}</span></div>'
       f'<span class="dn-badge">{len(isi)} kategori</span></div>'
       + donat(list(zip(isi["nama"], isi["pagu"])), format_otomatis(t_pagu), "total pagu") + '</div>') if not isi.empty else ""
dn2 = ('<div class="dn-card"><div class="dn-h"><div><b>Porsi Realisasi (per kategori)</b>'
       f'<span class="s">Total realisasi: {esc(rp_penuh(t_real))}</span></div>'
       f'<span class="dn-badge">{len(isi)} kategori</span></div>'
       + donat(list(zip(isi["nama"], isi["real"])), persen_id(t_cap), "dari pagu", palet=WARNA_DONAT_REAL) + '</div>') if not isi.empty else ""
st.markdown(f'<div class="dn-wrap">{dn1}{dn2}</div>', unsafe_allow_html=True)

# =====================================================
# 10. GRAFIK: PAGU, REALISASI, SISA PER KATEGORI
# =====================================================
st.markdown('<div class="sj">Perbandingan pagu, realisasi, dan sisa</div>', unsafe_allow_html=True)

with st.container(key="grafik"):
    st.markdown(
        '<div class="pt">Pagu, realisasi, dan sisa per kategori belanja</div>'
        '<div class="pst">Garis menunjukkan persentase realisasi terhadap pagu.'
        + (f' Titik abu-abu = capaian {esc(lab_pb)}.' if ada_pb else '') + '</div>'
        '<div class="legenda"><i style="background:#38BDF8"></i>Pagu'
        '<i style="background:#0B3A5C"></i>Realisasi<i style="background:#F59E0B"></i>Sisa'
        '<i style="background:#0F766E"></i>Garis: capaian (%)</div>',
        unsafe_allow_html=True)

    if d["pagu"].max() >= 1e12:
        satuan, bagi = "T", 1e12
    else:
        satuan, bagi = "M", 1e9
    desimal = 2 if satuan == "T" else 0
    fmt = lambda v: f"{v:,.{desimal}f}"
    xl = [bungkus(n) for n in d["nama"]]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for nama_seri, kolom, warna in (("Pagu", "pagu", "#38BDF8"), ("Realisasi", "real", "#0B3A5C"),
                                    ("Sisa", "sisa", "#F59E0B")):
        fig.add_trace(go.Bar(
            x=xl, y=d[kolom] / bagi, name=nama_seri, marker_color=warna,
            text=(d[kolom] / bagi).map(fmt), textposition="outside",
            textfont=dict(size=10, color="#0F2A43"), showlegend=False), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=xl, y=d["capaian"], name="Capaian (%)", mode="lines+markers+text",
        line=dict(color="#0F766E", width=3), marker=dict(size=8, color="#0F766E"),
        text=[("" if pd.isna(v) else f"{v:.1f}%") for v in d["capaian"]],
        textposition="top center", textfont=dict(size=11, color="#0F766E"),
        cliponaxis=False, showlegend=False), secondary_y=True)
    if ada_pb:
        cp = [pb.loc[n, "capaian"] if n in pb.index else None for n in d["nama"]]
        fig.add_trace(go.Scatter(
            x=xl, y=cp, name=f"Capaian {lab_pb}", mode="markers",
            marker=dict(size=10, color="#94A3B8", symbol="diamond", line=dict(color="#fff", width=1)),
            hovertemplate="%{y:.2f}%<extra>" + lab_pb + "</extra>", showlegend=False), secondary_y=True)
    maks = float(np.nanmax(d["capaian"])) if d["capaian"].notna().any() else 100
    fig.update_layout(
        barmode="group", height=420, template="plotly_white", bargap=0.28, bargroupgap=0.05,
        margin=dict(l=10, r=10, t=24, b=10), plot_bgcolor="white", showlegend=False,
        uniformtext_minsize=8, uniformtext_mode="hide",
        font=dict(family="Inter, Arial", size=12, color="#334155"))
    fig.update_xaxes(tickfont=dict(size=11), tickangle=0, showline=True, linecolor="#CBD5E1")
    fig.update_yaxes(title_text=f"Rp {satuan}", title_font=dict(size=11), secondary_y=False,
                     gridcolor="#EDF1F5", zeroline=False,
                     range=[0, float((d["pagu"] / bagi).max()) * 1.9])
    fig.update_yaxes(secondary_y=True, showgrid=False, range=[-130, max(100, maks) * 1.12],
                     tickvals=[0, 25, 50, 75, 100], ticksuffix="%", tickfont=dict(color="#0F766E"))
    tampilkan_grafik(fig)

# =====================================================
# 11. TABEL RINCIAN JENIS BELANJA NEGARA
# =====================================================
st.markdown('<div class="sj">Rincian jenis belanja negara</div>', unsafe_allow_html=True)

baris = ""
for _, r in d.iterrows():
    kelas = ' class="tot"' if str(r["nama"]).lower() == "belanja negara" else ""
    lebar = 0 if pd.isna(r["capaian"]) else min(max(r["capaian"], 0), 100)
    baris += (
        f'<tr{kelas}><td class="nm">{esc(r["nama"])}</td>'
        f'<td class="ds">{esc(penjelasan(r["nama"]))}</td>'
        f'<td class="n">{esc(rp_penuh(r["pagu"]))}</td>'
        f'<td class="n">{esc(rp_penuh(r["real"]))}</td>'
        f'<td class="n">{esc(rp_penuh(r["sisa"]))}</td>'
        f'<td class="n"><div class="cp"><span class="cp-t"><div style="width:{lebar:.1f}%"></div></span>'
        f'{persen_id(r["capaian"])}</div></td>')
    if ada_pb:
        if r["nama"] in pb.index:
            cpb = pb.loc[r["nama"], "capaian"]
            baris += f'<td class="n cmp">{persen_id(cpb)}</td><td class="n">{chip_pp(r["capaian"], cpb) or "-"}</td>'
        else:
            baris += '<td class="n cmp">-</td><td class="n">-</td>'
    baris += '</tr>'

kepala_pb = (f'<th class="n cmp">Capaian {esc(lab_pb)}</th><th class="n">Perubahan</th>' if ada_pb else '')
st.markdown(
    '<div class="rt-wrap"><table class="rt"><thead><tr>'
    '<th>Kategori</th><th>Yang termasuk</th><th class="n">Pagu</th><th class="n">Realisasi</th>'
    f'<th class="n">Sisa</th><th class="n">Capaian</th>{kepala_pb}</tr></thead>'
    f'<tbody>{baris}</tbody></table></div>',
    unsafe_allow_html=True)

# =====================================================
# 12. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

st.markdown("""
<div class="foot-p"><b>Catatan</b><br>
• <b>Sumber:</b> SINTESA 30 November 2026<br>
• Data yang disajikan adalah per tanggal 30 November 2026<br>
• <b>Perubahan:</b> selisih periode yang ditampilkan dengan periode pembanding. Hijau berarti membaik, merah berarti memburuk. Untuk sisa pagu, turun dianggap membaik
</div>
""", unsafe_allow_html=True)
