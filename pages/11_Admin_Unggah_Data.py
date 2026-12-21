import base64
import hmac
import html
import io
import re
import secrets as _acak
import struct
import shutil
import threading
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd
import streamlit as st

from utils import (
    tampilkan_header, tampilkan_sidebar, get_data,
    berkas_unggahan, DIR_UNGGAHAN, DAFTAR_DATA, sumber_data,
    simpan_unggahan, kembalikan_unggahan, hapus_unggahan, ada_versi_sebelumnya, waktu_unggahan,
    status_supabase, berkas_lokal_ada, pindahkan_lokal_ke_supabase,
)

# Riwayat unggah (ada di utils.py terbaru). Bila utils.py masih lama, halaman tetap jalan tanpa riwayat.
try:
    from utils import catat_riwayat, baca_riwayat
except ImportError:
    def catat_riwayat(*args, **kwargs):
        return None

    def baca_riwayat():
        return pd.DataFrame(columns=["Waktu", "Data", "Aksi", "Baris", "Keterangan"])

# Lokasi berkas riwayat dan saklar Supabase (bila utils.py lama tidak punya, dipakai nilai bawaan).
try:
    from utils import BERKAS_RIWAYAT
except ImportError:
    BERKAS_RIWAYAT = DIR_UNGGAHAN / "_riwayat.csv"
try:
    from utils import supabase_aktif
