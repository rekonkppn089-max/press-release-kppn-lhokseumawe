import base64
import html
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

import utils as _utils_mod
from utils import tampilkan_header, get_data, generate_press_release

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    page_title="Siaran Pers Kinerja APBN | KPPN Lhokseumawe",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

REPORT_YEAR = 2026                     # cadangan; nilai sebenarnya dibaca dari data (lihat bagian 4)
REPORT_MONTH = 11
SHEET_ARSIP = "ARSIP PRESS RELEASE"    # kolom: Tahun | Bulan | Judul (opsional) | Isi
FOLDER_ARSIP = Path(__file__).resolve().parent.parent / "data" / "arsip_press_release"

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
NO_BULAN = {b.lower(): i + 1 for i, b in enumerate(BULAN)}
TW = {"TW I (Januari – Maret)": (1, 2, 3), "TW II (April – Juni)": (4, 5, 6),
      "TW III (Juli – September)": (7, 8, 9), "TW IV (Oktober – Desember)": (10, 11, 12)}

# =====================================================
# 2. TAMPILAN (seragam dengan halaman lain)
# =====================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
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

.st-key-filterbar{background:#fff;border:1px solid var(--garis);border-radius:10px;padding:12px 16px 6px;box-shadow:var(--bayang);}
.fb-judul{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);margin-bottom:6px;}
.st-key-filterbar label p{font-size:12px !important;font-weight:600 !important;color:var(--teks2) !important;}
.st-key-filterbar [data-baseweb="select"]>div{border-radius:8px !important;min-height:38px;font-size:13px;}
.st-key-filterbar [data-testid="stHorizontalBlock"],.st-key-aksi [data-testid="stHorizontalBlock"]{align-items:stretch !important;}
.st-key-filterbar [data-testid="stColumn"],.st-key-filterbar [data-testid="column"]{align-self:stretch !important;padding-bottom:0 !important;}
.st-key-naskah{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);padding:28px 40px 24px;}
.kop{text-align:center;border-bottom:2px solid var(--navy);padding-bottom:14px;margin-bottom:18px;}
.kop b{display:block;font-size:12px;letter-spacing:.8px;color:var(--teks2);}
.kop h2{border:0 !important;padding:0 !important;margin:6px 0 4px !important;font-size:20px;color:var(--teks);letter-spacing:-.2px;}
.kop span{font-size:13px;color:var(--teks2);}
.st-key-naskah h2,.st-key-naskah h3{color:var(--navy);}
.st-key-naskah h2{font-size:17px;border-bottom:1px solid var(--garis);padding-bottom:6px;margin-top:22px;}
.st-key-naskah h3{font-size:14.5px;margin-top:14px;}
.st-key-naskah p,.st-key-naskah li{font-size:14px;line-height:1.75;color:#334155;}
.edisi{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;}
.edisi b{font-size:14px;color:var(--teks);} .edisi span{font-size:12px;color:var(--teks2);}
.tag{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;background:#EEF2F6;color:var(--teks2);margin-left:6px;}
.tag.baru{background:#E3F6EA;color:#13783A;}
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
.sj{text-transform:none !important;letter-spacing:-.2px !important;font-size:17px !important;font-weight:700 !important;color:#0F2A43 !important;border-bottom:0 !important;margin:18px 0 6px !important;padding-bottom:0 !important;}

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
.stApp .ph-chip{background:linear-gradient(135deg,#0B3A5C 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 10px 20px -12px rgba(11,58,92,.8);}
/* judul bagian */
.stApp .sj::after{content:"";display:block;width:44px;height:2px;margin-top:5px;border-radius:2px;background:linear-gradient(90deg,#1687C9,#0B3A5C);}
/* panel: kaca putih bergradien + kedalaman */
.stApp .foot-p,.stApp .notis,.stApp .st-key-filterbar,.stApp .st-key-naskah{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
.stApp .st-key-filterbar,.stApp .st-key-naskah{position:relative;}
.stApp .st-key-filterbar::before,.stApp .st-key-naskah::before{content:"";position:absolute;left:14px;right:14px;top:0;height:3px;border-radius:0 0 3px 3px;background:linear-gradient(90deg,#1687C9,#0B3A5C 60%,rgba(11,58,92,0));}
.stApp .st-key-filterbar [data-baseweb="select"]>div,.stApp .st-key-filterbar [data-baseweb="input"]>div{background:linear-gradient(180deg,#FFFFFF,#F1F6FB) !important;transition:border-color .2s,box-shadow .2s;}
.stApp .st-key-filterbar [data-baseweb="select"]>div:hover,.stApp .st-key-filterbar [data-baseweb="select"]>div:focus-within,.stApp .st-key-filterbar [data-baseweb="input"]>div:focus-within{border-color:#8DBDE3 !important;box-shadow:0 0 0 3px rgba(22,135,201,.15);}
.stApp .kop{border-bottom:0 !important;position:relative;}
.stApp .kop::after{content:"";position:absolute;left:0;right:0;bottom:0;height:3px;border-radius:3px;background:linear-gradient(90deg,rgba(11,58,92,0),#0B3A5C 25%,#1687C9 75%,rgba(22,135,201,0));}
.stApp .kop h2{background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .edisi b{background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .tag{background:linear-gradient(180deg,#F4F7FA,#E6EDF4);}
.stApp .tag.baru{background:linear-gradient(180deg,#E9F8EF,#D6F0DF);}
.stApp [data-testid="stExpander"] details{background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%);border-radius:12px;box-shadow:0 1px 2px rgba(15,42,67,.05),0 14px 28px -22px rgba(15,42,67,.35);}
.stApp [data-testid="stExpander"] summary:hover{background:#F2F8FD;}
/* tombol */
.stApp button[kind="secondary"],.stApp [data-testid="stDownloadButton"] button{background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover:not(:disabled),.stApp [data-testid="stDownloadButton"] button:hover{background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp button[kind="primary"]{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 8px 18px -10px rgba(22,135,201,.8);}
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
/* animasi masuk */
@keyframes naikMasuk{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes munculHalus{from{opacity:0;}to{opacity:1;}}
.ph{animation:naikMasuk .5s ease backwards;}
.st-key-filterbar{animation:naikMasuk .6s ease .1s backwards;}
.st-key-naskah{animation:munculHalus .8s ease .15s backwards;}
.foot-p{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .ph,.st-key-filterbar,.st-key-naskah,.foot-p{animation:none !important;}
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
    HALAMAN_INI = "Press Release"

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
    st.markdown(f"""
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
    """, unsafe_allow_html=True)


# =====================================================
# 4. FUNGSI BANTU
# =====================================================
def esc(t):
    return html.escape(str(t))


def bersihkan(teks):
    if not teks:
        return ""
    teks = str(teks).replace("<font color='grey'>---</font>", "")
    teks = re.sub(r"^\s*---\s*$", "", teks, flags=re.M)      # garis pemisah bawaan dibuang
    return re.sub(r"\n{3,}", "\n\n", teks).strip()


def admin_aktif():
    """True hanya bila admin sudah masuk (masuk lewat halaman Admin Unggah Data)."""
    return bool(st.session_state.get("admin_ok"))


def ke_bulan(v):
    s = str(v).strip().lower()
    if s in NO_BULAN:
        return NO_BULAN[s]
    try:
        n = int(float(s))
        return n if 1 <= n <= 12 else None
    except ValueError:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def muat_arsip():
    """Gabungan arsip dari sheet ARSIP PRESS RELEASE dan folder data/arsip_press_release."""
    hasil = []
    df = get_data(SHEET_ARSIP)
    if df is not None and not df.empty:
        kt = next((c for c in df.columns if str(c).strip().lower() == "tahun"), None)
        kb = next((c for c in df.columns if str(c).strip().lower() == "bulan"), None)
        ki = next((c for c in df.columns if str(c).strip().lower() in ("isi", "teks", "naskah")), None)
        kj = next((c for c in df.columns if str(c).strip().lower() == "judul"), None)
        if kt and kb and ki:   # sheet dianggap ada hanya jika kolom wajib ditemukan
            for _, r in df.iterrows():
                bln = ke_bulan(r[kb])
                try:
                    thn = int(float(str(r[kt]).strip()))
                except ValueError:
                    continue
                isi = bersihkan("" if pd.isna(r[ki]) else r[ki])
                if bln and isi:
                    hasil.append({"tahun": thn, "bulan": bln, "isi": isi, "sumber": "Sheet arsip",
                                  "judul": "" if not kj or pd.isna(r[kj]) else str(r[kj])})
    if FOLDER_ARSIP.is_dir():
        for f in sorted(FOLDER_ARSIP.iterdir()):
            m = re.match(r"^(\d{4})-(\d{1,2})$", f.stem)
            if m and f.suffix.lower() in (".md", ".txt", ".html"):
                try:
                    isi = bersihkan(f.read_text(encoding="utf-8"))
                except OSError:
                    continue
                if isi:
                    hasil.append({"tahun": int(m.group(1)), "bulan": int(m.group(2)), "isi": isi,
                                  "sumber": "Folder arsip", "judul": ""})
    # bila ada duplikat (tahun, bulan), ambil yang terakhir
    unik = {}
    for h in hasil:
        unik[(h["tahun"], h["bulan"])] = h
    return sorted(unik.values(), key=lambda h: (h["tahun"], h["bulan"]), reverse=True)


def ke_html(markdown_teks, judul):
    try:
        import markdown as md
        badan = md.markdown(markdown_teks, extensions=["extra"])
    except ImportError:
        badan = "<pre style='white-space:pre-wrap;font-family:inherit'>" + esc(markdown_teks) + "</pre>"
    return ("<!DOCTYPE html><html lang='id'><head><meta charset='utf-8'><title>" + esc(judul) + "</title>"
            "<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:820px;margin:32px auto;line-height:1.7;color:#334155}"
            "h1,h2,h3{color:#0B3A5C}</style></head><body><h1>" + esc(judul) + "</h1>" + badan + "</body></html>")


def judul_edisi(thn, bln):
    return f"Siaran Pers Kinerja APBN {BULAN[bln - 1]} {thn}"


# ---- Periode data: naskah hanya memakai periode terbaru pada tiap sheet ----
SHEET_NASKAH = ["KINERJA PENDAPATAN APBN", "REALISASI BELANJA KL", "CAPAIAN PENYALURAN TKD",
                "CAPAIAN PENYALURAN TKD WILAYAH", "REALISASI BELANJA NEGARA",
                "PENYALURAN PEMBIAYAAN UMi & KUR", "KOPDES", "MBG", "CAPAIAN DIGITALISASI PEMBAYARAN"]


def _kunci_periode(df):
    """Seri tahun*100+bulan per baris, atau None bila sheet tidak punya kolom Tahun dan Bulan."""
    kt = next((c for c in df.columns if str(c).strip().lower() == "tahun"), None)
    kb = next((c for c in df.columns if str(c).strip().lower() == "bulan"), None)
    if kt is None or kb is None:
        return None
    th = pd.to_numeric(df[kt], errors="coerce").fillna(0).astype(int)
    bl = df[kb].map(lambda v: ke_bulan(v) or 0).astype(int)
    return th * 100 + bl


def hanya_periode_terbaru(df, target=None):
    """Sisakan baris satu periode; baris yang persis sama dalam satu periode hanya dihitung sekali.
    target=None: periode terbaru. target=tahun*100+bulan: hanya baris bulan itu."""
    if df is None or not hasattr(df, "columns") or df.empty:
        return df
    k = _kunci_periode(df)
    if k is not None and k.max() > 0:
        if target is None:
            df = df[k == k.max()]
        else:
            # persis bulan yang dipilih; sheet yang belum diisi untuk bulan itu tidak memakai bulan lain
            df = df[k == target]
    return df.drop_duplicates().reset_index(drop=True)


def periode_tersedia():
    """Semua periode (tahun, bulan) yang ada di data, dari yang terbaru."""
    ada = set()
    for nama in SHEET_NASKAH:
        try:
            df = get_data(nama)
        except Exception:
            continue
        if df is None or not hasattr(df, "columns") or df.empty:
            continue
        k = _kunci_periode(df)
        if k is not None:
            ada |= {int(v) for v in k.unique() if v >= 190001 and 1 <= v % 100 <= 12}
    return sorted(((v // 100, v % 100) for v in ada), reverse=True)


def periode_terbaru():
    """(tahun, bulan) terbaru di seluruh sheet yang punya kolom Tahun/Bulan; None bila tidak ada."""
    terbaru = 0
    for nama in SHEET_NASKAH:
        try:
            df = get_data(nama)
        except Exception:
            continue
        if df is None or not hasattr(df, "columns") or df.empty:
            continue
        k = _kunci_periode(df)
        if k is not None:
            terbaru = max(terbaru, int(k.max()))
    return (terbaru // 100, terbaru % 100) if terbaru >= 190001 and 1 <= terbaru % 100 <= 12 else None


def tanda_data():
    """Sidik jari data: berubah bila periode atau jumlah baris berubah (dipakai untuk membuat naskah ulang)."""
    ukuran = []
    for nama in SHEET_NASKAH:
        try:
            df = get_data(nama)
            if df is None or not hasattr(df, "shape"):
                ukuran.append(0)
            else:   # jumlah baris + isi data, supaya perubahan angka pun terdeteksi
                ukuran.append((int(df.shape[0]),
                               int(pd.util.hash_pandas_object(df.astype(str), index=False).sum()) % (10 ** 12)))
        except Exception:
            ukuran.append(-1)
    return (periode_terbaru(), tuple(ukuran))


def buat_naskah(target=None):
    """Naskah otomatis dari satu periode saja (bawaan: terbaru). generate_press_release() membaca data lewat
    utils.get_data, jadi selama dibuat, fungsi itu diarahkan ke pembaca yang hanya mengambil periode itu."""
    asli = _utils_mod.get_data
    if target is None:
        _pt = periode_terbaru()
        target = _pt[0] * 100 + _pt[1] if _pt else None
    _utils_mod.get_data = lambda nama: hanya_periode_terbaru(asli(nama), target)
    try:
        teks = generate_press_release()
    finally:
        _utils_mod.get_data = asli
    teks = bersihkan(teks)
    # persentase MBG di sumber adalah kontribusi terhadap total penerima, bukan terhadap target
    return teks.replace("dari target)", "dari total penerima MBG)")


def naskah_periode(tahun, bulan):
    """Naskah otomatis untuk periode lama yang masih ada di data (disimpan sementara selama data tidak berubah)."""
    wadah = st.session_state.setdefault("pr_lama", {})
    if (tahun, bulan) not in wadah:
        try:
            wadah[(tahun, bulan)] = buat_naskah(tahun * 100 + bulan)
        except Exception:
            wadah[(tahun, bulan)] = ""
    return wadah[(tahun, bulan)]


def buat_pdf(markdown_teks, judul, subjudul=""):
    """Siaran pers (markdown) -> PDF A4. Mengembalikan bytes, atau None bila reportlab belum terpasang."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (HRFlowable, Paragraph, SimpleDocTemplate,
                                        Spacer, Table, TableStyle)
    except ImportError:
        return None

    import unicodedata
    navy, abu = colors.HexColor("#0B3A5C"), colors.HexColor("#5B6F82")

    def aman(s):
        """Font bawaan PDF hanya mengenal Latin-1/WinAnsi; karakter lain diganti yang mirip."""
        ganti = {"≥": ">=", "≤": "<=", "→": "->", "←": "<-", "↑": "naik ", "↓": "turun ",
                 "▲": "naik ", "▼": "turun ", "−": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
                 " ": " ", "​": ""}
        out = []
        for ch in s:
            ch = ganti.get(ch, ch)
            try:
                ch.encode("cp1252")
                out.append(ch)
            except UnicodeEncodeError:
                out.append(unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode())
        return "".join(out)

    def inline(s):
        s = re.sub(r"(?i)<br\s*/?>", " ", s)
        s = re.sub(r"<[^>]+>", "", s)                       # buang tag HTML
        s = html.escape(html.unescape(s), quote=False)
        s = re.sub(r"`([^`]*)`", r"\1", s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", s)
        return aman(s)

    dasar = ParagraphStyle("d", fontName="Helvetica", fontSize=10.5, leading=15.5,
                           textColor=colors.HexColor("#1F2937"), alignment=TA_JUSTIFY, spaceAfter=6)
    gaya = {
        "p": dasar,
        "h1": ParagraphStyle("h1", parent=dasar, fontName="Helvetica-Bold", fontSize=15, leading=19,
                             textColor=navy, alignment=0, spaceBefore=10, spaceAfter=6),
        "h2": ParagraphStyle("h2", parent=dasar, fontName="Helvetica-Bold", fontSize=13, leading=17,
                             textColor=navy, alignment=0, spaceBefore=12, spaceAfter=5),
        "h3": ParagraphStyle("h3", parent=dasar, fontName="Helvetica-Bold", fontSize=11.5, leading=15,
                             textColor=navy, alignment=0, spaceBefore=8, spaceAfter=4),
        "li": ParagraphStyle("li", parent=dasar, leftIndent=16, bulletIndent=4, spaceAfter=3, alignment=0),
        "sel": ParagraphStyle("sel", parent=dasar, fontSize=9, leading=12, alignment=0, spaceAfter=0),
        "selh": ParagraphStyle("selh", parent=dasar, fontName="Helvetica-Bold", fontSize=9, leading=12,
                               alignment=0, spaceAfter=0, textColor=colors.white),
    }
    kop1 = ParagraphStyle("k1", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=abu,
                          alignment=TA_CENTER)
    kop2 = ParagraphStyle("k2", fontName="Helvetica-Bold", fontSize=17, leading=22, textColor=colors.HexColor("#0F2A43"),
                          alignment=TA_CENTER, spaceBefore=4)
    kop3 = ParagraphStyle("k3", fontName="Helvetica", fontSize=10, leading=14, textColor=abu, alignment=TA_CENTER)

    isi = [Paragraph("KEMENTERIAN KEUANGAN RI", kop1),
           Paragraph(inline(judul.upper()), kop2)]
    if subjudul:
        isi.append(Paragraph(inline(subjudul), kop3))
    isi += [Spacer(1, 6), HRFlowable(width="100%", thickness=1.6, color=navy, spaceAfter=10)]

    baris = str(markdown_teks).replace("\r\n", "\n").split("\n")
    i, buf = 0, []

    def tutup():
        if buf:
            isi.append(Paragraph(inline(" ".join(buf)), gaya["p"]))
            buf.clear()

    while i < len(baris):
        b = baris[i].strip()
        if not b or re.fullmatch(r"[-*_]{3,}", b):
            tutup()
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", b)
        if m:
            tutup()
            isi.append(Paragraph(inline(m.group(2)), gaya["h%d" % min(len(m.group(1)), 3)]))
            i += 1
            continue
        if b.startswith("|"):                                # tabel markdown
            tutup()
            blok = []
            while i < len(baris) and baris[i].strip().startswith("|"):
                sel = [c.strip() for c in baris[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in sel if c):
                    blok.append(sel)
                i += 1
            if blok:
                n = max(len(r) for r in blok)
                data = [[Paragraph(inline(c), gaya["selh" if k == 0 else "sel"])
                         for c in r + [""] * (n - len(r))] for k, r in enumerate(blok)]
                t = Table(data, repeatRows=1, hAlign="LEFT")
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), navy),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
                isi += [t, Spacer(1, 8)]
            continue
        m = re.match(r"^([-*•])\s+(.*)$", b) or re.match(r"^(\d+[.)])\s+(.*)$", b)
        if m:
            tutup()
            tanda = "•" if m.group(1) in "-*•" else m.group(1)
            isi.append(Paragraph(inline(m.group(2)), gaya["li"], bulletText=aman(tanda)))
            i += 1
            continue
        buf.append(b)
        i += 1
    tutup()

    def kaki(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(abu)
        canvas.drawString(2 * cm, 1.2 * cm, aman("KPPN Lhokseumawe · Ditjen Perbendaharaan"))
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, "Halaman %d" % doc.page)
        canvas.restoreState()

    buf_pdf = BytesIO()
    SimpleDocTemplate(buf_pdf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                      bottomMargin=2 * cm, title=aman(judul), author="KPPN Lhokseumawe").build(
        isi, onFirstPage=kaki, onLaterPages=kaki)
    return buf_pdf.getvalue()


def buat_docx(markdown_teks, judul, subjudul=""):
    """Siaran pers (markdown) -> berkas Word (.docx) A4. Ditulis langsung (tanpa paket tambahan). Mengembalikan bytes."""
    def x(s):
        return html.escape(s, quote=False)

    def bersih(s):
        s = re.sub(r"(?i)<br\s*/?>", " ", s)
        s = re.sub(r"<[^>]+>", "", s)
        s = html.unescape(s)
        return re.sub(r"`([^`]*)`", r"\1", s)

    def runs(s, tebal=False, warna=None, ukuran=None):
        out = []
        for bag in re.split(r"(\*\*.+?\*\*|(?<![\*\w])\*(?!\s).+?(?<!\s)\*(?![\*\w]))", bersih(s)):
            if not bag:
                continue
            b, i = tebal, False
            if bag.startswith("**") and bag.endswith("**") and len(bag) > 4:
                bag, b = bag[2:-2], True
            elif bag.startswith("*") and bag.endswith("*") and len(bag) > 2:
                bag, i = bag[1:-1], True
            pr = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + (f'<w:color w:val="{warna}"/>' if warna else "") \
                + (f'<w:sz w:val="{ukuran}"/>' if ukuran else "")
            out.append(f'<w:r><w:rPr>{pr}</w:rPr><w:t xml:space="preserve">{x(bag)}</w:t></w:r>')
        return "".join(out)

    def para(s, gaya=None, rata=None, jarak=None, indent=None, tebal=False, warna=None, ukuran=None, garis=False):
        pp = (f'<w:pStyle w:val="{gaya}"/>' if gaya else "")
        if garis:
            pp += '<w:pBdr><w:bottom w:val="single" w:sz="12" w:space="6" w:color="0B3A5C"/></w:pBdr>'
        if jarak:
            pp += f'<w:spacing w:before="{jarak[0]}" w:after="{jarak[1]}"/>'
        if indent:
            pp += f'<w:ind w:left="{indent}" w:hanging="260"/>'
        if rata:
            pp += f'<w:jc w:val="{rata}"/>'
        return f"<w:p><w:pPr>{pp}</w:pPr>{runs(s, tebal, warna, ukuran)}</w:p>"

    def tabel(blok):
        n = max(len(r) for r in blok)
        lebar = 9638 // n
        baris = []
        for k, r in enumerate(blok):
            sel = []
            for c in r + [""] * (n - len(r)):
                isi = para(c, tebal=(k == 0), warna=("FFFFFF" if k == 0 else None), ukuran=18)
                bg = '<w:shd w:val="clear" w:color="auto" w:fill="0B3A5C"/>' if k == 0 else (
                    '<w:shd w:val="clear" w:color="auto" w:fill="F4F7FA"/>' if k % 2 == 0 else "")
                sel.append(f'<w:tc><w:tcPr><w:tcW w:w="{lebar}" w:type="dxa"/>{bg}</w:tcPr>{isi}</w:tc>')
            baris.append("<w:tr>" + ("<w:trPr><w:tblHeader/></w:trPr>" if k == 0 else "") + "".join(sel) + "</w:tr>")
        b = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        bd = "".join(b.format(s) for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        return (f'<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblBorders>{bd}</w:tblBorders>'
                '<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
                f'<w:tblGrid>{"".join(f"<w:gridCol w:w=\"{lebar}\"/>" for _ in range(n))}</w:tblGrid>{"".join(baris)}</w:tbl>'
                + para("", jarak=(0, 80)))

    isi = [para("KEMENTERIAN KEUANGAN RI", rata="center", tebal=True, warna="5B6F82", ukuran=19),
           para(judul.upper(), rata="center", tebal=True, warna="0F2A43", ukuran=34, jarak=(60, 40))]
    if subjudul:
        isi.append(para(subjudul, rata="center", warna="5B6F82", ukuran=20, garis=True, jarak=(0, 200)))
    baris = str(markdown_teks).replace("\r\n", "\n").split("\n")
    i, buf = 0, []

    def tutup():
        if buf:
            isi.append(para(" ".join(buf), rata="both", jarak=(0, 120)))
            buf.clear()

    while i < len(baris):
        b = baris[i].strip()
        if not b or re.fullmatch(r"[-*_]{3,}", b):
            tutup()
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", b)
        if m:
            tutup()
            isi.append(para(m.group(2), gaya="Judul%d" % min(len(m.group(1)), 3)))
            i += 1
            continue
        if b.startswith("|"):
            tutup()
            blok = []
            while i < len(baris) and baris[i].strip().startswith("|"):
                sel = [c.strip() for c in baris[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in sel if c):
                    blok.append(sel)
                i += 1
            if blok:
                isi.append(tabel(blok))
            continue
        m = re.match(r"^([-*•])\s+(.*)$", b) or re.match(r"^(\d+[.)])\s+(.*)$", b)
        if m:
            tutup()
            tanda = "•" if m.group(1) in "-*•" else m.group(1)
            isi.append(para(tanda + "\t" + m.group(2), indent=360, jarak=(0, 60)))
            i += 1
            continue
        buf.append(b)
        i += 1
    tutup()

    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    dok = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>{"".join(isi)}'
           '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
           'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')

    def gaya_judul(kode, ukuran):
        return (f'<w:style w:type="paragraph" w:styleId="Judul{kode}"><w:name w:val="heading {kode}"/><w:basedOn w:val="Normal"/>'
                f'<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="100"/>'
                f'<w:outlineLvl w:val="{kode - 1}"/></w:pPr><w:rPr><w:b/><w:color w:val="0B3A5C"/><w:sz w:val="{ukuran}"/></w:rPr></w:style>')

    gaya = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {ns}><w:docDefaults><w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:lang w:val="id-ID"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            + gaya_judul(1, 30) + gaya_judul(2, 26) + gaya_judul(3, 23) + '</w:styles>')
    tipe = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
    rel = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    rel_dok = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    keluar = BytesIO()
    with zipfile.ZipFile(keluar, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipe)
        z.writestr("_rels/.rels", rel)
        z.writestr("word/document.xml", dok)
        z.writestr("word/styles.xml", gaya)
        z.writestr("word/_rels/document.xml.rels", rel_dok)
    return keluar.getvalue()


# =====================================================
# 5. HEADER
# =====================================================
tampilkan_header()

_per = periode_terbaru()
if _per:
    REPORT_YEAR, REPORT_MONTH = _per      # edisi terbaru mengikuti periode terbaru di data

st.markdown(f"""
<div class="ph">
  <div>
    <div class="ph-k">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="ph-t">Siaran Pers Kinerja APBN</div>
    <div class="ph-s">Laporan otomatis kinerja Anggaran Pendapatan dan Belanja Negara, lengkap dengan arsip bulan sebelumnya</div>
  </div>
  <div class="ph-chip">Edisi terbaru: {BULAN[REPORT_MONTH - 1]} {REPORT_YEAR}</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 6. EDISI TERBARU (dibuat otomatis dari data)
# =====================================================
# Data berganti periode (mis. bulan baru diunggah): pencarian kembali ke edisi terbaru
if st.session_state.get("pr_per_terakhir") is not None and st.session_state["pr_per_terakhir"] != _per:
    for _k in ("pr_tahun", "pr_periode", "pr_bulan", "pr_tw", "pr_edisi", "pr_kata"):
        st.session_state.pop(_k, None)
st.session_state["pr_per_terakhir"] = _per

_tanda = tanda_data()
if "press_release" not in st.session_state or st.session_state.get("pr_tanda") != _tanda:
    st.session_state.press_release = buat_naskah()
    st.session_state.pr_tanda = _tanda
    st.session_state.pr_lama = {}
    st.session_state.pop("editor_area", None)


def _pantau_data():
    """Diperiksa otomatis tiap 30 detik: bila data berubah (unggahan baru), halaman memuat ulang dan naskah dibuat ulang."""
    if tanda_data() != st.session_state.get("pr_tanda"):
        st.rerun()


_fragmen = getattr(st, "fragment", None)
if _fragmen is not None:
    try:
        _pantau_data = _fragmen(run_every=30)(_pantau_data)
    except TypeError:
        pass
_pantau_data()

_periode_data = periode_tersedia()

arsip = muat_arsip()
arsip_map = {(a["tahun"], a["bulan"]): a for a in arsip}

# =====================================================
# 7. PENCARIAN ARSIP: bulan, triwulan, tahun
# =====================================================
st.markdown('<div class="sj">Cari edisi</div>', unsafe_allow_html=True)

semua_tahun = sorted({a["tahun"] for a in arsip} | {REPORT_YEAR} | {p[0] for p in _periode_data}, reverse=True)

with st.container(key="filterbar"):
    st.markdown('<div class="fb-judul">Pencarian arsip</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1, 1, 1.3, 1.7], gap="small")
    with c1:
        pil_tahun = st.selectbox("Tahun", semua_tahun, key="pr_tahun")
    with c2:
        pil_periode = st.selectbox("Periode", ["Bulanan", "Triwulan", "Tahunan"], key="pr_periode",
                                   help="Bulanan: satu bulan. Triwulan: TW I sampai IV. Tahunan: semua edisi pada tahun itu.")
    with c3:
        if pil_periode == "Bulanan":
            pil_bulan = st.selectbox("Bulan", BULAN, index=REPORT_MONTH - 1, key="pr_bulan")
        elif pil_periode == "Triwulan":
            pil_tw = st.selectbox("Triwulan", list(TW.keys()), index=3, key="pr_tw")
        else:
            st.selectbox("Bulan", ["Semua bulan"], disabled=True, key="pr_bulan_dis")
    with c4:
        kata = st.text_input("Kata kunci (opsional)", key="pr_kata", placeholder="Contoh: TKD, KUR, pajak")

# kumpulkan edisi yang cocok (termasuk edisi terbaru bila periodenya sesuai)
if pil_periode == "Bulanan":
    bulan_dicari = {BULAN.index(pil_bulan) + 1}
elif pil_periode == "Triwulan":
    bulan_dicari = set(TW[pil_tw])
else:
    bulan_dicari = set(range(1, 13))

kandidat = []
for a in arsip:
    if a["tahun"] == pil_tahun and a["bulan"] in bulan_dicari and (a["tahun"], a["bulan"]) != (REPORT_YEAR, REPORT_MONTH):
        kandidat.append({**a, "baru": False})
if pil_tahun == REPORT_YEAR and REPORT_MONTH in bulan_dicari:
    kandidat.append({"tahun": REPORT_YEAR, "bulan": REPORT_MONTH, "isi": None, "sumber": "Data terbaru", "judul": "", "baru": True})

# periode lama yang masih ada di data dibuat otomatis (arsip tetap diutamakan bila ada)
for _th, _bl in _periode_data:
    if (_th == pil_tahun and _bl in bulan_dicari and (_th, _bl) != (REPORT_YEAR, REPORT_MONTH)
            and (_th, _bl) not in arsip_map):
        _teks_lama = naskah_periode(_th, _bl)
        if _teks_lama:
            kandidat.append({"tahun": _th, "bulan": _bl, "isi": _teks_lama, "sumber": "Dari data", "judul": "", "baru": False})

# edisi terbaru selalu memakai teks yang sedang aktif (bisa diedit)
for k in kandidat:
    if k["baru"]:
        k["isi"] = st.session_state.press_release

if kata.strip():
    kandidat = [k for k in kandidat if kata.strip().lower() in (k["isi"] or "").lower()]

kandidat = sorted(kandidat, key=lambda k: k["bulan"], reverse=True)

if not arsip:
    st.markdown(
        '<div class="notis">Arsip bulan sebelumnya belum ada. Simpan edisi ini lewat tombol <b>Simpan ke arsip</b> '
        f'(tersimpan di folder <b>data/arsip_press_release</b> sebagai <b>{REPORT_YEAR}-{REPORT_MONTH:02d}.md</b>), '
        f'atau buat sheet <b>{esc(SHEET_ARSIP)}</b> dengan kolom <b>Tahun, Bulan, Isi</b>.</div>',
        unsafe_allow_html=True)

if not kandidat:
    st.markdown('<div class="notis">Tidak ada edisi yang cocok dengan pencarian ini. Coba ubah tahun, periode, atau kata kunci.</div>',
                unsafe_allow_html=True)
    st.stop()

# pilih edisi bila lebih dari satu (triwulan/tahunan)
label_edisi = {f"{BULAN[k['bulan'] - 1]} {k['tahun']}" + ("  (terbaru)" if k["baru"] else ""): k for k in kandidat}
if len(kandidat) > 1:
    pilih = st.selectbox(f"{len(kandidat)} edisi ditemukan. Pilih edisi:", list(label_edisi.keys()), key="pr_edisi")
else:
    pilih = list(label_edisi.keys())[0]
edisi = label_edisi[pilih]
judul = judul_edisi(edisi["tahun"], edisi["bulan"])
isi = edisi["isi"]

# =====================================================
# 8. NASKAH
# =====================================================
st.markdown(
    f'<div class="edisi"><div><b>{esc(judul)}</b>'
    f'<span class="tag {"baru" if edisi["baru"] else ""}">{"Terbaru" if edisi["baru"] else esc(edisi["sumber"])}</span></div>'
    f'<span>{len(kandidat)} edisi cocok dengan pencarian</span></div>', unsafe_allow_html=True)

with st.container(key="naskah"):
    st.markdown(
        '<div class="kop"><b>KEMENTERIAN KEUANGAN RI</b>'
        f'<h2>SIARAN PERS KINERJA APBN</h2>'
        f'<span>Kantor Pelayanan Perbendaharaan Negara Lhokseumawe · {BULAN[edisi["bulan"] - 1]} {edisi["tahun"]}</span></div>',
        unsafe_allow_html=True)
    st.markdown(isi, unsafe_allow_html=True)

# =====================================================
# 9. UNDUH DAN SIMPAN
# =====================================================
st.markdown('<div class="sj">Unduh dan simpan</div>', unsafe_allow_html=True)

nama_dasar = f"siaran_pers_apbn_{edisi['tahun']}-{edisi['bulan']:02d}"
with st.container(key="aksi"):
    a0, a0w, a1, a2, a3, a4 = st.columns(6, gap="small")
    with a0:
        _pdf = buat_pdf(isi, "Siaran Pers Kinerja APBN",
                        f"Kantor Pelayanan Perbendaharaan Negara Lhokseumawe · {BULAN[edisi['bulan'] - 1]} {edisi['tahun']}")
        if _pdf is not None:
            st.download_button("Unduh PDF", _pdf, f"{nama_dasar}.pdf", "application/pdf", use_container_width=True)
        else:
            st.button("Unduh PDF", disabled=True, use_container_width=True,
                      help="Pasang dulu: pip install reportlab (tambahkan juga ke requirements.txt)")
    with a0w:
        _sub = f"Kantor Pelayanan Perbendaharaan Negara Lhokseumawe · {BULAN[edisi['bulan'] - 1]} {edisi['tahun']}"
        st.download_button("Unduh Word", buat_docx(isi, "Siaran Pers Kinerja APBN", _sub), f"{nama_dasar}.docx",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)
    with a1:
        st.download_button("Unduh TXT", isi, f"{nama_dasar}.txt", "text/plain", use_container_width=True)
    with a2:
        st.download_button("Unduh HTML", ke_html(isi, judul), f"{nama_dasar}.html", "text/html", use_container_width=True)
    with a3:
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for k in kandidat:
                z.writestr(f"siaran_pers_apbn_{k['tahun']}-{k['bulan']:02d}.txt", k["isi"] or "")
        st.download_button(f"Unduh semua hasil ({len(kandidat)})", buf.getvalue(),
                           f"siaran_pers_{pil_tahun}_{pil_periode.lower()}.zip", "application/zip",
                           use_container_width=True)
    with a4:
        if edisi["baru"] and not admin_aktif():
            st.button("Simpan ke arsip", disabled=True, use_container_width=True,
                      help="Hanya admin yang dapat menyimpan edisi ke arsip.")
        elif edisi["baru"]:
            sudah = (edisi["tahun"], edisi["bulan"]) in arsip_map
            if st.button("Perbarui arsip" if sudah else "Simpan ke arsip", use_container_width=True,
                         help=f"Menyimpan edisi ini ke {FOLDER_ARSIP.name}/{edisi['tahun']}-{edisi['bulan']:02d}.md"):
                try:
                    FOLDER_ARSIP.mkdir(parents=True, exist_ok=True)
                    (FOLDER_ARSIP / f"{edisi['tahun']}-{edisi['bulan']:02d}.md").write_text(isi, encoding="utf-8")
                    muat_arsip.clear()
                    st.success("Edisi disimpan ke arsip.")
                    st.rerun()
                except OSError as e:
                    st.error(f"Gagal menyimpan ke arsip: {e}")
        elif edisi["sumber"] == "Dari data":
            st.button("Otomatis dari data", disabled=True, use_container_width=True,
                      help="Edisi periode lama ini dibuat otomatis dari data yang tersimpan.")
        else:
            st.button("Sudah ada di arsip", disabled=True, use_container_width=True)

with st.expander("Salin teks"):
    st.code(isi, language="markdown")

# =====================================================
# 10. EDITOR (hanya edisi terbaru)
# =====================================================
if edisi["baru"] and admin_aktif():
    with st.expander("Editor siaran pers (khusus admin)", expanded=False):
        diedit = st.text_area("Edit teks siaran pers", value=st.session_state.press_release, height=380,
                              key="editor_area", label_visibility="collapsed")
        e1, e2, e3 = st.columns([1, 1, 2], gap="small")
        with e1:
            if st.button("Simpan perubahan", use_container_width=True):
                st.session_state.press_release = diedit
                st.rerun()
        with e2:
            if st.button("Kembalikan ke versi asli", use_container_width=True):
                st.session_state.press_release = buat_naskah()
                st.session_state.pop("editor_area", None)
                st.rerun()
        with e3:
            if st.button("Perbarui dari data terkini", use_container_width=True,
                         help="Menghasilkan ulang siaran pers dari data Google Sheets terbaru"):
                st.cache_data.clear()
                st.session_state.pop("press_release", None)
                st.session_state.pop("editor_area", None)
                st.rerun()

# =====================================================
# 11. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

st.markdown(f"""
<div class="foot-p"><b>Catatan</b><br>
• Edisi terbaru dihasilkan otomatis dari data dashboard periode terbaru (data periode lama tidak ikut dijumlahkan) dan diperbarui sendiri bila ada unggahan data baru. Edisi periode lama yang masih ada di data dibuat otomatis juga. Penyuntingan dan penyimpanan arsip hanya untuk admin<br>
• Arsip dibaca dari sheet <b>{esc(SHEET_ARSIP)}</b> dan folder <b>data/arsip_press_release</b><br>
• Pembaruan terakhir halaman: {datetime.now().strftime("%d/%m/%Y %H:%M")}
</div>
""", unsafe_allow_html=True)
