import base64
import html
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path

from utils import tampilkan_header, get_data, parse_value, format_otomatis

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    layout="wide",
    page_title="Realisasi Belanja K/L | KPPN Lhokseumawe",
    page_icon=None,
    initial_sidebar_state="auto",
)

SHEET_BELANJA_KL = "REALISASI BELANJA KL"
REPORT_YEAR = 2026

# =====================================================
# 2. TAMPILAN (seragam dengan Home dan halaman Kinerja Pendapatan)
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

/* Judul halaman */
.ph{background:#fff;border:1px solid var(--garis);border-left:4px solid var(--navy);border-radius:10px;
  padding:16px 20px;box-shadow:var(--bayang);display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;}
.ph-k{font-size:11px;letter-spacing:.7px;font-weight:700;color:var(--teks2);margin-bottom:4px;}
.ph-t{font-size:22px;font-weight:700;color:var(--teks);letter-spacing:-.3px;}
.ph-s{font-size:13px;color:var(--teks2);margin-top:4px;}
.ph-chip{background:#EEF2F6;border:1px solid var(--garis);color:var(--teks);font-size:12.5px;font-weight:600;padding:6px 14px;border-radius:999px;white-space:nowrap;}

/* Judul bagian */
.sj{margin:12px 0 8px;padding-bottom:6px;border-bottom:1px solid var(--garis);font-size:13px;font-weight:700;
  letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);}
.sh{font-size:12.5px;color:var(--teks2);margin:0 0 4px;}
.sj + .sh{margin-top:2px;}