except ImportError:
    def supabase_aktif():
        return False

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    page_title="Admin Unggah Data | KPPN Lhokseumawe",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root{--garis:#DDE5EC;--teks:#0F2A43;--teks2:#5B6F82;--navy:#0B3A5C;--bayang:0 1px 2px rgba(15,42,67,.05);}
html,body,.stApp,.stApp p,.stApp label,.stApp button,.stApp div,.stApp span:not([data-testid="stIconMaterial"]){font-family:'Inter','Segoe UI',sans-serif;}
[data-testid="stAppDeployButton"],#MainMenu,footer{display:none !important;}
header[data-testid="stHeader"]{background:transparent;height:2.5rem;}
.stApp{background:#F4F6F9;}
.block-container{max-width:1240px !important;padding:.5rem 32px 32px !important;}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:12px;}
.ph{background:#fff;border:1px solid var(--garis);border-left:4px solid var(--navy);border-radius:10px;padding:16px 20px;box-shadow:var(--bayang);}
.ph-k{font-size:11px;letter-spacing:.7px;font-weight:700;color:var(--teks2);margin-bottom:4px;}
.ph-t{font-size:22px;font-weight:700;color:var(--teks);letter-spacing:-.3px;}
.ph-s{font-size:13px;color:var(--teks2);margin-top:4px;}
.sj{margin:12px 0 8px;padding-bottom:6px;border-bottom:1px solid var(--garis);font-size:13px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);}
.notis{background:#F7F9FB;border:1px solid var(--garis);color:var(--teks2);border-radius:8px;padding:10px 14px;font-size:12.5px;line-height:1.6;}
.notis b{color:var(--teks);}
.kg{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;}
.kk{background:#fff;border:1px solid var(--garis);border-top:3px solid var(--a,#0B5394);border-radius:10px;box-shadow:var(--bayang);padding:14px 18px;}
.kk-t{font-size:11px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:var(--teks2);}
.kk-v{font-size:20px;font-weight:700;letter-spacing:-.3px;color:var(--teks);margin:6px 0 2px;overflow-wrap:anywhere;}
.kk-s{font-size:12px;color:var(--teks2);}
@media(max-width:900px){.kg{grid-template-columns:1fr 1fr;}}
.rt-wrap{background:#fff;border:1px solid var(--garis);border-radius:10px;box-shadow:var(--bayang);overflow-x:auto;}
table.rt{width:100%;border-collapse:collapse;font-size:13px;}
table.rt th{text-align:left;font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--teks2);padding:10px 16px;border-bottom:1px solid var(--garis);background:#F7F9FB;white-space:nowrap;}
table.rt td{padding:10px 16px;border-bottom:1px solid #EDF1F5;color:#334155;}
table.rt tr:last-child td{border-bottom:0;}
table.rt td.nm{font-weight:600;color:var(--teks);}
.chip{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 9px;border-radius:6px;}
.chip.ok{background:#E3F6EA;color:#13783A;} .chip.nl{background:#EEF2F6;color:#5B6F82;}
.foot-p{background:#fff;border:1px solid var(--garis);border-radius:8px;padding:12px 16px;color:var(--teks2);font-size:12px;line-height:1.6;}
.foot-p b{color:var(--teks);}
button[kind="secondary"],button[kind="primary"]{border-radius:8px !important;font-weight:600 !important;font-size:13px !important;border:1px solid var(--garis) !important;}

/* ===== Kartu masuk admin (animasi) ===== */
@keyframes lgMuncul{from{opacity:0;transform:translateY(22px) scale(.97);}to{opacity:1;transform:none;}}
@keyframes lgDenyut{0%,100%{opacity:.55;transform:scale(1);}50%{opacity:.95;transform:scale(1.06);}}
@keyframes lgKilau{0%{transform:translateX(-120%);}60%,100%{transform:translateX(120%);}}
@keyframes lgGetar{0%,100%{transform:translateX(0);}20%{transform:translateX(-7px);}40%{transform:translateX(6px);}60%{transform:translateX(-4px);}80%{transform:translateX(3px);}}
@keyframes lgMelayang{0%,100%{transform:translateY(0);}50%{transform:translateY(-3px);}}
.st-key-kartu_masuk{position:relative;max-width:460px;margin:26px auto 8px;padding:26px 26px 20px;border-radius:20px;
  background:linear-gradient(160deg,#0A2740 0%,#0B3A5C 58%,#0E4A78 100%);border:1px solid rgba(120,185,255,.28);
  box-shadow:0 30px 70px -22px rgba(11,58,92,.7),0 0 0 1px rgba(255,255,255,.04) inset;animation:lgMuncul .7s cubic-bezier(.2,.8,.2,1) both;}
.st-key-kartu_masuk::before{content:"";position:absolute;inset:-46px;z-index:-1;border-radius:60px;pointer-events:none;
  background:radial-gradient(closest-side,rgba(56,152,236,.55),rgba(56,152,236,0) 72%);filter:blur(14px);animation:lgDenyut 4.5s ease-in-out infinite;}
.lg-kepala{display:flex;align-items:center;gap:14px;margin-bottom:6px;}
.lg-ikon{flex:0 0 52px;width:52px;height:52px;border-radius:14px;display:flex;align-items:center;justify-content:center;
  background:linear-gradient(145deg,#4DA3FF,#1F78E0);box-shadow:0 10px 24px -8px rgba(77,163,255,.9);animation:lgMelayang 3.6s ease-in-out infinite;}
.lg-ikon svg{width:26px;height:26px;stroke:#fff;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round;}
.lg-judul{font-size:20px;font-weight:700;color:#fff;letter-spacing:-.2px;}
.lg-sub{font-size:13px;color:#A9C4DE;margin-top:2px;}
.st-key-kartu_masuk [data-testid="stForm"]{border:0 !important;padding:0 !important;background:transparent !important;}
.stApp .st-key-kartu_masuk [data-testid="stWidgetLabel"] p,.stApp .st-key-kartu_masuk [data-testid="stWidgetLabel"] label{color:#C9DAEC !important;font-weight:600;font-size:13px;}
.st-key-kartu_masuk [data-testid="stTextInputRootElement"]{background:rgba(255,255,255,.07) !important;border:1px solid rgba(255,255,255,.16) !important;border-radius:10px !important;transition:border-color .2s,box-shadow .2s,background .2s;}
.st-key-kartu_masuk [data-testid="stTextInputRootElement"]:focus-within{border-color:#5BB0FF !important;background:rgba(255,255,255,.11) !important;box-shadow:0 0 0 3px rgba(91,176,255,.28),0 0 22px rgba(91,176,255,.25);}
.st-key-kartu_masuk [data-baseweb="input"],.st-key-kartu_masuk [data-baseweb="base-input"],.st-key-kartu_masuk [data-testid="stTextInputRootElement"] > div{background:transparent !important;}
.st-key-kartu_masuk input{color:#fff !important;-webkit-text-fill-color:#fff !important;caret-color:#7CC0FF;}
.st-key-kartu_masuk input::placeholder{color:#7F9BB8 !important;-webkit-text-fill-color:#7F9BB8 !important;opacity:1;}
.st-key-kartu_masuk input:-webkit-autofill{-webkit-box-shadow:0 0 0 1000px #12395A inset !important;-webkit-text-fill-color:#fff !important;}
.st-key-kartu_masuk [data-testid="stTextInputRootElement"] button,.st-key-kartu_masuk [data-testid="stTextInputRootElement"] svg{color:#A9C4DE !important;fill:#A9C4DE;background:transparent !important;}
.st-key-kartu_masuk [data-testid="stFormSubmitButton"],.st-key-kartu_masuk [data-testid="stFormSubmitButton"] > div,.st-key-kartu_masuk [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]){width:100% !important;}
.st-key-kartu_masuk [data-testid="stFormSubmitButton"] button{position:relative;overflow:hidden;width:100% !important;height:46px;border:0 !important;border-radius:11px !important;
  color:#fff !important;font-size:15px !important;font-weight:700 !important;background:linear-gradient(180deg,#3B97FF,#1F6FD4) !important;
  box-shadow:0 12px 26px -10px rgba(59,151,255,.95);transition:transform .15s,box-shadow .2s;}
.st-key-kartu_masuk [data-testid="stFormSubmitButton"] button:hover{transform:translateY(-2px);box-shadow:0 16px 30px -10px rgba(59,151,255,1);}
.st-key-kartu_masuk [data-testid="stFormSubmitButton"] button::after{content:"";position:absolute;top:0;bottom:0;width:45%;left:0;
  background:linear-gradient(100deg,transparent,rgba(255,255,255,.35),transparent);animation:lgKilau 3.2s ease-in-out infinite;pointer-events:none;}
.st-key-kartu_masuk [data-testid="stAlert"]{border-radius:10px;animation:lgGetar .45s both;}
.st-key-kartu_masuk [data-testid="InputInstructions"],.st-key-kartu_masuk [data-testid="InputInstructions"] *{color:#8FAECB !important;}
.lg-kepala{margin-bottom:14px !important;}
.st-key-kartu_masuk button[kind="secondary"]{width:100%;background:transparent !important;color:#A9C4DE !important;border:1px solid rgba(255,255,255,.2) !important;}
.st-key-kartu_masuk button[kind="secondary"]:hover{border-color:#5BB0FF !important;color:#fff !important;}
.lg-kaki{margin-top:12px;text-align:center;font-size:11.5px;line-height:1.6;color:#8FAECB;}
/* ===== Halaman masuk: tampilan premium navy, biru, emas (hanya aktif saat kartu masuk tampil) ===== */
.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"],.stApp:has(.st-key-kartu_masuk) section.main{
  background:radial-gradient(900px 480px at 78% -8%,rgba(22,135,201,.30),transparent 62%),
             radial-gradient(700px 420px at 8% 108%,rgba(224,169,46,.16),transparent 60%),
             linear-gradient(165deg,#07233C 0%,#0B3A5C 55%,#0A2E4D 100%) !important;}
.stApp:has(.st-key-kartu_masuk) header[data-testid="stHeader"]{background:transparent !important;}
.stApp:has(.st-key-kartu_masuk) header[data-testid="stHeader"] *{color:#C9DAEC !important;}
.stApp:has(.st-key-kartu_masuk) .block-container{min-height:calc(100vh - 40px);}
.stApp:has(.st-key-kartu_masuk) .hdr-logo{display:none !important;}
.lg-merek{max-width:500px;margin:10px auto 0;text-align:center;}
.lg-merek .lg-lencana{display:inline-block;font-size:11px;font-weight:700;letter-spacing:1.6px;text-transform:uppercase;color:#F2C14E;
  border:1px solid rgba(242,193,78,.45);background:rgba(242,193,78,.08);border-radius:999px;padding:5px 14px;}
.lg-merek .lg-nama{font-size:34px;font-weight:800;letter-spacing:-.8px;color:#fff;margin-top:14px;line-height:1.1;}
.lg-merek .lg-nama span{background:linear-gradient(90deg,#F2C14E,#E0A92E);-webkit-background-clip:text;background-clip:text;color:transparent;}
.lg-merek .lg-ket{font-size:13.5px;color:#A9C4DE;margin-top:8px;}
.stApp .st-key-kartu_masuk{max-width:500px !important;margin:22px auto 8px !important;padding:30px 30px 22px !important;border-radius:22px !important;
  background:linear-gradient(165deg,rgba(255,255,255,.10),rgba(255,255,255,.04)) !important;border:1px solid rgba(255,255,255,.16) !important;
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
  box-shadow:0 40px 80px -30px rgba(0,0,0,.65),0 0 0 1px rgba(255,255,255,.03) inset !important;}
.stApp .st-key-kartu_masuk::after{content:"";position:absolute;left:30px;right:30px;top:0;height:3px;border-radius:0 0 4px 4px;
  background:linear-gradient(90deg,#0B3A5C,#1687C9 55%,#E0A92E);}
.stApp .st-key-kartu_masuk::before{display:none;}
.stApp .lg-ikon{background:linear-gradient(145deg,#F2C14E,#C9971C) !important;box-shadow:0 10px 24px -8px rgba(224,169,46,.8) !important;animation:none !important;}
.stApp .lg-ikon svg{stroke:#0B2540 !important;}
.stApp .st-key-kartu_masuk [data-testid="stFormSubmitButton"] button{background:linear-gradient(180deg,#1E94DA,#0F6FB0) !important;box-shadow:0 12px 26px -10px rgba(22,135,201,.95) !important;}
.stApp .st-key-kartu_masuk [data-testid="stFormSubmitButton"] button::after{animation-duration:5s !important;}
.lg-jaminan{display:flex;justify-content:center;flex-wrap:wrap;gap:8px 18px;max-width:500px;margin:14px auto 0;font-size:12px;color:#8FAECB;}
.lg-jaminan span::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#E0A92E;margin-right:7px;vertical-align:middle;}
.lg-hak{max-width:500px;margin:22px auto 0;text-align:center;font-size:11.5px;color:#6F8BA8;}
@media(max-width:560px){
  .lg-merek{margin-top:12px;} .lg-merek .lg-nama{font-size:28px;}
  .stApp .st-key-kartu_masuk{padding:24px 20px 18px !important;border-radius:18px !important;}
}
@media(prefers-reduced-motion:reduce){.st-key-kartu_masuk,.st-key-kartu_masuk::before,.lg-ikon,.st-key-kartu_masuk [data-testid="stFormSubmitButton"] button::after,.st-key-kartu_masuk [data-testid="stAlert"]{animation:none !important;}}
/* ===== Latar halaman masuk: premium (aurora navy-biru-emas, garis kisi halus, vignet). Hanya aktif saat kartu masuk tampil ===== */
@keyframes bgHanyut1{0%{transform:translate3d(-3%,-2%,0) scale(1);}50%{transform:translate3d(4%,3%,0) scale(1.08);}100%{transform:translate3d(-3%,-2%,0) scale(1);}}
@keyframes bgHanyut2{0%{transform:translate3d(3%,2%,0) scale(1.05);}50%{transform:translate3d(-4%,-3%,0) scale(1);}100%{transform:translate3d(3%,2%,0) scale(1.05);}}
@keyframes bgGaris{0%{background-position:0 0,0 0,-60% 0;}100%{background-position:0 0,0 0,160% 0;}}
.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"],.stApp:has(.st-key-kartu_masuk) section.main{
  background:radial-gradient(1100px 620px at 50% -12%,rgba(30,148,218,.34),transparent 62%),
             radial-gradient(820px 520px at 100% 108%,rgba(224,169,46,.20),transparent 62%),
             radial-gradient(760px 480px at -6% 98%,rgba(22,135,201,.22),transparent 60%),
             linear-gradient(168deg,#041526 0%,#082B49 48%,#05203A 100%) !important;
  box-shadow:inset 0 0 240px 30px rgba(2,10,20,.68);position:relative;}
.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"]::before{content:"";position:fixed;inset:-18%;z-index:0;pointer-events:none;
  background:radial-gradient(34% 34% at 18% 28%,rgba(42,158,232,.42),transparent 72%),
             radial-gradient(30% 30% at 84% 72%,rgba(242,193,78,.26),transparent 72%),
             radial-gradient(26% 26% at 66% 14%,rgba(92,180,255,.20),transparent 72%);
  filter:blur(26px);animation:bgHanyut1 26s ease-in-out infinite;}
.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"]::after{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;
  background:linear-gradient(rgba(150,200,255,.055) 1px,transparent 1px) 0 0/64px 64px,
             linear-gradient(90deg,rgba(150,200,255,.055) 1px,transparent 1px) 0 0/64px 64px,
             linear-gradient(105deg,transparent 40%,rgba(242,193,78,.07) 50%,transparent 60%) -60% 0/60% 100% no-repeat;
  -webkit-mask-image:radial-gradient(ellipse 70% 62% at 50% 44%,#000 18%,transparent 78%);mask-image:radial-gradient(ellipse 70% 62% at 50% 44%,#000 18%,transparent 78%);
  animation:bgGaris 14s linear infinite;}
.stApp:has(.st-key-kartu_masuk) .block-container{position:relative;z-index:1;}
.stApp .st-key-kartu_masuk{box-shadow:0 50px 100px -34px rgba(0,0,0,.8),0 0 0 1px rgba(255,255,255,.04) inset,0 0 80px -10px rgba(30,148,218,.28) !important;}
@media(max-width:560px){.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"]::after{background-size:44px 44px,44px 44px,60% 100%;}}
@media(prefers-reduced-motion:reduce){.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"]::before,.stApp:has(.st-key-kartu_masuk) [data-testid="stMain"]::after{animation:none !important;}}
</style>
""", unsafe_allow_html=True)

tampilkan_sidebar("Admin Unggah Data")


# =====================================================
# 2. FUNGSI BANTU
# =====================================================
def esc(t):
    return html.escape(str(t))


def md(t):
    """Amankan teks dari file/pengguna sebelum masuk ke pesan markdown (tautan, gambar, dan format tidak ikut aktif)."""
    return re.sub(r"([\\`*_{}\[\]()#+!<>|~&])", r"\\\1", str(t))


# ---- Batas dan pembersih file unggahan (pertahanan terhadap XSS, rumus Excel berbahaya, dan file raksasa) ----
BATAS_UKURAN_MB = 10        # ukuran file unggahan maksimal
BATAS_BARIS = 50000         # baris maksimal per sheet
_TAG_AMAN = re.compile(r"</?(?:br|b|i|u|em|strong)\s*/?>", re.I)
_TAG_APA_SAJA = re.compile(r"<!--.*?-->|<[!?][^>]*>|</?[a-zA-Z][^<>]*>", re.S)
_SISA_KURUNG = re.compile(r"<(?!/?(?:br|b|i|u|em|strong)\s*/?>)(?=[a-zA-Z/!?])", re.I)
_SKEMA_BAHAYA = re.compile(r"(?i)(?:java|vb)script\s*:|data\s*:\s*text/html")
_RUMUS_AMAN = re.compile(r"^(?:[+-]?[\d.,]+%?|-)$")
_JUMLAH_DIBERSIHKAN = [0]


def bersihkan_html(t):
    """Buang tag HTML dan skrip dari teks sel. Hanya tag format polos tanpa atribut (<br>, <b>, <i>, <u>, <em>, <strong>) yang dipertahankan."""
    if "<" not in t and not _SKEMA_BAHAYA.search(t):
        return t
    baru = _TAG_APA_SAJA.sub(lambda m: m.group(0) if _TAG_AMAN.fullmatch(m.group(0)) else "", t)
    baru = _SISA_KURUNG.sub("", baru)
    return _SKEMA_BAHAYA.sub("", baru)


def netral_rumus(df):
    """Untuk unduhan CSV: teks berawalan = + - @ (bukan angka) diberi tanda petik supaya tidak dijalankan sebagai rumus di Excel."""
    def f(v):
        if isinstance(v, str) and v.lstrip()[:1] in ("=", "+", "-", "@") and not _RUMUS_AMAN.match(v.strip()):
            return "'" + v
        return v
    return df.apply(lambda c: c.map(f))


def kolom_tahun(df):
    for c in df.columns:
        if str(c).strip().lower() in ("tahun", "year"):
            return c
    return None


def daftar_tahun(df):
    c = kolom_tahun(df)
    if c is None or df.empty:
        return []
    th = pd.to_numeric(df[c], errors="coerce").dropna().astype(int)
    return sorted(th.unique().tolist())


def teks_sel(v):
    """Ubah nilai sel menjadi teks yang rapi (angka bulat tanpa .0, kosong tetap kosong)."""
    if v is None or (isinstance(v, float) and np.isnan(v)) or pd.isna(v):
        return None
    if isinstance(v, (float, np.floating)) and float(v).is_integer():
        return str(int(v))
    return str(v)


def jadikan_teks(df):
    return df.apply(lambda s: s.map(teks_sel)).astype("object")


# Kolom yang WAJIB ada agar halaman dashboard bisa membaca data.
# Setiap butir = daftar nama yang diterima (salah satu cukup). Kolom opsional ada di CONTOH_KOLOM.
KOLOM_WAJIB = {
    "KINERJA PENDAPATAN APBN": [["Kategori"], ["Anggaran (Rp)", "Realisasi (Rp)"]],
    "PENDAPATAN DETAIL": [["Tahun"], ["Bulan"], ["Kategori"], ["Realisasi (Rp)", "Anggaran (Rp)"]],
    "REALISASI BELANJA KL": [["Jenis Belanja", "Jenis", "Kategori"], ["Pagu (Rp)", "Pagu"], ["Realisasi (Rp)", "Realisasi"]],
    "REALISASI BELANJA NEGARA": [["Kategori", "Jenis Belanja"], ["Pagu (Rp)", "Pagu"], ["Realisasi (Rp)", "Realisasi"]],
    "CAPAIAN PENYALURAN TKD": [["Jenis Dana"], ["Pagu (Rp)", "Pagu"], ["Realisasi (Rp)", "Realisasi"]],
    "CAPAIAN PENYALURAN TKD WILAYAH": [["WILAYAH", "PEMDA", "Pemerintah Daerah"], ["PAGU"], ["REALISASI"]],
    "PENYALURAN PEMBIAYAAN UMi & KUR": [["Jenis Pembiayaan", "Jenis"], ["Wilayah", "Kabupaten/Kota", "Pemda"],
                                        ["Jumlah Pembiayaan (Rp)", "Jumlah Pembiayaan", "Pembiayaan"]],
    "KOPDES": [["PEMDA", "Wilayah"], ["total_desa", "total desa"], ["terbentuk"]],
    "MBG": [["PEMDA", "Wilayah"], ["penerima"]],
    "CAPAIAN DIGITALISASI PEMBAYARAN": [["Platform"], ["Nilai Transaksi (Rp)", "Nilai Transaksi"]],
    "ANTI KORUPSI": [["Kategori"], ["Indikator"]],
    "ARSIP PRESS RELEASE": [["Tahun"], ["Bulan"], ["Isi", "Teks", "Naskah"]],
}

# Judul kolom lengkap (wajib + opsional) untuk file contoh yang bisa diunduh.
CONTOH_KOLOM = {
    "KINERJA PENDAPATAN APBN": ["Kategori", "Anggaran (Rp)", "% YoY"],
    "PENDAPATAN DETAIL": ["Tahun", "Bulan", "Wilayah", "Kategori", "Target (Rp)", "Realisasi (Rp)", "Realisasi Tahun Lalu (Rp)"],
    "REALISASI BELANJA KL": ["Jenis Belanja", "Pagu (Rp)", "Realisasi (Rp)", "%YoY", "Keterangan"],
    "REALISASI BELANJA NEGARA": ["Tahun", "Bulan", "Kategori", "Pagu (Rp)", "Realisasi (Rp)", "Pagu Blokir"],
    "CAPAIAN PENYALURAN TKD": ["Tahun", "Bulan", "Jenis Dana", "Pagu (Rp)", "Realisasi (Rp)"],
    "CAPAIAN PENYALURAN TKD WILAYAH": ["Tahun", "Bulan", "WILAYAH", "PAGU", "REALISASI"],
    "PENYALURAN PEMBIAYAAN UMi & KUR": ["Jenis Pembiayaan", "Wilayah", "Jumlah Pembiayaan (Rp)", "Jumlah Debitur"],
    "KOPDES": ["PEMDA", "total_desa", "terbentuk"],
    "MBG": ["PEMDA", "penerima", "persentase"],
    "CAPAIAN DIGITALISASI PEMBAYARAN": ["Platform", "Metrik Utama", "Nilai Transaksi (Rp)", "Jumlah Transaksi", "Pertumbuhan YoY (%)"],
    "ANTI KORUPSI": ["Tahun", "Kategori", "Indikator", "Nilai", "Skala Maks", "Target", "Satuan", "Keterangan"],
    "ARSIP PRESS RELEASE": ["Tahun", "Bulan", "Judul", "Isi"],
}

BULAN_URUT = ["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus",
              "september", "oktober", "november", "desember"]
BULAN_OK = {"januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus",
            "september", "oktober", "november", "desember"}


def punya_kolom(kolom, alternatif):
    """Sama longgarnya dengan pembacaan di halaman dashboard: cocok persis, atau mengandung nama itu."""
    peta = [str(c).strip().lower() for c in kolom]
    for a in alternatif:
        if a.lower() in peta:
            return True
    return any(a.lower() in c for a in alternatif for c in peta)


def kolom_wajib_hilang(sheet, kolom):
    """Daftar kolom wajib yang belum ada (ditulis sebagai 'A atau B')."""
    if sheet in KOLOM_KETAT:
        return _kolom_ketat_ada(sheet, kolom)
    return [" atau ".join(alt) for alt in KOLOM_WAJIB.get(sheet, []) if not punya_kolom(kolom, alt)]


# Nama kolom PERSIS yang dibaca halaman-halaman dashboard (huruf besar/kecil tidak dipersoalkan saat unggah, tetapi ejaannya
# harus sama). Bila tidak sama, data bisa tersimpan tetapi halaman lain (mis. Press Release) gagal membacanya, jadi ditolak.
KOLOM_KETAT = {
    "KINERJA PENDAPATAN APBN": ["kategori", "anggaran (Rp)", "% yoy"],
    "REALISASI BELANJA KL": ["Jenis Belanja", "Pagu (Rp)", "Realisasi (Rp)", "%yoy"],
    "REALISASI BELANJA NEGARA": ["Kategori", "Pagu (Rp)", "Realisasi (Rp)"],
    "CAPAIAN PENYALURAN TKD": ["Jenis Dana", "Pagu (Rp)", "Realisasi (Rp)"],
    "CAPAIAN PENYALURAN TKD WILAYAH": ["WILAYAH", "PAGU", "REALISASI"],
    "PENYALURAN PEMBIAYAAN UMi & KUR": ["Jenis Pembiayaan", "Wilayah", "Jumlah Pembiayaan (Rp)", "Jumlah Debitur"],
    "KOPDES": ["PEMDA", "total_desa", "terbentuk", "persentase"],
    "MBG": ["PEMDA", "penerima", "persentase"],
    "CAPAIAN DIGITALISASI PEMBAYARAN": ["Platform", "Metrik Utama", "Jumlah Transaksi", "Nilai Transaksi (Rp)", "Pertumbuhan YoY (%)"],
}
# Isi kolom tertentu yang harus ada karena dipakai langsung oleh halaman (mis. mencari baris 'Belanja Negara').
NILAI_WAJIB = {
    "KINERJA PENDAPATAN APBN": ("kategori", ["Penerimaan Dalam Negeri", "Penerimaan Perpajakan", "Penerimaan Negara Bukan Pajak",
                                              "Pajak Dalam Negeri", "Pajak Perdagangan Internasional", "PNBP Lainnya", "Pendapatan BLU"]),
    "REALISASI BELANJA NEGARA": ("Kategori", ["Belanja Negara", "Belanja K/L", "Transfer ke Daerah"]),
    "PENYALURAN PEMBIAYAAN UMi & KUR": ("Jenis Pembiayaan", ["UMi", "KUR"]),
}


def _kolom_ketat_ada(sheet, kolom):
    kecil = {str(c).strip().lower() for c in kolom}
    return [k for k in KOLOM_KETAT.get(sheet, []) if k.lower() not in kecil]


def samakan_ejaan_kolom(sheet, df):
    """Ubah huruf besar/kecil judul kolom menjadi ejaan yang dipakai dashboard (tanpa mengubah isi)."""
    peta = {k.lower(): k for k in KOLOM_KETAT.get(sheet, [])}
    return df.rename(columns={c: peta[str(c).strip().lower()] for c in df.columns if str(c).strip().lower() in peta})


def nilai_wajib_hilang(sheet, df):
    if sheet not in NILAI_WAJIB:
        return []
    kol, wajib = NILAI_WAJIB[sheet]
    if kol not in df.columns:
        return wajib
    ada = {str(v).strip().lower() for v in df[kol].dropna()}
    return [w for w in wajib if w.lower() not in ada]


ALIAS_KOLOM = {}   # penyamaan nama kolom otomatis dimatikan: ejaan harus persis format dashboard


def _pecahan_ke_persen(v):
    """0,8807 atau 0.8807 jadi '88,07%'. Nilai yang bukan angka dibiarkan."""
    if v is None:
        return v
    t = str(v).strip()
    if t.endswith("%"):
        return t
    try:
        x = float(t.replace(",", "."))
    except ValueError:
        return v
    return f"{x * 100:.2f}".replace(".", ",") + "%"


def terapkan_alias(sheet, df, kolom_lama=()):
    """Beri nama kolom yang benar pada kolom file kerja. Hanya mengubah nama bila nama yang dipakai dashboard belum ada.
    Mengembalikan (df baru, daftar catatan perubahan)."""
    df = df.copy()
    catatan = []
    pakai_lama = {str(c).strip().lower(): c for c in kolom_lama}
    for target, sumber, persen in ALIAS_KOLOM.get(sheet, []):
        ada = {str(c).strip().lower(): c for c in df.columns}
        # nama yang diterima dashboard untuk kolom ini (butir KOLOM_WAJIB yang memuat target, atau target itu sendiri)
        grup = next((alt for alt in KOLOM_WAJIB.get(sheet, []) if target in alt), [target])
        if any(a.lower() in ada for a in grup) or target.lower() in ada:
            continue
        asal = next((ada[s] for s in sumber if s in ada), None)
        if asal is None:
            continue
        nama_baru = next((pakai_lama[a.lower()] for a in grup if a.lower() in pakai_lama), target)
        if persen:
            df[asal] = df[asal].map(_pecahan_ke_persen)
        df = df.rename(columns={asal: nama_baru})
        catatan.append(f"{asal} menjadi {nama_baru}" + (" (pecahan diubah ke persen)" if persen else ""))
    return df, catatan


_POLA_ANGKA = re.compile(r"^-?\d+([.,]\d+)*%?$")
_POLA_TITIK_DESIMAL = re.compile(r"^-?\d+\.\d+(%?)$")
_POLA_RIBUAN = re.compile(r"^-?\d{1,3}(\.\d{3})+$")


def normalkan_angka(df):
    """Dashboard membaca TITIK sebagai pemisah ribuan dan KOMA sebagai desimal (format Indonesia).
    Angka berdesimal titik (12.5 atau 78.5%) akan salah baca jadi 125 / 785, jadi diubah ke 12,5 / 78,5%.
    Hanya kolom yang hampir seluruhnya angka yang disentuh. Mengembalikan (df baru, jumlah sel diubah, kolom ambigu)."""
    df = df.copy()
    diubah, ambigu = 0, []
    for c in df.columns:
        s = df[c].dropna().astype(str).str.strip()
        s = s[s != ""]
        if s.empty or s.str.match(_POLA_ANGKA).mean() < 0.8:
            continue
        hasil = df[c].map(lambda v: v)
        for i, v in df[c].items():
            if v is None or (isinstance(v, float) and np.isnan(v)):
                continue
            t = str(v).strip()
            if _POLA_TITIK_DESIMAL.match(t) and not _POLA_RIBUAN.match(t):
                hasil.at[i] = t.replace(".", ",")
                diubah += 1
        df[c] = hasil
        sisa = df[c].dropna().astype(str).str.strip()
        if sisa.str.match(r"^-?\d{1,3}\.\d{3}$").any() and str(c).strip().lower() not in ("tahun", "year"):
            ambigu.append(str(c))
    return df, diubah, ambigu


def bulan_tak_dikenal(df):
    """Nilai kolom Bulan yang bukan nama bulan Indonesia (dan bukan angka 1-12)."""
    kb = next((c for c in df.columns if str(c).strip().lower() in ("bulan", "month")), None)
    if kb is None:
        return []
    salah = []
    for v in df[kb].dropna().astype(str).str.strip().unique():
        vv = v.lower()
        if vv in BULAN_OK:
            continue
        try:
            if 1 <= int(float(vv)) <= 12:
                continue
        except ValueError:
            pass
        salah.append(v)
    return salah[:6]


def _bersih_sel(v):
    """Rapikan satu sel: spasi/tab berlebih dibuang, sel kosong jadi None, 12345.0 jadi 12345."""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    t = re.sub(r"\s+", " ", str(v).replace("\xa0", " ")).strip()
    t2 = bersihkan_html(t).strip()
    if t2 != t:
        _JUMLAH_DIBERSIHKAN[0] += 1
        t = t2
    if t == "" or t.lower() in ("nan", "none"):
        return None
    if re.fullmatch(r"-?\d+\.0+", t):
        t = t.split(".")[0]
    return t


def _segmen_baris(nilai):
    """Pecah satu baris menjadi blok sel terisi yang bersambungan: [(kolom awal, kolom akhir tidak ikut)]."""
    seg, awal = [], None
    for j, v in enumerate(list(nilai) + [None]):
        if v is not None and awal is None:
            awal = j
        elif v is None and awal is not None:
            seg.append((awal, j))
            awal = None
    return seg


def _cocok_wajib(sheet, nama):
    """(jumlah kolom wajib terpenuhi termasuk lewat nama lain, jumlah yang cocok langsung) untuk daftar judul `nama`."""
    kecil = {str(x).strip().lower() for x in nama}
    if sheet in KOLOM_KETAT:
        n = sum(1 for k in KOLOM_KETAT[sheet] if k.lower() in kecil)
        return n, n
    total, langsung = 0, 0
    for alt in KOLOM_WAJIB.get(sheet, []):
        if punya_kolom(nama, alt):
            total += 1
            langsung += 1
            continue
        for target, sumber, _ in ALIAS_KOLOM.get(sheet, []):
            if target in alt and any(s in kecil for s in sumber):
                total += 1
                break
    return total, langsung


def cari_judul(m, sheet, maks_baris=80):
    """Cari baris judul kolom di tabel mentah (tanpa judul). Judul bisa tidak di baris 1 (ada judul laporan di atasnya)
    dan tabel boleh berada di tengah lembar. Dipilih blok yang paling banyak memuat kolom wajib.
    Mengembalikan (nomor baris 0-based, kolom awal, kolom akhir, jumlah kolom wajib cocok, jumlah cocok langsung) atau None."""
    terbaik, skor_terbaik = None, None
    for i in range(min(len(m), maks_baris)):
        baris = m.iloc[i].tolist()
        for a, b in _segmen_baris(baris):
            nama = baris[a:b]
            if len(nama) < 2:
                continue
            n_teks = sum(1 for x in nama if not _POLA_ANGKA.match(x))
            if n_teks < max(2, 0.6 * len(nama)):
                continue
            if m.iloc[i + 1:i + 4, a:b].notna().sum().sum() == 0:
                continue
            cocok, langsung = _cocok_wajib(sheet, nama)
            skor = (cocok, langsung, len(nama), -i)
            if skor_terbaik is None or skor > skor_terbaik:
                terbaik, skor_terbaik = (i, a, b, cocok, langsung), skor
    return terbaik


def _nama_unik(nama):
    hasil, pakai = [], {}
    for x in nama:
        pakai[x] = pakai.get(x, 0) + 1
        hasil.append(x if pakai[x] == 1 else f"{x} ({pakai[x]})")
    return hasil


def ambil_blok(m, i, a, b):
    """Ambil tabel di bawah baris judul i, kolom a..b, sampai bertemu baris kosong."""
    isi = m.iloc[i + 1:, a:b]
    kosong = isi.isna().all(axis=1).to_numpy()
    akhir = int(np.argmax(kosong)) if kosong.any() else len(isi)
    d = isi.iloc[:akhir].copy()
    d.columns = _nama_unik([str(x) for x in m.iloc[i, a:b].tolist()])
    return d.dropna(how="all").reset_index(drop=True)


def _baca_mentah_csv(berkas):
    import csv
    import io
    mentah = berkas.getvalue()
    try:
        teks = mentah.decode("utf-8-sig")
    except UnicodeDecodeError:
        teks = mentah.decode("latin-1")
    contoh = teks[:5000]
    try:
        pemisah = csv.Sniffer().sniff(contoh, delimiters=",;\t|").delimiter
    except csv.Error:
        pemisah = ";" if contoh.count(";") > contoh.count(",") else ","
    baris = list(csv.reader(io.StringIO(teks), delimiter=pemisah))
    lebar = max((len(x) for x in baris), default=0)
    return pd.DataFrame([x + [None] * (lebar - len(x)) for x in baris], dtype=object)


def _rapikan_mentah(m):
    m = m.apply(lambda s: s.map(_bersih_sel)).astype("object")
    m = m.where(m.notna(), None)
    return m.reset_index(drop=True)


def _mirip_nama(a, b):
    a, b = re.sub(r"[^a-z0-9]", "", str(a).lower()), re.sub(r"[^a-z0-9]", "", str(b).lower())
    if not a or not b:
        return 0
    return 2 if a == b else (1 if (a in b or b in a) else 0)


def baca_semua_mentah(berkas):
    """Baca seluruh isi file sebagai tabel mentah tanpa judul. Hasil: {nama sheet: tabel}. CSV hanya satu."""
    nama = berkas.name.lower()
    _JUMLAH_DIBERSIHKAN[0] = 0
    if nama.endswith((".xlsx", ".xls")):
        if nama.endswith(".xlsx"):
            try:
                with zipfile.ZipFile(io.BytesIO(berkas.getvalue())) as z:
                    info = z.infolist()
                    if len(info) > 500 or sum(i.file_size for i in info) > 300 * 1024 * 1024:
                        raise ValueError("isi file Excel terlalu besar setelah dibuka")
            except zipfile.BadZipFile:
                raise ValueError("file bukan .xlsx yang sah atau rusak")
        xl = pd.ExcelFile(berkas)
        hasil = {}
        for s in xl.sheet_names:
            try:
                mm = pd.read_excel(xl, sheet_name=s, header=None, dtype=str, nrows=BATAS_BARIS + 1)
            except Exception:
                continue
            if len(mm) > BATAS_BARIS:
                raise ValueError(f"sheet {s} lebih dari {BATAS_BARIS:,} baris".replace(",", "."))
            m = _rapikan_mentah(mm)
            if not m.empty:
                hasil[s] = m
        return hasil
    mm = _baca_mentah_csv(berkas)
    if len(mm) > BATAS_BARIS:
        raise ValueError(f"file lebih dari {BATAS_BARIS:,} baris".replace(",", "."))
    m = _rapikan_mentah(mm)
    return {"CSV": m} if not m.empty else {}


def bentuk_tabel(m, key, i, a, b):
    """Ambil tabel dari blok (baris judul i, kolom a..b), buang baris total/tanpa nama, lalu samakan judul kolomnya."""
    d = ambil_blok(m, i, a, b)
    catatan = []
    if len(d.columns):
        kol0 = d.iloc[:, 0].astype(str).str.strip().str.lower()
        total = kol0.isin(["total", "jumlah", "grand total"])
        if total.any():
            d = d[~total].reset_index(drop=True)
            catatan.append(f"{int(total.sum())} baris Total/Jumlah dilewati")
    try:
        kolom_lama = get_data(key).columns
    except Exception:
        kolom_lama = []
    d = samakan_ejaan_kolom(key, d)
    d, cat_alias = terapkan_alias(key, d, kolom_lama)
    catatan += [f"kolom {x}" for x in cat_alias]
    grup0 = (KOLOM_WAJIB.get(key) or [[]])[0]
    k0 = next((c for c in d.columns if str(c).strip().lower() in [x.lower() for x in grup0]), None)
    if k0 is not None:
        kosong0 = d[k0].isna() | (d[k0].astype(str).str.strip() == "")
        if kosong0.any():
            d = d[~kosong0].reset_index(drop=True)
            catatan.append(f"{int(kosong0.sum())} baris tanpa isi di kolom {k0} dilewati")
    return d, catatan


def deteksi_data(mentah, kunci):
    """Cari tabel mana di file yang cocok dengan tiap jenis data dashboard. Satu tabel hanya dipakai untuk satu jenis data.
    Mengembalikan (daftar temuan, nama sheet yang tidak dikenali)."""
    kandidat, ditolak = [], []
    for nm, m in mentah.items():
        for key in kunci:
            c = cari_judul(m, key)
            if c is None:
                continue
            i, a, b, cocok, langsung = c
            if cocok < len(KOLOM_KETAT.get(key, KOLOM_WAJIB[key])):
                continue
            d, cat = bentuk_tabel(m, key, i, a, b)
            if d.empty or kolom_wajib_hilang(key, d.columns):
                continue
            kurang = nilai_wajib_hilang(key, d)
            if kurang:
                ditolak.append((key, nm, "isi kolom belum memuat: " + ", ".join(kurang)))
                continue
            skor = (cocok, _mirip_nama(nm, key), langsung, len(d))
            kandidat.append({"key": key, "sheet": nm, "baris": i + 1, "df": d, "catatan": cat,
                             "skor": skor, "blok": (nm, i, a)})
    kandidat.sort(key=lambda x: x["skor"], reverse=True)
    dipakai_key, dipakai_blok, temuan = set(), set(), []
    for k in kandidat:
        if k["key"] in dipakai_key or k["blok"] in dipakai_blok:
            continue
        dipakai_key.add(k["key"])
        dipakai_blok.add(k["blok"])
        temuan.append(k)
    urut = {s: n for n, s in enumerate(kunci)}
    temuan.sort(key=lambda x: urut[x["key"]])
    terpakai = {k["sheet"] for k in temuan}
    return temuan, [s for s in mentah if s not in terpakai], [x for x in ditolak if x[0] not in dipakai_key]


# =====================================================
# KONVERSI FILE KERJA BULANAN -> FORMAT DASHBOARD
# =====================================================
def _kecil(v):
    return "" if v is None else str(v).strip().lower()


def _angka(v):
    try:
        return float(str(v).strip().replace(",", ".").replace("%", ""))
    except (TypeError, ValueError):
        return None


def _bulat(v):
    x = _angka(v)
    return "" if x is None else str(int(round(x)))


def _persen2(v):
    x = _angka(v)
    return "" if x is None else f"{x * 100:.2f}".replace(".", ",") + "%"


def _tahun_di(teks):
    m_ = re.search(r"((?:19|20)\d{2})", str(teks))
    return int(m_.group(1)) if m_ else 0


def _kolom_terbaru(baris, awalan, kecuali=()):
    """Kolom berjudul diawali `awalan` dengan angka tahun terbesar (mis. 'pagu 2026' mengalahkan 'pagu 2025')."""
    cand = [(j, _tahun_di(v)) for j, v in enumerate(baris)
            if _kecil(v).startswith(awalan) and not any(k in _kecil(v) for k in kecuali)]
    return max(cand, key=lambda c: (c[1], -c[0]))[0] if cand else None


def _tampung(m, i, a, kolom_label=None):
    """Baris-baris di bawah baris i yang labelnya (kolom a) terisi, sampai label kosong dua kali berturut-turut."""
    hasil, kosong = [], 0
    for r in range(i + 1, len(m)):
        baris = m.iloc[r].tolist()
        if baris[a] is None:
            kosong += 1
            if kosong >= 1:
                break
            continue
        hasil.append((r, baris))
    return hasil


def _konv_pendapatan(m):
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        j = next((c for c, v in enumerate(baris) if _kecil(v) == "data pakai"), None)
        if j is None:
            continue
        vc = j + 1
        yc = next((c for c, v in enumerate(baris) if _kecil(v) == "yoy"), None)
        if yc is None:
            continue
        peta = [("total pendapatan", "Penerimaan Dalam Negeri"), ("pajak dalam negeri", "Pajak Dalam Negeri"),
                ("internasional", "Pajak Perdagangan Internasional"), ("internasiaonal", "Pajak Perdagangan Internasional"),
                ("pnbp lainnya", "PNBP Lainnya"), ("blu", "Pendapatan BLU"),
                ("bukan pajak", "Penerimaan Negara Bukan Pajak"), ("perpajakan", "Penerimaan Perpajakan")]
        hasil = {}
        for r, b in _tampung(m, i, j):
            lab = _kecil(b[j])
            nama = next((n for k, n in peta if k in lab), None)
            if nama and nama not in hasil and _angka(b[vc]) is not None:
                hasil[nama] = [nama, _bulat(b[vc]), _persen2(b[yc])]
        urut = ["Penerimaan Perpajakan", "Pajak Dalam Negeri", "Pajak Perdagangan Internasional",
                "Penerimaan Negara Bukan Pajak", "PNBP Lainnya", "Pendapatan BLU", "Penerimaan Dalam Negeri"]
        if all(n in hasil for n in urut):
            return pd.DataFrame([hasil[n] for n in urut], columns=KOLOM_KETAT["KINERJA PENDAPATAN APBN"])
    return None


def _konv_belanja_kl(m):
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        kecil = [_kecil(v) for v in baris]
        if "nama belanja" not in kecil:
            continue
        nc = kecil.index("nama belanja")
        pc = _kolom_terbaru(baris, "pagu")
        rc = _kolom_terbaru(baris, "realisasi", kecuali=("total",))
        yc = next((c for c, v in enumerate(kecil) if "yoy" in v or "perubahan" in v), None)
        if pc is None or rc is None:
            continue
        peta = {"pegawai": "B. Pegawai", "barang": "B. Barang", "modal": "B. Modal", "bansos": "B. Bansos"}
        hasil = []
        for r, b in _tampung(m, i, nc):
            nama = next((v for k, v in peta.items() if k in _kecil(b[nc])), None)
            if nama:
                y = _angka(b[yc]) if yc is not None else None
                hasil.append([nama, _bulat(b[pc]), _bulat(b[rc]), _persen2(y) if y else "0"])
        if hasil:
            return pd.DataFrame(hasil, columns=KOLOM_KETAT["REALISASI BELANJA KL"])
    return None


def _konv_belanja_negara(m):
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        pc = _kolom_terbaru(baris, "pagu")
        rc = _kolom_terbaru(baris, "realisasi")
        if pc is None or rc is None or pc < 1 or "nama belanja" in [_kecil(v) for v in baris]:
            continue
        lc = pc - 1
        peta = {"belanja k/l": "Belanja K/L", "transfer ke daerah": "Transfer ke Daerah", "belanja negara": "Belanja Negara"}
        hasil = {}
        for r in range(i + 1, min(len(m), i + 12)):
            b = m.iloc[r].tolist()
            nama = peta.get(_kecil(b[lc]))
            if nama and nama not in hasil:
                hasil[nama] = [nama, _bulat(b[pc]), _bulat(b[rc])]
        if len(hasil) == 3:
            return pd.DataFrame([hasil[n] for n in ("Belanja K/L", "Transfer ke Daerah", "Belanja Negara")],
                                columns=KOLOM_KETAT["REALISASI BELANJA NEGARA"])
    return None


def _konv_tkd(m):
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        for j, v in enumerate(baris):
            if "jenis belanja" in _kecil(v) and _kecil(baris[j + 1] if j + 1 < len(baris) else None) == "pagu":
                hasil = []
                for r in range(i + 1, len(m)):
                    b = m.iloc[r].tolist()
                    lab = _kecil(b[j])
                    if lab in ("", "jumlah", "total"):
                        break
                    pendek = b[j + 4] if j + 4 < len(b) and b[j + 4] is not None else str(b[j]).strip().title()
                    hasil.append([pendek, _bulat(b[j + 1]), _bulat(b[j + 2])])
                if hasil:
                    return pd.DataFrame(hasil, columns=KOLOM_KETAT["CAPAIAN PENYALURAN TKD"])
    return None


def _konv_tkd_wilayah(m):
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        for j, v in enumerate(baris):
            if _kecil(v).endswith("wilayah") and _kecil(baris[j + 1] if j + 1 < len(baris) else None) == "pagu":
                hasil = []
                for r in range(i + 1, len(m)):
                    b = m.iloc[r].tolist()
                    lab = _kecil(b[j])
                    if lab in ("", "jumlah", "total"):
                        break
                    hasil.append([str(b[j]).strip(), _bulat(b[j + 1]), _bulat(b[j + 2])])
                if hasil:
                    return pd.DataFrame(hasil, columns=KOLOM_KETAT["CAPAIAN PENYALURAN TKD WILAYAH"])
    return None


def _nama_wilayah_pendek(v):
    return re.sub(r"^(kota|kab\.?|kabupaten)\s+", "", str(v).strip(), flags=re.I).strip()


def _angka_id(v):
    """Angka dari sel mentah, tahan format Indonesia (1.234.567,89) maupun polos (1234567)."""
    t = str(v).strip().replace("Rp", "").replace(" ", "")
    if not t:
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def _jenis_dari_teks(teks):
    t = _kecil(teks)
    ada_kur, ada_umi = "kur" in t.split() or t.startswith("kur") or " kur" in t, "umi" in t
    if ada_kur and not ada_umi:
        return "KUR"
    if ada_umi and not ada_kur:
        return "UMi"
    return None


def _wilayah_rapi(v):
    n = _nama_wilayah_pendek(v)
    return n.title() if n.isupper() else n


def _bulat_id(v):
    """Seperti _bulat, tetapi tahan angka berformat Indonesia (1.250.000.000 atau 1.250.000.000,50)."""
    x = _angka_id(v)
    return "" if x is None else str(int(round(x)))


def _umi_kur_ringkasan(m, nama_sheet=""):
    """Tabel ringkas tiga kolom (daerah, nilai, debitur) dengan label KUR atau UMi di atasnya atau pada nama sheet."""
    hasil = []
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        for a, b_ in _segmen_baris(baris):
            kec = [_kecil(x) for x in baris[a:b_]]
            if len(kec) < 3:
                continue
            daerah = kec[0] in ("daerah", "kota/kab.", "kota/kab", "kab./kota", "kab/kota", "kabupaten/kota", "wilayah", "pemda") \
                or kec[0].startswith("daerah")
            nilai = any(k in kec[1] for k in ("nilai", "penyaluran", "pembiayaan"))
            if not (daerah and nilai and "debitur" in kec[2]):
                continue
            jenis = None
            for r in range(i - 1, max(-1, i - 4), -1):
                jenis = _jenis_dari_teks(" ".join(str(x) for x in m.iloc[r, a:b_].tolist() if x is not None))
                if jenis:
                    break
            jenis = jenis or _jenis_dari_teks(" ".join(kec)) or _jenis_dari_teks(nama_sheet)
            if jenis is None:
                continue
            for r in range(i + 1, len(m)):
                b = m.iloc[r].tolist()
                if b[a] is None or _kecil(b[a]) in ("total", "jumlah"):
                    break
                hasil.append((jenis, [jenis, _wilayah_rapi(b[a]), _bulat_id(b[a + 1]), _bulat_id(b[a + 2])]))
    return hasil


def _umi_kur_mentah(m, nama_sheet=""):
    """Data rinci per baris (bukan tabel ringkas): dijumlahkan per daerah. Jenis dari nama sheet atau judul kolomnya."""
    nama_wil = ("nama_wilayah", "wilayah", "kabupaten/kota", "kota/kab.", "kota/kab", "kab./kota", "daerah", "pemda")
    for i in range(min(len(m), 80)):
        baris = m.iloc[i].tolist()
        for a, b_ in _segmen_baris(baris):
            kec = [_kecil(x) for x in baris[a:b_]]
            jw = next((j for j, k in enumerate(kec) if k in nama_wil), None)
            jd = next((j for j, k in enumerate(kec) if "debitur" in k), None)
            jn = next((j for j, k in enumerate(kec) if any(x in k for x in ("penyaluran", "pembiayaan")) and "debitur" not in k), None)
            if None in (jw, jd, jn):
                continue
            jenis = _jenis_dari_teks(nama_sheet)
            if jenis is None:
                if "nama_skema" in kec or "jml_penyaluran" in kec:
                    jenis = "KUR"
                elif any("linkage" in k or "penyalur" == k for k in kec):
                    jenis = "UMi"
            if jenis is None:
                continue
            agr = {}
            for r in range(i + 1, len(m)):
                b = m.iloc[r].tolist()[a:b_]
                if all(x is None for x in b):
                    break
                if b[jw] is None or _kecil(b[jw]) in ("total", "jumlah", "grand total"):
                    continue
                n, d = _angka_id(b[jn]), _angka_id(b[jd])
                if n is None and d is None:
                    continue
                w = _wilayah_rapi(b[jw])
                x = agr.setdefault(w, [0.0, 0.0])
                x[0] += n or 0.0
                x[1] += d or 0.0
            if agr:
                return [(jenis, [jenis, w, str(int(round(v[0]))), str(int(round(v[1])))]) for w, v in agr.items()]
    return []


def _umi_kur_longgar(m, nama_sheet=""):
    """Cadangan terakhir bila bentuk tabel tidak cocok dengan dua pembaca di atas: judul kolom dicari dengan kata kunci
    (bukan nama persis), sel kosong di tengah judul tidak masalah, jenis UMi/KUR diambil dari nama sheet atau kolom jenis."""
    kunci_wil = [("kabupaten/kota", "kab/kota", "kota/kab", "kab./kota", "kabupaten", "wilayah", "daerah", "pemda", "kota", "kab", "lokasi", "nama")]
    kunci_deb = ("debitur", "nasabah", "penerima", "akad")
    kunci_nil = ("penyaluran", "pembiayaan", "plafon", "plafond", "outstanding", "realisasi", "nilai", "jumlah (rp)", "rp")
    kunci_jns = ("jenis", "skema", "produk", "program")
    jenis_sheet = _jenis_dari_teks(nama_sheet)
    for i in range(min(len(m), 80)):
        baris = [_kecil(x) for x in m.iloc[i].tolist()]
        if sum(1 for x in baris if x) < 3:
            continue
        jd = next((j for j, k in enumerate(baris) if k and any(x in k for x in kunci_deb)), None)
        if jd is None:
            continue
        jn = next((j for j, k in enumerate(baris) if k and j != jd and not any(x in k for x in kunci_deb)
                   and any(x in k for x in kunci_nil)), None)
        jw = None
        for grup in kunci_wil[0]:
            jw = next((j for j, k in enumerate(baris) if k and j not in (jd, jn) and (k == grup or grup in k)
                       and "kecamatan" not in k and "debitur" not in k), None)
            if jw is not None:
                break
        jj = next((j for j, k in enumerate(baris) if k and j not in (jd, jn, jw) and any(x in k for x in kunci_jns)), None)
        if None in (jn, jw) or (jenis_sheet is None and jj is None):
            continue
        agr, kosong = {}, 0
        for r in range(i + 1, len(m)):
            b = m.iloc[r].tolist()
            if all(x is None or str(x).strip() == "" for x in b):
                kosong += 1
                if kosong >= 3:
                    break
                continue
            kosong = 0
            nm = b[jw]
            if nm is None or _kecil(nm) in ("total", "jumlah", "grand total", "sub total", "subtotal", ""):
                continue
            n, d = _angka_id(b[jn]), _angka_id(b[jd])
            if n is None and d is None:
                continue
            jenis = jenis_sheet or _jenis_dari_teks(b[jj]) or ("KUR" if "kur" in _kecil(b[jj]) else None)
            if jenis is None:
                continue
            x = agr.setdefault((jenis, _wilayah_rapi(nm)), [0.0, 0.0])
            x[0] += n or 0.0
            x[1] += d or 0.0
        if agr:
            return [(k[0], [k[0], k[1], str(int(round(v[0]))), str(int(round(v[1])))]) for k, v in agr.items()]
    return []


def _konv_umi_kur(m, nama_sheet=""):
    hasil = _umi_kur_ringkasan(m, nama_sheet) or _umi_kur_mentah(m, nama_sheet) or _umi_kur_longgar(m, nama_sheet)
    if not hasil:
        return None
    urut = sorted(hasil, key=lambda x: 0 if x[0] == "UMi" else 1)
    return pd.DataFrame([x[1] for x in urut], columns=KOLOM_KETAT["PENYALURAN PEMBIAYAAN UMi & KUR"])


def _nama_pemda(v):
    return re.sub(r"\s+", " ", str(v)).strip().title()


def _persen_bulat(v):
    x = _angka(v)
    if x is None:
        return ""
    return str(round(x * 100)) if abs(x) <= 1.5 else str(round(x))


def _konv_kopdes_mbg(m):
    kop, mbg = None, None
    for i in range(len(m)):
        baris = m.iloc[i].tolist()
        for a, b_ in _segmen_baris(baris):
            kec = [_kecil(x) for x in baris[a:b_]]
            if kec[0] != "pemda":
                continue
            isi = []
            for r in range(i + 1, len(m)):
                b = m.iloc[r].tolist()
                if b[a] is None:
                    break
                isi.append(b)
            if len(kec) >= 4 and "desa" in kec[1] and kop is None:
                kop = pd.DataFrame([[_nama_pemda(b[a]), _bulat(b[a + 1]), _bulat(b[a + 2]), _persen_bulat(b[a + 3])] for b in isi],
                                   columns=KOLOM_KETAT["KOPDES"])
            elif len(kec) >= 3 and "penerima" in kec[1] and mbg is None:
                mbg = pd.DataFrame([[_nama_pemda(b[a]), _bulat(b[a + 1]), _persen_bulat(b[a + 2])] for b in isi],
                                   columns=KOLOM_KETAT["MBG"])
    return kop, mbg


def _konv_digitalisasi(m):
    bagian, cur = {}, None
    for r in range(len(m)):
        baris = m.iloc[r].tolist()
        if baris[0] is not None and (len(baris) < 2 or baris[1] is None):
            cur = _kecil(baris[0])
            bagian[cur] = {}
        elif cur is not None and baris[0] is not None:
            bagian[cur][_kecil(baris[0])] = baris
    def ambil(sek, *kunci, tahun=False):
        d = bagian.get(sek, {})
        if tahun:
            c = [(k, _tahun_di(k)) for k in d if k.startswith("nilai transaksi")]
            return d[max(c, key=lambda x: x[1])[0]][1] if c else None
        for k in kunci:
            for nama, b in d.items():
                if nama.startswith(k):
                    return b[1]
        return None
    if not {"cms", "kkp", "digipay"} <= set(bagian):
        return None
    yo = lambda x: "" if _angka(x) is None else f"{_angka(x) * 100:.2f}".replace(".", ",")
    cms = ["CMS", f"{_bulat(ambil('cms', 'satker total'))} dari {_bulat(ambil('cms', 'satker pengguna'))} Satker pengguna",
           _bulat(ambil("cms", "transaksi")), _bulat(ambil("cms", tahun=True)), yo(ambil("cms", "yoy"))]
    kkp = ["KKP", f"{_bulat(ambil('kkp', 'satker mengajukan'))} dari {_bulat(ambil('kkp', 'satker pengguna'))} Satker pengguna",
           _bulat(ambil("kkp", "transaksi")), _bulat(ambil("kkp", tahun=True)), yo(ambil("kkp", "yoy"))]
    dig = ["digipay", f"{_bulat(ambil('digipay', 'jml satker'))} Satker & {_bulat(ambil('digipay', 'jml vendor'))} Vendor",
           _bulat(ambil("digipay", "jml transaksi")), _bulat(ambil("digipay", tahun=True)), yo(ambil("digipay", "yoy"))]
    # kolom: Platform, Metrik Utama, Jumlah Transaksi, Nilai Transaksi (Rp), Pertumbuhan YoY (%)
    return pd.DataFrame([dig, kkp, cms], columns=KOLOM_KETAT["CAPAIAN DIGITALISASI PEMBAYARAN"])


def konversi_file_kerja(mentah):
    """Kenali file kerja bulanan (bukan format dashboard) dari label di dalamnya, lalu ubah ke format dashboard.
    Mengembalikan {nama data: {"df", "sheet", "catatan"}}. Data yang tidak ditemukan tidak dimasukkan."""
    pekerjaan = [
        ("KINERJA PENDAPATAN APBN", _konv_pendapatan), ("REALISASI BELANJA KL", _konv_belanja_kl),
        ("REALISASI BELANJA NEGARA", _konv_belanja_negara), ("CAPAIAN PENYALURAN TKD", _konv_tkd),
        ("CAPAIAN PENYALURAN TKD WILAYAH", _konv_tkd_wilayah), ("PENYALURAN PEMBIAYAAN UMi & KUR", _konv_umi_kur),
        ("CAPAIAN DIGITALISASI PEMBAYARAN", _konv_digitalisasi),
    ]
    hasil = {}
    KUNCI_UMI = "PENYALURAN PEMBIAYAAN UMi & KUR"
    for nm, m in mentah.items():
        for key, fn in pekerjaan:
            if key == KUNCI_UMI:
                # UMi dan KUR boleh berada di sheet yang berbeda: hasil semua sheet digabung.
                try:
                    d = _konv_umi_kur(m, nm)
                except Exception:
                    d = None
                if d is not None and not d.empty:
                    if key in hasil:
                        gab = pd.concat([hasil[key]["df"], d], ignore_index=True)
                        gab = gab.drop_duplicates(subset=["Jenis Pembiayaan", "Wilayah"], keep="first")
                        gab = gab.sort_values("Jenis Pembiayaan", key=lambda c: c.map({"UMi": 0, "KUR": 1}), kind="stable")
                        hasil[key] = {"df": gab.reset_index(drop=True), "sheet": hasil[key]["sheet"] + " + " + nm,
                                      "sheets": hasil[key]["sheets"] + [nm], "catatan": []}
                    else:
                        hasil[key] = {"df": d, "sheet": nm, "sheets": [nm], "catatan": []}
                continue
            if key in hasil:
                continue
            try:
                d = fn(m)
            except Exception:
                d = None
            if d is not None and not d.empty:
                hasil[key] = {"df": d, "sheet": nm, "catatan": []}
        try:
            kop, mbg = _konv_kopdes_mbg(m)
        except Exception:
            kop, mbg = None, None
        for key, d in (("KOPDES", kop), ("MBG", mbg)):
            if d is not None and not d.empty and key not in hasil:
                hasil[key] = {"df": d, "sheet": nm, "catatan": []}
    dg = hasil.get("CAPAIAN DIGITALISASI PEMBAYARAN")
    if dg is not None:
        # Kolom Keterangan NAIK/TURUN di file kerja kadang tidak cocok dengan angka YoY; cukup diberi catatan.
        for nm, m in mentah.items():
            if nm == dg["sheet"]:
                for r in range(len(m)):
                    b = m.iloc[r].tolist()
                    if _kecil(b[0]) == "yoy" and len(b) > 2 and b[2] is not None and _angka(b[1]) is not None:
                        naik = _kecil(b[2]) == "naik"
                        if (_angka(b[1]) < 0) == naik:
                            dg["catatan"].append(f"keterangan '{b[2]}' di file tidak cocok dengan YoY {_persen2(b[1])}; angka YoY yang dipakai")
                            break
    return hasil


# Sheet berisi nilai KUMULATIF per bulan; dipakai untuk menangkap salah isi (mis. file bulan lain, angka bulan salah).
_SHEET_KUMULATIF = {
    "REALISASI BELANJA NEGARA": "Realisasi Belanja Negara",
    "CAPAIAN PENYALURAN TKD": "Realisasi TKD",
    "REALISASI BELANJA KL": "Realisasi Belanja K/L",
}


def _total_kumulatif(df, sheet):
    """Total realisasi per (tahun, nomor bulan) dari satu tabel; {} bila kolom tidak lengkap."""
    if df is None or df.empty:
        return {}
    kt = kolom_tahun(df)
    kb = next((c for c in df.columns if str(c).strip().lower() == "bulan"), None)
    kr = next((c for c in df.columns if str(c).strip().lower() in ("realisasi (rp)", "realisasi")), None)
    if not (kt and kb and kr):
        return {}
    kn = next((c for c in df.columns if str(c).strip().lower() in ("kategori", "jenis dana", "jenis belanja", "nama belanja")), None)
    d = pd.DataFrame({
        "t": pd.to_numeric(df[kt].astype(str).str.replace(r"\.0$", "", regex=True), errors="coerce"),
        "b": df[kb].astype(str).str.strip().str.lower().map({b: i + 1 for i, b in enumerate(BULAN_URUT)}),
        "v": df[kr].map(_angka_id),
        "n": df[kn].astype(str).str.strip().str.lower() if kn else "",
    }).dropna(subset=["t", "b", "v"])
    if d.empty:
        return {}
    d = d[~d["n"].str.match(r"^(total|jumlah)\b", na=False)]
    hasil = {}
    for (t, b), g in d.groupby(["t", "b"]):
        if sheet == "REALISASI BELANJA NEGARA":
            tot = g[g["n"] == "belanja negara"]
            g = tot if not tot.empty else g
        hasil[(int(t), int(b))] = float(g["v"].sum())
    return hasil


def periksa_kumulatif(sheet, baru, lama):
    """Bandingkan nilai kumulatif bulan yang diunggah dengan bulan sebelum dan sesudahnya yang sudah ada.
    Tampilkan peringatan (tidak memblokir simpan) bila turun, melebihi bulan berikutnya, atau melonjak tajam."""
    nama = _SHEET_KUMULATIF.get(sheet)
    if not nama:
        return
    nb = _total_kumulatif(baru, sheet)
    if not nb:
        return
    nl = _total_kumulatif(lama, sheet)
    nm_bln = [b.capitalize() for b in BULAN_URUT]

    def fmt(v):
        return f"Rp {v / 1e12:,.2f} T".replace(",", "X").replace(".", ",").replace("X", ".") if abs(v) >= 1e12 \
            else f"Rp {v / 1e9:,.2f} M".replace(",", "X").replace(".", ",").replace("X", ".")

    for (t, b), v in sorted(nb.items()):
        sebelum = sorted(k for k in nl if k[0] == t and k[1] < b and k not in nb)
        sesudah = sorted(k for k in nl if k[0] == t and k[1] > b and k not in nb)
        label = f"{nm_bln[b - 1]} {t}"
        if sebelum:
            k = sebelum[-1]
            if v < nl[k]:
                st.warning(f"{nama} {label} ({fmt(v)}) lebih RENDAH dari {nm_bln[k[1] - 1]} ({fmt(nl[k])}). Data ini kumulatif, "
                           "jadi seharusnya tidak turun. Periksa apakah file dan bulan yang dipilih sudah benar.")
        if sesudah:
            k = sesudah[0]
            if v > nl[k]:
                st.warning(f"{nama} {label} ({fmt(v)}) lebih TINGGI dari {nm_bln[k[1] - 1]} ({fmt(nl[k])}) yang sudah tersimpan. "
                           "Data kumulatif seharusnya makin besar tiap bulan. Periksa apakah file ini memang posisi bulan tersebut.")
        if sebelum and not sesudah:
            k = sebelum[-1]
            naik = v - nl[k]
            rata = nl[k] / k[1] if k[1] else 0
            if rata > 0 and naik > 3 * rata * (b - k[1]) and naik > 0:
                st.warning(f"{nama} {label} naik {fmt(naik)} dari {nm_bln[k[1] - 1]}, lebih dari 3 kali rata-rata kenaikan per bulan sejauh ini. "
                           "Pastikan angka ini memang posisi akhir bulan yang dipilih.")



def _kunci_periode(df):
    """Seri 'tahun|bulan' (huruf kecil) per baris, atau None bila tabel tidak punya kolom Tahun dan Bulan."""
    kt = kolom_tahun(df)
    kb = next((c for c in df.columns if str(c).strip().lower() == "bulan"), None)
    if kt is None or kb is None:
        return None
    th = df[kt].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    bl = df[kb].astype(str).str.strip().str.lower()
    return th + "|" + bl


def buang_periode_sama(lama, baru):
    """Buang dari data lama baris yang periodenya (Tahun + Bulan) sama dengan periode di file baru.
    Mengembalikan (data lama sisa, jumlah baris dibuang, daftar nama periode yang diganti)."""
    kl, kb = _kunci_periode(lama), _kunci_periode(baru)
    if kl is None or kb is None:
        return lama, 0, []
    ada = set(kb[kb.str.strip("|") != ""])
    ada = {k for k in ada if not k.startswith("nan|") and not k.endswith("|nan") and not k.endswith("|")}
    hapus = kl.isin(ada)
    if not hapus.any():
        return lama, 0, []
    nm = [b.capitalize() for b in BULAN_URUT]
    nama = []
    for k in sorted(set(kl[hapus])):
        t, b = k.split("|", 1)
        nama.append(f"{b.capitalize()} {t}")
    return lama[~hapus].reset_index(drop=True), int(hapus.sum()), nama


def siapkan_simpan(sheet, baru, mode, tampil=True):
    """Periksa satu tabel terhadap data yang sudah ada dan tampilkan peringatan. Mengembalikan (hasil siap simpan atau None, jumlah baris baru)."""
    lama = get_data(sheet)
    lama = lama if lama is not None else pd.DataFrame()
    th_lama = daftar_tahun(lama)
    gabung = (mode == "Tambahkan ke data yang ada") and not lama.empty
    siap = True

    baru, n_diubah, kolom_ambigu = normalkan_angka(baru)
    if n_diubah:
        st.info(f"{n_diubah} sel angka berdesimal titik (mis. 12.5) otomatis diubah menjadi koma (12,5) "
                "supaya terbaca benar oleh dashboard.")
    if kolom_ambigu:
        st.warning("Kolom " + ", ".join(md(x) for x in kolom_ambigu) + " berisi angka seperti 12.500. Dashboard membacanya sebagai "
                   "dua belas ribu lima ratus. Bila maksudnya 12,5 tulis 12,5. Bila memang 12.500, abaikan peringatan ini.")
    salah_bulan = bulan_tak_dikenal(baru)
    if salah_bulan:
        st.warning("Nilai kolom Bulan tidak dikenali: " + ", ".join(md(x) for x in salah_bulan)
                   + ". Tulis nama bulan Indonesia (Januari sampai Desember).")

    if gabung:
        peta = {str(c).strip().lower(): c for c in lama.columns}
        baru = baru.rename(columns={c: peta.get(str(c).strip().lower(), c) for c in baru.columns})
        hilang = [c for c in lama.columns if c not in baru.columns]
        lebih = [c for c in baru.columns if c not in lama.columns]
        if not [c for c in baru.columns if c in lama.columns]:
            siap = False
            st.error("Tidak ada nama kolom yang sama dengan data lama, jadi tidak bisa ditambahkan.")
        else:
            if hilang:
                st.warning("Kolom ini ada di data lama tetapi tidak ada di file Anda, nilainya akan kosong: "
                           + ", ".join(md(x) for x in hilang))
            if lebih:
                st.warning("Kolom ini hanya ada di file Anda dan akan ikut ditambahkan: " + ", ".join(md(x) for x in lebih))

    th_baru = daftar_tahun(baru)
    c_th = kolom_tahun(baru)
    if c_th is None and (th_lama or gabung):
        st.warning("Tabel ini tidak punya kolom Tahun. Dashboard memakai kolom Tahun untuk memisahkan data per tahun. "
                   "Tambahkan kolom Tahun supaya data tahun lama tetap bisa dipilih.")
    elif c_th is not None and not th_baru:
        st.warning("Kolom Tahun ada, tetapi isinya bukan angka tahun (mis. 2027).")
    if gabung and th_lama and th_baru and set(th_baru) <= set(th_lama):
        st.info("Semua tahun di tabel ini (" + ", ".join(map(str, th_baru)) + ") sudah ada di data lama. "
                "Baris yang sama persis akan dilewati.")
    try:
        periksa_kumulatif(sheet, baru, lama)
    except Exception:
        pass   # pemeriksaan tambahan; tidak boleh menggagalkan unggahan
    st.dataframe(baru.head(30).fillna(""), use_container_width=True, hide_index=True)
    if not siap:
        return None, 0
    if gabung:
        _ada_bln = any(str(c).strip().lower() == "bulan" for c in baru.columns)
        # Periode (Tahun + Bulan) yang sama dengan file baru diganti seluruhnya, supaya angka koreksi tidak berdampingan dengan angka lama.
        lama, _n_ganti, _periode_ganti = buang_periode_sama(lama, baru)
        if _n_ganti:
            st.info(f"Data periode {', '.join(_periode_ganti)} yang sudah tersimpan ({_n_ganti} baris) akan DIGANTI dengan isi file ini. "
                    "Periode lain tidak diubah.")
        _bagian = [jadikan_teks(baru), jadikan_teks(lama)] if _ada_bln else [jadikan_teks(lama), jadikan_teks(baru)]
        hasil = pd.concat(_bagian, ignore_index=True).drop_duplicates().reset_index(drop=True)
        return hasil, len(hasil) - len(lama)
    hasil = jadikan_teks(baru)
    return hasil, len(hasil)


def baca_riwayat_berkas():
    """Isi berkas riwayat apa adanya (semua kolom teks), urutan asli. None bila tidak ada berkas."""
    try:
        if BERKAS_RIWAYAT.is_file():
            return pd.read_csv(BERKAS_RIWAYAT, encoding="utf-8-sig", dtype=str).fillna("")
    except Exception:
        pass
    return None


def hapus_riwayat(nomor):
    """Hapus baris riwayat bernomor `nomor` (indeks pada berkas). Mengembalikan jumlah baris yang dihapus."""
    d = baca_riwayat_berkas()
    if d is None or not nomor:
        return 0
    sisa = d.drop(index=[n for n in nomor if n in d.index])
    sisa.to_csv(BERKAS_RIWAYAT, index=False, encoding="utf-8-sig")
    return len(d) - len(sisa)


EKS_FOTO_LATAR = (".png", ".jpg", ".jpeg", ".webp")


@st.cache_data(show_spinner=False, max_entries=4)
def _foto_latar_uri(path_str, waktu_ubah, maks=1400):
    """Foto latar dikecilkan lalu disematkan sebagai data URI (cache menyegar bila file berubah). '' bila gagal."""
    try:
        from PIL import Image, ImageOps
        g = ImageOps.exif_transpose(Image.open(path_str)).convert("RGB")
        g.thumbnail((maks, maks))
        buf = io.BytesIO()
        g.save(buf, format="JPEG", quality=74, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ""


def css_latar_kppn():
    """CSS latar halaman masuk memakai foto gedung KPPN (folder foto_kppn atau data/foto_kppn, sama seperti halaman Home).
    Bila tidak ada foto, latar aurora bawaan tetap dipakai."""
    akar = Path(__file__).resolve().parent.parent
    for folder in (akar / "data" / "foto_kppn", akar / "foto_kppn", akar / "assets" / "foto_kppn", akar / "data" / "foto"):
        try:
            if not folder.is_dir():
                continue
            daftar = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in EKS_FOTO_LATAR),
                            key=lambda p: p.name.lower())
            if not daftar:
                continue
            uri = _foto_latar_uri(str(daftar[0]), daftar[0].stat().st_mtime)
            if not uri:
                continue
            return (
                "<style>"
                "@keyframes fotoZoom{0%{transform:scale(1.02);}50%{transform:scale(1.09);}100%{transform:scale(1.02);}}"
                ".stApp:has(.st-key-kartu_masuk) [data-testid=\"stMain\"]::before{inset:-2% !important;filter:none !important;"
                "background:linear-gradient(180deg,rgba(4,21,38,.50) 0%,rgba(7,35,60,.62) 55%,rgba(4,21,38,.88) 100%),"
                "radial-gradient(60% 50% at 50% 38%,rgba(11,58,92,.0),rgba(4,16,30,.55) 100%),"
                f"url('{uri}') center 38%/cover no-repeat !important;"
                "animation:fotoZoom 36s ease-in-out infinite !important;}"
                ".stApp:has(.st-key-kartu_masuk) [data-testid=\"stMain\"]{background:#041526 !important;}"
                "@media(prefers-reduced-motion:reduce){.stApp:has(.st-key-kartu_masuk) [data-testid=\"stMain\"]::before{animation:none !important;}}"
                "</style>")
        except OSError:
            continue
    return ""



def sandi_admin():
    try:
        return str(st.secrets.get("ADMIN_PASSWORD", "") or "")
    except Exception:
        return ""


# =====================================================
# 3. HEADER
# =====================================================
tampilkan_header()

# =====================================================
# 4. MASUK ADMIN
#    Login lewat Supabase Auth (email + kata sandi). Bila Supabase belum diatur, dipakai ADMIN_PASSWORD seperti sebelumnya.
#    Pengamanan: daftar email admin, batas percobaan gagal, sesi berakhir otomatis, token dicabut saat keluar.
# =====================================================
BATAS_GAGAL = 5            # percobaan gagal sebelum akun/email dikunci sementara
JEDA_KUNCI = 10 * 60       # lama kunci (detik)
BATAS_DIAM = 30 * 60       # sesi berakhir bila tidak ada aktivitas selama ini (detik)
BATAS_SESI = 8 * 3600      # sesi berakhir paling lama sekian detik sejak masuk


@st.cache_resource
def _buku_gagal():
    return {"kunci": threading.Lock(), "data": {}}


def _kunci_email(email):
    return "email:" + (email or "-").strip().lower()[:120]


def _sisa_kunci(email):
    """Sisa detik kunci untuk email ini (atau kunci global bila terlalu banyak gagal dari mana pun). 0 = tidak terkunci."""
    b, skrg, sisa = _buku_gagal(), time.time(), 0
    with b["kunci"]:
        for k, batas in ((_kunci_email(email), BATAS_GAGAL), ("semua", BATAS_GAGAL * 4)):
            daftar = [t for t in b["data"].get(k, []) if skrg - t < JEDA_KUNCI]
            if daftar:
                b["data"][k] = daftar
            else:
                b["data"].pop(k, None)
            if len(daftar) >= batas:
                sisa = max(sisa, int(JEDA_KUNCI - (skrg - daftar[-1])) + 1)
    return sisa


def _catat_gagal(email):
    """Catat satu percobaan gagal. Mengembalikan jumlah gagal untuk email ini dalam jendela waktu."""
    b, skrg = _buku_gagal(), time.time()
    with b["kunci"]:
        for k in (_kunci_email(email), "semua"):
            b["data"][k] = [t for t in b["data"].get(k, []) if skrg - t < JEDA_KUNCI] + [skrg]
        return len(b["data"][_kunci_email(email)])


def _hapus_gagal(email):
    b = _buku_gagal()
    with b["kunci"]:
        b["data"].pop(_kunci_email(email), None)


def _auth_konfig():
    """(url, kunci) Supabase untuk login, atau None. Kunci sebaiknya SUPABASE_ANON_KEY (publishable); bila tidak ada dipakai SUPABASE_KEY."""
    try:
        url = str(st.secrets.get("SUPABASE_URL", "") or "").strip().rstrip("/")
        kunci = str(st.secrets.get("SUPABASE_ANON_KEY", "") or st.secrets.get("SUPABASE_KEY", "") or "").strip()
    except Exception:
        return None
    return (url, kunci) if url and kunci else None


def _email_admin():
    try:
        v = st.secrets.get("ADMIN_EMAILS", "")
    except Exception:
        return set()
    if isinstance(v, str):
        v = v.replace(";", ",").split(",")
    try:
        return {str(x).strip().lower() for x in (v or []) if str(x).strip()}
    except Exception:
        return set()


def _berhak_admin(pengguna):
    """Akun boleh jadi admin bila emailnya ada di ADMIN_EMAILS, atau app_metadata.role = admin (hanya bisa diatur lewat server Supabase)."""
    pengguna = pengguna or {}
    em = str(pengguna.get("email", "") or "").strip().lower()
    peran = (pengguna.get("app_metadata") or {}).get("role")
    return bool(em) and (em in _email_admin() or peran == "admin")


def _masuk_supabase(email, sandi):
    """Login ke Supabase Auth. Mengembalikan (pengguna, token, galat). galat: None | 'salah' | 'batas' | 'layanan'."""
    import requests
    url, kunci = _auth_konfig()
    try:
        r = requests.post(f"{url}/auth/v1/token", params={"grant_type": "password"},
                          headers={"apikey": kunci, "Content-Type": "application/json"},
                          json={"email": email, "password": sandi}, timeout=15)
    except requests.RequestException:
        return None, None, "layanan"
    if r.status_code == 200:
        try:
            d = r.json()
        except ValueError:
            return None, None, "layanan"
        return d.get("user") or {}, d.get("access_token"), None
    if r.status_code == 429:
        return None, None, "batas"
    if r.status_code in (400, 401, 422):
        return None, None, "salah"
    return None, None, "layanan"


def _cabut_token(token):
    """Akhiri sesi ini di Supabase (hanya sesi ini, bukan semua perangkat)."""
    kf = _auth_konfig()
    if not token or kf is None:
        return
    try:
        import requests
        requests.post(f"{kf[0]}/auth/v1/logout", params={"scope": "local"}, timeout=5,
                      headers={"apikey": kf[1], "Authorization": "Bearer " + token})
    except Exception:
        pass


def keluar_admin(pesan=None):
    _cabut_token(st.session_state.pop("admin_token", None))
    for k in ("admin_email", "admin_masuk_pada", "admin_terakhir"):
        st.session_state.pop(k, None)
    st.session_state["admin_ok"] = False
    if pesan:
        st.session_state["pesan_masuk"] = pesan


def _aman_log(t):
    return re.sub(r"[\r\n\t]+", " ", str(t or "")).strip()[:80]


# ---- MFA (TOTP, RFC 6238) tanpa paket tambahan. Kunci rahasia: ADMIN_TOTP_SECRET di secrets.toml ----
BATAS_OTP = 5 * 60         # waktu memasukkan kode MFA setelah kata sandi benar (detik)


@st.cache_resource
def _buku_otp():
    return {"kunci": threading.Lock(), "terakhir": {}}


def _rahasia_totp():
    try:
        return str(st.secrets.get("ADMIN_TOTP_SECRET", "") or "").replace(" ", "").upper()
    except Exception:
        return ""


def _kunci_totp(rahasia):
    try:
        k = base64.b32decode(rahasia + "=" * (-len(rahasia) % 8))
        return k if len(k) >= 10 else None
    except Exception:
        return None


def _status_totp():
    """'tidak' = MFA belum diatur, 'aktif' = siap dipakai, 'rusak' = kunci ada tetapi tidak sah (login ditolak)."""
    r = _rahasia_totp()
    if not r:
        return "tidak"
    return "aktif" if _kunci_totp(r) else "rusak"


def _totp_kode(kunci, langkah):
    d = hmac.new(kunci, struct.pack(">Q", langkah), "sha1").digest()
    o = d[-1] & 15
    return f"{(struct.unpack('>I', d[o:o + 4])[0] & 0x7FFFFFFF) % 1000000:06d}"


def _cek_totp(email, kode):
    """Benar bila kode cocok (toleransi satu jendela 30 detik) dan belum pernah dipakai (anti pakai ulang)."""
    kunci = _kunci_totp(_rahasia_totp())
    if kunci is None or not (len(kode) == 6 and kode.isdigit()):
        return False
    skrg = int(time.time() // 30)
    b = _buku_otp()
    for g in (0, -1, 1):
        if hmac.compare_digest(kode, _totp_kode(kunci, skrg + g)):
            with b["kunci"]:
                if skrg + g <= b["terakhir"].get(email, 0):
                    return False
                b["terakhir"][email] = skrg + g
            return True
    return False


def _kepala_kartu(judul, sub):
    st.markdown(
        '<div class="lg-kepala"><div class="lg-ikon"><svg viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6l7-3z"/>'
        '<path d="M9.5 12.2l1.8 1.8 3.4-3.6"/></svg></div>'
        f'<div><div class="lg-judul">{esc(judul)}</div><div class="lg-sub">{esc(sub)}</div></div></div>',
        unsafe_allow_html=True)


def _selesai_masuk(em, token):
    _hapus_gagal(em)
    st.session_state.pop("otp_tunggu", None)
    st.session_state.update(admin_ok=True, admin_token=token, admin_email=em,
                            admin_masuk_pada=time.time(), admin_terakhir=time.time())
    catat_riwayat("Keamanan", "Masuk admin" + (" (dengan MFA)" if _status_totp() == "aktif" else ""), 0,
                  _aman_log(em) or "kata sandi admin")
    st.rerun()


SANDI = sandi_admin()
MODE_SUPABASE = _auth_konfig() is not None

# Sesi yang sudah berjalan: berakhir bila terlalu lama atau tidak ada aktivitas.
if st.session_state.get("admin_ok"):
    _skrg = time.time()
    _m, _t = st.session_state.get("admin_masuk_pada"), st.session_state.get("admin_terakhir")
    if _m is None or _t is None:
        keluar_admin()
    elif _skrg - _m > BATAS_SESI:
        keluar_admin("Sesi admin berakhir (maksimal 8 jam). Silakan masuk lagi.")
    elif _skrg - _t > BATAS_DIAM:
        keluar_admin("Sesi admin berakhir karena 30 menit tidak ada aktivitas. Silakan masuk lagi.")
    else:
        st.session_state["admin_terakhir"] = _skrg

if not st.session_state.get("admin_ok"):
    if not MODE_SUPABASE and not SANDI:
        st.markdown(
            '<div class="notis"><b>Login admin belum diatur.</b> Halaman ini terkunci supaya tidak sembarang orang '
            'bisa mengubah data. Isi file <b>.streamlit/secrets.toml</b> (atau Settings, lalu Secrets, pada Streamlit Cloud):<br>'
            '<b>SUPABASE_URL = "https://xxxx.supabase.co"</b><br>'
            '<b>SUPABASE_ANON_KEY = "kunci publishable/anon Supabase"</b><br>'
            '<b>ADMIN_EMAILS = ["email-admin@contoh.go.id"]</b><br>'
            'Buat akun admin di Supabase (Authentication, lalu Users). Atau, tanpa Supabase, isi satu baris '
            '<b>ADMIN_PASSWORD = "isi-sandi-anda"</b>. Setelah itu restart Streamlit dan muat ulang halaman ini.</div>',
            unsafe_allow_html=True)
        st.stop()

    _css_foto = css_latar_kppn()
    if _css_foto:
        st.markdown(_css_foto, unsafe_allow_html=True)

    _otp = st.session_state.get("otp_tunggu")
    if _otp and time.time() - _otp["sejak"] > BATAS_OTP:
        _cabut_token(_otp.get("token"))
        st.session_state.pop("otp_tunggu", None)
        st.session_state["pesan_masuk"] = "Waktu verifikasi MFA habis. Silakan masuk lagi."
        _otp = None
    if _otp:
        with st.container(key="kartu_masuk"):
            _kepala_kartu("Verifikasi MFA", "Masukkan kode 6 digit dari aplikasi Authenticator")
            with st.form("form_otp"):
                kode = st.text_input("Kode MFA", max_chars=6, placeholder="123456")
                kirim = st.form_submit_button("Verifikasi", type="primary")
            batal = st.button("Batal", key="otp_batal")
            st.markdown('<div class="lg-kaki">Kode berganti setiap 30 detik dan hanya berlaku sekali pakai.</div>', unsafe_allow_html=True)
            if batal:
                _cabut_token(_otp.get("token"))
                st.session_state.pop("otp_tunggu", None)
                st.rerun()
            if kirim:
                em = _otp["email"]
                sisa = _sisa_kunci(em)
                if sisa > 0:
                    st.error(f"Terlalu banyak percobaan gagal. Coba lagi dalam {-(-sisa // 60)} menit.")
                elif _cek_totp(em, kode.strip()):
                    _selesai_masuk(em, _otp.get("token"))
                else:
                    time.sleep(1)
                    n = _catat_gagal(em)
                    if n >= BATAS_GAGAL:
                        _cabut_token(_otp.get("token"))
                        st.session_state.pop("otp_tunggu", None)
                        catat_riwayat("Keamanan", "Akun dikunci sementara (kode MFA salah berulang)", 0, _aman_log(em))
                        st.error(f"Terlalu banyak percobaan gagal. Dikunci {JEDA_KUNCI // 60} menit.")
                    else:
                        st.error(f"Kode MFA salah atau sudah dipakai. Sisa percobaan: {BATAS_GAGAL - n}.")
        st.stop()

    st.markdown(
        '<div class="lg-merek"><span class="lg-lencana">Area Terbatas</span>'
        '<div class="lg-nama">SIPANDA <span>Admin</span></div>'
        '<div class="lg-ket">Dashboard Kinerja APBN · KPPN Lhokseumawe</div></div>', unsafe_allow_html=True)
    with st.container(key="kartu_masuk"):
        _kepala_kartu("Masuk Admin", "Khusus petugas KPPN Lhokseumawe")
        _pesan_masuk = st.session_state.pop("pesan_masuk", None)
        if _pesan_masuk:
            st.info(_pesan_masuk)
        with st.form("form_masuk_admin"):
            if MODE_SUPABASE:
                email = st.text_input("Email admin", placeholder="nama@kppn.go.id")
            else:
                email = ""
            sandi = st.text_input("Kata sandi", type="password")
            masuk = st.form_submit_button("Masuk", type="primary")
        st.markdown(
            '<div class="lg-kaki">' + ("Dilindungi Supabase Auth. " if MODE_SUPABASE else "")
            + 'Sesi berakhir otomatis setelah 30 menit tidak aktif.</div>', unsafe_allow_html=True)

        if masuk:
            em = email.strip()
            sisa = _sisa_kunci(em)
            if sisa > 0:
                st.error(f"Terlalu banyak percobaan gagal. Coba lagi dalam {-(-sisa // 60)} menit.")
            elif not sandi or (MODE_SUPABASE and not em):
                st.error("Isi email dan kata sandi." if MODE_SUPABASE else "Isi kata sandi.")
            else:
                token, galat, ok = None, None, False
                if MODE_SUPABASE:
                    pengguna, token, galat = _masuk_supabase(em, sandi)
                    ok = galat is None and _berhak_admin(pengguna)
                    if galat is None and not ok:
                        _cabut_token(token)
                        galat = "salah"
                else:
                    ok = hmac.compare_digest(sandi.encode(), SANDI.encode())
                    galat = None if ok else "salah"
                if ok and _status_totp() == "rusak":
                    _cabut_token(token)
                    st.error("Kunci MFA (ADMIN_TOTP_SECRET) tidak sah, jadi login ditolak demi keamanan. Perbaiki di secrets.toml.")
                elif ok and _status_totp() == "aktif":
                    # kata sandi benar, tinggal kode MFA; hitungan gagal baru dihapus setelah MFA lolos
                    st.session_state["otp_tunggu"] = {"email": em, "token": token, "sejak": time.time()}
                    st.rerun()
                elif ok:
                    _selesai_masuk(em, token)
                elif galat == "layanan":
                    st.error("Layanan login (Supabase) tidak bisa dihubungi. Coba lagi sebentar lagi.")
                elif galat == "batas":
                    st.error("Supabase membatasi permintaan login untuk sementara. Tunggu beberapa menit lalu coba lagi.")
                else:
                    time.sleep(1)          # memperlambat tebak-tebakan sandi
                    n = _catat_gagal(em)
                    if n >= BATAS_GAGAL:
                        catat_riwayat("Keamanan", "Akun dikunci sementara (gagal masuk berulang)", 0, _aman_log(em))
                        st.error(f"Terlalu banyak percobaan gagal. Dikunci {JEDA_KUNCI // 60} menit.")
                    else:
                        st.error(("Email atau kata sandi salah, atau akun ini tidak punya akses admin."
                                  if MODE_SUPABASE else "Kata sandi salah.")
                                 + f" Sisa percobaan: {BATAS_GAGAL - n}.")
    st.markdown(
        '<div class="lg-jaminan"><span>Percobaan masuk dibatasi</span><span>Sesi berakhir otomatis</span>'
        + ('<span>Verifikasi MFA aktif</span>' if _status_totp() == "aktif" else '<span>Khusus petugas berwenang</span>')
        + '</div><div class="lg-hak">Kementerian Keuangan RI · Direktorat Jenderal Perbendaharaan</div>', unsafe_allow_html=True)
    st.stop()

# Judul halaman hanya tampil setelah admin masuk
st.markdown("""
<div class="ph">
  <div class="ph-k">KPPN LHOKSEUMAWE · KHUSUS ADMIN</div>
  <div class="ph-t">Unggah dan Perbarui Data Dashboard</div>
  <div class="ph-s">Tambahkan data tahun atau bulan baru tanpa menghapus data lama, atau ganti seluruh data</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 5. STATUS SEMUA DATA
# =====================================================
def _toast(pesan):
    """Notifikasi pop-up singkat di pojok layar (tetap jalan bila versi Streamlit tidak mendukung ikon Material)."""
    try:
        st.toast(pesan, icon=":material/check_circle:")
    except Exception:
        try:
            st.toast(pesan)
        except Exception:
            pass


_notif = st.session_state.pop("notif_sukses", None)
if _notif:
    _toast("Data berhasil diunggah dan sudah dipakai dashboard.")
    _baris_n = "".join(
        f'<tr><td class="nm">{esc(n)}</td><td>{j:,}</td><td>{("+" + format(t, ",")) if t > 0 else "0"}</td></tr>'.replace(",", ".")
        for n, j, t in _notif["rincian"])
    st.markdown(
        '<div style="background:#E9F8EF;border:1px solid #BFE6CD;border-left:5px solid #1E9E55;border-radius:10px;padding:14px 18px;">'
        '<div style="font-size:16px;font-weight:700;color:#0F6B38;">Data berhasil diunggah</div>'
        f'<div style="font-size:12.5px;color:#2F6B4A;margin-top:3px;">{esc(_notif["waktu"])} WIB · periode {esc(_notif["periode"])} · '
        f'{esc(_notif["mode"])} · berkas {esc(_notif["berkas"])}</div>'
        '<div style="font-size:12.5px;color:#2F6B4A;margin-top:2px;">Dashboard sudah memakai data ini. Muat ulang halaman dashboard bila masih menampilkan angka lama.</div>'
        '</div>', unsafe_allow_html=True)
    st.markdown('<div class="rt-wrap" style="margin-top:10px"><table class="rt"><thead><tr><th>Data tersimpan</th><th>Total baris</th><th>Baris baru</th></tr></thead>'
                f'<tbody>{_baris_n}</tbody></table></div>', unsafe_allow_html=True)
if st.session_state.get("pesan_admin"):
    _pesan_a = st.session_state.pop("pesan_admin")
    if not _notif:
        _toast(_pesan_a)
    if not _notif:
        st.success(_pesan_a)

st.markdown('<div class="sj">Sumber data saat ini</div>', unsafe_allow_html=True)
baris = ""
for sheet, label in DAFTAR_DATA:
    _sumber = sumber_data(sheet)
    if _sumber != "Google Sheets":
        _w = waktu_unggahan(sheet)
        diubah = _w.strftime("%d/%m/%Y %H:%M") if _w else ""
        _nama_chip = "Database Supabase" if _sumber == "database Supabase" else "File unggahan"
        status = f'<span class="chip ok">{_nama_chip}</span> <span style="color:#5B6F82;font-size:12px">diubah {diubah}</span>'
    else:
        status = '<span class="chip nl">Google Sheets</span>'
    baris += f'<tr><td class="nm">{esc(label)}</td><td>{esc(sheet)}</td><td>{status}</td></tr>'
st.markdown('<div class="rt-wrap"><table class="rt"><thead><tr><th>Data</th><th>Nama sheet</th><th>Sumber yang dipakai</th></tr></thead>'
            f'<tbody>{baris}</tbody></table></div>', unsafe_allow_html=True)

# Status penyimpanan Supabase + pemindahan file unggahan di server ke Supabase
_sb_ok, _sb_pesan = status_supabase()
if _sb_ok:
    st.caption("Penyimpanan Supabase: terhubung. Data yang disimpan dari halaman ini tersimpan di database dan tidak hilang saat aplikasi di-deploy ulang.")
    _lokal = berkas_lokal_ada()
    _belum = [x for x in _lokal if sumber_data(x) != "database Supabase"]
    if _belum:
        st.info(f"{len(_belum)} data masih berupa file di server dan belum ada di Supabase. Pindahkan supaya tidak hilang saat deploy ulang.")
        if st.button("Pindahkan file unggahan di server ke Supabase", key="adm_pindah"):
            try:
                _n = pindahkan_lokal_ke_supabase()
                catat_riwayat("Keamanan", "Pindahkan file unggahan ke Supabase", _n, f"{_n} data dipindahkan")
                st.cache_data.clear()
                st.session_state["pesan_admin"] = f"{_n} data dipindahkan ke Supabase. Data yang sudah ada di Supabase tidak ditimpa."
                st.rerun()
            except Exception as e:
                st.error(f"Gagal memindahkan: {md(e)}")
else:
    st.caption("Penyimpanan Supabase: " + md(_sb_pesan) + ". Data disimpan sebagai file di server (bisa hilang saat deploy ulang).")

# =====================================================
# 6. UNGGAH (SEMUA JENIS DATA DIKENALI OTOMATIS)
# =====================================================
st.markdown('<div class="sj">Unggah data</div>', unsafe_allow_html=True)
label_ke_sheet = {label: sheet for sheet, label in DAFTAR_DATA}
sheet_ke_label = {sheet: label for sheet, label in DAFTAR_DATA}
KUNCI = [s for s, _ in DAFTAR_DATA if s in KOLOM_WAJIB]

mode = st.radio(
    "Cara menyimpan",
    ["Tambahkan ke data yang ada", "Ganti seluruh data"],
    horizontal=True, key="adm_mode",
    help="Tambahkan: baris baru ditaruh di bawah data lama, jadi data tahun sebelumnya tetap bisa dilihat. "
         "Ganti: data lama diganti seluruhnya dengan isi file.",
)
if mode == "Tambahkan ke data yang ada":
    st.caption("Cocok untuk data tahun atau bulan baru, misalnya 2027. Baris yang persis sama dengan data lama tidak dobel.")
else:
    st.caption("Seluruh data lama akan diganti. Pastikan file berisi data lengkap, termasuk tahun-tahun sebelumnya.")

berkas = st.file_uploader("File data (CSV atau Excel). Jenis data dan sheet dikenali otomatis dari judul kolomnya.",
                          type=["csv", "xlsx", "xls"], key="adm_file")

if berkas is not None and berkas.size > BATAS_UKURAN_MB * 1024 * 1024:
    st.error(f"File terlalu besar ({berkas.size / 1048576:.1f} MB). Batas {BATAS_UKURAN_MB} MB. Pecah file atau kecilkan isinya.")
    berkas = None

if berkas is not None:
    try:
        mentah = baca_semua_mentah(berkas)
    except Exception as e:
        mentah = None
        st.error(f"File tidak bisa dibaca: {md(e)}")
    if mentah is not None and _JUMLAH_DIBERSIHKAN[0]:
        st.warning(f"{_JUMLAH_DIBERSIHKAN[0]} sel berisi kode HTML atau skrip, kode itu dibuang otomatis demi keamanan "
                   "(tag format polos seperti <br> dan <b> tetap dipertahankan). Periksa pratinjau di bawah.")

    if mentah is not None:
        if not mentah:
            st.error("File kosong, tidak ada isi yang bisa dibaca.")
        else:
            temuan, tak_dikenal, ditolak = deteksi_data(mentah, KUNCI)
            # File kerja bulanan (bukan format dashboard) dikenali dari label di dalamnya lalu dikonversi otomatis.
            _sudah = {x["key"] for x in temuan}
            for _k, _v in konversi_file_kerja(mentah).items():
                if _k in _sudah or _k not in KUNCI:
                    continue
                if kolom_wajib_hilang(_k, _v["df"].columns) or nilai_wajib_hilang(_k, _v["df"]):
                    continue
                temuan.append({"key": _k, "sheet": _v["sheet"], "baris": None, "df": _v["df"],
                               "catatan": ["dikonversi otomatis dari format file kerja"] + _v["catatan"],
                               "sheets": _v.get("sheets"), "skor": (0,), "blok": (_v["sheet"], -1, 0)})
            _urut = {s: n for n, s in enumerate(KUNCI)}
            temuan.sort(key=lambda x: _urut[x["key"]])
            _dipakai = set()
            for _x in temuan:
                _dipakai |= set(_x.get("sheets") or [_x["sheet"]])
            tak_dikenal = [s for s in mentah if s not in _dipakai]

            with st.expander("Data tidak terdeteksi atau salah deteksi? Atur manual"):
                man = st.selectbox("Jenis data", ["(tidak perlu)"] + list(label_ke_sheet), key="adm_man_jenis")
                if man != "(tidak perlu)":
                    key_m = label_ke_sheet[man]
                    sh_m = st.selectbox("Sheet", list(mentah), key="adm_man_sheet") if len(mentah) > 1 else list(mentah)[0]
                    m_m = mentah[sh_m]
                    br_m = st.number_input("Judul kolom di baris ke- (0 = cari otomatis)", min_value=0, max_value=len(m_m),
                                           value=0, step=1, key="adm_man_baris")
                    if br_m > 0:
                        seg = [s for s in _segmen_baris(m_m.iloc[int(br_m) - 1].tolist()) if s[1] - s[0] >= 2]
                        blok = (int(br_m) - 1,) + max(seg, key=lambda s: s[1] - s[0]) if seg else None
                    else:
                        c = cari_judul(m_m, key_m)
                        blok = c[:3] if c else None
                    if blok is None:
                        st.error("Tidak ditemukan baris judul kolom di sheet itu.")
                    else:
                        d_m, cat_m = bentuk_tabel(m_m, key_m, *blok)
                        h_m = kolom_wajib_hilang(key_m, d_m.columns)
                        if h_m or d_m.empty:
                            st.error("Kolom wajib belum ada: " + "; ".join(md(x) for x in h_m) + ". Kolom yang terbaca: "
                                     + ", ".join(md(x) for x in d_m.columns[:15]))
                        else:
                            temuan = [x for x in temuan if x["key"] != key_m] + [
                                {"key": key_m, "sheet": sh_m, "baris": blok[0] + 1, "df": d_m, "catatan": cat_m,
                                 "skor": (0,), "blok": (sh_m, blok[0], blok[1])}]
                            urut = {s: n for n, s in enumerate(KUNCI)}
                            temuan.sort(key=lambda x: urut[x["key"]])
                            st.success("Pengaturan manual dipakai untuk " + man + ".")

            if not temuan:
                st.error("Tidak ada data yang dikenali dari file ini. Sheet yang terbaca: " + ", ".join(md(x) for x in mentah)
                         + ". Program mengenali file kerja bulanan (sheet PENDAPATAN, REALISASI BELANJA KL, BELANJA NEGARA, "
                         "PENYALURAN TKD, UMI KUR, KOPDES MBG, DIGITALISASI) dan file berformat dashboard. "
                         "Bila file Anda berbeda, pakai pengaturan manual di atas.")
            else:
                baris = ""
                for x in temuan:
                    asal = "" if x["sheet"] == "CSV" else f"sheet {esc(x['sheet'])}, "
                    baris += (f'<tr><td class="nm">{esc(sheet_ke_label[x["key"]])}</td>'
                              f'<td>{asal}{("judul di baris " + str(x["baris"])) if x["baris"] else "dikonversi otomatis dari file kerja"}</td><td>{len(x["df"]):,}</td></tr>'.replace(",", "."))
                st.markdown(f'<div class="notis"><b>{len(temuan)}</b> jenis data dikenali dari file ini:</div>', unsafe_allow_html=True)
                st.markdown('<div class="rt-wrap"><table class="rt"><thead><tr><th>Data</th><th>Diambil dari</th><th>Baris</th></tr></thead>'
                            f'<tbody>{baris}</tbody></table></div>', unsafe_allow_html=True)
                if tak_dikenal:
                    st.caption("Sheet yang tidak dikenali dan dilewati: " + ", ".join(md(x) for x in tak_dikenal))
                _umi_kur_ada = any("PENYALURAN PEMBIAYAAN UMi & KUR" == x["key"] for x in temuan)
                _umi_kur_sheet = [x for x in tak_dikenal if re.search(r"umi|kur", str(x), re.I)]
                if _umi_kur_sheet and not _umi_kur_ada:
                    st.warning("Sheet " + ", ".join(md(x) for x in _umi_kur_sheet) + " belum bisa dibaca otomatis, jadi data UMi dan KUR "
                               "tidak ikut disimpan. Isi lewat kotak \"Isi data UMi & KUR manual\" di bawah (bagian Unggah data), "
                               "atau kirim file ini ke pengembang untuk dicocokkan.")
                    with st.expander("Lihat isi sheet UMI/KUR yang gagal dibaca (untuk dicocokkan)"):
                        for _sh in _umi_kur_sheet:
                            st.caption(f"Sheet {md(_sh)}: 15 baris pertama seperti terbaca program")
                            st.dataframe(mentah[_sh].head(15).fillna(""), use_container_width=True, hide_index=True)

                # Periode data: kolom Tahun dan Bulan ditambahkan supaya filter Tahun dan Bulan di dashboard berfungsi.
                _nama_bln = [b.capitalize() for b in BULAN_URUT]
                _fn = str(getattr(berkas, "name", "")).lower()
                _th_fn = re.search(r"(20\d{2})", _fn)
                _bl_fn = next((i for i, b in enumerate(BULAN_URUT) if b in _fn), None)
                _skrg = datetime.now(timezone.utc) + timedelta(hours=7)
                _th_def = int(_th_fn.group(1)) if _th_fn else _skrg.year
                _bl_def = _bl_fn if _bl_fn is not None else (_skrg.month - 2) % 12
                _pt, _pb = st.columns(2)
                with _pt:
                    th_pilih = st.number_input("Tahun data", min_value=2000, max_value=2100, value=_th_def, step=1,
                                               key=f"adm_th_{_fn}")
                with _pb:
                    bl_pilih = st.selectbox("Bulan data", _nama_bln, index=_bl_def, key=f"adm_bl_{_fn}")
                st.caption("Tahun dan Bulan ini ditulis ke setiap tabel yang belum punya kolom Tahun dan Bulan, "
                           "sehingga filter Tahun dan Bulan di dashboard bisa dipakai. Tabel yang sudah punya kolom itu tidak diubah.")
                for x in temuan:
                    _d = x["df"].copy()
                    if kolom_tahun(_d) is None:
                        _d.insert(0, "Tahun", str(int(th_pilih)))
                    if not any(str(c).strip().lower() == "bulan" for c in _d.columns):
                        _d.insert(1 if kolom_tahun(_d) is not None else 0, "Bulan", bl_pilih)
                    x["df"] = _d
                for _k, _s, _al in ditolak:
                    st.warning(f"{md(sheet_ke_label.get(_k, _k))} dari sheet {md(_s)} tidak dipakai: {md(_al)}.")

                paket = []
                for x in temuan:
                    with st.expander(f"{sheet_ke_label[x['key']]}: periksa isi dan peringatan"):
                        if x["catatan"]:
                            st.caption("Penyesuaian otomatis: " + "; ".join(md(c) for c in x["catatan"]) + ".")
                        hasil, tambah = siapkan_simpan(x["key"], x["df"], mode)
                        if hasil is not None:
                            paket.append((x["key"], hasil, tambah))

                if paket and st.button(f"Simpan {len(paket)} data dan pakai di dashboard", type="primary", key="adm_simpan"):
                    try:
                        ringkas, _rincian = [], []
                        for key, hasil, tambah in paket:
                            simpan_unggahan(key, hasil)      # Supabase bila aktif, selain itu file lokal
                            catat_riwayat(key, "Tambahkan data" if mode.startswith("Tambahkan") else "Ganti seluruh data",
                                          len(hasil), f"{tambah} baris baru; berkas {_aman_log(berkas.name)}")
                            ringkas.append(f"{sheet_ke_label[key]} ({len(hasil)} baris)")
                            _rincian.append((sheet_ke_label[key], len(hasil), int(tambah)))
                        st.cache_data.clear()
                        st.session_state["notif_sukses"] = {
                            "waktu": (datetime.now(timezone.utc) + timedelta(hours=7)).strftime("%d/%m/%Y %H:%M"),
                            "periode": f"{bl_pilih} {int(th_pilih)}", "mode": mode,
                            "berkas": _aman_log(berkas.name), "rincian": _rincian}
                        st.session_state["pesan_admin"] = "Tersimpan: " + "; ".join(ringkas) + ". Dashboard sudah memakai data ini."
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menyimpan: {md(e)}")

# =====================================================
# 6B. ISI DATA UMi & KUR SECARA MANUAL (cadangan bila file tidak terbaca otomatis)
# =====================================================
with st.expander("Isi data UMi & KUR manual (bila file tidak terbaca otomatis)"):
    _SH_UMI = "PENYALURAN PEMBIAYAAN UMi & KUR"
    _KOL_UMI = ["Tahun", "Bulan", "Jenis Pembiayaan", "Wilayah", "Jumlah Pembiayaan (Rp)", "Jumlah Debitur"]
    st.caption("Ketik angka dari laporan SIKP per kabupaten/kota. Bila Tahun dan Bulan yang sama sudah ada, barisnya diganti. "
               "Data periode lain tidak diubah, jadi September, Oktober, dan November bisa dibandingkan di dashboard.")
    _lama_u = get_data(_SH_UMI)
    _lama_u = _lama_u if _lama_u is not None else pd.DataFrame()
    _wil = []
    _cw = next((c for c in _lama_u.columns if str(c).strip().lower() in ("wilayah", "kabupaten/kota", "pemda")), None)
    if _cw is not None:
        _wil = [w for w in dict.fromkeys(str(x).strip() for x in _lama_u[_cw].dropna()) if w]
    _wil = _wil or ["Lhokseumawe", "Aceh Utara", "Bireuen"]
    _skrg_u = datetime.now(timezone.utc) + timedelta(hours=7)
    _mt, _mb = st.columns(2)
    with _mt:
        _th_u = st.number_input("Tahun", min_value=2000, max_value=2100, value=_skrg_u.year, step=1, key="umi_man_th")
    with _mb:
        _nama_bln_u = [b.capitalize() for b in BULAN_URUT]
        _bl_u = st.selectbox("Bulan", _nama_bln_u, index=(_skrg_u.month - 2) % 12, key="umi_man_bl")
    _awal = pd.DataFrame([{"Jenis Pembiayaan": j, "Wilayah": w, "Jumlah Pembiayaan (Rp)": None, "Jumlah Debitur": None}
                          for j in ("UMi", "KUR") for w in _wil])
    _isi = st.data_editor(
        _awal, hide_index=True, use_container_width=True, num_rows="fixed", key=f"umi_man_tabel_{_th_u}_{_bl_u}",
        disabled=["Jenis Pembiayaan", "Wilayah"],
        column_config={
            "Jumlah Pembiayaan (Rp)": st.column_config.NumberColumn("Jumlah Pembiayaan (Rp)", min_value=0, step=1, format="%d"),
            "Jumlah Debitur": st.column_config.NumberColumn("Jumlah Debitur", min_value=0, step=1, format="%d"),
        })
    _terisi = _isi.dropna(subset=["Jumlah Pembiayaan (Rp)", "Jumlah Debitur"])
    st.caption(f"{len(_terisi)} dari {len(_isi)} baris terisi. Baris yang salah satu angkanya kosong tidak disimpan.")
    if st.button("Simpan data UMi & KUR manual", type="primary", key="umi_man_simpan", disabled=_terisi.empty):
        try:
            _baru = pd.DataFrame({
                "Tahun": str(int(_th_u)), "Bulan": _bl_u,
                "Jenis Pembiayaan": _terisi["Jenis Pembiayaan"].astype(str).values,
                "Wilayah": _terisi["Wilayah"].astype(str).values,
                "Jumlah Pembiayaan (Rp)": [str(int(round(v))) for v in _terisi["Jumlah Pembiayaan (Rp)"]],
                "Jumlah Debitur": [str(int(round(v))) for v in _terisi["Jumlah Debitur"]],
            })
            _lt = jadikan_teks(_lama_u) if not _lama_u.empty else pd.DataFrame(columns=_KOL_UMI)
            _peta_k = {k.lower(): k for k in _KOL_UMI}
            _lt = _lt.rename(columns={c: _peta_k[str(c).strip().lower()] for c in _lt.columns if str(c).strip().lower() in _peta_k})
            if "Tahun" in _lt.columns and "Bulan" in _lt.columns:
                _sama = (_lt["Tahun"].astype(str).str.strip() == str(int(_th_u))) & \
                        (_lt["Bulan"].astype(str).str.strip().str.lower() == _bl_u.lower())
                _lt = _lt[~_sama]
            for _c in _KOL_UMI:
                if _c not in _lt.columns:
                    _lt[_c] = None
            _hasil = pd.concat([_lt[_KOL_UMI], _baru], ignore_index=True)
            simpan_unggahan(_SH_UMI, _hasil)      # Supabase bila aktif, selain itu file lokal
            catat_riwayat(_SH_UMI, "Isi manual", len(_hasil), f"{len(_baru)} baris untuk {_bl_u} {int(_th_u)}")
            st.cache_data.clear()
            st.session_state["pesan_admin"] = f"Tersimpan: UMi & KUR {_bl_u} {int(_th_u)} ({len(_baru)} baris). Dashboard sudah memakai data ini."
            st.rerun()
        except Exception as e:
            st.error(f"Gagal menyimpan: {md(e)}")

# =====================================================
# 7. KEMBALIKAN ATAU HAPUS
# =====================================================
st.markdown('<div class="sj">Kelola data yang sudah ada</div>', unsafe_allow_html=True)
pilih_label = st.selectbox("Data", list(label_ke_sheet), key="adm_jenis")
SHEET = label_ke_sheet[pilih_label]
BERKAS = berkas_unggahan(SHEET)
BACKUP = BERKAS.with_name(BERKAS.stem + "__sebelumnya.csv")
lama = get_data(SHEET)
lama = lama if lama is not None else pd.DataFrame()
th_lama = daftar_tahun(lama)
st.markdown(
    '<div class="kg">'
    f'<div class="kk"><div class="kk-t">Sumber</div><div class="kk-v">{esc(sumber_data(SHEET))}</div><div class="kk-s">yang dipakai dashboard sekarang</div></div>'
    f'<div class="kk"><div class="kk-t">Jumlah baris</div><div class="kk-v">{len(lama):,}</div><div class="kk-s">{len(lama.columns)} kolom</div></div>'.replace(",", ".")
    + f'<div class="kk"><div class="kk-t">Tahun di data</div><div class="kk-v">{esc(", ".join(map(str, th_lama)) or "-")}</div><div class="kk-s">dari kolom Tahun</div></div>'
    f'<div class="kk"><div class="kk-t">Nama sheet</div><div class="kk-v" style="font-size:14px">{esc(SHEET)}</div><div class="kk-s">dipakai sebagai nama file</div></div>'
    '</div>', unsafe_allow_html=True)
if not lama.empty:
    with st.expander("Lihat kolom dan contoh data yang sekarang dipakai"):
        st.dataframe(jadikan_teks(lama.head(10)).fillna(""), use_container_width=True, hide_index=True)
        st.download_button("Unduh data ini (CSV)", netral_rumus(lama).to_csv(index=False).encode("utf-8-sig"),
                           file_name=BERKAS.name, mime="text/csv", key="adm_unduh_lama")
if SHEET in CONTOH_KOLOM:
    st.download_button("Unduh contoh judul kolom (CSV)",
                       (",".join(CONTOH_KOLOM[SHEET]) + "\n").encode("utf-8-sig"),
                       file_name="contoh_" + BERKAS.name, mime="text/csv", key="adm_contoh_" + SHEET,
                       help="Berkas kosong berisi judul kolom yang benar untuk jenis data ini.")
k1, k2 = st.columns(2)
with k1:
    if ada_versi_sebelumnya(SHEET):
        if st.button("Kembalikan versi sebelumnya", key="adm_kembali"):
            try:
                kembalikan_unggahan(SHEET)
            except Exception as e:
                st.error(f"Gagal mengembalikan: {md(e)}")
                st.stop()
            st.cache_data.clear()
            catat_riwayat(SHEET, "Kembalikan versi sebelumnya")
            st.session_state["pesan_admin"] = f"Data {pilih_label} dikembalikan ke versi sebelumnya."
            st.rerun()
    else:
        st.caption("Belum ada versi sebelumnya untuk dikembalikan.")
with k2:
    if sumber_data(SHEET) != "Google Sheets":
        if st.button("Hapus data unggahan (kembali ke Google Sheets)", key="adm_hapus"):
            try:
                hapus_unggahan(SHEET)
            except Exception as e:
                st.error(f"Gagal menghapus: {md(e)}")
                st.stop()
            st.cache_data.clear()
            catat_riwayat(SHEET, "Hapus unggahan (kembali ke Google Sheets)")
            st.session_state["pesan_admin"] = f"Data {pilih_label} kembali memakai Google Sheets."
            st.rerun()
    else:
        st.caption("Data ini belum memakai file unggahan.")

st.markdown('<div class="sj">Riwayat unggah</div>', unsafe_allow_html=True)
_riw_berkas = None if supabase_aktif() else baca_riwayat_berkas()
if _riw_berkas is not None and not _riw_berkas.empty:
    _riw = _riw_berkas.iloc[::-1]          # terbaru di atas; indeks asli dipertahankan untuk penghapusan
    st.dataframe(_riw.head(50), use_container_width=True, hide_index=True)
    if len(_riw) > 50:
        st.caption(f"Menampilkan 50 riwayat terbaru dari {len(_riw)}.")
    with st.expander("Hapus riwayat"):
        _pilih = st.multiselect(
            "Pilih riwayat yang ingin dihapus (boleh satu per satu atau beberapa sekaligus)",
            list(_riw.index), key="adm_riw_pilih",
            format_func=lambda n: f"{_riw.at[n, 'Waktu']} · {_riw.at[n, 'Data']} · {_riw.at[n, 'Aksi']}",
        )
        _r1, _r2 = st.columns(2)
        with _r1:
            if st.button(f"Hapus {len(_pilih)} riwayat terpilih", disabled=not _pilih, key="adm_riw_hapus"):
                _n = hapus_riwayat(_pilih)
                st.session_state.pop("adm_riw_pilih", None)
                st.session_state["pesan_admin"] = f"{_n} riwayat dihapus. Data dashboard tidak berubah."
                st.rerun()
        with _r2:
            _yakin = st.checkbox("Saya yakin menghapus seluruh riwayat", key="adm_riw_yakin")
            if st.button("Hapus seluruh riwayat", disabled=not _yakin, key="adm_riw_semua"):
                _n = hapus_riwayat(list(_riw_berkas.index))
                st.session_state.pop("adm_riw_pilih", None)
                st.session_state.pop("adm_riw_yakin", None)
                st.session_state["pesan_admin"] = f"Seluruh riwayat ({_n}) dihapus. Data dashboard tidak berubah."
                st.rerun()
        st.caption("Yang dihapus hanya catatan riwayat. Data di dashboard dan versi sebelumnya tidak ikut terhapus.")
else:
    _riwayat = baca_riwayat()
    if _riwayat.empty:
        st.caption("Belum ada riwayat unggah.")
    else:
        st.dataframe(_riwayat.head(30), use_container_width=True, hide_index=True)
        if supabase_aktif():
            st.caption("Riwayat disimpan di Supabase, jadi penghapusan dari halaman ini belum tersedia.")

# =====================================================
# 7B. PRESENTASI ANTI KORUPSI: DAFTAR SLIDE DAN CATATAN (khusus admin)
# =====================================================
st.markdown('<div class="sj">Presentasi Anti Korupsi: daftar slide dan catatan</div>', unsafe_allow_html=True)
_FILE_PPT = Path(__file__).resolve().parent.parent / "data" / "ANTI_KORUPSI.pptx"


@st.cache_data(show_spinner=False)
def _ringkas_ppt(path_str, waktu_ubah):
    from pptx import Presentation
    hasil = []
    for n, sl in enumerate(Presentation(path_str).slides, 1):
        judul, catatan = "", ""
        try:
            if sl.shapes.title is not None and sl.shapes.title.has_text_frame:
                judul = sl.shapes.title.text_frame.text.strip()
        except Exception:
            pass
        try:
            if sl.has_notes_slide:
                catatan = sl.notes_slide.notes_text_frame.text.strip()
        except Exception:
            pass
        hasil.append({"No": n, "Judul": judul or "(tanpa judul)", "Catatan pembicara": catatan})
    return hasil


if not _FILE_PPT.is_file():
    st.caption("Belum ada presentasi Anti Korupsi. Unggah file PowerPoint dari halaman Anti Korupsi (bagian admin di bawah halaman).")
else:
    try:
        _ringkas = _ringkas_ppt(str(_FILE_PPT), _FILE_PPT.stat().st_mtime)
    except ImportError:
        _ringkas = None
        st.warning("Paket python-pptx belum terpasang, jadi daftar slide belum bisa dibaca. Tambahkan ke requirements.txt lalu restart Streamlit.")
    except Exception:
        _ringkas = None
        st.warning("Presentasi tidak bisa dibaca. Coba unggah ulang file PowerPoint-nya.")
    if _ringkas:
        st.caption(f"{len(_ringkas)} slide. Pengunjung biasa hanya melihat slidenya; daftar ini dan catatan pembicara hanya terlihat oleh admin.")
        st.dataframe(pd.DataFrame(_ringkas), use_container_width=True, hide_index=True)

st.markdown('<div class="sj">Keamanan akun</div>', unsafe_allow_html=True)
if _status_totp() == "aktif":
    st.success("MFA aktif: login admin meminta kode 6 digit dari aplikasi Authenticator.")
else:
    st.warning("MFA belum aktif. Login hanya dijaga kata sandi. Buat kunci MFA di bawah, pasang di aplikasi Authenticator, lalu isi secrets.toml.")
with st.expander("Buat kunci MFA (Google Authenticator, Microsoft Authenticator, Authy)"):
    if st.button("Buat kunci baru", key="mfa_buat"):
        st.session_state["mfa_baru"] = base64.b32encode(_acak.token_bytes(20)).decode()
    _mb = st.session_state.get("mfa_baru")
    if _mb:
        _em_mfa = st.session_state.get("admin_email") or "admin"
        st.markdown("1. Di aplikasi Authenticator pilih tambah akun, lalu **Masukkan kunci setelan** (setup key), isi kunci ini:")
        st.code(_mb, language=None)
        st.markdown("2. Tambahkan satu baris ini ke `.streamlit/secrets.toml` (atau Secrets di hosting), lalu restart Streamlit:")
        st.code(f'ADMIN_TOTP_SECRET = "{_mb}"', language=None)
        st.caption("Alamat otpauth untuk aplikasi yang bisa membukanya: "
                   f"otpauth://totp/SIPANDA:{quote(_em_mfa)}?secret={_mb}&issuer=SIPANDA")
        st.caption("Kunci ini rahasia seperti kata sandi. Jangan dikirim lewat chat atau disimpan di GitHub. "
                   "Semua admin memakai kunci yang sama, jadi daftarkan di ponsel masing-masing.")
if st.session_state.get("admin_email"):
    st.caption(f"Masuk sebagai {md(st.session_state['admin_email'])}. Sesi berakhir otomatis setelah 30 menit tidak aktif.")
if st.button("Keluar dari mode admin", key="adm_keluar"):
    catat_riwayat("Keamanan", "Keluar admin", 0, _aman_log(st.session_state.get("admin_email")) or "kata sandi admin")
    keluar_admin()
    st.rerun()

st.markdown("""
<div class="foot-p"><b>Catatan</b><br>
• Setelah data disimpan dari halaman ini, dashboard memakai file unggahan itu, bukan lagi Google Sheets untuk data yang sama.
Perubahan di Google Sheets pada data tersebut tidak akan terlihat sampai file unggahan dihapus.<br>
• Bila penyimpanan Supabase terhubung (lihat keterangan di bawah tabel sumber data), data unggahan tersimpan di database dan tidak hilang saat deploy ulang. Bila tidak, file bisa hilang: simpan salinan di Google Sheets atau unduh CSV-nya.<br>
• Data tahun lama tetap bisa dilihat selama kolom Tahun terisi dan filter Tahun memuat tahun tersebut.
</div>
""", unsafe_allow_html=True)
