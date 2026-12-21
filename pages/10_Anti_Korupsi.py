import base64
import html
import re
import time
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

from utils import tampilkan_header, get_data
try:
    from utils import periksa_sesi_admin
except ImportError:                      # utils.py versi lama: sesi admin tidak dibatasi waktu
    def periksa_sesi_admin():
        return None
import zipfile
from io import BytesIO

try:
    from utils import sumber_data, simpan_unggahan, hapus_unggahan
except ImportError:                      # utils.py versi lama: unggah Excel tidak tersedia
    sumber_data = simpan_unggahan = hapus_unggahan = None

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    page_title="Anti Korupsi dan Integritas | KPPN Lhokseumawe",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

SHEET_INTEGRITAS = "ANTI KORUPSI"
# kolom: Kategori | Indikator | Nilai | Skala Maks | Target | Satuan | Keterangan | Tahun
NAMA_VIDEO = "kartun_anti_korupsi.mp4"
_ROOT = Path(__file__).resolve().parent.parent


def cari_video():
    """Cari video di data/, folder utama, pages/, atau static/. Pakai mp4 berawalan 'kartun' bila nama berbeda."""
    for folder in (_ROOT / "data", _ROOT, _ROOT / "pages", _ROOT / "static", Path.cwd(), Path.cwd() / "data"):
        f = folder / NAMA_VIDEO
        if f.is_file():
            return f
    for folder in (_ROOT / "data", _ROOT, Path.cwd() / "data"):
        if folder.is_dir():
            for f in sorted(folder.glob("*.mp4")):
                if "kartun" in f.name.lower() or "korupsi" in f.name.lower():
                    return f
    return None


DIR_DOK = _ROOT / "data" / "anti_korupsi_dokumen"
EKS_GAMBAR = (".png", ".jpg", ".jpeg", ".webp", ".gif")
EKS_DOK = EKS_GAMBAR + (".pdf", ".docx")
FILE_VIDEO = cari_video()
FILE_LOKAL = Path(__file__).resolve().parent.parent / "data" / "ANTI_KORUPSI.csv"
FILE_PPT = Path(__file__).resolve().parent.parent / "data" / "ANTI_KORUPSI.pptx"
DIR_SLIDE = _ROOT / "data" / "anti_korupsi_slide"      # slide berupa gambar JPG

# Saluran pengaduan (sesuai kode sebelumnya)
SALURAN = [
    ("WhatsApp", "0811 6840 089", "https://wa.me/628116840089"),
    ("Telepon", "(0645) 42258", "tel:+6264542258"),
    ("E-mail", "ukip.kppn089@gmail.com", "mailto:ukip.kppn089@gmail.com"),
    ("SIPANDU", "pengaduandjpb.kemenkeu.go.id", "https://pengaduandjpb.kemenkeu.go.id"),
    ("Whistleblowing System", "www.wise.kemenkeu.go.id", "https://www.wise.kemenkeu.go.id"),
]
TAGAR = ["#LayananKPPNGratis", "#TolakGratifikasi", "#WISEKemenkeu", "#SIPANDU"]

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

.banner{background:#fff;border:1px solid var(--garis);border-left:4px solid #B42318;border-radius:10px;box-shadow:var(--bayang);
  padding:14px 20px;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;}