/* Empat kotak ringkasan */
.kg{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;}
.kk{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.kk-t{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.kk-v{font-size:24px;font-weight:700;letter-spacing:-.4px;color:var(--teks);margin:6px 0 4px;white-space:nowrap;font-variant-numeric:tabular-nums;}
.kk-s{font-size:12px;color:var(--teks2);}
.kk-bar{height:5px;background:#E6ECF2;border-radius:3px;overflow:hidden;margin:8px 0 2px;}
.kk-bar>div{height:100%;background:var(--a);border-radius:3px;}
@media(max-width:900px){.kg{grid-template-columns:1fr 1fr;}}

/* Panel */
.pn{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);padding:6px 20px 14px;}
.pn-legenda{display:flex;gap:20px;font-size:12px;color:var(--teks2);padding:12px 0 4px;}
.pn-legenda i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;vertical-align:-1px;}
.br{display:grid;grid-template-columns:240px 1fr 150px;gap:20px;align-items:center;padding:14px 0;border-top:1px solid #EDF1F5;}
.br:first-of-type{border-top:0;}
.br-n{font-weight:600;color:var(--teks);font-size:14px;line-height:1.3;}
.br-n small{display:block;font-weight:400;font-size:11.5px;color:var(--teks2);margin-top:3px;line-height:1.4;}
.br-g{display:flex;flex-direction:column;gap:5px;min-width:0;}
.br-r{position:relative;height:20px;background:#F1F4F7;border-radius:4px;}
.br-r>div{height:100%;border-radius:4px;}
.br-r span{position:absolute;left:8px;top:50%;transform:translateY(-50%);font-size:11.5px;font-weight:600;color:#fff;mix-blend-mode:normal;text-shadow:0 0 2px rgba(0,0,0,.35);}
.br-r.p span{color:var(--teks);text-shadow:none;}
.br-s{text-align:right;font-size:12px;color:var(--teks2);line-height:1.5;}
.br-s b{display:block;font-size:17px;color:var(--teks);font-weight:700;}
.up{color:#13783A;font-weight:600;} .dn{color:#B42318;font-weight:600;} .nl{color:var(--teks2);font-weight:600;}
@media(max-width:900px){.br{grid-template-columns:1fr;gap:8px;} .br-s{text-align:left;}}

/* Penjelasan naik/turun */
.pj-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;}
.pj{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.pj-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;}
.pj-h b{font-size:14px;color:var(--teks);}
.pj-h span{font-size:12px;font-weight:700;}
.pj p{font-size:13px;line-height:1.6;color:#334155;margin:6px 0 0;}
.pj p.fk{color:var(--teks2);font-size:12.5px;}
@media(max-width:900px){.pj-grid{grid-template-columns:1fr;}}

/* Contoh barang dan jasa yang dibelanjakan */
.bl-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;}
.bl{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--navy);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.bl h4{margin:0 0 2px;font-size:14px;color:var(--teks);font-weight:700;}
.bl .bl-d{font-size:12.5px;color:var(--teks2);margin:0 0 8px;line-height:1.5;}
.bl ul{margin:0;padding-left:18px;font-size:13px;color:#334155;line-height:1.75;}
@media(max-width:900px){.bl-grid{grid-template-columns:1fr;}}

/* Tabel realisasi per jenis belanja */
.tb-wrap{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);overflow-x:auto;}
table.tb{width:100%;border-collapse:collapse;font-size:13px;margin:0;}
table.tb th,table.tb td{border-left:0 !important;border-right:0 !important;}
table.tb td.r{white-space:nowrap;}
table.tb th{text-align:left;font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);
  padding:14px 16px;background:#FAFBFC;border-bottom:1px solid var(--garis);white-space:nowrap;}
table.tb th.r,table.tb td.r{text-align:right;}
table.tb td{padding:14px 16px;border-bottom:1px solid #EDF1F5;color:#334155;vertical-align:middle;}
table.tb tbody tr:hover td{background:#F7FAFC;}
table.tb tr.tt td{background:#F4F6F9;font-weight:700;color:var(--teks);border-bottom:0;}
.tb-no{width:44px;color:var(--teks2);}
.tb-nm{font-weight:700;color:var(--teks);line-height:1.35;}
.tb-nm small{display:block;font-weight:400;font-size:11.5px;color:var(--teks2);margin-top:2px;max-width:340px;}
.tb-num{font-family:ui-monospace,"SF Mono",Consolas,monospace;font-size:12.5px;white-space:nowrap;font-variant-numeric:tabular-nums;}
.tb-rl{color:#0F766E;font-weight:600;}
.tb-pc{min-width:130px;text-align:right;}
.tb-pc b{font-size:13px;color:var(--teks);}
.tb-lb{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:5px;font-size:10.5px;font-weight:700;}
.tb-lb.bk{background:#DCF5E6;color:#13783A;} .tb-lb.rd{background:#FDE8E8;color:#B42318;}
.tb-bar{height:5px;background:#E6ECF2;border-radius:3px;overflow:hidden;margin-top:6px;}
.tb-bar>div{height:100%;border-radius:3px;background:#0B5394;}
.tb-bar.bk>div{background:#0F9D58;} .tb-bar.rd>div{background:#D93025;}

/* Popup rincian jenis belanja (tanpa JavaScript: memakai checkbox tersembunyi) */
.mchk{position:absolute;opacity:0;pointer-events:none;width:0;height:0;}
.tb-nm label{cursor:pointer;display:block;}
.tb-nm label::after{content:"";position:absolute;inset:0;}
table.tb tbody tr.klik{position:relative;cursor:pointer;}
table.tb tbody tr.klik:hover td{background:#EEF4FA;}
.tb-nm .tb-cta{display:inline-block;margin-left:8px;font-size:11px;font-weight:600;color:#0B5394;}
.mdl{display:none;position:fixed;inset:0;z-index:999999;align-items:center;justify-content:center;padding:20px;
  background:rgba(8,20,36,.55);font-family:'Inter','Segoe UI',sans-serif;}
.mchk:checked + .mdl{display:flex;}
.mdl-bg{position:absolute;inset:0;cursor:default;}
.mdl-box{position:relative;background:#fff;border-radius:14px;width:min(560px,100%);max-height:88vh;overflow:hidden;
  display:flex;flex-direction:column;box-shadow:0 20px 50px rgba(0,0,0,.35);}
.mdl-hd{background:#0F2A4D;color:#fff;padding:18px 54px 16px 20px;position:relative;}
.mdl-hd .mdl-tg{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 9px;border-radius:6px;margin-bottom:8px;
  background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.25);}
.mdl-hd .mdl-tg.bk{background:#0F9D58;border-color:#0F9D58;}
.mdl-hd .mdl-tg.rd{background:#D93025;border-color:#D93025;}
.mdl-hd h3{margin:0 !important;padding:0 !important;line-height:1.3;font-size:18px;font-weight:800;color:#fff;letter-spacing:-.2px;}
.mdl-hd p{margin:4px 0 0 !important;padding:0 !important;font-size:12.5px;color:rgba(255,255,255,.82);}
.mdl-x{position:absolute;top:14px;right:14px;width:30px;height:30px;border-radius:8px;display:flex;align-items:center;
  justify-content:center;background:rgba(255,255,255,.14);color:#fff;font-size:15px;cursor:pointer;}
.mdl-bd{padding:16px 20px;overflow-y:auto;}
.mdl-g{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px;}
.mdl-c{border:1px solid var(--garis);border-radius:10px;padding:10px 14px;background:#F8FAFC;}
.mdl-c small{display:block;font-size:11px;font-weight:700;letter-spacing:.5px;text-transform:uppercase;color:var(--teks2);}
.mdl-c b{display:block;margin-top:5px;font-size:14px;color:var(--teks);font-family:ui-monospace,Consolas,monospace;}
.mdl-c.hj{background:#ECFAF2;border-color:#BFE8D0;} .mdl-c.hj small,.mdl-c.hj b{color:#0F7B49;}
.mdl-c.kn{background:#FFF8EA;border-color:#F3DDB0;} .mdl-c.kn small,.mdl-c.kn b{color:#B45309;}
.mdl-c.mr{background:#FEF0F0;border-color:#F5C9C9;} .mdl-c.mr small,.mdl-c.mr b{color:#B42318;}
.mdl-p{border:1px solid var(--garis);border-radius:10px;padding:10px 14px;background:#F8FAFC;margin-bottom:14px;}
.mdl-p div{display:flex;justify-content:space-between;font-size:12.5px;color:var(--teks2);margin-bottom:6px;}
.mdl-p div b{color:var(--teks);}
.mdl-p .tb-bar{height:8px;margin:0;}
.mdl-h{font-size:11.5px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);margin:2px 0 8px;}
.mdl-l{list-style:none !important;margin:0 0 4px !important;padding:0 !important;}
.mdl-l li{list-style:none !important;padding:9px 12px;margin:0 0 6px !important;border:1px solid #EDF1F5;border-radius:8px;background:#F8FAFC;font-size:13px;color:#334155;}
.mdl-ket{font-size:12.5px;color:#334155;line-height:1.55;margin:10px 0 0;padding:10px 12px;border-left:3px solid #0B5394;background:#F4F8FC;border-radius:4px;}
.mdl-ft{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 20px;border-top:1px solid var(--garis);
  font-size:11.5px;color:var(--teks2);}
.mdl-ft label{background:#1A56DB;color:#fff;font-weight:700;font-size:12.5px;padding:7px 16px;border-radius:8px;cursor:pointer;}

/* Kamus singkatan */
.kamus{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);padding:6px 20px;}
.kamus-r{display:grid;grid-template-columns:200px 1fr;gap:16px;padding:10px 0;border-top:1px solid #EDF1F5;font-size:13px;}
.kamus-r:first-child{border-top:0;}
.kamus-r b{color:var(--teks);} .kamus-r span{color:#334155;line-height:1.5;}

.notis{background:#F7F9FB;border:1px solid var(--garis);color:var(--teks2);border-radius:8px;padding:10px 14px;font-size:12.5px;}
.foot-p{background:#fff;border:1px solid var(--garis);border-radius:8px;padding:12px 16px;color:var(--teks2);font-size:12px;line-height:1.6;}
.foot-p b{color:var(--teks);}
button[kind="secondary"],button[kind="primary"]{border-radius:8px !important;font-weight:600 !important;font-size:13px !important;}
/* ===== Sidebar disamakan dengan Home ===== */
[data-testid="stSidebarNav"] { display: none !important; }
[data-testid="stSidebar"] { background: #082F50; border-right: 1px solid rgba(255,255,255,.06); }
[data-testid="stSidebar"] a { border-radius: 6px !important; padding: 7px 10px !important; font-weight: 500; font-size: 13.5px; }
[data-testid="stSidebar"] a:hover { background: #174D73 !important; }
[data-testid="stSidebar"] p strong { font-size: 11px; letter-spacing: .8px; opacity: .75; }
[data-testid="stSidebarUserContent"] { margin-top: -24px; }

/* ===== Gaya SIPANTAS: tiga kartu atas + kartu jenis belanja ===== */
.sp3{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:10px 0 6px;}
.sp{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:18px 22px;}
.sp-t{display:flex;justify-content:space-between;align-items:center;font-size:11.5px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);}
.sp-t i{width:9px;height:9px;border-radius:50%;background:var(--a);}
.sp-m{display:flex;justify-content:space-between;align-items:center;gap:10px;}
.sp-v{font-family:ui-monospace,"SF Mono",Consolas,monospace;font-size:22px;font-weight:700;color:var(--c,var(--teks));margin:12px 0 14px;white-space:nowrap;font-variant-numeric:tabular-nums;}
.sp-v.pc{font-family:'Inter','Segoe UI',sans-serif;font-size:28px;}
.sp-f{display:flex;justify-content:space-between;gap:8px;border-top:1px solid #EDF1F5;padding-top:10px;font-size:12.5px;color:var(--teks2);}
.sp-f b{color:var(--c,var(--teks));font-weight:700;}
.ring{flex:none;}
.ring text{font:700 10px 'Inter',sans-serif;fill:var(--c);}
.rk-panel{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:18px 20px 20px;}
.st-key-rincian{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:18px 20px 20px;}
.rk-h{font-size:17px;font-weight:700;color:var(--teks);margin:0;}
.rk-s{font-size:12.5px;color:var(--teks2);margin:2px 0 4px;}
.st-key-bl_tampil [role="radiogroup"]{background:#F1F4F8;border-radius:10px;padding:3px;gap:2px !important;justify-content:flex-end;flex-wrap:nowrap;}
.st-key-bl_tampil [data-testid="stRadioOption"]{margin:0 !important;padding:6px 14px;border-radius:8px;cursor:pointer;}
.st-key-bl_tampil [data-testid="stRadioOption"] > div > div:first-child{display:none !important;}
.st-key-bl_tampil [data-testid="stRadioOption"] p{font-size:13px !important;font-weight:600 !important;color:var(--teks2) !important;white-space:nowrap;}
.st-key-bl_tampil [data-testid="stRadioOption"]:has(input:checked){background:#fff;box-shadow:0 1px 3px rgba(15,42,67,.12);}
.st-key-bl_tampil [data-testid="stRadioOption"]:has(input:checked) p{color:#1A56DB !important;}
.cg{margin-bottom:12px;display:grid;grid-template-columns:repeat(auto-fill,minmax(228px,1fr));gap:14px;margin-top:10px;}
.cd{position:relative;background:#fff;border:1px solid var(--garis);border-radius:12px;padding:14px 16px 14px;transition:box-shadow .15s,border-color .15s;}
.cd:hover{box-shadow:0 4px 14px rgba(15,42,67,.10);border-color:#BFD0E0;}
.cd-hit{position:absolute;inset:0;z-index:2;cursor:pointer;border-radius:12px;}
.cd-h{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;min-height:38px;margin-bottom:10px;}
.cd-n{font-size:13.5px;font-weight:700;color:var(--teks);line-height:1.3;text-transform:uppercase;}
.chp{flex:none;font-size:11px;font-weight:600;padding:2px 9px;border-radius:999px;border:1px solid;white-space:nowrap;}
.chp.ot{color:#13783A;background:#E8F7EE;border-color:#BFE8D0;}
.chp.tr{color:#1A56DB;background:#EAF1FD;border-color:#C5D8F8;}
.chp.ak{color:#B42318;background:#FEF0F0;border-color:#F5C9C9;}
.chp.ak::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#D93025;margin-right:5px;vertical-align:1px;}
.cr{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:var(--teks2);margin-bottom:5px;}
.cr b{font-family:ui-monospace,"SF Mono",Consolas,monospace;font-size:11.5px;font-weight:600;color:var(--teks);white-space:nowrap;}
.cr b.rl{color:var(--c);}
.cs{display:flex;justify-content:space-between;align-items:baseline;font-size:12px;color:var(--teks2);margin-top:12px;}
.cs b{font-size:13px;font-weight:700;color:var(--c);}
.cb{height:6px;background:#E8EDF3;border-radius:999px;overflow:hidden;margin-top:6px;}
.cb>div{height:100%;border-radius:999px;background:var(--c);}
.cy{font-size:11.5px;margin-top:8px;color:var(--teks2);}
@media(max-width:900px){.sp3{grid-template-columns:1fr;}}
@media(max-width:560px){.sp-v{font-size:17px;}.sp-v.pc{font-size:24px;}.cg{grid-template-columns:1fr;}}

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
[data-testid="stMainBlockContainer"] .stElementContainer:has(~ .stElementContainer .hdr-logo){display:none !important;}
/* ukuran kolom dan menu samping disamakan dengan Home */
@media (min-width:769px) and (max-width:1400px){[data-testid="stSidebar"]{min-width:290px !important;max-width:290px !important;}}
.block-container{max-width:1280px !important;padding-left:32px !important;padding-right:32px !important;}

/* ===== Judul halaman ala SIPANTAS ===== */
.ph2{padding:14px 0 6px;}
.ph2-k{display:flex;align-items:center;gap:8px;font-size:11.5px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:#2F5FD0;}
.ph2-k i{width:7px;height:7px;border-radius:50%;background:#2F5FD0;}
.ph2-t{font-size:28px;font-weight:800;letter-spacing:-.5px;color:var(--teks);margin:4px 0 2px;line-height:1.15;}
.ph2-s{font-size:13px;color:var(--teks2);}
.st-key-dl_csv button{background:#0F1E3A !important;color:#fff !important;border:0 !important;border-radius:10px !important;
  padding:9px 18px !important;font-weight:700 !important;font-size:13px !important;}
.st-key-dl_csv{display:flex;justify-content:flex-end;width:100% !important;}
@media(max-width:900px){.st-key-dl_csv{justify-content:flex-start;}}
.st-key-dl_csv button:hover{background:#1B2F57 !important;}
.st-key-dl_csv button p{color:#fff !important;font-size:13px !important;font-weight:700 !important;}
.sp-v small{font-family:'Inter','Segoe UI',sans-serif;font-size:14px;font-weight:600;color:var(--teks2);margin-right:5px;}
.sp-f span{min-width:0;}
.sp-f b{white-space:nowrap;}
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
.ph-k{display:flex;align-items:center;gap:8px;color:#E0A200 !important;font-size:11px;font-weight:700;letter-spacing:1px;}
.ph-k::before{content:"";width:6px;height:6px;border-radius:50%;background:#E0A200;flex:none;}
.ph-t{font-size:30px !important;font-weight:800 !important;letter-spacing:-.7px !important;color:#0F2A43 !important;line-height:1.15;}
.ph-s{font-size:13.5px !important;color:#5B6F82 !important;}
.ph-chip{background:#0B3A5C !important;color:#fff !important;border:0 !important;border-radius:10px !important;font-weight:600 !important;padding:10px 18px !important;}
.pn,.cerita,.rt-wrap,.notis,.foot-p{border-radius:14px !important;}
.pn,.cerita,.rt-wrap{box-shadow:var(--bayang) !important;}
.pn{border-top:1px solid var(--garis) !important;padding:16px 20px 8px !important;}
.pn-h b{display:flex;align-items:center;font-size:15px !important;color:#0F2A43 !important;}
.pn-h b::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--a);margin-right:8px;flex:none;}
.cerita{border-top:1px solid var(--garis) !important;}
.kk{border:1px solid var(--garis) !important;border-radius:14px !important;padding:18px 20px !important;box-shadow:var(--bayang) !important;}
.kk-t{display:flex;justify-content:space-between;align-items:center;color:#5B6F82 !important;letter-spacing:.9px !important;}
.kk-t::after{content:"";width:9px;height:9px;border-radius:50%;background:var(--a);flex:none;}
.stApp .kk-v{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:26px !important;font-weight:700 !important;color:#082F50 !important;letter-spacing:-.5px !important;margin:10px 0 8px !important;}
.kk-bar{height:6px !important;border-radius:999px !important;} .kk-bar>div{border-radius:999px !important;}
.kk-s{color:#5B6F82 !important;font-size:12.5px !important;}
.sj{text-transform:none !important;letter-spacing:-.2px !important;font-size:17px !important;font-weight:700 !important;color:#0F2A43 !important;border-bottom:0 !important;margin:18px 0 6px !important;padding-bottom:0 !important;}
table.rt th{background:#F8FAFC !important;}
.sh{color:#5B6F82 !important;}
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
.stApp .ph2-t{background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .ph2-k i{background:linear-gradient(135deg,#1D9BE0,#0B3A5C);}
/* judul bagian */
.stApp .sj{position:relative;}
.stApp .sj::after{content:"";display:block;width:44px;height:2px;margin-top:5px;border-radius:2px;background:linear-gradient(90deg,#1687C9,#0B3A5C);}
/* kartu ringkasan, panel, donat, penjelasan: kaca putih bergradien + kedalaman */
.stApp .sp,.stApp .kk,.stApp .pj,.stApp .dn-card,.stApp .cerita,.stApp .foot-p,.stApp .st-key-filterbar,.stApp .st-key-rincian,.stApp .notis{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
.stApp .sp{position:relative;overflow:hidden;transition:transform .18s ease,box-shadow .18s ease;}
.stApp .sp:hover{transform:translateY(-2px);box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .sp::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--a) 0%,var(--a) 38%,rgba(255,255,255,0) 100%);}
.stApp .sp-v{background:linear-gradient(180deg,var(--c,#0B3A5C) 25%,color-mix(in srgb,var(--c,#0B3A5C) 55%,#1687C9) 140%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .pj{transition:transform .18s ease,box-shadow .18s ease;}
.stApp .pj:hover,.stApp .dn-card:hover{transform:translateY(-2px);}
.stApp .dn-card{transition:transform .18s ease;}
/* kartu jenis belanja */
.stApp .cd{overflow:hidden;background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 14px 26px -18px rgba(15,42,67,.34);transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease;}
.stApp .cd::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--c) 0%,var(--c) 38%,rgba(255,255,255,0) 100%);}
.stApp .cd:hover{transform:translateY(-3px);border-color:#9CC4E4;box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 36px -16px rgba(15,42,67,.42) !important;}
.stApp .cb>div,.stApp .kk-bar>div,.stApp .tb-bar>div{background:linear-gradient(90deg,var(--c,var(--a,#1687C9)) 0%,color-mix(in srgb,var(--c,var(--a,#1687C9)) 62%,#ffffff) 100%) !important;}
.stApp .cb,.stApp .kk-bar{box-shadow:inset 0 1px 2px rgba(15,42,67,.08);}
/* pilihan Kartu/Grafik */
.stApp .st-key-bl_tampil [role="radiogroup"]{background:linear-gradient(180deg,#EEF2F7 0%,#E6ECF3 100%);box-shadow:inset 0 1px 2px rgba(15,42,67,.08);}
.stApp .st-key-bl_tampil [data-testid="stRadioOption"]:has(input:checked){background:linear-gradient(180deg,#FFFFFF 0%,#F1F6FB 100%);}
/* popup rincian */
.stApp .mdl-hd{background:radial-gradient(420px 200px at 100% 0%,rgba(29,155,224,.35),transparent 65%),linear-gradient(135deg,#0B2545 0%,#0F2A4D 55%,#12467A 100%) !important;}
.stApp .mdl-box{box-shadow:0 30px 70px -20px rgba(5,20,40,.6),0 0 0 1px rgba(255,255,255,.06);}
.stApp .mdl-ft label{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;box-shadow:0 8px 16px -10px rgba(22,135,201,.8);}
.stApp .mdl-ket{background:linear-gradient(90deg,#EDF4FB 0%,#F8FAFD 100%);}
/* tombol dan input */
.stApp button[kind="secondary"],.stApp div[data-testid="stPopover"] button{
  background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover{background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp .st-key-dl_csv button[kind]{background:linear-gradient(135deg,#0B3A5C 0%,#1273B3 100%) !important;box-shadow:0 10px 20px -12px rgba(11,58,92,.8);transition:transform .15s,box-shadow .2s;}
.stApp .st-key-dl_csv button[kind]:hover{background:linear-gradient(135deg,#0F4C7A 0%,#1687C9 100%) !important;transform:translateY(-1px);box-shadow:0 14px 24px -12px rgba(22,135,201,.8);}
.stApp .st-key-filterbar [data-baseweb="select"]>div{background:linear-gradient(180deg,#FFFFFF 0%,#F2F7FC 100%) !important;}
.stApp [data-baseweb="select"]>div:focus-within,.stApp input:focus{box-shadow:0 0 0 3px rgba(22,135,201,.18) !important;border-color:#1687C9 !important;}
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
/* animasi masuk (tidak dipasang pada wadah yang memuat popup) */
@keyframes naikMasuk{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes munculHalus{from{opacity:0;}to{opacity:1;}}
@keyframes isiBar{from{transform:scaleX(0);}to{transform:scaleX(1);}}
.ph2{animation:naikMasuk .5s ease backwards;}
.st-key-filterbar{animation:naikMasuk .5s ease .06s backwards;}
.stApp .sp{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
.sp3 .sp:nth-child(1){animation-delay:.10s;} .sp3 .sp:nth-child(2){animation-delay:.20s;} .sp3 .sp:nth-child(3){animation-delay:.30s;}
.stApp .cd{animation:naikMasuk .55s cubic-bezier(.22,.8,.3,1) backwards;}
.cg .cd:nth-child(1){animation-delay:.08s;} .cg .cd:nth-child(2){animation-delay:.14s;} .cg .cd:nth-child(3){animation-delay:.20s;}
.cg .cd:nth-child(4){animation-delay:.26s;} .cg .cd:nth-child(5){animation-delay:.32s;} .cg .cd:nth-child(n+6){animation-delay:.38s;}
.cb>div{transform-origin:left center;animation:isiBar 1.1s cubic-bezier(.22,.8,.3,1) .4s backwards;}
.cerita,.dn-card,.pj{animation:naikMasuk .6s ease .1s backwards;}
.foot-p{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .ph2,.st-key-filterbar,.stApp .sp,.stApp .cd,.cb>div,.cerita,.dn-card,.pj,.foot-p{animation:none !important;}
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
    HALAMAN_INI = "Realisasi Belanja K/L"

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
KAMUS_BELANJA = [
    # (kata kunci, kepanjangan, faktor yang lazim memengaruhi serapan)
    ("pegawai", "Belanja Pegawai: gaji, tunjangan, dan honor pegawai.",
     "Bersifat rutin dan dibayar tiap bulan, sehingga serapannya relatif stabil. Perubahan biasanya dipengaruhi "
     "jumlah pegawai, penyesuaian gaji/tunjangan, dan jadwal pembayaran tunjangan khusus."),
    ("barang", "Belanja Barang: operasional kantor, jasa, pemeliharaan, perjalanan dinas, dan persediaan.",
     "Dipengaruhi pola kegiatan dan jadwal pengadaan, kebijakan efisiensi anggaran, serta penyelesaian "
     "kegiatan dan perjalanan dinas pada periode berjalan."),
    ("modal", "Belanja Modal: pembelian aset tetap seperti tanah, gedung, jalan, peralatan, dan mesin.",
     "Sangat bergantung pada proses lelang, progres fisik pekerjaan, dan termin pembayaran kontrak. "
     "Serapan biasanya rendah di awal tahun dan menumpuk menjelang akhir tahun."),
    ("sosial", "Belanja Bantuan Sosial: bantuan kepada masyarakat untuk melindungi dari risiko sosial.",
     "Dipengaruhi jadwal penyaluran per tahap, validasi data penerima, dan perubahan kebijakan program."),
    ("hibah", "Belanja Hibah: pemberian dana kepada pihak lain tanpa kewajiban pengembalian.",
     "Dipengaruhi penetapan penerima, kesiapan administrasi, dan jadwal pencairan."),
    ("subsidi", "Belanja Subsidi: dukungan biaya kepada produsen/konsumen agar harga terjangkau.",
     "Dipengaruhi volume penyaluran dan harga komoditas yang disubsidi."),
    ("bunga", "Belanja Bunga: pembayaran bunga atas utang negara.",
     "Mengikuti jadwal jatuh tempo, nilai utang, dan tingkat bunga."),
    ("lain", "Belanja Lain-lain: belanja di luar jenis belanja utama.",
     "Dipengaruhi kebutuhan yang bersifat insidentil dan jadwal pencairannya."),
]


def cari_kamus(nama):
    n = str(nama).lower()
    for kunci, panjang, faktor in KAMUS_BELANJA:
        if kunci in n or (kunci == "sosial" and "bansos" in n):
            return panjang, faktor
    return None, None


def persen_id(v, tanda=False):
    if pd.isna(v):
        return "-"
    teks = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if tanda:
        return f"+{teks}%" if v > 0 else (f"-{teks}%" if v < 0 else f"{teks}%")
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


def esc(t):
    return html.escape(str(t))


def rp_html(v):
    """Rupiah penuh dengan awalan 'Rp' kecil (gaya SIPANTAS)."""
    if pd.isna(v):
        return "-"
    return "<small>Rp</small>" + f"{v:,.0f}".replace(",", ".")


def rp(v):
    """Rupiah penuh dengan titik pemisah ribuan."""
    if pd.isna(v):
        return "-"
    return "Rp " + f"{v:,.0f}".replace(",", ".")


# =====================================================
# 4b. PERIODE, PERUBAHAN, DONAT
# =====================================================
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]
WARNA_DONAT = ["#1E5FAE", "#F59E0B", "#14B8A6", "#E4572E", "#7C5CD6", "#94A3B8"]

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
.kt-grid_x{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;}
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


def chip_rp(now, prev):
    """Selisih rupiah antara dua nilai; hijau bila naik."""
    if prev is None or pd.isna(now) or pd.isna(prev):
        return ""
    d = now - prev
    if abs(d) < 1:
        return '<span class="dl nol">▬ tetap</span>'
    return f'<span class="dl {"up" if d > 0 else "dn"}">{"▲ +" if d > 0 else "▼ −"}{esc(format_otomatis(abs(d)))}</span>'


def chip_pp(now, prev):
    """Selisih capaian dalam poin persentase."""
    if prev is None or pd.isna(now) or pd.isna(prev):
        return ""
    d = now - prev
    if abs(d) < 0.005:
        return '<span class="dl nol">▬ tetap</span>'
    return f'<span class="dl {"up" if d > 0 else "dn"}">{"▲ +" if d > 0 else "▼ −"}{desimal_id(d)} poin</span>'


def donat(bagian, tengah_besar, tengah_kecil, maks=6):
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
        busur += (f'<circle cx="110" cy="110" r="{r}" fill="none" stroke="{WARNA_DONAT[i % len(WARNA_DONAT)]}" '
                  f'stroke-width="{tebal}" stroke-dasharray="{max(panjang - 1.5, 0):.2f} {keliling:.2f}" '
                  f'stroke-dashoffset="{-awal:.2f}" transform="rotate(-90 110 110)"><title>{esc(n)}: {persen_id(v / total * 100)}</title></circle>')
        awal += panjang
    svg = (f'<svg class="dn-svg" viewBox="0 0 220 220">{busur}'
           f'<text x="110" y="108" text-anchor="middle" font-size="20" font-weight="800" fill="#0F2A43">{esc(tengah_besar)}</text>'
           f'<text x="110" y="128" text-anchor="middle" font-size="11" fill="#5B6F82">{esc(tengah_kecil)}</text></svg>')
    leg = "".join(f'<span><i style="background:{WARNA_DONAT[i % len(WARNA_DONAT)]}"></i>{esc(n)}: {persen_id(v / total * 100)}</span>'
                  for i, (n, v) in enumerate(bagian))
    return svg + f'<div class="dn-leg">{leg}</div>'



# =====================================================
# 5. HEADER
# =====================================================
tampilkan_header()

kolom_judul, kolom_unduh = st.columns([4, 1.1], gap="small", vertical_alignment="center")

# =====================================================
# 6. DATA
# =====================================================
_muat = st.empty()
_muat.markdown(
    '<div class="muat-lapis"><div class="muat-kartu"><div class="muat-merek">SIPANDA</div>'
    '<div class="muat-titik"><i></i><i></i><i></i></div><div class="muat-bar"></div>'
    '<div class="muat-teks">Memuat data belanja K/L...</div></div></div>',
    unsafe_allow_html=True
)
df = get_data(SHEET_BELANJA_KL)
df = df if df is not None else pd.DataFrame()

kol = {}
if not df.empty:
    kol = {
        "jenis": cari_kolom(df, ["Jenis Belanja", "Jenis", "Kategori"]),
        "pagu": cari_kolom(df, ["Pagu (Rp)", "Pagu"]),
        "real": cari_kolom(df, ["Realisasi (Rp)", "Realisasi"]),
        "yoy": cari_kolom(df, ["%yoy", "% yoy", "yoy"]),
        "ket": cari_kolom(df, ["Keterangan", "Penjelasan", "Catatan"]),
    }

_muat.empty()   # data sudah terbaca: animasi memuat dihilangkan

if not (kol and kol["jenis"] and kol["pagu"] and kol["real"]):
    st.markdown(
        f'<div class="notis">Data belum dapat dibaca dari sheet <b>{esc(SHEET_BELANJA_KL)}</b>. '
        'Pastikan kolom <b>Jenis Belanja</b>, <b>Pagu (Rp)</b>, dan <b>Realisasi (Rp)</b> tersedia '
        'dan file dapat diakses publik.</div>', unsafe_allow_html=True)
    st.stop()

d = pd.DataFrame({
    "jenis": df[kol["jenis"]].astype(str).str.strip(),
    "pagu": df[kol["pagu"]].apply(parse_value),
    "real": df[kol["real"]].apply(parse_value),
})
d["yoy"] = df[kol["yoy"]].apply(
    lambda v: np.nan if str(v).strip() in ("", "-", "nan", "None") else parse_value(v)
) if kol["yoy"] else np.nan
d["ket"] = df[kol["ket"]].fillna("").astype(str).str.strip() if kol["ket"] else ""
d = d[d["jenis"] != ""].copy()
# Nama jenis belanja ditampilkan lengkap: "B. Pegawai" menjadi "Belanja Pegawai" (hanya tampilan)
d["jenis"] = d["jenis"].str.replace(r"^\s*(?:(?:B|Bel|Blj)\.\s*|(?:B|Bel|Blj)\s+)(?=\S)", "Belanja ", regex=True)
d["capaian"] = np.where(d["pagu"] > 0, d["real"] / d["pagu"] * 100, np.nan)
_kt, _kb = kolom_persis(df, "tahun"), kolom_persis(df, "bulan")
_th = pd.to_numeric(df[_kt], errors="coerce").fillna(0).astype(int) if _kt else 0
_bl = df[_kb].map(nomor_bulan).astype(int) if _kb else 0
d["kunci"] = (_th * 100 + _bl) if (_kt or _kb) else 0
d_semua = d.copy()
semua_kunci = sorted(set(d_semua["kunci"]), reverse=True) or [0]

with st.container(key="filterbar"):
    st.markdown('<div class="fb-t">Periode data</div>'
                '<div class="fb-s">Pilih periode yang ditampilkan, lalu bandingkan dengan periode lain.</div>',
                unsafe_allow_html=True)
    f1, f2, f3 = st.columns([1.2, 1.2, 1.6], gap="medium")
    with f1:
        kunci_ini = st.selectbox("Periode ditampilkan", semua_kunci, index=0, key="kl_periode",
                                 format_func=label_periode, label_visibility="collapsed")
    lain = [k for k in semua_kunci if k != kunci_ini]
    with f2:
        pilihan_pb = [None] + lain
        lebih_lama = [k for k in lain if k < kunci_ini]
        idx_pb = pilihan_pb.index(lebih_lama[0]) if lebih_lama else 0
        kunci_pb = st.selectbox("Bandingkan dengan", pilihan_pb, index=idx_pb, key=f"kl_banding_{kunci_ini}",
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


def _per(k):
    x = d_semua[d_semua["kunci"] == k].drop_duplicates("jenis", keep="last")
    return x.sort_values("pagu", ascending=False).reset_index(drop=True)


d = _per(kunci_ini)
dp = _per(kunci_pb) if kunci_pb is not None else None
ada_pb = dp is not None and not dp.empty
pb = dp.set_index("jenis") if ada_pb else None

with kolom_judul:
    st.markdown(f"""
<div class="ph2">
  <div class="ph2-k"><i></i>Realisasi Belanja K/L · KPPN Lhokseumawe</div>
  <div class="ph2-t">Realisasi Belanja Kementerian/Lembaga</div>
  <div class="ph2-s">{esc(lab_ini)} · Pagu, realisasi, dan pertumbuhan belanja K/L lingkup KPPN Lhokseumawe</div>
</div>
""", unsafe_allow_html=True)

total_pagu = d["pagu"].sum()
total_real = d["real"].sum()
total_sisa = total_pagu - total_real
total_cap = total_real / total_pagu * 100 if total_pagu > 0 else 0
if ada_pb:
    p_pagu, p_real = dp["pagu"].sum(), dp["real"].sum()
    p_sisa = p_pagu - p_real
    p_cap = p_real / p_pagu * 100 if p_pagu > 0 else np.nan
else:
    p_pagu = p_real = p_sisa = p_cap = None


def _kd(chip):
    return f'<div class="kk-d" style="margin-top:8px">{chip} <span>vs {esc(lab_pb)}</span></div>' if chip else ""

with kolom_unduh:
    _csv = pd.DataFrame({
        "Jenis Belanja": d["jenis"], "Pagu (Rp)": d["pagu"], "Realisasi (Rp)": d["real"],
        "Capaian (%)": d["capaian"].round(2), "YoY (%)": d["yoy"],
    }).to_csv(index=False).encode("utf-8-sig")
    st.download_button("Unduh CSV", _csv, file_name=f"realisasi_belanja_kl_{REPORT_YEAR}.csv",
                       mime="text/csv", key="dl_csv")

# =====================================================
# 7. RINGKASAN (tiga kartu ala SIPANTAS)
# =====================================================
def kelas_status(c):
    """Optimal >= 90%, On Track 60-<90%, Akselerasi < 60%."""
    if pd.isna(c):
        return "", ""
    if c >= 90:
        return "ot", "Optimal"
    if c >= 60:
        return "tr", "On Track"
    return "ak", "Akselerasi"


def ring_svg(c, warna):
    r, k = 20, 2 * 3.14159265 * 20
    isi = k * min(max(c, 0), 100) / 100
    return (f'<svg class="ring" width="52" height="52" viewBox="0 0 52 52" style="--c:{warna}">'
            f'<circle cx="26" cy="26" r="{r}" fill="none" stroke="#EDF1F5" stroke-width="5"/>'
            f'<circle cx="26" cy="26" r="{r}" fill="none" stroke="{warna}" stroke-width="5" stroke-linecap="round" '
            f'stroke-dasharray="{isi:.1f} {k:.1f}" transform="rotate(-90 26 26)"/>'
            f'<text x="26" y="29" text-anchor="middle">{total_cap:.1f}%</text></svg>')


_k, _lab = kelas_status(total_cap)
_warna_cap = {"ot": "#13783A", "tr": "#1A56DB", "ak": "#D97706"}.get(_k, "#D97706")
_ket_cap = {"ot": "Optimal", "tr": "On Track", "ak": "Perlu akselerasi"}.get(_k, "")
st.markdown(f"""
<div class="sp3">
  <div class="sp" style="--a:#2F5FD0">
    <div class="sp-t">Total pagu<i></i></div>
    <div class="sp-v">{rp_html(total_pagu)}</div>
    <div class="sp-f"><span>{len(d)} jenis belanja</span><b style="--c:var(--teks)">{esc(format_otomatis(total_pagu))}</b></div>{_kd(chip_rp(total_pagu, p_pagu)) if ada_pb else ""}
  </div>
  <div class="sp" style="--a:#14B88A;--c:#0F766E">
    <div class="sp-t">Total realisasi<i></i></div>
    <div class="sp-v">{rp_html(total_real)}</div>
    <div class="sp-f"><span>Sisa pagu {esc(format_otomatis(total_sisa))}</span><b>{esc(format_otomatis(total_real))}</b></div>{_kd(chip_rp(total_real, p_real)) if ada_pb else ""}
  </div>
  <div class="sp" style="--a:#F59E0B;--c:{_warna_cap}">
    <div class="sp-t">Persentase serapan<i></i></div>
    <div class="sp-m"><div class="sp-v pc">{persen_id(total_cap)}</div>{ring_svg(total_cap, _warna_cap)}</div>
    <div class="sp-f"><span>Target: 90% pada akhir tahun</span><b>{_ket_cap}</b></div>{_kd(chip_pp(total_cap, p_cap)) if ada_pb else ""}
  </div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 8. PAGU VS REALISASI PER JENIS BELANJA
# =====================================================
CONTOH_BELANJA = {
    "pegawai": ["Gaji pokok dan tunjangan keluarga", "Tunjangan jabatan dan tunjangan kinerja",
                "Uang makan dan uang lembur", "Honorarium pegawai non-ASN",
                "Iuran jaminan kesehatan dan jaminan kecelakaan kerja"],
    "barang": ["Alat tulis kantor dan bahan habis pakai", "Listrik, air, telepon, dan internet",
               "Pemeliharaan gedung, kendaraan, dan peralatan", "Perjalanan dinas dan paket pertemuan",
               "Honor narasumber, jasa profesi, dan sewa", "Bahan bakar dan barang persediaan"],
    "modal": ["Tanah", "Peralatan dan mesin: komputer, laptop, kendaraan, AC, mesin",
              "Gedung dan bangunan", "Jalan, irigasi, dan jaringan",
              "Aset tak berwujud seperti perangkat lunak"],
    "sosial": ["Bantuan tunai atau pangan untuk keluarga penerima manfaat",
               "Bantuan pendidikan bagi siswa dan mahasiswa", "Bantuan penanganan bencana"],
    "hibah": ["Dana kepada pemerintah daerah", "Dana kepada lembaga atau organisasi tertentu"],
    "subsidi": ["Subsidi energi", "Subsidi pupuk dan pangan", "Subsidi bunga kredit program"],
    "bunga": ["Bunga atas surat berharga negara", "Bunga atas pinjaman"],
    "lain": ["Belanja yang bersifat insidentil", "Belanja di luar jenis belanja utama"],
}


def kunci_belanja(jenis):
    n = str(jenis).lower()
    for kunci, _p, _f in KAMUS_BELANJA:
        if kunci in n or (kunci == "sosial" and "bansos" in n):
            return kunci
    return None


WARNA_KARTU = ["#2F5FD0", "#F59E0B", "#14B8A6", "#EC4899", "#22A06B",
               "#6D5BD0", "#E4572E", "#0EA5E9", "#7C9A2E", "#B45309"]

with st.container(key="rincian"):
    kh, kt = st.columns([3, 2], gap="small", vertical_alignment="center")
    with kh:
        st.markdown('<div class="rk-h">Rincian Pagu &amp; Realisasi per Jenis Belanja</div>'
                    '<div class="rk-s">Klik kartu atau batang grafik untuk melihat rincian dan contoh belanja.</div>',
                    unsafe_allow_html=True)
    with kt:
        tampil = st.radio("Tampilan", ["Kartu", "Grafik"], horizontal=True, key="bl_tampil",
                          label_visibility="collapsed",
                          format_func=lambda x: f"Kartu ({len(d)})" if x == "Kartu" else "Grafik Komparasi")

    if tampil == "Kartu":
        kartu_html = ""
        popup = ""
        for i, (_, r) in enumerate(d.iterrows(), start=1):
            panjang, _faktor = cari_kamus(r["jenis"])
            warna = WARNA_KARTU[(i - 1) % len(WARNA_KARTU)]
            if pd.isna(r["yoy"]):
                yoy_html, yoy_txt = '<span class="nl">YoY belum tersedia</span>', "-"
            elif r["yoy"] > 0:
                yoy_html, yoy_txt = f'<span class="up">▲ {persen_id(r["yoy"])} YoY</span>', f'▲ {persen_id(r["yoy"])}'
            elif r["yoy"] < 0:
                yoy_html, yoy_txt = f'<span class="dn">▼ {persen_id(abs(r["yoy"]))} YoY</span>', f'▼ {persen_id(abs(r["yoy"]))}'
            else:
                yoy_html, yoy_txt = '<span class="nl">0,00% YoY</span>', "0,00%"
            kls, lab = kelas_status(r["capaian"])
            sisa = r["pagu"] - r["real"]
            lebar = 0 if pd.isna(r["capaian"]) else min(max(r["capaian"], 0), 100)
            blok_ket = f'<div class="mdl-ket"><b>Keterangan:</b> {esc(r["ket"])}</div>' if r["ket"] else ""
            kls_popup = {"ot": "bk", "ak": "rd"}.get(kls, "")
            tag = f'<span class="mdl-tg {kls_popup}">{lab} · {persen_id(r["capaian"])}</span>'
            chip = f'<span class="chp {kls}">{lab}</span>' if lab else ""
            banding = ""
            if ada_pb:
                if r["jenis"] in pb.index:
                    _cp = pb.loc[r["jenis"], "capaian"]
                    banding = (f'<div class="cy" style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap">'
                               f'<span>{esc(lab_pb)}: {persen_id(_cp)}</span>{chip_pp(r["capaian"], _cp)}</div>')
                else:
                    banding = f'<div class="cy">{esc(lab_pb)}: belum ada data</div>'

            kartu_html += (
                f'<div class="cd" style="--c:{warna}"><label class="cd-hit" for="mj{i}"></label>'
                f'<div class="cd-h"><div class="cd-n">{esc(r["jenis"])}</div>{chip}</div>'
                f'<div class="cr"><span>Pagu</span><b>{rp(r["pagu"])}</b></div>'
                f'<div class="cr"><span>Real</span><b class="rl">{rp(r["real"])}</b></div>'
                f'<div class="cs"><span>Serapan</span><b>{persen_id(r["capaian"])}</b></div>'
                f'<div class="cb"><div style="width:{lebar:.2f}%"></div></div>'
                f'<div class="cy">{yoy_html}</div>{banding}</div>'
            )
            popup += (
                f'<input type="checkbox" id="mj{i}" class="mchk">'
                '<div class="mdl"><label class="mdl-bg" for="mj' + str(i) + '"></label>'
                '<div class="mdl-box">'
                f'<div class="mdl-hd"><label class="mdl-x" for="mj{i}">✕</label>{tag}'
                f'<h3>{esc(r["jenis"])}</h3><p>{esc(panjang) if panjang else "Realisasi belanja K/L"}</p></div>'
                '<div class="mdl-bd">'
                '<div class="mdl-g">'
                f'<div class="mdl-c"><small>Pagu</small><b>{rp(r["pagu"])}</b></div>'
                f'<div class="mdl-c hj"><small>Realisasi</small><b>{rp(r["real"])}</b></div>'
                f'<div class="mdl-c kn"><small>Sisa pagu</small><b>{rp(sisa)}</b></div>'
                f'<div class="mdl-c"><small>Pertumbuhan YoY</small><b>{yoy_txt}</b></div>'
                '</div>'
                f'<div class="mdl-p"><div><span>Tingkat penyerapan anggaran:</span><b>{persen_id(r["capaian"])}</b></div>'
                f'<div class="tb-bar {kls_popup}" style="height:8px"><div style="width:{lebar:.2f}%"></div></div></div>'
                + (f'<div class="mdl-ket"><b>Dibanding {esc(lab_pb)}:</b> capaian {persen_id(pb.loc[r["jenis"], "capaian"])} menjadi {persen_id(r["capaian"])}.</div>'
                   if ada_pb and r["jenis"] in pb.index else "")
                + blok_ket +
                '</div>'
                '<div class="mdl-ft"><span>Sumber: SINTESA · KPPN Lhokseumawe</span>'
                f'<label for="mj{i}">Tutup</label></div>'
                '</div></div>'
            )
        st.markdown(f'<div class="cg">{kartu_html}</div>{popup}', unsafe_allow_html=True)
        st.caption("Status: Optimal = serapan 90% atau lebih; On Track = 60% sampai kurang dari 90%; "
                   "Akselerasi = di bawah 60%.")
    else:
        import plotly.graph_objects as go
        nama = [str(x) for x in d["jenis"]]
        fig = go.Figure()
        fig.add_bar(y=nama, x=d["pagu"], name="Pagu", orientation="h", marker_color="#C5D3DF",
                    text=[format_otomatis(v) for v in d["pagu"]], textposition="outside", cliponaxis=False)
        fig.add_bar(y=nama, x=d["real"], name="Realisasi", orientation="h", marker_color="#0B5394",
                    text=[f"{format_otomatis(v)} · {persen_id(c)}" for v, c in zip(d["real"], d["capaian"])],
                    textposition="outside", cliponaxis=False)
        if ada_pb:
            _rp = [pb.loc[n, "real"] if n in pb.index else None for n in nama]
            fig.add_bar(y=nama, x=_rp, name=f"Realisasi {lab_pb}", orientation="h", marker_color="#94A3B8",
                        text=[("" if v is None else format_otomatis(v)) for v in _rp], textposition="outside", cliponaxis=False)
        fig.update_layout(barmode="group", template="plotly_white", height=max(380, 95 * len(d) + 80) if ada_pb else max(320, 70 * len(d) + 80),
                          margin=dict(l=10, r=90, t=10, b=10), bargap=0.3,
                          legend=dict(orientation="h", y=1.08, x=0),
                          font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
                          yaxis=dict(autorange="reversed"), xaxis=dict(showticklabels=False, showgrid=False))
        st.plotly_chart(fig, config={"displayModeBar": False}, **({"width": "stretch"} if tuple(int(x) for x in st.__version__.split(".")[:2]) >= (1, 50) else {"use_container_width": True}))

# =====================================================
# 8b. RINGKASAN PERUBAHAN DAN DONAT PORSI
# =====================================================
if ada_pb:
    poin = [f"Realisasi belanja K/L <b>{'naik' if total_real >= p_real else 'turun'} {esc(format_otomatis(abs(total_real - p_real)))}</b> "
            f"dibanding {esc(lab_pb)}, dari {esc(format_otomatis(p_real))} menjadi {esc(format_otomatis(total_real))}.",
            f"Serapan terhadap pagu menjadi <b>{persen_id(total_cap)}</b> (sebelumnya {persen_id(p_cap)})."]
    _m = d.merge(dp[["jenis", "capaian"]], on="jenis", suffixes=("", "_p")).dropna(subset=["capaian", "capaian_p"])
    if not _m.empty:
        _m["dc"] = _m["capaian"] - _m["capaian_p"]
        _a, _b = _m.loc[_m["dc"].idxmax()], _m.loc[_m["dc"].idxmin()]
        if _a["dc"] > 0:
            poin.append(f"Kenaikan serapan terbesar: <b>{esc(_a['jenis'])}</b> (+{desimal_id(_a['dc'])} poin).")
        if _b["dc"] < 0 and _b["jenis"] != _a["jenis"]:
            poin.append(f"Penurunan serapan terbesar: <b>{esc(_b['jenis'])}</b> (−{desimal_id(_b['dc'])} poin).")
    st.markdown('<div class="cerita"><h4>Ringkasan perubahan</h4><ul>' + "".join(f"<li>{p}</li>" for p in poin) + '</ul></div>',
                unsafe_allow_html=True)

st.markdown('<div class="sj">Porsi per jenis belanja</div>', unsafe_allow_html=True)
_dn1 = ('<div class="dn-card"><div class="dn-h"><div><b>Porsi Pagu (per jenis belanja)</b>'
        f'<span class="s">Total pagu: {esc(format_otomatis(total_pagu))}</span></div>'
        f'<span class="dn-badge">{len(d)} jenis</span></div>'
        + donat(list(zip(d["jenis"], d["pagu"])), format_otomatis(total_pagu), "total pagu") + '</div>') if not d.empty else ""
_dn2 = ('<div class="dn-card"><div class="dn-h"><div><b>Porsi Realisasi (per jenis belanja)</b>'
        f'<span class="s">Total realisasi: {esc(format_otomatis(total_real))}</span></div>'
        f'<span class="dn-badge">{len(d)} jenis</span></div>'
        + donat(list(zip(d["jenis"], d["real"])), persen_id(total_cap), "dari pagu") + '</div>') if not d.empty else ""
st.markdown(f'<div class="dn-wrap">{_dn1}{_dn2}</div>', unsafe_allow_html=True)

# =====================================================
# 9. PENJELASAN NAIK / TURUN
# =====================================================
st.markdown('<div class="sj">Penjelasan naik dan turun</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sh">Angka dihitung otomatis dari data. Bagian "Faktor yang lazim" adalah gambaran umum '
    'jenis belanja tersebut, bukan hasil audit; isi kolom <b>Keterangan</b> di sheet bila ada sebab yang pasti.</div>',
    unsafe_allow_html=True,
)

rata_cap = total_cap
kartu = ""
for _, r in d.iterrows():
    _, faktor = cari_kamus(r["jenis"])
    if pd.isna(r["yoy"]):
        arah, warna, kelas = "Pertumbuhan YoY belum tersedia", "#5B6F82", "nl"
        kalimat = (f"Realisasi <b>{esc(format_otomatis(r['real']))}</b> "
                   f"atau <b>{persen_id(r['capaian'])}</b> dari pagu.")
    elif r["yoy"] > 0:
        arah, warna, kelas = f"Naik {persen_id(r['yoy'])} YoY", "#0F766E", "up"
        kalimat = (f"Realisasi <b>{esc(format_otomatis(r['real']))}</b> lebih tinggi "
                   f"<b>{persen_id(r['yoy'])}</b> dibanding periode yang sama tahun lalu, "
                   f"capaian <b>{persen_id(r['capaian'])}</b> dari pagu.")
    elif r["yoy"] < 0:
        arah, warna, kelas = f"Turun {persen_id(abs(r['yoy']))} YoY", "#B42318", "dn"
        kalimat = (f"Realisasi <b>{esc(format_otomatis(r['real']))}</b> lebih rendah "
                   f"<b>{persen_id(abs(r['yoy']))}</b> dibanding periode yang sama tahun lalu, "
                   f"capaian <b>{persen_id(r['capaian'])}</b> dari pagu.")
    else:
        arah, warna, kelas = "Sama dengan tahun lalu", "#5B6F82", "nl"
        kalimat = f"Realisasi <b>{esc(format_otomatis(r['real']))}</b>, setara tahun lalu."

    if pd.notna(r["capaian"]):
        selisih = r["capaian"] - rata_cap
        if abs(selisih) >= 1:
            kalimat += (f" Capaian {'di atas' if selisih > 0 else 'di bawah'} rata-rata total "
                        f"({persen_id(rata_cap)}).")

    if r["ket"]:
        sebab = f'<p><b>Keterangan:</b> {esc(r["ket"])}</p>'
    elif faktor:
        sebab = f'<p class="fk"><b>Faktor yang lazim:</b> {esc(faktor)}</p>'
    else:
        sebab = ""

    kartu += (
        f'<div class="pj" style="--a:{warna}"><div class="pj-h"><b>{esc(r["jenis"])}</b>'
        f'<span class="{kelas}">{arah}</span></div><p>{kalimat}</p>{sebab}</div>'
    )

st.markdown(f'<div class="pj-grid">{kartu}</div>', unsafe_allow_html=True)

# =====================================================
# 11. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Beranda", type="secondary"):
    st.switch_page("Home.py")

st.markdown("""
<div class="foot-p"><b>Catatan</b><br>
• <b>Sumber:</b> SINTESA 30 November 2026<br>
• Data disajikan per tanggal 30 November 2026<br>
• YoY merupakan perbandingan dengan periode yang sama pada tahun sebelumnya<br>
• Perubahan terhadap periode pembanding: hijau berarti membaik, merah berarti memburuk<br>
• Satuan: M = miliar rupiah, T = triliun rupiah, Jt = juta rupiah
</div>
""", unsafe_allow_html=True)