.banner b{font-size:16px;color:var(--teks);letter-spacing:-.2px;} .banner span{font-size:13px;color:var(--teks2);display:block;margin-top:2px;}
.banner .rp{font-size:22px;font-weight:700;color:#B42318;white-space:nowrap;}
.ik{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;}
.ic{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.ic-t{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.ic-n{font-size:14px;font-weight:600;color:var(--teks);margin-top:4px;}
.ic-v{font-size:26px;font-weight:700;letter-spacing:-.4px;color:var(--teks);margin:4px 0 2px;white-space:nowrap;font-variant-numeric:tabular-nums;}
.ic-v small{font-size:13px;font-weight:600;color:var(--teks2);margin-left:4px;}
.ic-v.kosong{font-size:14px;font-weight:600;color:var(--teks2);letter-spacing:0;white-space:normal;}
.ic-bar{height:5px;background:#E6ECF2;border-radius:3px;overflow:hidden;margin:8px 0 4px;position:relative;}
.ic-bar>div{height:100%;background:var(--a);border-radius:3px;}
.ic-s{font-size:12px;color:var(--teks2);line-height:1.5;}
.chip{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 9px;border-radius:6px;margin-top:4px;}
.chip.ok{background:#E3F6EA;color:#13783A;} .chip.pr{background:#FEF3DC;color:#B45309;} .chip.nl{background:#EEF2F6;color:#5B6F82;}
.zn{display:grid;grid-template-columns:1fr 1fr;gap:16px;} @media(max-width:900px){.zn{grid-template-columns:1fr;}}
.zc{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a);border-radius:10px;box-shadow:var(--bayang);padding:16px 20px;}
.zc-h{display:flex;justify-content:space-between;align-items:center;gap:8px;}
.zc-h b{font-size:20px;color:var(--teks);letter-spacing:-.3px;}
.zc-n{font-size:12px;color:var(--teks2);margin-top:2px;}
.sl{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:8px;}
@media(max-width:1100px){.sl{grid-template-columns:repeat(2,1fr);}}
.sc{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.sc-t{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.sc-v{font-size:14px;font-weight:600;color:var(--teks);margin-top:6px;word-break:break-word;}
.sc-v a{color:#0B5394;text-decoration:none;} .sc-v a:hover{text-decoration:underline;}
.tg{display:flex;flex-wrap:wrap;gap:8px;margin-top:2px;}
.tg span{background:#EEF2F6;border:1px solid var(--garis);color:var(--teks);font-size:12.5px;font-weight:600;padding:5px 12px;border-radius:999px;}

/* ---- tampilan presentasi (slide) ---- */
.sd{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--navy);border-radius:10px;box-shadow:var(--bayang);
  padding:24px 32px;min-height:380px;color:var(--teks);margin-bottom:14px;}
.sd-j{font-size:24px;font-weight:700;letter-spacing:-.3px;color:var(--navy);padding-bottom:10px;margin-bottom:14px;border-bottom:2px solid #E6ECF2;}
.sd-p{font-size:15px;line-height:1.65;margin:0 0 10px;color:#334155;} .sd-p.b{font-weight:700;color:var(--teks);}
.sd ul.sd-l{margin:0 0 12px 20px;padding:0;} .sd ul.sd-l li{font-size:15px;line-height:1.6;margin-bottom:6px;color:#334155;}
.sd-pn{max-height:560px !important;}
.sd-i{display:block;max-width:100%;max-height:360px;object-fit:contain;margin:6px auto 14px;border-radius:6px;}
.sd .rt-wrap{margin:6px 0 14px;}
.sd-cap{font-size:11.5px;color:var(--teks2);margin:-6px 0 12px;}
.sd-nav{text-align:center;font-size:13px;font-weight:600;color:var(--teks2);padding-top:6px;}
.sd-dot{display:flex;justify-content:center;flex-wrap:wrap;gap:6px;margin:4px 0 2px;}
.sd-dot i{width:8px;height:8px;border-radius:50%;background:#D5DEE7;display:block;} .sd-dot i.on{background:var(--navy);width:22px;border-radius:5px;}
/* ---- animasi halus ---- */
@keyframes naik{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes isi{from{transform:scaleX(0);}to{transform:scaleX(1);}}
@keyframes denyut{0%{box-shadow:0 0 0 0 rgba(180,35,24,.30);}70%{box-shadow:0 0 0 12px rgba(180,35,24,0);}100%{box-shadow:0 0 0 0 rgba(180,35,24,0);}}
.ph,.sj{animation:naik .55s cubic-bezier(.2,.7,.2,1) both;}
.banner{animation:naik .55s .08s cubic-bezier(.2,.7,.2,1) both,denyut 2.4s 1.2s ease-out 2;}
.ic,.zc,.sc{animation:naik .6s cubic-bezier(.2,.7,.2,1) both;transition:transform .25s ease,box-shadow .25s ease;}
.ic:hover,.zc:hover,.sc:hover{transform:translateY(-4px);box-shadow:0 10px 24px rgba(11,40,70,.12);}
.ik .ic:nth-child(1),.zn .zc:nth-child(1),.sl .sc:nth-child(1){animation-delay:.15s;}
.ik .ic:nth-child(2),.zn .zc:nth-child(2),.sl .sc:nth-child(2){animation-delay:.28s;}
.ik .ic:nth-child(3),.sl .sc:nth-child(3){animation-delay:.41s;}
.sl .sc:nth-child(4){animation-delay:.54s;} .sl .sc:nth-child(5){animation-delay:.67s;}
.ic-bar>div{transform-origin:left;animation:isi 1.1s .5s cubic-bezier(.2,.7,.2,1) both;}
.chip{animation:naik .5s .9s both;}
.tg span{animation:naik .5s 1s both;transition:transform .2s ease,background .2s ease;}
.tg span:hover{transform:translateY(-2px);background:#E1E8EF;}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;}}
/* ===== Sidebar disamakan dengan Home ===== */
[data-testid="stSidebarNav"] { display: none !important; }
[data-testid="stSidebar"] { background: #082F50; border-right: 1px solid rgba(255,255,255,.06); }
[data-testid="stSidebar"] a { border-radius: 6px !important; padding: 7px 10px !important; font-weight: 500; font-size: 13.5px; }
[data-testid="stSidebar"] a:hover { background: #174D73 !important; }
[data-testid="stSidebar"] p strong { font-size: 11px; letter-spacing: .8px; opacity: .75; }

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
/* kartu indikator, zona, saluran */
.stApp .ic,.stApp .zc,.stApp .sc{position:relative;overflow:hidden;}
.stApp .ic:hover,.stApp .zc:hover,.stApp .sc:hover{box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .ic::before,.stApp .zc::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--a) 0%,var(--a) 38%,rgba(255,255,255,0) 100%);}
.stApp .sc::before{content:"";position:absolute;left:0;top:0;right:0;height:3px;background:linear-gradient(90deg,#1687C9 0%,#0B3A5C 55%,rgba(11,58,92,0) 100%);}
.stApp .ic-v:not(.kosong){background:linear-gradient(180deg,#082F50 25%,#1687C9 150%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .ic-v:not(.kosong) small{-webkit-text-fill-color:#5B6F82;}
.stApp .zc-h b{background:linear-gradient(180deg,#082F50 25%,var(--a) 170%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .ic-bar{box-shadow:inset 0 1px 2px rgba(15,42,67,.08);}
.stApp .ic-bar>div{background:linear-gradient(90deg,var(--a) 0%,color-mix(in srgb,var(--a) 62%,#ffffff) 100%) !important;}
.stApp .chip.ok{background:linear-gradient(180deg,#E9F8EF,#D6F0DF);} .stApp .chip.pr{background:linear-gradient(180deg,#FEF6E4,#FBE8C2);} .stApp .chip.nl{background:linear-gradient(180deg,#F4F7FA,#E6EDF4);}
.stApp .tg span{background:linear-gradient(180deg,#FFFFFF,#EAF1F8);box-shadow:0 1px 2px rgba(15,42,67,.06);}
.stApp .tg span:hover{background:linear-gradient(180deg,#F2F8FE,#DCEBF8);border-color:#8DBDE3;}
/* spanduk gratis */
.stApp .banner{background:linear-gradient(135deg,#FFFFFF 0%,#FFF6F5 100%) !important;}
.stApp .banner .rp{background:linear-gradient(180deg,#B42318 20%,#E4572E 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
/* slide presentasi */
.stApp .sd-j{background:linear-gradient(180deg,#0B3A5C 30%,#1687C9 160%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .sd-dot i.on{background:linear-gradient(90deg,#0B3A5C,#1687C9);}
.stApp .ph-t,.stApp .sj{animation-fill-mode:both;}
/* panel: kaca putih bergradien + kedalaman */
.stApp .ic,.stApp .zc,.stApp .sc,.stApp .sd,.stApp .banner,.stApp .cerita,.stApp .rt-wrap,.stApp .foot-p,.stApp .notis{
  background-image:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%);
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38);}
.stApp .banner{background-image:linear-gradient(135deg,#FFFFFF 0%,#FFF6F5 100%);}
.stApp .cerita{border-left:4px solid #1687C9;}
.stApp table.rt th{background:linear-gradient(180deg,#F8FAFC 0%,#EFF4F9 100%) !important;}
.stApp table.rt tbody tr{transition:background .15s;}
.stApp table.rt tbody tr:hover td{background:#F2F8FD;}
.stApp [data-testid="stExpander"] details{background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%);border-radius:12px;box-shadow:0 1px 2px rgba(15,42,67,.05),0 14px 28px -22px rgba(15,42,67,.35);}
.stApp [data-testid="stExpander"] summary:hover{background:#F2F8FD;}
/* tombol */
.stApp button[kind="secondary"],.stApp [data-testid="stDownloadButton"] button{background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover:not(:disabled),.stApp [data-testid="stDownloadButton"] button:hover{background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp button[kind="primary"]{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 8px 18px -10px rgba(22,135,201,.8);}
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. SIDEBAR
# =====================================================
with st.sidebar:

    st.markdown("""<style>[data-testid="stSidebarUserContent"]{padding-bottom:16px !important;}[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]{gap:clamp(.25rem,.7vh,.5rem);}[data-testid="stSidebarContent"]{overflow-x:hidden;}@media (min-width:769px){.stApp section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{margin-top:-48px !important;}}@media (max-width:768px){[data-testid="stSidebarUserContent"]{margin-top:0 !important;padding-top:8px !important;}}</style>""", unsafe_allow_html=True)

    @st.cache_data(show_spinner=False)
    def _logo_sipanda_b64(path_str):
        try:
            from io import BytesIO
            from PIL import Image, ImageChops
            _im = Image.open(path_str).convert("RGBA")
            _bg = Image.new("RGBA", _im.size, (255, 255, 255, 255))
            _kotak = ImageChops.difference(Image.alpha_composite(_bg, _im).convert("RGB"),
                                           Image.new("RGB", _im.size, (255, 255, 255))).getbbox()
            if _kotak:
                _im = _im.crop(_kotak)
            _buf = BytesIO()
            _im.save(_buf, format="PNG")
            return base64.b64encode(_buf.getvalue()).decode()
        except Exception:
            return base64.b64encode(Path(path_str).read_bytes()).decode()

    _lg = None
    _akar_logo = Path(__file__).resolve().parent.parent
    for _fd in (_akar_logo, _akar_logo / "logo", _akar_logo / "assets", _akar_logo / "data"):
        # nama berkas dicocokkan tanpa membedakan huruf besar/kecil (SIPANDA.png di GitHub/Linux tetap ketemu)
        try:
            _isi_fd = sorted(_fd.iterdir()) if _fd.is_dir() else []
        except OSError:
            _isi_fd = []
        for _p in _isi_fd:
            if _lg is None and _p.is_file() and _p.name.lower() in ("sipanda.png", "sipanda.jpg", "sipanda.jpeg", "sipanda.webp"):
                _lg = _logo_sipanda_b64(str(_p))
    _img_logo = (
        '<div style="flex:none;width:46px;height:46px;border-radius:11px;background:#FFFFFF;display:flex;align-items:center;justify-content:center;box-shadow:0 1px 4px rgba(0,0,0,.25);">'
        f'<img src="data:image/png;base64,{_lg}" alt="SIPANDA" style="width:34px;height:34px;object-fit:contain;display:block;"></div>'
        if _lg else ""
    )
    st.markdown(
        '<div style="padding:8px 2px 10px;display:flex;align-items:center;gap:12px;">' + _img_logo +
        '<div style="min-width:0;"><div style="font-size:18px;font-weight:700;color:#FFFFFF;letter-spacing:.5px;line-height:1.25;">SIPANDA</div>'
        '<div style="font-size:13px;font-weight:500;color:#A9C4DA;margin-top:4px;letter-spacing:.2px;">Dashboard Kinerja APBN</div></div></div>',
        unsafe_allow_html=True)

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
    HALAMAN_INI = "Anti Korupsi"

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


# ---- Batas dan pemeriksaan berkas unggahan (admin) ----
BATAS_PPT_MB, BATAS_DOK_MB, BATAS_VIDEO_MB = 25, 15, 100
BATAS_SLIDE = 300
AUTO_DETIK = 8              # lama tiap slide tampil sebelum berpindah otomatis (detik)
_TIPE_GAMBAR_OK = ("image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp")
_MAGIC = {
    ".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"), ".pdf": (b"%PDF",), ".docx": (b"PK\x03\x04",), ".pptx": (b"PK\x03\x04",), ".xlsx": (b"PK\x03\x04",),
}


def nama_aman(nama):
    """Nama berkas aman: tanpa folder, tanpa titik di depan, karakter dibatasi, panjang dibatasi."""
    n = Path(str(nama).replace("\\", "/")).name
    n = re.sub(r"[^\w.\- ]", "_", n).lstrip(". ").strip()
    return n[:100] if n else ""


def zip_wajar(isi):
    """Tolak ZIP (pptx/docx) yang berpotensi bom dekompresi: terlalu banyak berkas atau terlalu besar saat dibuka."""
    try:
        with zipfile.ZipFile(BytesIO(isi)) as z:
            info = z.infolist()
            return len(info) <= 5000 and sum(i.file_size for i in info) <= 400 * 1024 * 1024
    except Exception:
        return False


def cek_berkas(nama, isi, batas_mb):
    """Kembalikan (aman, alasan). Memeriksa ukuran, ekstensi, tanda awal berkas (magic bytes), dan bom ZIP."""
    if len(isi) > batas_mb * 1024 * 1024:
        return False, f"lebih dari {batas_mb} MB"
    eks = Path(nama).suffix.lower()
    if eks == ".webp":
        ok = isi[:4] == b"RIFF" and isi[8:12] == b"WEBP"
    elif eks == ".mp4":
        ok = isi[4:8] == b"ftyp"
    elif eks in _MAGIC:
        ok = any(isi.startswith(m) for m in _MAGIC[eks])
    else:
        return False, "jenis berkas tidak diizinkan"
    if not ok:
        return False, "isi berkas tidak sesuai ekstensinya"
    if eks in (".docx", ".pptx", ".xlsx") and not zip_wajar(isi):
        return False, "struktur arsip tidak wajar"
    return True, ""


def ke_angka(v):
    """Baca angka dari teks: '3,65', '3.65', '87%', '1.250', '87,5 %'. Kosong -> NaN."""
    if v is None:
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = re.sub(r"[^\d,.\-]", "", str(v).strip())
    if s in ("", "-", ",", "."):
        return np.nan
    if "," in s and "." in s:            # 1.250,50 -> 1250.50
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:                       # 3,65 -> 3.65
        s = s.replace(",", ".")
    elif s.count(".") > 1:               # 1.250.000 -> ribuan
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return np.nan


def angka_id(v, maks_desimal=2):
    if pd.isna(v):
        return "-"
    teks = f"{v:,.{maks_desimal}f}".rstrip("0").rstrip(".") if maks_desimal else f"{v:,.0f}"
    return teks.replace(",", "X").replace(".", ",").replace("X", ".")


def teks_atau_kosong(v):
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip().lower() in ("nan", "none") else str(v).strip()


def cari_kolom(df, kandidat):
    peta = {str(c).strip().lower(): c for c in df.columns}
    for k in kandidat:
        if k.lower() in peta:
            return peta[k.lower()]
    return None


def kelompok(kategori):
    k = str(kategori).lower()
    if "zona" in k or "wbk" in k or "wbbm" in k:
        return "zona"
    if "kepuasan" in k:
        return "kepuasan"
    if "survei" in k or "korupsi" in k or "spi" in k:
        return "korupsi"
    if "integritas" in k or "indeks" in k:
        return "indeks"
    return "lain"


def status_kelas(teks):
    t = str(teks).lower()
    if any(x in t for x in ("ditetapkan", "predikat", "meraih", "lulus", "tercapai", "sudah", "memperoleh")):
        return "ok"
    if any(x in t for x in ("proses", "usul", "persiapan", "pembangunan", "evaluasi", "menunggu", "sedang")):
        return "pr"
    return "nl"


def kartu_indikator(r, warna):
    nilai, skala, target = r["nilai"], r["skala"], r["target"]
    satuan = r["satuan"]
    judul = esc(r["kategori"] or "Indikator")
    nama = esc(r["indikator"])
    if pd.isna(nilai):
        isi = '<div class="ic-v kosong">Data belum diisi</div>'
        bar = ""
        sub = esc(r["keterangan"]) if r["keterangan"] else ""
    else:
        satuan_html = f"<small>{esc(satuan)}</small>" if satuan else ""
        isi = f'<div class="ic-v">{angka_id(nilai)}{satuan_html}</div>'
        penuh = skala if pd.notna(skala) and skala > 0 else (100.0 if satuan.strip() == "%" else np.nan)
        bar, sub = "", []
        if pd.notna(penuh):
            bar = f'<div class="ic-bar"><div style="width:{min(max(nilai / penuh * 100, 0), 100):.1f}%"></div></div>'
            sub.append(f"skala 0 – {angka_id(penuh)}")
        chip = ""
        if pd.notna(target):
            sub.append(f"target {angka_id(target)}")
            chip = (f'<span class="chip ok">Target tercapai</span>' if nilai >= target
                    else f'<span class="chip pr">Di bawah target</span>')
        if r["tahun"]:
            sub.append(f"tahun {esc(r['tahun'])}")
        sub = " · ".join(sub)
        if r["keterangan"]:
            sub += (("<br>" if sub else "") + esc(r["keterangan"]))
        sub += ("<br>" + chip) if chip else ""
    return (f'<div class="ic" style="--a:{warna}"><div class="ic-t">{judul}</div><div class="ic-n">{nama}</div>{isi}{bar}'
            f'<div class="ic-s">{sub}</div></div>')


def tampil_kelompok(judul, keterangan, baris, warna, kosong_teks):
    st.markdown(f'<div class="sj">{judul}</div>', unsafe_allow_html=True)
    if baris.empty:
        st.markdown(f'<div class="notis">{kosong_teks}</div>', unsafe_allow_html=True)
        return
    st.markdown('<div class="ik">' + "".join(kartu_indikator(r, warna) for _, r in baris.iterrows()) + '</div>',
                unsafe_allow_html=True)


# =====================================================
# 4B. PEMBACA PRESENTASI (PPTX)
# =====================================================
def _paket_pptx():
    try:
        import pptx  # noqa: F401
        return True
    except ImportError:
        return False


def _tipe(s):
    try:
        return int(s.shape_type) if s.shape_type is not None else None
    except Exception:
        return None


def _semua_bentuk(bentuk):
    for s in bentuk:
        if _tipe(s) == 6:      # GROUP
            yield from _semua_bentuk(s.shapes)
        else:
            yield s


def _urut_alami(nama):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", nama)]


def daftar_slide_gambar():
    if not DIR_SLIDE.is_dir():
        return []
    return sorted([f for f in DIR_SLIDE.iterdir() if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg")],
                  key=lambda f: _urut_alami(f.name))


def presentasi_aktif():
    """'ppt' atau 'gambar' (yang paling baru diunggah bila keduanya ada), None bila belum ada."""
    gambar = daftar_slide_gambar()
    ada_ppt = FILE_PPT.is_file()
    if ada_ppt and gambar:
        return "ppt" if FILE_PPT.stat().st_mtime >= max(f.stat().st_mtime for f in gambar) else "gambar"
    return "ppt" if ada_ppt else ("gambar" if gambar else None)


@st.cache_data(show_spinner="Membaca gambar slide...")
def baca_slide_gambar(kunci):
    """Tiap gambar JPG jadi satu slide. `kunci` = tuple (nama, waktu ubah) supaya cache ikut berubah bila gambar diganti."""
    import base64 as _b
    hasil = []
    for n, (nama, _) in enumerate(kunci, 1):
        f = DIR_SLIDE / nama
        try:
            isi = f.read_bytes()
        except OSError:
            continue
        if not (isi.startswith(b"\xff\xd8\xff") and len(isi) < 8_000_000):
            continue
        hasil.append({"no": n, "judul": "", "nama": Path(nama).stem.split("_", 1)[-1],
                      "blok": [("gambar", "data:image/jpeg;base64," + _b.b64encode(isi).decode())],
                      "catatan": "", "penuh": True})
    return hasil


@st.cache_data(show_spinner="Membaca presentasi...")
def baca_ppt(path_str, mtime):
    """Baca isi file PowerPoint: judul, teks, tabel, gambar, dan data grafik tiap slide."""
    import base64 as _b
    from pptx import Presentation
    prs = Presentation(path_str)
    hasil = []
    for n, slide in enumerate(prs.slides, 1):
        judul, id_judul = "", None
        try:
            if slide.shapes.title is not None and slide.shapes.title.has_text_frame:
                judul = slide.shapes.title.text_frame.text.strip()
                id_judul = slide.shapes.title.shape_id
        except Exception:
            pass
        daftar = sorted(_semua_bentuk(slide.shapes), key=lambda s: ((s.top or 0) // 91440, s.left or 0))
        blok = []
        for s in daftar:
            if s.shape_id == id_judul:
                continue
            try:
                if getattr(s, "has_table", False) and s.has_table:
                    baris = [[c.text.strip() for c in r.cells] for r in s.table.rows]
                    if baris:
                        blok.append(("tabel", baris))
                    continue
                if getattr(s, "has_chart", False) and s.has_chart:
                    ch = s.chart
                    kat = [str(k) for k in ch.plots[0].categories]
                    seri = [(str(x.name), list(x.values)) for x in ch.plots[0].series]
                    baris = [["Kategori"] + [x[0] for x in seri]]
                    for i, k in enumerate(kat):
                        baris.append([k] + [("" if i >= len(x[1]) or x[1][i] is None else angka_id(float(x[1][i]))) for x in seri])
                    blok.append(("grafik", baris))
                    continue
                if _tipe(s) == 13 or hasattr(s, "image"):
                    img = s.image
                    if (img.ext.lower() in ("png", "jpg", "jpeg", "gif", "webp", "bmp") and len(img.blob) < 6_000_000
                            and str(img.content_type).lower() in _TIPE_GAMBAR_OK):
                        blok.append(("gambar", f"data:{img.content_type};base64," + _b.b64encode(img.blob).decode()))
                    continue
            except Exception:
                pass
            if getattr(s, "has_text_frame", False) and s.has_text_frame:
                paras = []
                for p in s.text_frame.paragraphs:
                    tx = "".join(r.text for r in p.runs).strip() or p.text.strip()
                    if tx:
                        tebal = bool(p.runs) and all(bool(r.font.bold) for r in p.runs)
                        paras.append((p.level, tx, tebal))
                if paras:
                    blok.append(("teks", paras))
        if not judul and blok and blok[0][0] == "teks" and len(blok[0][1]) == 1 and len(blok[0][1][0][1]) <= 90:
            judul = blok[0][1][0][1]
            blok = blok[1:]
        catatan = ""
        try:
            if slide.has_notes_slide:
                catatan = slide.notes_slide.notes_text_frame.text.strip()
        except Exception:
            pass
        hasil.append({"no": n, "judul": judul, "blok": blok, "catatan": catatan})
    return hasil


def html_tabel(baris):
    kepala = "".join(f"<th>{esc(c)}</th>" for c in baris[0])
    isi = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in baris[1:])
    return f'<div class="rt-wrap"><table class="rt"><thead><tr>{kepala}</tr></thead><tbody>{isi}</tbody></table></div>'


def html_slide(s):
    kelas_img = "sd-i sd-pn" if s.get("penuh") else "sd-i"
    out = [f'<div class="sd-j">{esc(s["judul"])}</div>'] if s["judul"] else []
    for jenis, isi in s["blok"]:
        if jenis == "teks":
            if len(isi) > 1 or isi[0][0] > 0:
                out.append('<ul class="sd-l">' + "".join(
                    f'<li style="margin-left:{lv * 18}px;{"font-weight:700;" if b else ""}">{esc(tx)}</li>' for lv, tx, b in isi) + "</ul>")
            else:
                out.append(f'<p class="sd-p{" b" if isi[0][2] else ""}">{esc(isi[0][1])}</p>')
        elif jenis == "gambar":
            if str(isi).startswith("data:image/") and re.fullmatch(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+", str(isi)):
                out.append(f'<img class="{kelas_img}" src="{esc(isi)}" alt="">')
        elif jenis == "tabel":
            out.append(html_tabel(isi))
        elif jenis == "grafik":
            out.append('<div class="sd-cap">Data grafik</div>' + html_tabel(isi))
    if not out:
        out.append('<p class="sd-p" style="color:#5B6F82">Slide ini tidak berisi teks, tabel, atau gambar yang bisa dibaca.</p>')
    return '<div class="sd">' + "".join(out) + "</div>"


def tabel_indikator_dari_ppt(slides):
    """Tabel di presentasi yang judul kolomnya memuat Kategori dan Indikator dipakai sebagai data kartu indikator."""
    bagian = []
    for s in slides:
        for jenis, isi in s["blok"]:
            if jenis != "tabel" or len(isi) < 2:
                continue
            kepala = [c.strip() for c in isi[0]]
            if any(k.lower() == "kategori" for k in kepala) and any(k.lower() == "indikator" for k in kepala):
                lebar = len(kepala)
                bagian.append(pd.DataFrame([(r + [""] * lebar)[:lebar] for r in isi[1:]], columns=kepala))
    return pd.concat(bagian, ignore_index=True) if bagian else pd.DataFrame()


def contoh_pptx():
    """Berkas PPT contoh: satu slide judul, satu slide teks, dan satu slide tabel indikator."""
    from io import BytesIO
    from pptx import Presentation
    from pptx.util import Inches
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[0])
    s.shapes.title.text = "Anti Korupsi dan Integritas Layanan"
    s.placeholders[1].text = "KPPN Lhokseumawe"
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Komitmen Kami"
    s.placeholders[1].text_frame.text = "Seluruh layanan KPPN tanpa biaya (gratis)"
    s.placeholders[1].text_frame.add_paragraph().text = "Tolak dan laporkan gratifikasi"
    s = p.slides.add_slide(p.slide_layouts[5])
    s.shapes.title.text = "Indikator Integritas"
    baris = [["Kategori", "Indikator", "Nilai", "Skala Maks", "Target", "Satuan", "Keterangan", "Tahun"],
             ["Indeks Integritas", "Indeks Integritas Layanan", "", "4", "", "", "", ""],
             ["Survei Kepuasan", "Indeks Kepuasan Masyarakat", "", "100", "", "%", "", ""],
             ["Zona Integritas", "WBK", "", "", "", "", "", ""],
             ["Zona Integritas", "WBBM", "", "", "", "", "", ""]]
    tb = s.shapes.add_table(len(baris), 8, Inches(0.3), Inches(1.7), Inches(9.4), Inches(2.5)).table
    for i, r in enumerate(baris):
        for j, v in enumerate(r):
            tb.cell(i, j).text = v
    buf = BytesIO()
    p.save(buf)
    return buf.getvalue()


def tampil_presentasi():
    if presentasi_aktif() == "gambar":
        slides = baca_slide_gambar(tuple((f.name, f.stat().st_mtime) for f in daftar_slide_gambar()))
    elif not _paket_pptx():
        if ADMIN:
            st.markdown('<div class="notis">Paket <b>python-pptx</b> belum terpasang, jadi presentasi belum bisa dibaca. '
                        'Tambahkan baris <b>python-pptx</b> ke requirements.txt, lalu restart Streamlit.</div>', unsafe_allow_html=True)
        return []
    try:
        if presentasi_aktif() != "gambar":
            slides = baca_ppt(str(FILE_PPT), FILE_PPT.stat().st_mtime)
    except Exception as e:
        if ADMIN:
            st.error(f"Presentasi tidak bisa dibaca: {e}")
        return []
    if not slides:
        if ADMIN:
            st.markdown('<div class="notis">Presentasi tidak memiliki slide.</div>', unsafe_allow_html=True)
        return []
    n = len(slides)
    st.session_state.setdefault("ak_auto", True)          # slide berpindah otomatis begitu presentasi tampil
    st.session_state.setdefault("ak_detik", AUTO_DETIK)
    st.session_state.setdefault("ak_ganti", time.time())

    def _catat_ganti():
        st.session_state["ak_ganti"] = time.time()         # hitungan mundur slide berikutnya dimulai ulang

    def ke(i):
        st.session_state["ak_idx"] = max(0, min(n - 1, i))
        st.session_state["ak_loncat"] = st.session_state["ak_idx"]
        _catat_ganti()

    def dari_pilihan():
        st.session_state["ak_idx"] = st.session_state["ak_loncat"]
        _catat_ganti()

    def putar_jeda():
        st.session_state["ak_auto"] = not st.session_state["ak_auto"]
        _catat_ganti()

    detik = int(st.session_state["ak_detik"])

    def tayang():
        # Bila mode putar aktif dan waktunya sudah tiba, pindah ke slide berikutnya (setelah slide terakhir kembali ke awal).
        if n > 1 and st.session_state["ak_auto"] and time.time() - st.session_state["ak_ganti"] >= detik - 0.3:
            st.session_state["ak_idx"] = (st.session_state.get("ak_idx", 0) + 1) % n
            st.session_state["ak_loncat"] = st.session_state["ak_idx"]
            _catat_ganti()
        idx = max(0, min(n - 1, st.session_state.get("ak_idx", 0)))
        st.session_state["ak_idx"] = idx
        st.session_state.setdefault("ak_loncat", idx)
        s = slides[idx]
        st.markdown(html_slide(s), unsafe_allow_html=True)
        k1, k2, k3, k4 = st.columns([1, 1, 3, 1])
        k1.button("Sebelumnya", key="ak_prev", disabled=idx == 0, on_click=ke, args=(idx - 1,), use_container_width=True)
        if n > 1:
            k2.button("Jeda" if st.session_state["ak_auto"] else "Putar", key="ak_pj", on_click=putar_jeda,
                      use_container_width=True)
        k4.button("Berikutnya", key="ak_next", disabled=idx >= n - 1, on_click=ke, args=(idx + 1,), use_container_width=True)
        status = "" if n < 2 else (f" · berpindah otomatis tiap {detik} detik" if st.session_state["ak_auto"] else " · dijeda")
        k3.markdown(f'<div class="sd-nav">Slide {idx + 1} dari {n}{status}</div>', unsafe_allow_html=True)
        if n <= 40:
            st.markdown('<div class="sd-dot">' + "".join(f'<i class="{"on" if i == idx else ""}"></i>' for i in range(n)) + '</div>',
                        unsafe_allow_html=True)
        if ADMIN:     # daftar slide dan catatan pembicara hanya untuk admin
            with st.expander("Daftar slide dan catatan"):
                st.selectbox("Loncat ke slide", list(range(n)), key="ak_loncat", on_change=dari_pilihan,
                             format_func=lambda i: f"{i + 1}. {slides[i]['judul'] or slides[i].get('nama') or '(tanpa judul)'}")
                if s["catatan"]:
                    st.markdown('<div class="cerita"><h4>Catatan pembicara</h4>' + esc(s["catatan"]).replace("\n", "<br>") + "</div>",
                                unsafe_allow_html=True)

    if n > 1 and hasattr(st, "fragment"):
        # Hanya bagian slide yang dimuat ulang berkala, bukan seluruh halaman.
        st.fragment(run_every=max(2.0, detik / 2))(tayang)()
        if ADMIN:     # pengaturan kecepatan hanya terlihat oleh admin
            st.number_input("Detik per slide (putar otomatis)", min_value=3, max_value=60, step=1, key="ak_detik")
    else:
        tayang()
    return slides


# Pengguna biasa hanya melihat isi yang diunggah admin; petunjuk dan pesan kosong hanya untuk admin.
periksa_sesi_admin()   # sesi admin berakhir otomatis: 30 menit tanpa aktivitas atau 8 jam sejak masuk
ADMIN = bool(st.session_state.get("admin_ok"))

# =====================================================
# 5. HEADER DAN PESAN UTAMA
# =====================================================
tampilkan_header()

st.markdown("""
<div class="ph">
  <div>
    <div class="ph-k">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="ph-t">Anti Korupsi dan Integritas Layanan</div>
    <div class="ph-s">Indeks integritas, zona integritas WBK/WBBM, hasil survei, dan saluran pengaduan</div>
  </div>
</div>
""", unsafe_allow_html=True)

_slot_banner = st.empty()   # diisi nanti, hanya bila admin sudah mengunggah isi
_HTML_BANNER = """
<div class="banner">
  <div><b>Seluruh layanan kami tanpa biaya (gratis)</b><span>Tolak dan laporkan gratifikasi melalui saluran pengaduan di bawah.</span></div>
  <div class="rp">Rp0,-</div>
</div>
"""

# =====================================================
# 5B. PRESENTASI (dibaca dari file PowerPoint yang diunggah)
# =====================================================
SLIDES = []
if presentasi_aktif():
    st.markdown('<div class="sj">Presentasi</div>', unsafe_allow_html=True)
    SLIDES = tampil_presentasi()

# =====================================================
# 6. DATA INTEGRITAS
# =====================================================
def valid(d):
    return (d is not None and not d.empty and cari_kolom(d, ["Kategori"]) is not None
            and cari_kolom(d, ["Indikator"]) is not None)


def baca_tabel(sumber, nama):
    """Baca CSV atau Excel menjadi DataFrame dengan nama kolom bersih."""
    if str(nama).lower().endswith((".xlsx", ".xls")):
        d = pd.read_excel(sumber)
    else:
        try:
            d = pd.read_csv(sumber, encoding="utf-8-sig", sep=None, engine="python")
        except Exception:
            if hasattr(sumber, "seek"):
                sumber.seek(0)
            d = pd.read_csv(sumber, encoding="latin-1", sep=None, engine="python")
    d.columns = [str(c).strip() for c in d.columns]
    return d


KOLOM_INDIKATOR = ["Kategori", "Indikator", "Nilai", "Skala Maks", "Target", "Satuan", "Keterangan", "Tahun"]


def tabel_indikator_dari_excel(isi, nama):
    """Baca Excel atau CSV unggahan admin. Judul kolom dicari otomatis (boleh tidak di baris pertama dan di sheet mana saja).
    Mengembalikan (DataFrame berkolom KOLOM_INDIKATOR, nama sheet) atau (None, alasan)."""
    mentah = {}
    if str(nama).lower().endswith(".csv"):
        try:
            mentah["CSV"] = pd.read_csv(BytesIO(isi), header=None, dtype=str, encoding="utf-8-sig", sep=None, engine="python")
        except Exception:
            mentah["CSV"] = pd.read_csv(BytesIO(isi), header=None, dtype=str, encoding="latin-1", sep=None, engine="python")
    else:
        xl = pd.ExcelFile(BytesIO(isi))
        for sh in xl.sheet_names[:30]:
            try:
                mentah[sh] = pd.read_excel(xl, sheet_name=sh, header=None, dtype=str, nrows=5001)
            except Exception:
                continue
    for sh, m in mentah.items():
        m = m.dropna(how="all").reset_index(drop=True)
        for i in range(min(len(m), 40)):
            kec = [str(x).strip().lower() if pd.notna(x) else "" for x in m.iloc[i].tolist()]
            if "kategori" in kec and "indikator" in kec:
                d = m.iloc[i + 1:].copy()
                d.columns = [str(x).strip() if pd.notna(x) else f"kolom{j}" for j, x in enumerate(m.iloc[i].tolist())]
                d = d.dropna(how="all")
                hasil = pd.DataFrame(index=d.index)
                for k in KOLOM_INDIKATOR:
                    c = cari_kolom(d, [k] + (["Skala"] if k == "Skala Maks" else []))
                    hasil[k] = d[c].map(lambda v: re.sub(r"\s+", " ", str(v)).strip() if pd.notna(v) else "") if c else ""
                hasil["Tahun"] = hasil["Tahun"].map(lambda v: re.sub(r"\.0+$", "", v))
                hasil = hasil[hasil["Indikator"] != ""].reset_index(drop=True)
                # buang sisa kode HTML pada teks
                hasil = hasil.apply(lambda col: col.map(lambda v: re.sub(r"<[^>]*>", "", v)))
                if not hasil.empty:
                    return hasil, sh
    return None, "tidak ditemukan baris judul dengan kolom Kategori dan Indikator"


def contoh_excel():
    """Berkas Excel contoh untuk diisi admin."""
    contoh = pd.DataFrame([
        ["Indeks Integritas", "Indeks Integritas Layanan", "", "4", "", "", "", ""],
        ["Survei Kepuasan", "Indeks Kepuasan Masyarakat", "", "100", "", "%", "", ""],
        ["Survei Anti Korupsi", "Survei Penilaian Integritas (SPI)", "", "100", "", "", "", ""],
        ["Zona Integritas", "WBK", "", "", "", "", "", ""],
        ["Zona Integritas", "WBBM", "", "", "", "", "", ""],
    ], columns=KOLOM_INDIKATOR)
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        contoh.to_excel(w, sheet_name="ANTI KORUPSI", index=False)
    return buf.getvalue()


# Prioritas: file yang diunggah lewat halaman ini, lalu Google Sheets.
df = pd.DataFrame()
SUMBER_DATA = ""
if sumber_data is not None and sumber_data(SHEET_INTEGRITAS) != "Google Sheets":
    # Data yang diunggah admin dari Excel (tersimpan di Supabase atau file server) dipakai lebih dulu.
    _d_unggah = get_data(SHEET_INTEGRITAS)
    if valid(_d_unggah):
        df, SUMBER_DATA = _d_unggah, "Excel unggahan admin"
if not valid(df) and SLIDES:
    df = tabel_indikator_dari_ppt(SLIDES)
    SUMBER_DATA = "presentasi PPT" if not df.empty else ""
if not valid(df) and FILE_LOKAL.is_file():
    try:
        df = baca_tabel(FILE_LOKAL, FILE_LOKAL.name)
        SUMBER_DATA = "file unggahan"
    except Exception:
        df = pd.DataFrame()
if not valid(df):
    # Google mengembalikan sheet PERTAMA bila nama sheet tidak ada, jadi sheet dipakai hanya bila kolomnya cocok.
    df = get_data(SHEET_INTEGRITAS)
    df = df if df is not None else pd.DataFrame()
    SUMBER_DATA = "Google Sheets" if valid(df) else ""

data = pd.DataFrame()
if valid(df):
    kc = {n: cari_kolom(df, [n]) for n in ("Kategori", "Indikator", "Nilai", "Skala Maks", "Target", "Satuan", "Keterangan", "Tahun")}
    data = pd.DataFrame({
        "kategori": df[kc["Kategori"]].apply(teks_atau_kosong),
        "indikator": df[kc["Indikator"]].apply(teks_atau_kosong),
        "nilai": df[kc["Nilai"]].apply(ke_angka) if kc["Nilai"] else np.nan,
        "skala": df[kc["Skala Maks"]].apply(ke_angka) if kc["Skala Maks"] else np.nan,
        "target": df[kc["Target"]].apply(ke_angka) if kc["Target"] else np.nan,
        "satuan": df[kc["Satuan"]].apply(teks_atau_kosong) if kc["Satuan"] else "",
        "keterangan": df[kc["Keterangan"]].apply(teks_atau_kosong) if kc["Keterangan"] else "",
        "tahun": df[kc["Tahun"]].apply(lambda v: re.sub(r"\.0$", "", teks_atau_kosong(v))) if kc["Tahun"] else "",
    })
    data = data[data["indikator"] != ""].copy()
    data["grup"] = data["kategori"].apply(kelompok)

if ADMIN and data.empty and not presentasi_aktif():
    st.markdown(
        f'<div class="notis">Data integritas belum tersedia. Unggah file PowerPoint di bagian admin bawah halaman, atau buat sheet <b>{esc(SHEET_INTEGRITAS)}</b> '
        '(atau file <b>data/ANTI_KORUPSI.csv</b>) dengan kolom <b>Kategori, Indikator, Nilai, Skala Maks, Target, '
        'Satuan, Keterangan, Tahun</b>.</div>', unsafe_allow_html=True)


def ambil(grup):
    return data[data["grup"] == grup] if not data.empty else pd.DataFrame()


_TANPA_INDIKATOR = bool(presentasi_aktif()) and data.empty
if not _TANPA_INDIKATOR:
    # =====================================================
    # 7. INDEKS INTEGRITAS LAYANAN DAN HASIL SURVEI
    # =====================================================
    urutan = [("indeks", "#0B5394"), ("kepuasan", "#B45309"), ("korupsi", "#B42318"), ("lain", "#5B6F82")]
    kartu_all = ""
    for grup, warna in urutan:
        bag = ambil(grup)
        if not bag.empty:
            kartu_all += "".join(kartu_indikator(r, warna) for _, r in bag.iterrows())
    if kartu_all:
        st.markdown('<div class="sj">Indeks integritas layanan dan hasil survei</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="ik">{kartu_all}</div>', unsafe_allow_html=True)
    elif ADMIN:
        st.markdown('<div class="sj">Indeks integritas layanan dan hasil survei</div>', unsafe_allow_html=True)
        st.markdown('<div class="notis">Belum ada indikator. Isi kategori <b>Indeks Integritas</b>, <b>Survei Kepuasan</b>, '
                    'dan <b>Survei Anti Korupsi</b> pada sheet.</div>', unsafe_allow_html=True)

    # =====================================================
    # 8. ZONA INTEGRITAS WBK DAN WBBM
    # =====================================================
    zona = ambil("zona")
    kartu_zona = ""
    for kode, nama, warna in (("WBK", "Wilayah Bebas dari Korupsi", "#0F766E"), ("WBBM", "Wilayah Birokrasi Bersih dan Melayani", "#5B4BB5")):
        cocok = zona[zona["indikator"].str.upper().str.contains(kode)] if not zona.empty else pd.DataFrame()
        if kode == "WBK" and not cocok.empty:
            cocok = cocok[~cocok["indikator"].str.upper().str.contains("WBBM")]
        if cocok.empty:
            chip, nilai_html, ket = '<span class="chip nl">Belum ada data</span>', "", ""
        else:
            r = cocok.iloc[0]
            status = r["keterangan"] or ("Nilai " + angka_id(r["nilai"]) if pd.notna(r["nilai"]) else "Belum ada keterangan")
            chip = f'<span class="chip {status_kelas(status)}">{esc(status)}</span>'
            nilai_html = ""
            ket = []
            if pd.notna(r["nilai"]):
                ket.append(f"Nilai {angka_id(r['nilai'])}{(' ' + esc(r['satuan'])) if r['satuan'] else ''}"
                           + (f" dari target {angka_id(r['target'])}" if pd.notna(r["target"]) else ""))
            if r["tahun"]:
                ket.append(f"Tahun {esc(r['tahun'])}")
            ket = " · ".join(ket)
        kartu_zona += (f'<div class="zc" style="--a:{warna}"><div class="zc-h"><b>{kode}</b>{chip}</div>'
                       f'<div class="zc-n">{nama}</div><div class="ic-s" style="margin-top:8px">{ket}</div></div>')
    if not zona.empty or ADMIN:
        st.markdown('<div class="sj">Zona integritas WBK dan WBBM</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="zn">{kartu_zona}</div>', unsafe_allow_html=True)


# =====================================================
# 9A. DOKUMEN DAN MATERI (hasil unggahan)
# =====================================================
def daftar_dokumen():
    if not DIR_DOK.is_dir():
        return []
    return sorted([f for f in DIR_DOK.iterdir() if f.is_file() and f.suffix.lower() in EKS_DOK], key=lambda f: f.name.lower())


def tampil_dokumen(f):
    eks = f.suffix.lower()
    st.markdown(f'<div class="sh"><b>{esc(f.stem)}</b></div>', unsafe_allow_html=True)
    if eks in EKS_GAMBAR:
        st.image(str(f), use_container_width=True)
    elif eks == ".pdf":
        try:
            st.pdf(str(f), height=620)
        except Exception:
            import base64 as _b64
            _isi = _b64.b64encode(f.read_bytes()).decode()
            st.markdown(f'<iframe sandbox src="data:application/pdf;base64,{_isi}" width="100%" height="620" style="border:1px solid #DDE5EC;border-radius:10px;"></iframe>',
                        unsafe_allow_html=True)
    elif eks == ".docx":
        try:
            import docx as _docx
            _par = [p.text.strip() for p in _docx.Document(str(f)).paragraphs if p.text.strip()]
            st.markdown('<div class="cerita">' + "".join(f"<p style='margin:0 0 8px'>{esc(p)}</p>" for p in _par[:80]) + '</div>',
                        unsafe_allow_html=True)
        except Exception:
            st.markdown('<div class="notis">Pratinjau Word tidak tersedia. Gunakan tombol unduh di bawah.</div>', unsafe_allow_html=True)
    st.download_button("Unduh " + f.name, f.read_bytes(), file_name=f.name, key="dl_" + f.name)


_dok = daftar_dokumen()
# Halaman kosong sampai admin mengunggah sesuatu (PPT, data indikator, dokumen, atau video)
HAS_ISI = bool(presentasi_aktif() or not data.empty or _dok or FILE_VIDEO is not None)
if HAS_ISI:
    _slot_banner.markdown(_HTML_BANNER, unsafe_allow_html=True)
if _dok:
    st.markdown('<div class="sj">Dokumen dan materi</div>', unsafe_allow_html=True)
    for _f in _dok:
        tampil_dokumen(_f)

# =====================================================
# 9B. VIDEO KARTUN
# =====================================================
if FILE_VIDEO is not None:
    st.markdown('<div class="sj">Video singkat: layanan gratis dan tolak gratifikasi</div>', unsafe_allow_html=True)
    _kv1, _kv2, _kv3 = st.columns([1, 3, 1])
    with _kv2:
        try:
            st.video(str(FILE_VIDEO), autoplay=True, muted=True, loop=True)
        except TypeError:          # Streamlit versi lama belum punya autoplay/muted/loop
            st.video(str(FILE_VIDEO))
elif ADMIN:
    st.markdown('<div class="sj">Video singkat: layanan gratis dan tolak gratifikasi</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="notis">Video belum ditemukan. Taruh file <b>{esc(NAMA_VIDEO)}</b> di folder '
        f'<b>{esc(str(_ROOT / "data"))}</b>, lalu muat ulang halaman ini.</div>', unsafe_allow_html=True)

# =====================================================
# 10. SALURAN PENGADUAN
# =====================================================
if HAS_ISI:
    st.markdown('<div class="sj">Saluran pengaduan</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sl">' + "".join(
            f'<div class="sc"><div class="sc-t">{esc(n)}</div><div class="sc-v"><a href="{esc(h)}" target="_blank" rel="noopener">{esc(v)}</a></div></div>'
            for n, v, h in SALURAN) + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="tg">' + "".join(f"<span>{esc(t)}</span>" for t in TAGAR) + '</div>', unsafe_allow_html=True)

# =====================================================
# 10B. PERBARUI DATA (UNGGAH FILE)
# =====================================================
# Bagian ini hanya tampil bila admin sudah masuk (lewat halaman Admin Unggah Data)
if st.session_state.get("admin_ok"):
    st.markdown('<div class="sj">Perbarui data halaman ini</div>', unsafe_allow_html=True)
    TEMPLATE_CSV = (
        "Kategori,Indikator,Nilai,Skala Maks,Target,Satuan,Keterangan,Tahun\n"
        "Indeks Integritas,Indeks Integritas Layanan,,4,,,,\n"
        "Survei Kepuasan,Indeks Kepuasan Masyarakat,,100,,%,,\n"
        "Survei Anti Korupsi,Survei Penilaian Integritas (SPI),,100,,,,\n"
        "Zona Integritas,WBK,,,,,,\n"
        "Zona Integritas,WBBM,,,,,,\n"
    )


    def sandi_admin():
        try:
            return st.secrets.get("ADMIN_PASSWORD", "")
        except Exception:
            return ""


    with st.expander("Unggah data indikator dari Excel (untuk admin)"):
        if simpan_unggahan is None:
            st.error("utils.py di server masih versi lama, jadi unggah Excel belum tersedia. Perbarui utils.py lalu coba lagi.")
        else:
            st.caption(f"Data indikator yang sedang tampil berasal dari: {SUMBER_DATA or 'belum ada'}. "
                       "Isi file Excel (.xlsx) atau CSV dengan kolom Kategori, Indikator, Nilai, Skala Maks, Target, Satuan, Keterangan, Tahun. "
                       "Judul kolom dicari otomatis di sheet dan baris mana pun. Hanya Kategori dan Indikator yang wajib. "
                       "Kotak ini khusus Excel dan CSV. Untuk PDF dan Word pakai kotak \"Unggah dokumen\" di bawahnya; untuk PPT dan JPG pakai kotak \"Unggah presentasi\".")
            st.download_button("Unduh contoh Excel", contoh_excel(), file_name="ANTI_KORUPSI_contoh.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="ak_xl_tpl")
            _mode_x = st.radio("Cara menyimpan", ["Ganti seluruh data", "Tambahkan ke data yang ada"], horizontal=True, key="ak_xl_mode",
                               help="Tambahkan: baris baru ditaruh di bawah data lama (baris yang sama persis tidak dobel). "
                                    "Cocok untuk data tahun baru, asalkan kolom Tahun terisi.")
            _xf = st.file_uploader("File Excel atau CSV data indikator", type=["xlsx", "csv"], key="ak_xl_up")
            if _xf is not None:
                _isi_x = _xf.getvalue()
                if _xf.name.lower().endswith(".xlsx"):
                    _ok_x, _why_x = cek_berkas(_xf.name, _isi_x, 10)
                else:
                    _ok_x, _why_x = (len(_isi_x) <= 10 * 1024 * 1024), "lebih dari 10 MB"
                if not _ok_x:
                    st.error(f"File ditolak: {_why_x}.")
                else:
                    try:
                        _dx, _sh_x = tabel_indikator_dari_excel(_isi_x, _xf.name)
                    except Exception:
                        _dx, _sh_x = None, "file tidak bisa dibaca sebagai Excel atau CSV"
                    if _dx is None:
                        st.error(f"Data tidak terbaca: {_sh_x}. Pakai contoh Excel di atas sebagai acuan judul kolom.")
                    else:
                        st.caption(f"{len(_dx)} baris indikator terbaca dari sheet {_sh_x}.")
                        st.dataframe(_dx.head(30), use_container_width=True, hide_index=True)
                        if st.button("Simpan dan pakai di halaman ini", type="primary", key="ak_xl_simpan"):
                            try:
                                _hasil_x = _dx
                                if _mode_x.startswith("Tambahkan"):
                                    _lama_x = get_data(SHEET_INTEGRITAS)
                                    if valid(_lama_x):
                                        _lama_t = pd.DataFrame({k: (_lama_x[cari_kolom(_lama_x, [k])].map(
                                            lambda v: "" if pd.isna(v) else re.sub(r"\.0+$", "", str(v)).strip())
                                            if cari_kolom(_lama_x, [k]) else "") for k in KOLOM_INDIKATOR})
                                        _hasil_x = pd.concat([_lama_t, _dx], ignore_index=True).drop_duplicates().reset_index(drop=True)
                                simpan_unggahan(SHEET_INTEGRITAS, _hasil_x)
                                st.cache_data.clear()
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menyimpan: {e}")
            if sumber_data(SHEET_INTEGRITAS) != "Google Sheets" and st.button(
                    "Hapus data Excel unggahan (kembali ke Google Sheets atau presentasi)", key="ak_xl_hapus"):
                try:
                    hapus_unggahan(SHEET_INTEGRITAS)
                    st.cache_data.clear()
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal menghapus: {e}")

    with st.expander("Unggah presentasi (PPT atau JPG) atau video (untuk admin)"):
        _sandi = ""   # sudah masuk sebagai admin lewat halaman Admin, tidak perlu sandi lagi
        _boleh = True
        if _sandi:
            _boleh = st.text_input("Kata sandi admin", type="password", key="ak_sandi") == _sandi
            if not _boleh:
                st.caption("Masukkan kata sandi admin untuk membuka fitur unggah.")
        if _boleh:
            st.caption(f"Data indikator yang sedang tampil berasal dari: {SUMBER_DATA or 'belum ada'}. "
                       "Presentasi dibaca langsung dari file PowerPoint; tabel dengan kolom Kategori dan Indikator "
                       "otomatis menjadi kartu indikator.")
            if _paket_pptx():
                st.download_button("Unduh contoh PPT", contoh_pptx(), file_name="ANTI_KORUPSI_contoh.pptx",
                                   mime="application/vnd.openxmlformats-officedocument.presentationml.presentation", key="ak_tpl")
            else:
                st.error("Paket python-pptx belum terpasang. Tambahkan baris python-pptx ke requirements.txt, lalu restart Streamlit.")
            _f = st.file_uploader("File presentasi PowerPoint (.pptx)", type=["pptx"], key="ak_up")
            if _f is not None and _paket_pptx():
                _ok, _why = cek_berkas(_f.name, _f.getvalue(), BATAS_PPT_MB)
                if not _ok:
                    _jml = None
                    st.error(f"File ditolak: {_why}.")
                else:
                    try:
                        from pptx import Presentation
                        _jml = len(Presentation(_f).slides)
                        _f.seek(0)
                        if _jml > BATAS_SLIDE:
                            st.error(f"File ditolak: lebih dari {BATAS_SLIDE} slide.")
                            _jml = None
                    except Exception:
                        _jml = None
                        st.error("File tidak bisa dibaca sebagai presentasi PowerPoint.")
                if _jml is not None:
                    st.caption(f"{_jml} slide terbaca.")
                    if st.button("Pakai presentasi ini", type="primary", key="ak_simpan"):
                        FILE_PPT.parent.mkdir(parents=True, exist_ok=True)
                        FILE_PPT.write_bytes(_f.getvalue())
                        st.cache_data.clear()
                        st.session_state["ak_idx"] = 0
                        st.session_state["ak_loncat"] = 0
                        st.rerun()
            st.markdown("**Atau unggah slide berupa gambar JPG**")
            st.caption("Pilih beberapa gambar sekaligus. Urutan slide mengikuti nama berkas (1.jpg, 2.jpg, 3.jpg ...). "
                       "Gambar yang diunggah menggantikan slide gambar sebelumnya. Presentasi yang paling baru diunggah (PPT atau JPG) yang tampil.")
            _gj = st.file_uploader("Gambar slide (JPG atau JPEG)", type=["jpg", "jpeg"], accept_multiple_files=True, key="ak_jpg_up")
            if _gj:
                _gj = sorted(_gj, key=lambda x: _urut_alami(x.name))
                _ok_g, _tolak_g = [], []
                if len(_gj) > BATAS_SLIDE:
                    st.error(f"Terlalu banyak gambar (maksimal {BATAS_SLIDE}).")
                else:
                    for _x in _gj:
                        _okx, _whyx = cek_berkas(nama_nm := (nama_aman(_x.name) or "slide.jpg"), _x.getvalue(), 6)
                        if _okx and Path(nama_nm).suffix.lower() in (".jpg", ".jpeg"):
                            _ok_g.append((nama_nm, _x.getvalue()))
                        else:
                            _tolak_g.append(f"{_x.name}: {_whyx or 'bukan gambar JPG'}")
                    for _t in _tolak_g:
                        st.error("Ditolak: " + _t)
                    if _ok_g:
                        st.caption(f"{len(_ok_g)} gambar siap dipakai sebagai slide.")
                        if st.button("Pakai gambar ini sebagai slide", type="primary", key="ak_jpg_simpan"):
                            DIR_SLIDE.mkdir(parents=True, exist_ok=True)
                            for _lama in daftar_slide_gambar():
                                _lama.unlink()
                            for _i, (_nm, _isi) in enumerate(_ok_g, 1):
                                (DIR_SLIDE / f"{_i:03d}_{_nm}").write_bytes(_isi)
                            st.cache_data.clear()
                            st.session_state["ak_idx"] = 0
                            st.session_state["ak_loncat"] = 0
                            st.rerun()
            if daftar_slide_gambar() and st.button("Hapus slide gambar", key="ak_jpg_hapus"):
                for _lama in daftar_slide_gambar():
                    _lama.unlink()
                st.cache_data.clear()
                st.rerun()
            if FILE_PPT.is_file() and st.button("Hapus presentasi", key="ak_hapus_ppt"):
                FILE_PPT.unlink()
                st.cache_data.clear()
                st.rerun()
            if FILE_LOKAL.is_file() and st.button("Hapus data CSV unggahan lama (kembali ke Google Sheets)", key="ak_hapus"):
                FILE_LOKAL.unlink()
                st.cache_data.clear()
                st.rerun()

            st.divider()
            _v = st.file_uploader("Ganti video kartun (MP4)", type=["mp4"], key="ak_vid")
            if _v is not None and st.button("Pakai video ini", type="primary", key="ak_vsimpan"):
                _isi_v = _v.getvalue()
                _ok, _why = cek_berkas("video.mp4", _isi_v, BATAS_VIDEO_MB)
                if not _ok:
                    st.error(f"Video ditolak: {_why}.")
                else:
                    _tujuan = _ROOT / "data" / NAMA_VIDEO
                    _tujuan.parent.mkdir(parents=True, exist_ok=True)
                    _tujuan.write_bytes(_isi_v)
                    st.rerun()


    with st.expander("Unggah dokumen PDF, Word, atau gambar materi (untuk admin)"):
        st.caption("Dokumen PDF, Word (.docx), atau gambar (JPG, PNG) yang diunggah di sini tampil di bagian Dokumen dan materi pada halaman ini. "
                   "Satu berkas maksimal 15 MB. Berkas disimpan di server, jadi bisa hilang saat aplikasi di-deploy ulang.")
        _dk = st.file_uploader("Dokumen atau gambar materi (PDF, Word, JPG, PNG)", type=["pdf", "docx", "png", "jpg", "jpeg", "webp"],
                               accept_multiple_files=True, key="ak_dok")
        if _dk and st.button("Tampilkan di halaman", type="primary", key="ak_dsimpan"):
            DIR_DOK.mkdir(parents=True, exist_ok=True)
            _ditolak = []
            for _x in _dk:
                _nm = nama_aman(_x.name)
                _isi = _x.getvalue()
                _ok, _why = cek_berkas(_nm, _isi, BATAS_DOK_MB) if _nm else (False, "nama berkas tidak valid")
                if _ok and Path(_nm).suffix.lower() in EKS_DOK:
                    (DIR_DOK / _nm).write_bytes(_isi)
                else:
                    _ditolak.append(f"{_nm or _x.name}: {_why or 'jenis berkas tidak diizinkan'}")
            if _ditolak:
                st.session_state["ak_ditolak"] = _ditolak
            st.rerun()
        for _t in st.session_state.pop("ak_ditolak", []):
            st.error("Ditolak: " + _t)
        for _f in daftar_dokumen():
            _c1, _c2 = st.columns([5, 1])
            _c1.caption(_f.name)
            if _c2.button("Hapus", key="hd_" + _f.name):
                _f.unlink()
                st.rerun()


    with st.expander("Hapus isi halaman ini (untuk admin)"):
        st.caption("Semua yang sedang tampil di halaman ini dan tombol hapusnya ada di satu tempat. Centang kotak konfirmasi dulu supaya tombol hapus aktif.")
        _yakin = st.checkbox("Saya yakin ingin menghapus", key="ak_yakin_hapus")

        st.markdown("**Data indikator**")
        st.caption(f"Sumber yang tampil sekarang: {SUMBER_DATA or 'belum ada'}.")
        if sumber_data is not None and sumber_data(SHEET_INTEGRITAS) != "Google Sheets":
            if st.button("Hapus data Excel unggahan", key="ak_h2_xl", disabled=not _yakin):
                try:
                    hapus_unggahan(SHEET_INTEGRITAS)
                    st.cache_data.clear()
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal menghapus: {e}")
        if FILE_LOKAL.is_file():
            if st.button("Hapus data CSV unggahan lama", key="ak_h2_csv", disabled=not _yakin):
                FILE_LOKAL.unlink()
                st.cache_data.clear()
                st.rerun()
        if SUMBER_DATA == "presentasi PPT":
            st.caption("Angka ini diambil dari tabel di presentasi. Hapus presentasinya di bawah untuk menghilangkannya.")
        elif SUMBER_DATA == "Google Sheets":
            st.caption("Angka ini berasal dari sheet ANTI KORUPSI di Google Sheets, jadi dihapus atau diubah langsung di Google Sheets. "
                       "Atau unggah Excel baru yang menggantikannya.")

        st.markdown("**Presentasi**")
        _ada_pres = False
        if FILE_PPT.is_file():
            _ada_pres = True
            if st.button("Hapus presentasi PPT", key="ak_h2_ppt", disabled=not _yakin):
                FILE_PPT.unlink()
                st.cache_data.clear()
                st.rerun()
        if daftar_slide_gambar():
            _ada_pres = True
            if st.button(f"Hapus {len(daftar_slide_gambar())} slide gambar JPG", key="ak_h2_jpg", disabled=not _yakin):
                for _lm in daftar_slide_gambar():
                    _lm.unlink()
                st.cache_data.clear()
                st.rerun()
        if not _ada_pres:
            st.caption("Belum ada presentasi.")

        st.markdown("**Dokumen dan materi**")
        _dok_h = daftar_dokumen()
        if not _dok_h:
            st.caption("Belum ada dokumen.")
        for _fh in _dok_h:
            _h1, _h2 = st.columns([5, 1])
            _h1.caption(_fh.name)
            if _h2.button("Hapus", key="ak_h2_dok_" + _fh.name, disabled=not _yakin):
                _fh.unlink()
                st.rerun()

        st.markdown("**Video**")
        if FILE_VIDEO is not None:
            _v1, _v2 = st.columns([5, 1])
            _v1.caption(FILE_VIDEO.name)
            if _v2.button("Hapus", key="ak_h2_vid", disabled=not _yakin):
                try:
                    FILE_VIDEO.unlink()
                    st.cache_data.clear()
                    st.rerun()
                except OSError as e:
                    st.error(f"Gagal menghapus video: {e}")
            st.caption("Bila video ini ikut tersimpan di GitHub (folder data), setelah deploy ulang video muncul lagi. "
                       "Hapus juga dari GitHub: git rm data/" + FILE_VIDEO.name + ", lalu git commit dan git push.")
        else:
            st.caption("Belum ada video.")
        st.caption("Catatan: presentasi, dokumen, dan video disimpan sebagai file di server. Yang berasal dari GitHub muncul lagi setelah deploy ulang kecuali dihapus juga dari GitHub.")


# =====================================================
# 11. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

st.markdown("""
<div class="foot-p"><b>Kantor Pelayanan Perbendaharaan Negara Lhokseumawe</b><br>
djpb.kemenkeu.go.id · WBK: Wilayah Bebas dari Korupsi · WBBM: Wilayah Birokrasi Bersih dan Melayani
</div>
""", unsafe_allow_html=True)
