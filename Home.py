import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from io import BytesIO
from datetime import datetime, timedelta, timezone
import re
import base64
import time
from html import escape as _esc_html
from pathlib import Path

from utils import tampilkan_header, get_data, tampilkan_sidebar

try:
    from utils import get_data_senyap
except ImportError:
    get_data_senyap = get_data

try:
    from utils import sumber_data, info_fetch
except ImportError:
    def sumber_data(nama):
        return "Google Sheets"

    def info_fetch(nama):
        return {"sumber": "Google Sheets", "waktu": None, "galat": "utils.py belum versi terbaru"}


# =========================================================
# 1. KONFIGURASI
# =========================================================
_IKON_TAB = Path(__file__).resolve().parent / "logo" / "DJPb.png"

def _ikon_tab():
    """Ikon tab browser: logo DJPb bila ada, jika tidak emoji."""
    try:
        from PIL import Image
        if _IKON_TAB.is_file():
            return Image.open(_IKON_TAB)
    except Exception:
        pass
    return "📊"


st.set_page_config(
    layout="wide",
    page_title="SIPANDA | KPPN Lhokseumawe",
    page_icon=_ikon_tab(),
    initial_sidebar_state="auto"
)

BULAN = [
    "Januari", "Februari", "Maret", "April",
    "Mei", "Juni", "Juli", "Agustus",
    "September", "Oktober", "November", "Desember"
]


# =========================================================
# 2. FUNGSI PENDUKUNG
# =========================================================
def angka(value):
    """Baca angka format Indonesia (titik = ribuan, koma = desimal),
    sama dengan parse_value di utils.py."""
    if value is None or pd.isna(value):
        return np.nan

    if isinstance(value, (int, float, np.number)):
        return float(value)

    teks = str(value).strip()

    if not teks or teks in ["-", "—", "None", "nan"]:
        return np.nan

    teks = teks.replace("Rp", "").replace("%", "").replace(" ", "")
    teks = teks.replace(".", "").replace(",", ".")

    try:
        return float(teks)
    except (ValueError, TypeError):
        return np.nan


def _id(teks):
    return teks.replace(",", "X").replace(".", ",").replace("X", ".")


def format_rupiah(value):
    if pd.isna(value):
        return "—"

    nilai = abs(float(value))

    if nilai >= 1_000_000_000_000:
        return f"Rp\u00a0{_id(f'{value / 1_000_000_000_000:,.2f}')}\u00a0T"
    elif nilai >= 1_000_000_000:
        return f"Rp\u00a0{_id(f'{value / 1_000_000_000:,.2f}')}\u00a0M"
    elif nilai >= 1_000_000:
        return f"Rp\u00a0{_id(f'{value / 1_000_000:,.2f}')}\u00a0Jt"

    return f"Rp {_id(f'{value:,.0f}')}"


def format_angka(value):
    if pd.isna(value):
        return "—"
    return f"{value:,.0f}".replace(",", ".")


def format_persen(value):
    if pd.isna(value):
        return "—"
    return f"{value:,.2f}%"


def cari_kolom(df, kandidat):
    if df is None or df.empty:
        return None

    mapping = {
        str(col).strip().lower(): col
        for col in df.columns
    }

    for nama in kandidat:
        if nama.lower() in mapping:
            return mapping[nama.lower()]

    for col in df.columns:
        nama_col = str(col).strip().lower()

        for kandidat_nama in kandidat:
            if kandidat_nama.lower() in nama_col:
                return col

    return None


LOG_SUMBER = []


def catat_sumber(nama, df=None, galat=None):
    if galat is not None:
        status, baris, kolom = f"Gagal: {str(galat)[:160]}", "-", "-"
    elif df is None or df.empty:
        status, baris, kolom = "Terbaca, tetapi kosong", 0, "-"
    else:
        status, baris, kolom = "OK", len(df), ", ".join(map(str, df.columns))
    LOG_SUMBER.append(
        {"Sheet": nama, "Status": status, "Baris": baris, "Kolom": kolom}
    )


def ambil_data(sheet_name):
    """Baca sheet. Boleh satu nama atau daftar nama (dicoba berurutan,
    dipakai yang pertama berisi)."""
    daftar = [sheet_name] if isinstance(sheet_name, str) else list(sheet_name)
    galat = None

    for nama in daftar:
        try:
            df = get_data_senyap(nama)
            catat_sumber(nama, df)

            if df is not None and not df.empty:
                return df.copy()

        except Exception as e:
            galat = e
            catat_sumber(nama, galat=e)

    if galat is not None:
        if sedang_admin():
            st.error(f"Gagal membaca sheet {' / '.join(daftar)}: {galat}")
        else:
            st.warning("Sebagian data belum dapat ditampilkan. Silakan coba lagi beberapa saat.")

    return pd.DataFrame()


# Data bulanan di sheet ini bersifat KUMULATIF (Januari s.d. bulan berjalan). Menjumlahkan semua bulan
# akan menghitung angka yang sama berulang kali, jadi saat Bulan = "Semua" dipakai BULAN TERAKHIR yang ada.
# Ubah ke False bila suatu saat data bulanan berisi nilai per bulan (bukan kumulatif).
DATA_KUMULATIF = True


def nomor_bulan(nilai):
    """Nomor bulan 1-12 dari nama bulan Indonesia atau angka; NaN bila tidak dikenali."""
    t = str(nilai).strip().lower()
    for i, nama in enumerate(BULAN, 1):
        if t == nama.lower():
            return i
    try:
        n = int(float(t))
        return n if 1 <= n <= 12 else np.nan
    except (ValueError, TypeError):
        return np.nan


def bulan_terakhir(df, kolom_tahun, kolom_bulan):
    """Pertahankan hanya baris bulan terakhir pada setiap tahun."""
    nb = df[kolom_bulan].map(nomor_bulan)
    if nb.isna().all():
        return df
    if kolom_tahun:
        kunci = df[kolom_tahun].astype(str).str.strip()
    else:
        kunci = pd.Series("", index=df.index)
    maks = nb.groupby(kunci).transform("max")
    return df[(nb == maks) | nb.isna()]


def label_periode(df):
    """Teks 'Data s.d. November 2026' dari baris terbaru pada df, atau '' bila tidak ada kolom bulan."""
    if df is None or df.empty:
        return ""
    kt = cari_kolom(df, ["Tahun", "Year"])
    kb = cari_kolom(df, ["Bulan", "Month"])
    if not kb:
        return ""
    nb = df[kb].map(nomor_bulan).dropna()
    if nb.empty:
        return ""
    th = (
        pd.to_numeric(df.loc[nb.index, kt], errors="coerce")
        if kt else pd.Series(np.nan, index=nb.index)
    )
    urut = pd.DataFrame({"t": th.fillna(0), "b": nb}).sort_values(["t", "b"])
    t, b = urut.iloc[-1]["t"], int(urut.iloc[-1]["b"])
    if st.session_state.get("filter_periode") == "Triwulan" and b % 3 == 0 and not cari_kolom(df, ["Periode"]):
        return f"Data s.d. Triwulan {'I' * (b // 3) if b < 12 else 'IV'}" + (f" {int(t)}" if t else "")
    return f"Data s.d. {BULAN[b - 1]}" + (f" {int(t)}" if t else "")


def filter_dataframe(df):
    if df is None or df.empty:
        return pd.DataFrame()

    hasil = df.copy()

    tahun = st.session_state.get("filter_tahun", "Semua")
    periode = st.session_state.get("filter_periode", "Semua")
    bulan = st.session_state.get("filter_bulan", "Semua")

    kolom_tahun = cari_kolom(hasil, ["Tahun", "Year"])
    kolom_periode = cari_kolom(
        hasil, ["Periode", "Triwulan", "TW"]
    )
    kolom_bulan = cari_kolom(hasil, ["Bulan", "Month"])

    if tahun != "Semua" and kolom_tahun:
        hasil = hasil[
            hasil[kolom_tahun].astype(str).str.strip()
            == str(tahun)
        ]

    # Tanpa kolom Periode, Periode diturunkan dari kolom Bulan (data bersifat kumulatif):
    #   Bulanan  = ikuti pilihan Bulan (bawaan: bulan terakhir)
    #   Triwulan = posisi akhir triwulan terakhir (Maret / Juni / September / Desember)
    #   Tahunan  = posisi bulan terakhir pada tahun itu
    if periode != "Semua" and not kolom_periode and kolom_bulan:
        nb = hasil[kolom_bulan].map(nomor_bulan)
        if periode == "Triwulan":
            akhir_tw = hasil[nb.isin([3, 6, 9, 12])]
            hasil = bulan_terakhir(akhir_tw if not akhir_tw.empty else hasil, kolom_tahun, kolom_bulan)
            return hasil
        if periode == "Tahunan":
            return bulan_terakhir(hasil, kolom_tahun, kolom_bulan)

    if periode != "Semua" and kolom_periode:
        nilai_periode = hasil[kolom_periode].astype(str).str.strip().str.lower()

        if periode == "Triwulan":
            hasil = hasil[
                nilai_periode.str.contains(
                    r"triwulan|triwulan|^tw|triwulan",
                    regex=True,
                    na=False
                )
            ]
        else:
            hasil = hasil[
                nilai_periode == periode.lower()
            ]

    if bulan != "Semua" and kolom_bulan:
        hasil = hasil[hasil[kolom_bulan].map(nomor_bulan) == nomor_bulan(bulan)]
    elif bulan == "Semua" and kolom_bulan and DATA_KUMULATIF:
        hasil = bulan_terakhir(hasil, kolom_tahun, kolom_bulan)

    return hasil


def hitung_persentase(realisasi, target):
    if pd.isna(realisasi) or pd.isna(target) or target == 0:
        return np.nan
    return realisasi / target * 100


def hitung_pertumbuhan(sekarang, sebelumnya):
    if (
        pd.isna(sekarang)
        or pd.isna(sebelumnya)
        or sebelumnya == 0
    ):
        return np.nan

    return (sekarang - sebelumnya) / sebelumnya * 100


WIB = timezone(timedelta(hours=7))


def segarkan_data():
    st.cache_data.clear()


def tautan_admin(label):
    """Tautan ke halaman admin. Bila file halaman tidak ditemukan, tidak error."""
    try:
        st.page_link("pages/11_Admin_Unggah_Data.py", label=label)
    except Exception:
        st.markdown(
            f'<a href="Admin_Unggah_Data" target="_self" style="font-size:13px;">{label}</a>',
            unsafe_allow_html=True
        )


def sedang_admin():
    """True bila admin sudah masuk. Rincian teknis (galat, nama sheet) hanya ditampilkan kepada admin."""
    return bool(st.session_state.get("admin_ok"))


def keluar_admin():
    st.session_state["admin_ok"] = False
    for _k in ("admin_email", "admin_masuk_pada", "admin_terakhir"):
        st.session_state.pop(_k, None)


def periksa_sesi_admin():
    """Sesi admin berakhir otomatis: 30 menit tanpa aktivitas atau 8 jam sejak masuk (sama dengan halaman admin)."""
    if not st.session_state.get("admin_ok"):
        return
    skrg = time.time()
    m, t = st.session_state.get("admin_masuk_pada"), st.session_state.get("admin_terakhir")
    if m is None or t is None or skrg - m > 8 * 3600 or skrg - t > 30 * 60:
        keluar_admin()
    else:
        st.session_state["admin_terakhir"] = skrg


_RUMUS_AMAN = re.compile(r"^(?:[+-]?[\d.,]+%?|-)$")


def netral_rumus(df):
    """Untuk unduhan Excel/CSV: teks berawalan = + - @ (bukan angka) diberi tanda petik supaya tidak dijalankan sebagai rumus."""
    def f(v):
        if isinstance(v, str) and v.lstrip()[:1] in ("=", "+", "-", "@") and not _RUMUS_AMAN.match(v.strip()):
            return "'" + v
        return v
    return df.apply(lambda c: c.map(f)) if len(df.columns) else df


def reset_filter():
    st.session_state["filter_tahun"] = st.session_state.get("_tahun_default", "Semua")
    st.session_state["filter_periode"] = "Semua"
    st.session_state["filter_bulan"] = "Semua"
    st.session_state["filter_scope"] = "semua"


EKS_FOTO = (".png", ".jpg", ".jpeg", ".webp")
MAKS_FOTO = 8            # jumlah foto paling banyak di papan
DETIK_PER_FOTO = 5       # lama tiap foto tampil
_AKAR_HOME = Path(__file__).resolve().parent


def cari_foto_kppn():
    """Foto papan KPPN: taruh di folder data/foto_kppn (atau foto_kppn). Urut menurut nama file."""
    for folder in (_AKAR_HOME / "data" / "foto_kppn", _AKAR_HOME / "foto_kppn",
                   _AKAR_HOME / "assets" / "foto_kppn", _AKAR_HOME / "data" / "foto"):
        try:
            if folder.is_dir():
                daftar = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in EKS_FOTO),
                                key=lambda p: p.name.lower())
                if daftar:
                    return daftar[:MAKS_FOTO]
        except OSError:
            continue
    return []


@st.cache_data(show_spinner=False, max_entries=32)
def foto_ke_uri(path_str, waktu_ubah, maks=1100):
    """Foto dikecilkan (maks 1000 px) dan disematkan sebagai data URI. Cache menyegar bila file berubah."""
    try:
        from PIL import Image, ImageOps
        gambar = ImageOps.exif_transpose(Image.open(path_str)).convert("RGB")
        gambar.thumbnail((maks, maks))
        buf = BytesIO()
        gambar.save(buf, format="JPEG", quality=72, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        try:
            ekt = Path(path_str).suffix.lower()
            mime = {".png": "image/png", ".webp": "image/webp"}.get(ekt, "image/jpeg")
            return f"data:{mime};base64," + base64.b64encode(Path(path_str).read_bytes()).decode()
        except OSError:
            return ""


def papan_foto_html(judul, sub, tagline=""):
    """Banner foto KPPN (berganti otomatis) + galeri kecil di bawahnya. '' bila belum ada foto."""
    from html import escape
    daftar = cari_foto_kppn()
    besar = []
    for p in daftar:
        try:
            mt = p.stat().st_mtime
            u = foto_ke_uri(str(p), mt, 1100)
        except OSError:
            continue
        if u:
            besar.append(u)
    n = len(besar)
    total = n * DETIK_PER_FOTO
    lembar = ""
    for i, u in enumerate(besar):
        gaya = ("opacity:1;" if n == 1 else
                f"animation-name:pf{n};animation-duration:{total}s;animation-delay:{i * DETIK_PER_FOTO}s;")
        lembar += f'<img class="pf-s" src="{u}" alt="" style="{gaya}">'
    kelas = 'pf-papan' if besar else 'pf-papan pf-kosong'
    banner = ('<div class="' + kelas + '" role="img" aria-label="Foto kegiatan KPPN Lhokseumawe">' + lembar +
              f'<div class="pf-teks"><div class="pf-judul">{escape(judul)}</div>'
              f'<div class="pf-sub">{escape(sub)}</div>'
              + (f'<div class="pf-tag">{escape(tagline)}</div>' if tagline else '') + '</div></div>')
    return banner


def _waktu_unduh():
    """Jam sekarang (WIB) untuk keterangan 'Diunduh'. Dikirim sebagai argumen supaya hasil cache tidak membeku."""
    return (datetime.now(timezone.utc) + timedelta(hours=7)).strftime("%d/%m/%Y %H.%M")


def _jenis_kolom(nama):
    """'rp' untuk kolom rupiah, 'persen' untuk kolom capaian, selain itu 'teks'."""
    n = str(nama).lower()
    if "capaian" in n or "%" in n:
        return "persen"
    if "(rp" in n or n.startswith("sisa") or n.startswith("pagu") or n.startswith("realisasi"):
        return "rp"
    return "teks"


@st.cache_data(show_spinner=False, max_entries=16)
def buat_excel(df, subjudul="", diunduh=""):
    """Excel rapi: judul, header navy, angka berformat ribuan, lebar kolom pas, baris selang-seling."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Rincian APBN", startrow=3)
        ws = writer.sheets["Rincian APBN"]

        navy, biru_muda, garis = "082F50", "F2F6FA", "DCE5ED"
        tipis = Side(style="thin", color=garis)
        batas = Border(left=tipis, right=tipis, top=tipis, bottom=tipis)
        n_kol = max(len(df.columns), 1)

        ws["A1"] = "Rincian Kinerja APBN"
        ws["A1"].font = Font(name="Calibri", size=16, bold=True, color=navy)
        ws["A2"] = (subjudul or "KPPN Lhokseumawe") + "  ·  Diunduh " + (diunduh or _waktu_unduh()) + " WIB"
        ws["A2"].font = Font(name="Calibri", size=10.5, color="52677B")
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_kol)
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_kol)
        ws.row_dimensions[1].height = 24

        baris_header = 4
        ws.row_dimensions[baris_header].height = 30
        for k, nama in enumerate(df.columns, 1):
            c = ws.cell(row=baris_header, column=k)
            c.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=navy)
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = batas

        for r in range(len(df)):
            baris = baris_header + 1 + r
            ws.row_dimensions[baris].height = 22
            for k, nama in enumerate(df.columns, 1):
                c = ws.cell(row=baris, column=k)
                jenis = _jenis_kolom(nama)
                c.font = Font(name="Calibri", size=11)
                c.border = batas
                if r % 2 == 1:
                    c.fill = PatternFill("solid", fgColor=biru_muda)
                if jenis == "rp":
                    c.number_format = '#,##0'
                    c.alignment = Alignment(horizontal="right", vertical="center")
                elif jenis == "persen":
                    c.number_format = '0.00"%"'
                    c.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        for k, nama in enumerate(df.columns, 1):
            jenis = _jenis_kolom(nama)
            if jenis == "rp":
                lebar = 22
            elif jenis == "persen":
                lebar = 14
            else:
                isi = [len(str(v)) for v in df.iloc[:, k - 1].tolist()] or [10]
                lebar = min(max(max(isi) + 3, len(str(nama)) + 3, 18), 42)
            ws.column_dimensions[get_column_letter(k)].width = lebar

        ws.freeze_panes = ws.cell(row=baris_header + 1, column=1)
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True

    output.seek(0)
    return output.getvalue()


@st.cache_data(show_spinner=False, max_entries=16)
def buat_pdf(df, subjudul="", diunduh=""):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    output = BytesIO()
    dokumen = SimpleDocTemplate(
        output, pagesize=landscape(A4),
        rightMargin=1.4 * cm, leftMargin=1.4 * cm, topMargin=1.3 * cm, bottomMargin=1.3 * cm,
        title="Rincian Kinerja APBN - KPPN Lhokseumawe",
    )
    dasar = getSampleStyleSheet()
    gaya_judul = ParagraphStyle("j", parent=dasar["Title"], fontName="Helvetica-Bold", fontSize=16,
                                textColor=colors.HexColor("#082F50"), alignment=TA_LEFT, spaceAfter=2)
    gaya_sub = ParagraphStyle("s", parent=dasar["Normal"], fontName="Helvetica", fontSize=9.5,
                              textColor=colors.HexColor("#52677B"))
    gaya_head = ParagraphStyle("h", parent=dasar["Normal"], fontName="Helvetica-Bold", fontSize=8.5,
                               textColor=colors.white, alignment=TA_CENTER, leading=10.5)
    gaya_teks = ParagraphStyle("t", parent=dasar["Normal"], fontName="Helvetica", fontSize=8.5,
                               textColor=colors.HexColor("#102A43"), alignment=TA_LEFT, leading=10.5)
    gaya_angka = ParagraphStyle("a", parent=gaya_teks, alignment=TA_RIGHT)

    def fmt(v, jenis):
        if pd.isna(v):
            return "-"
        if jenis == "rp":
            try:
                return f"{float(v):,.0f}".replace(",", ".")
            except (TypeError, ValueError):
                return str(v)
        if jenis == "persen":
            try:
                return f"{float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + "%"
            except (TypeError, ValueError):
                return str(v)
        return str(v)

    jenis_kol = [_jenis_kolom(c) for c in df.columns]
    data = [[Paragraph(str(c), gaya_head) for c in df.columns]]
    for _, row in df.iterrows():
        data.append([
            Paragraph(_esc_html(fmt(v, j)), gaya_teks if j == "teks" else gaya_angka)
            for v, j in zip(row.tolist(), jenis_kol)
        ])

    lebar_total = landscape(A4)[0] - 2.8 * cm
    bobot = [2.6 if j == "teks" else (1.5 if j == "persen" else 2.3) for j in jenis_kol]
    lebar_kol = [lebar_total * b / sum(bobot) for b in bobot]

    tabel_pdf = Table(data, colWidths=lebar_kol, repeatRows=1)
    tabel_pdf.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#082F50")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DCE5ED")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]))

    waktu = diunduh or _waktu_unduh()

    def kaki(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#52677B"))
        canvas.drawString(1.4 * cm, 0.8 * cm, f"Dashboard Kinerja APBN - KPPN Lhokseumawe  |  Diunduh {waktu} WIB")
        canvas.drawRightString(landscape(A4)[0] - 1.4 * cm, 0.8 * cm, f"Halaman {doc.page}")
        canvas.restoreState()

    elemen = [
        Paragraph("Rincian Kinerja APBN", gaya_judul),
        Paragraph(_esc_html(subjudul or "KPPN Lhokseumawe"), gaya_sub),
        Spacer(1, 12),
        tabel_pdf,
    ]
    dokumen.build(elemen, onFirstPage=kaki, onLaterPages=kaki)
    output.seek(0)
    return output.getvalue()


# =========================================================
# 3. CSS
# =========================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');

/* =====================================================================
   DASHBOARD KINERJA APBN - satu stylesheet terpadu
   - Huruf   : Inter (cadangan: Segoe UI / system-ui), angka rata (tabular-nums)
   - Skala   : 12 / 13 / 14 / 16 / 22 / 28 px, tinggi baris 1,25-1,5
   - Jarak   : kelipatan 4 px (8 / 12 / 16 / 24)
   - Warna   : teks utama 15:1, teks kedua 6:1 di atas putih (lolos WCAG AA)
   - Layar   : HP (<=560), tablet (<=900), laptop (<=1240 / <=1400), desktop
   ===================================================================== */
:root {
    --navy: #0B3A5C;
    --teks: #0F2A43;
    --teks2: #4B6075;
    --garis: #D9E2EA;
    --latar: #F3F5F8;
    --kartu: #FFFFFF;
    --bayang: 0 1px 2px rgba(15,42,67,.06);
    --r: 12px;
    --font: 'Inter', 'Segoe UI', system-ui, -apple-system, Roboto, 'Helvetica Neue', Arial, sans-serif;
}

html { -webkit-text-size-adjust: 100%; }
html, body, .stApp, .stApp p, .stApp label, .stApp button, .stApp input,
.stApp textarea, .stApp div, .stApp span:not([data-testid="stIconMaterial"]) {
    font-family: var(--font);
}
.stApp { background: var(--latar); color: var(--teks); font-size: 14px; line-height: 1.5; -webkit-font-smoothing: antialiased; }
[data-testid="stAppDeployButton"], #MainMenu, footer { display: none !important; }
header[data-testid="stHeader"] { background: transparent; height: 2.5rem; }
[data-testid="stSidebarNav"] { display: none !important; }

.block-container { max-width: 1280px !important; padding: 1rem 32px 32px !important; }
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] { gap: 16px; }

/* fokus papan ketik terlihat jelas */
.stApp :is(button, input, select, [role="tab"], [role="option"], a):focus-visible {
    outline: 2px solid #1D6FB8 !important; outline-offset: 2px;
}

/* ---------- Judul dan teks umum ---------- */
.section-title {
    margin: 8px 0 0; padding-bottom: 8px; border-bottom: 1px solid var(--garis);
    font-size: 13px; font-weight: 700; letter-spacing: .7px; text-transform: uppercase; color: var(--teks2);
}
.panel-title { color: var(--teks); font-size: 16px; font-weight: 700; line-height: 1.3; }
.panel-subtitle { color: var(--teks2); font-size: 13px; margin: 2px 0 8px; }
.empty-state {
    background: #F7F9FB; border: 1px dashed #C2D0DC; color: var(--teks2);
    border-radius: 8px; padding: 24px 12px; text-align: center; font-size: 14px;
}
.petunjuk { background: #fff; border: 1px dashed #C2D0DC; border-radius: 8px; color: var(--teks2); font-size: 14px; padding: 12px 16px; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--teks2); font-size: 12.5px; }

/* ---------- Top bar ---------- */
.st-key-topbar {
    background: var(--kartu); border: 1px solid var(--garis); border-radius: var(--r);
    box-shadow: var(--bayang); padding: 14px 18px 16px !important;
}
.st-key-topbar [data-testid="stVerticalBlock"] { gap: 12px; }
.st-key-topbar [data-testid="stHorizontalBlock"] { align-items: center; }
.st-key-topbar [data-baseweb="select"] > div { min-height: 40px; border-radius: 8px; font-size: 14px; }
.tb-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.tb-logo {
    flex: none; width: 40px; height: 40px; border-radius: 10px; background: var(--navy); color: #fff;
    display: flex; align-items: center; justify-content: center; font-size: 17px; font-weight: 700;
}
.tb-title { color: var(--teks); font-size: 16px; font-weight: 700; line-height: 1.25; }
.tb-sub { color: var(--teks2); font-size: 13px; margin-top: 1px; line-height: 1.35; }
.tb-garis { height: 1px; background: #E6ECF2; margin: 0; }
.tb-live-wrap { display: flex; justify-content: flex-end; align-items: center; min-height: 40px; }
.tb-live {
    display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 999px;
    background: #E6F5EE; color: #0F5C42; border: 1px solid rgba(22,163,74,.28);
    font-size: 12px; font-weight: 700; letter-spacing: .3px; white-space: nowrap;
}
.tb-live i { width: 8px; height: 8px; border-radius: 50%; background: #16A34A; display: inline-block; animation: denyut 2s ease-in-out infinite; }
.tb-live.mati { background: #FDECEC; color: #8F2323; border-color: rgba(220,38,38,.28); }
.tb-live.mati i { background: #DC2626; animation: none; }
@keyframes denyut { 0%,100% { opacity: 1; } 50% { opacity: .35; } }
.st-key-topbar [data-testid="stColumn"] button[kind="secondary"] { min-height: 40px; }
.st-key-topbar div[data-testid="stPopover"] button {
    background: #F4F7FA !important; border: 1px solid var(--garis) !important; border-radius: 999px !important;
    min-height: 40px; padding: 0 14px 0 10px !important; justify-content: flex-start;
}
.st-key-topbar div[data-testid="stPopover"] button p { color: var(--teks) !important; font-size: 14px; font-weight: 600; white-space: nowrap; }

/* ---------- Ringkasan pagu (hero) ---------- */
.st-key-hero {
    background: linear-gradient(135deg, #0A1F44 0%, #0E2A5A 55%, #0B2350 100%);
    border: 1px solid #1B3A70; border-radius: 16px; color: #EAF1FB;
    box-shadow: 0 8px 24px rgba(8,25,60,.22); padding: 18px 22px 18px !important;
}
.st-key-hero [data-testid="stVerticalBlock"] { gap: 16px; }
.st-key-hero [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
/* tab cakupan: segmen gelap, pilihan aktif biru */
.st-key-hero [data-testid="stRadio"] div[role="radiogroup"] {
    background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.14); border-radius: 10px;
    padding: 3px; gap: 2px; width: fit-content; max-width: 100%;
}
.st-key-hero [data-testid="stRadio"] label { padding: 8px 16px; border-radius: 8px; margin: 0; cursor: pointer; }
.st-key-hero [data-testid="stRadio"] label > div > div:first-child { display: none; }
.st-key-hero [data-testid="stRadio"] label p { color: #C9DAF0 !important; font-size: 13.5px; font-weight: 600; white-space: nowrap; }
.st-key-hero [data-testid="stRadio"] label:hover { background: rgba(255,255,255,.08); }
.st-key-hero [data-testid="stRadio"] label:has(input:checked) { background: #2F6FE4; box-shadow: 0 2px 8px rgba(47,111,228,.45); }
.st-key-hero [data-testid="stRadio"] label:has(input:checked) p { color: #FFFFFF !important; }

.hs { display: flex; flex-direction: column; gap: 16px; }
.hs-top { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr) minmax(0, 1fr); gap: 16px; align-items: stretch; }
.hs-main { display: flex; flex-direction: column; justify-content: center; gap: 6px; min-width: 0; }
.hs-main span { font-size: 12px; font-weight: 700; letter-spacing: .7px; text-transform: uppercase; color: #9DB6D6; }
.hs-main b { font-size: 36px; font-weight: 700; color: #FFFFFF; letter-spacing: -.5px; line-height: 1.15; font-variant-numeric: tabular-nums; white-space: nowrap; }
.hs-main i { font-style: normal; font-size: 13px; color: #9DB6D6; line-height: 1.45; }
.hs-box { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.14); border-radius: 12px; padding: 14px 18px; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.hs-box span { display: flex; justify-content: space-between; align-items: center; font-size: 13px; font-weight: 600; color: #C9DAF0; }
.hs-box span:after { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--dot); }
.hs-box b { font-size: 24px; font-weight: 700; letter-spacing: -.3px; line-height: 1.2; font-variant-numeric: tabular-nums; white-space: nowrap; color: var(--nilai); }
.hs-box i { font-style: normal; font-size: 13px; color: #9DB6D6; }
.hs-box.r { --dot: #4C8DFF; --nilai: #FFFFFF; }
.hs-box.s { --dot: #F5B83D; --nilai: #F8CB5C; background: rgba(245,184,61,.08); border-color: rgba(245,184,61,.35); }
.hs-cap { display: flex; justify-content: space-between; gap: 12px; font-size: 13px; color: #C9DAF0; }
.hs-cap b { font-weight: 700; margin-left: 6px; font-variant-numeric: tabular-nums; }
.hs-cap .a b { color: #6EA4FF; }
.hs-cap .b b { color: #F5C451; }
.hs-bar { height: 10px; border-radius: 5px; overflow: hidden; background: #E0A92E; margin-top: -6px; }
.hs-bar.kosong { background: rgba(255,255,255,.14); }
.hs-bar > div { height: 100%; background: #3B82F6; border-radius: 5px 0 0 5px; }
.hs-foot { border-top: 1px solid rgba(255,255,255,.12); padding-top: 12px; font-size: 13px; color: #9DB6D6; line-height: 1.5; }
.hs-foot b { color: #FF9A9A; font-weight: 600; }

/* ---------- Empat kartu ringkasan ---------- */
.sum-card {
    --acc: #0B5394;
    background: var(--kartu); color: var(--teks); border: 1px solid var(--garis); border-top: 3px solid var(--acc);
    border-radius: var(--r); box-shadow: var(--bayang);
    min-height: 184px; padding: 14px 18px; display: flex; flex-direction: column;
}
.sum-card.c1 { --acc: #0B5394; }
.sum-card.c2 { --acc: #0B6B61; }
.sum-card.c3 { --acc: #A3480A; }
.sum-card.c4 { --acc: #5443A8; }
.sum-top { font-size: 12px; font-weight: 700; letter-spacing: .7px; text-transform: uppercase; color: var(--teks2); }
.sum-val { font-size: 24px; font-weight: 700; letter-spacing: -.3px; line-height: 1.2; margin: 8px 0 4px; color: var(--teks); font-variant-numeric: tabular-nums; white-space: nowrap; }
.sum-val small { font-size: 12px; font-weight: 600; color: var(--teks2); margin-left: 6px; letter-spacing: .3px; }
.sum-sub { font-size: 13px; line-height: 1.45; color: var(--teks2); min-height: 38px; flex: 1; }
.sum-bar { height: 6px; background: #E3EAF1; border-radius: 3px; overflow: hidden; margin-top: 10px; }
.sum-bar > div { height: 100%; background: var(--acc); border-radius: 3px; }
.sum-pct { text-align: right; color: var(--acc); font-size: 12.5px; font-weight: 600; margin-top: 6px; }
@media (prefers-reduced-motion: reduce) { .tb-live i { animation: none !important; } }

/* ---------- Panel grafik, tabel, detail ---------- */
.st-key-panel_grafik, .st-key-panel_tabel, .st-key-panel_detail {
    background: var(--kartu); border: 1px solid var(--garis); border-radius: var(--r);
    box-shadow: var(--bayang); padding: 16px 18px 14px !important;
}
.st-key-panel_grafik [data-testid="stVerticalBlock"], .st-key-panel_tabel [data-testid="stVerticalBlock"] { gap: 10px; }
.st-key-panel_tabel [data-testid="stHorizontalBlock"] { align-items: flex-start; }
.st-key-panel_tabel [data-testid="stTextInput"] input { border-radius: 8px; background: #F7F9FB; border: 1px solid var(--garis); font-size: 14px; }
button[kind="secondary"], div[data-testid="stPopover"] button, div[data-testid="stDownloadButton"] button {
    border-radius: 8px !important; border: 1px solid var(--garis) !important; font-weight: 600 !important; font-size: 14px !important;
}
.total-strip {
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px;
    background: #F7F9FB; border: 1px solid var(--garis); border-radius: 8px; padding: 10px 14px;
}
.total-strip div { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.total-strip span { color: var(--teks2); font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; }
.total-strip b { color: var(--teks); font-size: 14px; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.dt-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 8px 12px; margin: 4px 0 8px; }
.dt-item { background: #F7F9FB; border: 1px solid #E3EAF1; border-radius: 8px; padding: 8px 12px; min-width: 0; }
.dt-item span { display: block; color: var(--teks2); font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .4px; }
.dt-item b { color: var(--teks); font-size: 14px; overflow-wrap: anywhere; }

.footer { border-top: 1px solid var(--garis); margin-top: 8px; padding-top: 14px; text-align: center; color: var(--teks2); font-size: 12.5px; }

[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .sum-card),
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-panel_grafik) { gap: 16px !important; }

/* =====================================================================
   RESPONSIF
   ===================================================================== */
/* ---- Laptop kecil / layar sedang ---- */
@media (min-width: 769px) and (max-width: 1400px) {
    /* hanya saat sidebar terbuka; kalau dipaksa juga saat tertutup, ruang kosong tersisa di kiri */
    [data-testid="stSidebar"]:not([data-collapsed="true"]):not([aria-expanded="false"]) { min-width: 290px !important; max-width: 290px !important; }
}
@media (max-width: 1400px) {
    .block-container { padding-left: 24px !important; padding-right: 24px !important; }
    .hs-main b { font-size: 30px; }
    .hs-box b { font-size: 21px; }
}
/* ---- Kartu 2x2 dan grafik di atas tabel ---- */
@media (max-width: 1240px) {
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .sum-card) { flex-wrap: wrap !important; }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .sum-card) > [data-testid="stColumn"] {
        flex: 0 0 calc(50% - 8px) !important; width: calc(50% - 8px) !important; min-width: calc(50% - 8px) !important;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-panel_grafik) { flex-wrap: wrap !important; }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-panel_grafik) > [data-testid="stColumn"] {
        flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important;
    }
}
/* ---- Tablet ---- */
@media (max-width: 1000px) {
    .hs-top { grid-template-columns: 1fr 1fr; }
    .hs-main { grid-column: 1 / -1; }
    .hs-main b { white-space: normal; overflow-wrap: anywhere; }
    .total-strip { grid-template-columns: repeat(2, 1fr); }
}
/* ---- Top bar: dua baris rapi bila ruang konten sempit (HP, tablet, atau laptop kecil dengan sidebar terbuka) ---- */
@media (max-width: 1000px) {
    /* baris identitas: judul penuh, status + segarkan + akun sebaris di bawahnya */
    .st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 8px !important; }
    .st-key-topbar [data-testid="stHorizontalBlock"]:has(.tb-left) > [data-testid="stColumn"] {
        flex: 1 1 auto !important; width: auto !important; min-width: 0 !important;
    }
    .st-key-topbar [data-testid="stHorizontalBlock"]:has(.tb-left) > [data-testid="stColumn"]:first-child {
        flex: 1 1 100% !important; width: 100% !important; min-height: 58px;
    }
    .tb-live-wrap { justify-content: flex-start; }
    /* baris filter: dua kolom */
    .st-key-topbar [data-testid="stHorizontalBlock"]:not(:has(.tb-left)) > [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 4px) !important; width: calc(50% - 4px) !important; min-width: calc(50% - 4px) !important;
    }
}
@media (max-width: 768px) {
    .tb-title { font-size: 15px; }
}
/* ---- HP ---- */
@media (max-width: 768px) {
    .block-container { padding: 3.25rem 14px 24px !important; }
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] { gap: 12px; }
    .st-key-topbar { padding: 12px 14px 14px !important; }
    .st-key-hero { padding: 14px 14px 16px !important; }
    .st-key-panel_grafik, .st-key-panel_tabel, .st-key-panel_detail { padding: 14px !important; }


    .hs-main b { font-size: 28px; }
    .hs-box { padding: 12px 14px; }
    .hs-box b { font-size: 20px; }
    .hs-cap { font-size: 12.5px; }
    .st-key-hero [data-testid="stRadio"] div[role="radiogroup"] { width: 100%; overflow-x: auto; flex-wrap: nowrap; }
    .st-key-hero [data-testid="stRadio"] label { flex: 1 0 auto; justify-content: center; padding: 7px 9px; }
    .st-key-hero [data-testid="stRadio"] label p { font-size: 13px; }

    .sum-card { min-height: 0; }
    .sum-sub { min-height: 0; flex: none; margin-bottom: 4px; }
    .sum-val { white-space: normal; overflow-wrap: anywhere; font-size: 22px; }
    .dt-grid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
    .section-title { font-size: 12.5px; }
}
@media (max-width: 560px) {
    .hs-box b { font-size: 18px; }
    .hs-main b { font-size: 26px; }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .sum-card) > [data-testid="stColumn"] {
        flex: 0 0 100% !important; width: 100% !important; min-width: 100% !important;
    }
    .total-strip { grid-template-columns: 1fr 1fr; gap: 10px; }
    .st-key-panel_tabel [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
    .st-key-panel_tabel [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important;
    }
}
/* ---- Layar sentuh: sasaran sentuh minimal 44 px ---- */
@media (pointer: coarse) {
    .stApp button, .stApp [data-baseweb="select"] > div, .stApp input { min-height: 44px; }
    .st-key-hero [data-testid="stRadio"] label { padding: 10px 10px; }
}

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
[data-testid="stMainBlockContainer"] .stElementContainer:has(style):not(:has(.hdr-logo)){display:none !important;}
/* ===== Gaya ala SIPANTAS/SINTESA + rapi (hanya tampilan; data tidak berubah) ===== */
:root{--garis:#DDE5EC;--teks:#0F2A43;--teks2:#5B6F82;--bayang:0 1px 2px rgba(15,42,67,.05),0 6px 16px rgba(15,42,67,.04);--r:14px;
  --font:'Plus Jakarta Sans','Inter','Segoe UI',system-ui,-apple-system,Roboto,Arial,sans-serif;}
/* menu samping: font, ukuran, dan penanda aktif seragam dengan halaman lain */
[data-testid="stSidebar"]{background:#082F50 !important;border-right:1px solid rgba(255,255,255,.06) !important;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] *:not([data-testid="stIconMaterial"]){font-family:'Plus Jakarta Sans','Inter','Segoe UI',system-ui,sans-serif !important;}
[data-testid="stSidebar"] p strong{font-size:10.5px !important;letter-spacing:1.3px !important;opacity:.6 !important;font-weight:700 !important;}
[data-testid="stSidebar"] a{border-radius:10px !important;padding:9px 12px !important;min-height:42px;margin:2px 0 !important;}
[data-testid="stSidebar"] a:hover{background:rgba(255,255,255,.07) !important;}
[data-testid="stSidebar"] a p,[data-testid="stSidebar"] a span:not([data-testid="stIconMaterial"]){font-size:14px !important;font-weight:500 !important;line-height:1.35 !important;}
.nav-aktif{background:#1687C9 !important;border-radius:10px !important;box-shadow:0 2px 10px rgba(22,135,201,.35) !important;margin:2px 0 11px !important;font-size:14px !important;font-weight:600 !important;}
/* kartu dan panel */
.st-key-topbar,.st-key-panel_grafik,.st-key-panel_tabel,.st-key-panel_detail,.sum-card{border-radius:14px !important;box-shadow:var(--bayang) !important;border-color:var(--garis) !important;}
.st-key-hero{border-radius:16px !important;}
.tb-logo{border-radius:12px !important;}
.tb-title{font-size:17px !important;font-weight:800 !important;letter-spacing:-.3px;}
.sum-card{border-top:1px solid var(--garis) !important;padding:18px 20px !important;}
.sum-top{display:flex;justify-content:space-between;align-items:center;letter-spacing:.9px !important;}
.sum-top::after{content:"";width:9px;height:9px;border-radius:50%;background:var(--acc);flex:none;}
.stApp .sum-val{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;font-size:24px !important;font-weight:700 !important;color:#082F50 !important;letter-spacing:-.5px !important;margin:10px 0 6px !important;}
.stApp .sum-val small{font-family:'Plus Jakarta Sans','Inter',sans-serif !important;}
.sum-bar{height:6px !important;border-radius:999px !important;} .sum-bar>div{border-radius:999px !important;}
.stApp .hs-main b,.stApp .hs-box b{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace !important;}
.total-strip,.dt-item,.empty-state{border-radius:10px !important;}
.section-title{text-transform:none !important;letter-spacing:-.2px !important;font-size:17px !important;font-weight:700 !important;color:#0F2A43 !important;border-bottom:0 !important;margin:18px 0 0 !important;padding-bottom:0 !important;}
.panel-title{font-size:15px !important;}
@media(max-width:768px){
  .section-title{font-size:16px !important;}
  .stApp .sum-val{font-size:22px !important;}
  .tb-title{font-size:15px !important;}
}
@media(max-width:560px){
  .st-key-topbar [data-baseweb="select"]>div{font-size:13px !important;padding-left:4px !important;}
  .stApp .hs-main b{font-size:24px !important;} .stApp .hs-box b{font-size:17px !important;}
}
/* ===== Banner foto KPPN + galeri (gaya poster film) ===== */
.pf-papan{position:relative;width:100%;margin-bottom:16px;height:320px;border-radius:16px;overflow:hidden;background:#0B3A5C;box-shadow:0 8px 24px rgba(8,25,60,.18);}
.pf-papan::after{content:"";position:absolute;inset:0;z-index:1;
  background:linear-gradient(270deg,rgba(6,28,50,.82) 0%,rgba(6,28,50,.45) 45%,rgba(6,28,50,.05) 100%);}
.pf-kosong{background:linear-gradient(135deg,#0A1F44 0%,#0E2A5A 55%,#1D6FB8 100%);}
.stApp .pf-papan img.pf-s{position:absolute !important;top:0 !important;left:0 !important;width:100% !important;height:100% !important;max-width:none !important;min-width:100% !important;object-fit:cover !important;object-position:center !important;opacity:0;animation-timing-function:ease-in-out;animation-iteration-count:infinite;}
.pf-teks{position:absolute;right:48px;top:50%;transform:translateY(-50%);z-index:2;color:#fff;text-align:right;max-width:60%;}
.pf-judul{font-size:44px;font-weight:800;letter-spacing:-1.5px;line-height:1.02;text-transform:uppercase;text-shadow:0 2px 12px rgba(0,0,0,.45);}
.pf-judul small{font-size:.55em;font-weight:700;letter-spacing:-.5px;}
.pf-sub{font-size:15px;font-weight:600;margin-top:10px;letter-spacing:.4px;text-shadow:0 1px 6px rgba(0,0,0,.45);}
@keyframes pf2{0%{opacity:0}3.00%{opacity:1}50.00%{opacity:1}53.00%{opacity:0}100%{opacity:0}}
@keyframes pf3{0%{opacity:0}3.00%{opacity:1}33.33%{opacity:1}36.33%{opacity:0}100%{opacity:0}}
@keyframes pf4{0%{opacity:0}3.00%{opacity:1}25.00%{opacity:1}28.00%{opacity:0}100%{opacity:0}}
@keyframes pf5{0%{opacity:0}3.00%{opacity:1}20.00%{opacity:1}23.00%{opacity:0}100%{opacity:0}}
@keyframes pf6{0%{opacity:0}3.00%{opacity:1}16.67%{opacity:1}19.67%{opacity:0}100%{opacity:0}}
@keyframes pf7{0%{opacity:0}2.86%{opacity:1}14.29%{opacity:1}17.14%{opacity:0}100%{opacity:0}}
@keyframes pf8{0%{opacity:0}2.50%{opacity:1}12.50%{opacity:1}15.00%{opacity:0}100%{opacity:0}}
@media(max-width:900px){.pf-papan{height:240px;}.pf-judul{font-size:30px;}.pf-teks{right:22px;}}
@media(max-width:560px){.pf-papan{height:190px;}.pf-judul{font-size:22px;}.pf-sub{font-size:13px;}.pf-teks{right:16px;max-width:75%;}}
@media (prefers-reduced-motion:reduce){.pf-s{animation:none !important;opacity:0 !important;}.pf-s:first-of-type{opacity:1 !important;}}
/* ===== Penyempurnaan: tagline banner, filter ringkas, sidebar padat, kartu KPI ===== */
.pf-tag{font-size:13px;font-weight:500;margin-top:8px;opacity:.88;max-width:420px;margin-left:auto;line-height:1.4;text-shadow:0 1px 4px rgba(0,0,0,.45);}
@media(max-width:560px){.pf-tag{display:none;}}
/* filter: satu baris, rapi, tidak mencolok */
.stApp .st-key-topbar{padding:10px 14px !important;border-radius:14px !important;}
.stApp .st-key-topbar [data-testid="stVerticalBlock"]{gap:0 !important;}
.stApp .st-key-topbar [data-baseweb="select"]>div{min-height:38px !important;background:#F6F9FC !important;border:1px solid #E1E8EF !important;border-radius:10px !important;font-size:13.5px !important;font-weight:600;color:#0F2A43;box-shadow:none !important;transition:border-color .15s,background .15s;}
.stApp .st-key-topbar [data-baseweb="select"]>div:hover{border-color:#9DB7CC !important;background:#fff !important;}
.stApp .st-key-topbar button[kind="secondary"]{min-height:38px !important;border-radius:10px !important;background:#fff !important;border:1px solid #D9E2EA !important;color:#0B3A5C !important;font-size:13.5px !important;font-weight:600 !important;}
.stApp .st-key-topbar button[kind="secondary"]:hover{background:#F1F6FB !important;border-color:#9DB7CC !important;}
.stApp .st-key-topbar .tb-live-wrap{min-height:38px;}
.stApp .st-key-topbar .tb-live{padding:5px 11px;}
/* kartu KPI: tinta warna lembut, ikon, pita aksen, efek angkat */
.stApp .sum-card{--tint:#EEF5FC;position:relative;overflow:hidden;
  background:radial-gradient(circle at 100% 0%,var(--tint) 0,rgba(255,255,255,0) 58%),#FFFFFF !important;
  border:1px solid #E1E8EF !important;border-radius:16px !important;padding:18px 20px 16px !important;
  box-shadow:0 1px 2px rgba(15,42,67,.05),0 12px 26px -16px rgba(15,42,67,.30) !important;
  transition:transform .18s ease,box-shadow .18s ease;}
.stApp .sum-card:hover{transform:translateY(-2px);box-shadow:0 2px 4px rgba(15,42,67,.06),0 16px 30px -14px rgba(15,42,67,.38) !important;}
.stApp .sum-card::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--acc) 0%,var(--acc) 40%,rgba(255,255,255,0) 100%);}
.sum-card.c1{--tint:#EAF3FC;} .sum-card.c2{--tint:#E8F6F3;} .sum-card.c3{--tint:#FCF0E6;} .sum-card.c4{--tint:#EFEDFB;}
.stApp .sum-card .sum-top{align-items:center;letter-spacing:.9px;}
.stApp .sum-card:not(.noic) .sum-top::after{display:none;}
.sum-ic{width:34px;height:34px;border-radius:11px;background:var(--tint);border:1px solid rgba(15,42,67,.07);display:inline-flex;align-items:center;justify-content:center;font-size:17px;line-height:1;letter-spacing:0;}
.stApp .sum-card .sum-pct{align-self:flex-end;background:var(--tint);color:var(--acc);padding:3px 11px;border-radius:999px;margin-top:8px;font-size:12px;font-weight:700;}
.stApp .sum-card .sum-bar{background:#E8EEF4 !important;}
/* ===== Animasi halus (hanya tampilan; data dan ukuran tidak berubah) ===== */
@keyframes naikMasuk{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
@keyframes munculHalus{from{opacity:0;}to{opacity:1;}}
@keyframes isiBar{from{transform:scaleX(0);}to{transform:scaleX(1);}}
@keyframes kilau{0%{transform:translateX(-120%);}60%,100%{transform:translateX(320%);}}
@keyframes cahayaHero{0%,100%{box-shadow:0 8px 24px rgba(8,25,60,.22);}50%{box-shadow:0 10px 32px rgba(47,111,228,.34);}}
@keyframes apungIkon{0%,100%{transform:translateY(0);}50%{transform:translateY(-3px);}}
@keyframes garisMasuk{from{opacity:0;transform:translateX(-10px);}to{opacity:1;transform:none;}}
.pf-papan{animation:munculHalus .8s ease both;}
.st-key-topbar{animation:naikMasuk .5s ease backwards;}
.st-key-hero{animation:naikMasuk .6s ease .08s backwards,cahayaHero 6s ease-in-out 1s infinite;}
.hs-box{animation:naikMasuk .55s ease backwards;}
.hs-box.r{animation-delay:.2s;} .hs-box.s{animation-delay:.3s;}
.hs-main{animation:naikMasuk .55s ease .14s backwards;}
.hs-bar>div,.sum-bar>div{transform-origin:left center;animation:isiBar 1.1s cubic-bezier(.22,.8,.3,1) .45s backwards;}
.hs-bar{position:relative;}
.hs-bar:not(.kosong)::after{content:"";position:absolute;top:0;bottom:0;left:0;width:28%;border-radius:5px;
  background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.38),rgba(255,255,255,0));animation:kilau 3.8s ease-in-out 1.6s infinite;}
.section-title{animation:garisMasuk .5s ease backwards;}
.stApp .sum-card{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
[data-testid="stColumn"]:nth-child(1) .sum-card{animation-delay:.10s;}
[data-testid="stColumn"]:nth-child(2) .sum-card{animation-delay:.20s;}
[data-testid="stColumn"]:nth-child(3) .sum-card{animation-delay:.30s;}
[data-testid="stColumn"]:nth-child(4) .sum-card{animation-delay:.40s;}
.sum-ic{animation:apungIkon 3.6s ease-in-out 1s infinite;}
.sum-card.c2 .sum-ic{animation-delay:1.4s;} .sum-card.c3 .sum-ic{animation-delay:1.8s;} .sum-card.c4 .sum-ic{animation-delay:2.2s;}
.st-key-panel_grafik,.st-key-panel_tabel,.st-key-panel_detail{animation:naikMasuk .6s ease .15s backwards;transition:box-shadow .2s ease,transform .2s ease;}
.st-key-panel_grafik:hover,.st-key-panel_tabel:hover{box-shadow:0 2px 4px rgba(15,42,67,.06),0 14px 28px -16px rgba(15,42,67,.30) !important;}
.total-strip,.dt-grid{animation:munculHalus .6s ease .2s backwards;}
.dt-item{transition:border-color .15s,background .15s,transform .15s;}
.dt-item:hover{border-color:#9DB7CC;background:#fff;transform:translateY(-1px);}
.hs-box{transition:transform .18s ease,background .18s ease;}
.hs-box:hover{transform:translateY(-2px);background:rgba(255,255,255,.10);}
.stApp .st-key-topbar button[kind="secondary"]{transition:background .15s,border-color .15s,transform .15s;}
.stApp .st-key-topbar button[kind="secondary"]:active{transform:scale(.97);}
.stApp .st-key-hero [data-testid="stRadio"] label{transition:background .2s ease,box-shadow .2s ease;}
.footer{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .pf-papan,.st-key-topbar,.st-key-hero,.hs-box,.hs-main,.hs-bar>div,.sum-bar>div,.hs-bar::after,.section-title,.stApp .sum-card,.sum-ic,
  .st-key-panel_grafik,.st-key-panel_tabel,.st-key-panel_detail,.total-strip,.dt-grid,.footer{animation:none !important;}
}
/* ===== Sentuhan premium: gradien, kedalaman, kilau (hanya tampilan; ukuran, data, dan warna dasar biru tetap) ===== */
::selection{background:#1687C9;color:#fff;}
html{scroll-behavior:smooth;}
/* latar halaman: gradien biru sangat lembut dari atas */
.stApp{background:
  radial-gradient(1100px 380px at 78% -60px,rgba(22,135,201,.13),transparent 70%),
  radial-gradient(900px 320px at 0% 0%,rgba(11,58,92,.07),transparent 70%),
  linear-gradient(180deg,#EAF0F8 0,#F3F5F8 460px,#F3F5F8 100%) !important;}
/* menu samping: gradien vertikal + garis cahaya tipis */
.stApp section[data-testid="stSidebar"]{background:
  radial-gradient(420px 260px at 0% 0%,rgba(22,135,201,.28),transparent 70%),
  linear-gradient(180deg,#0B4070 0%,#082F50 42%,#051E36 100%) !important;
  box-shadow:inset -1px 0 0 rgba(255,255,255,.06),6px 0 24px -12px rgba(5,30,54,.45);}
.stApp section[data-testid="stSidebar"] .nav-aktif,
.stApp section[data-testid="stSidebar"] div[style*="rgb(36, 87, 125)"]{background:linear-gradient(135deg,#1D9BE0 0%,#1687C9 55%,#1273B3 100%) !important;}
/* navbar atas: bayangan halus + garis gradien di dasar */
.stElementContainer:has(.hdr-logo)::before{box-shadow:0 1px 0 rgba(15,42,67,.04),0 8px 22px -14px rgba(15,42,67,.28) !important;}
.stElementContainer:has(.hdr-logo)::after{content:"";position:absolute;left:-100vw;right:-100vw;bottom:0;height:2px;z-index:-1;
  background:linear-gradient(90deg,rgba(22,135,201,0) 0%,rgba(22,135,201,.55) 30%,rgba(11,58,92,.55) 70%,rgba(11,58,92,0) 100%);}
/* banner foto: lapisan biru bergradien supaya teks lebih tegas dan elegan */
.pf-papan{box-shadow:0 18px 40px -18px rgba(8,25,60,.55),0 2px 6px rgba(8,25,60,.12) !important;}
.pf-papan::after{background:
  linear-gradient(0deg,rgba(5,24,46,.55) 0%,rgba(5,24,46,0) 38%),
  linear-gradient(270deg,rgba(6,28,50,.88) 0%,rgba(11,58,92,.52) 46%,rgba(22,135,201,.10) 100%) !important;}
.pf-judul{background:linear-gradient(180deg,#FFFFFF 40%,#BFD9F5 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;text-shadow:none !important;
  filter:drop-shadow(0 2px 10px rgba(0,0,0,.45));}
/* panel filter: kaca putih bergradien */
.stApp .st-key-topbar{background:linear-gradient(180deg,#FFFFFF 0%,#F7FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 14px 30px -20px rgba(15,42,67,.35) !important;}
/* kotak ringkasan biru (hero): kedalaman bertingkat */
.stApp .st-key-hero{background:
  radial-gradient(760px 300px at 100% 0%,rgba(76,141,255,.34),transparent 62%),
  radial-gradient(560px 260px at 0% 100%,rgba(22,135,201,.26),transparent 64%),
  linear-gradient(135deg,#071A3D 0%,#0E2A5A 52%,#0A2B6A 100%) !important;
  border:1px solid rgba(130,176,255,.28) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.10),0 18px 40px -18px rgba(8,25,60,.65);}
.stApp .hs-main b{background:linear-gradient(180deg,#FFFFFF 35%,#B9D4FF 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .hs-box{background:linear-gradient(160deg,rgba(255,255,255,.11) 0%,rgba(255,255,255,.04) 100%) !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.12);}
.stApp .hs-box.s{background:linear-gradient(160deg,rgba(245,184,61,.16) 0%,rgba(245,184,61,.05) 100%) !important;}
.stApp .hs-bar>div{background:linear-gradient(90deg,#2F6FE4 0%,#4C9AFF 100%) !important;box-shadow:0 0 14px rgba(76,154,255,.55);}
.stApp .st-key-hero [data-testid="stRadio"] label:has(input:checked){background:linear-gradient(135deg,#3B82F6 0%,#2F6FE4 100%) !important;}
/* judul seksi: aksen garis gradien di bawah teks (tanpa menggeser tata letak) */
.stApp .section-title{position:relative;}
.stApp .section-title::after{content:"";position:absolute;left:0;bottom:-3px;width:46px;height:2px;border-radius:2px;
  background:linear-gradient(90deg,#1687C9 0%,#0B3A5C 100%);}
/* kartu ringkasan: kilap kaca + warna angka bergradien + bar berwarna halus */
.stApp .sum-card{background:
  radial-gradient(circle at 100% 0%,var(--tint) 0,rgba(255,255,255,0) 60%),
  linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 30px -18px rgba(15,42,67,.34) !important;}
.stApp .sum-card:hover{box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .sum-card .sum-val{background:linear-gradient(180deg,#0B3A5C 20%,#1687C9 130%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .sum-card .sum-val small{-webkit-text-fill-color:#5B6F82;}
.stApp .sum-card .sum-bar>div{background:linear-gradient(90deg,var(--acc) 0%,color-mix(in srgb,var(--acc) 62%,#ffffff) 100%) !important;}
.stApp .sum-ic{background:linear-gradient(145deg,#FFFFFF 0%,var(--tint) 100%) !important;box-shadow:0 4px 10px -4px rgba(15,42,67,.25),inset 0 1px 0 #fff;}
/* panel grafik, tabel, detail: tepi atas bercahaya */
.stApp .st-key-panel_grafik,.stApp .st-key-panel_tabel,.stApp .st-key-panel_detail{
  background:linear-gradient(180deg,#FFFFFF 0%,#FAFCFE 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
.stApp .total-strip{background:linear-gradient(180deg,#F8FAFD 0%,#F1F5FA 100%) !important;}
.stApp .dt-item{background:linear-gradient(180deg,#FBFCFE 0%,#F4F7FB 100%) !important;}
/* tombol: gradien biru saat disorot, tekan terasa */
.stApp button[kind="secondary"],.stApp div[data-testid="stPopover"] button,.stApp div[data-testid="stDownloadButton"] button{
  background:linear-gradient(180deg,#FFFFFF 0%,#F4F8FC 100%) !important;box-shadow:0 1px 2px rgba(15,42,67,.06);transition:background .2s,border-color .2s,box-shadow .2s,transform .15s;}
.stApp button[kind="secondary"]:hover,.stApp div[data-testid="stDownloadButton"] button:hover{
  background:linear-gradient(180deg,#F2F8FE 0%,#E3F0FB 100%) !important;border-color:#8DBDE3 !important;box-shadow:0 6px 14px -8px rgba(22,135,201,.55);}
.stApp button[kind="primary"]{background:linear-gradient(135deg,#1D9BE0 0%,#1273B3 100%) !important;color:#fff !important;border:0 !important;box-shadow:0 8px 18px -10px rgba(22,135,201,.8);}
/* kolom pilihan (select) dan input */
.stApp [data-baseweb="select"]>div:focus-within,.stApp input:focus{box-shadow:0 0 0 3px rgba(22,135,201,.18) !important;border-color:#1687C9 !important;}
/* bilah gulir tipis */
*{scrollbar-width:thin;scrollbar-color:#B7C6D6 transparent;}
::-webkit-scrollbar{width:8px;height:8px;} ::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#B7C6D6,#9DB3C9);border-radius:8px;}
/* footer: garis gradien */
.stApp .footer{border-top:0 !important;position:relative;}
.stApp .footer::before{content:"";position:absolute;left:0;right:0;top:0;height:1px;background:linear-gradient(90deg,transparent,#9DB7CC 25%,#9DB7CC 75%,transparent);}
/* ===== Animasi memuat data: Bouncing Dots + Indeterminate Bar (hanya tampilan) ===== */
@keyframes muatMuncul{from{opacity:0;}to{opacity:1;}}
@keyframes muatLompat{0%,70%,100%{transform:translateY(0);opacity:.55;}35%{transform:translateY(-14px);opacity:1;}}
@keyframes muatGeser{0%{left:-40%;}100%{left:100%;}}
@keyframes muatHilang{to{opacity:0;visibility:hidden;}}
.muat-lapis{position:fixed;inset:0;z-index:999990;display:flex;align-items:center;justify-content:center;pointer-events:none;
  background:radial-gradient(700px 320px at 70% 0%,rgba(22,135,201,.18),transparent 70%),linear-gradient(180deg,rgba(234,240,248,.96),rgba(243,245,248,.97));
  backdrop-filter:blur(6px);animation:muatMuncul .35s ease .3s both,muatHilang .4s ease 25s forwards;}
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
/* ===== Penyempurnaan tampilan v2: banner, kartu KPI, panel filter (palet biru tetap) ===== */
/* 1. Banner: lebih rendah, judul di kiri bawah blok teks kanan dengan garis aksen */
.stApp .pf-papan{height:264px;}
.stApp .pf-papan::after{background:
  linear-gradient(0deg,rgba(5,24,46,.80) 0%,rgba(5,24,46,.30) 46%,rgba(5,24,46,0) 72%),
  linear-gradient(270deg,rgba(6,28,50,.62) 0%,rgba(11,58,92,.28) 50%,rgba(22,135,201,.05) 100%) !important;}
.stApp .pf-teks{top:auto !important;bottom:26px;right:40px;transform:none !important;max-width:58%;text-align:right;}
.stApp .pf-judul{font-size:36px;font-weight:800;letter-spacing:-.8px;line-height:1.1;text-transform:none;}
.stApp .pf-judul::before{content:"";display:block;width:44px;height:3px;border-radius:3px;margin:0 0 12px auto;
  background:linear-gradient(90deg,#8CC8F2,#1D9BE0);}
.stApp .pf-sub{font-size:14px;font-weight:600;margin-top:8px;letter-spacing:.2px;}
.stApp .pf-tag{font-size:12.5px;margin-top:6px;opacity:.82;max-width:380px;}
@media(max-width:900px){.stApp .pf-papan{height:210px;}.stApp .pf-judul{font-size:28px;}.stApp .pf-teks{right:22px;bottom:20px;}}
@media(max-width:560px){.stApp .pf-papan{height:170px;}.stApp .pf-judul{font-size:22px;}.stApp .pf-judul::before{width:34px;height:2px;margin-bottom:8px;}
  .stApp .pf-sub{font-size:12.5px;margin-top:6px;}.stApp .pf-teks{right:16px;bottom:16px;max-width:84%;}}
/* 2. Kartu KPI: angka lebih mantap, jarak antarelemen lebih teratur */
.stApp .sum-card{min-height:174px;padding:20px 22px 18px !important;}
.stApp .sum-card .sum-top{font-size:11.5px;font-weight:700;letter-spacing:1px;color:#5B6F82;}
.stApp .sum-val{font-size:25px !important;font-weight:700 !important;line-height:1.15;letter-spacing:-.6px !important;margin:14px 0 8px !important;}
.stApp .sum-card .sum-val{font-size:clamp(15px,1.45vw,20px) !important;white-space:nowrap;letter-spacing:-.4px !important;}
.stApp .sum-sub{overflow-wrap:anywhere;}
.stApp .total-strip{grid-template-columns:repeat(auto-fit,minmax(185px,1fr)) !important;}
.stApp .total-strip b{white-space:nowrap !important;overflow-wrap:normal !important;font-size:14px !important;}
.stApp .hs-box b{font-size:clamp(14px,1.4vw,19px) !important;letter-spacing:-.6px !important;}
.stApp .sum-val small{font-size:11.5px;margin-left:8px;letter-spacing:.5px;text-transform:uppercase;font-weight:700;}
.stApp .sum-sub{font-size:13px;line-height:1.55;color:#5B6F82;min-height:40px;}
.stApp .sum-card .sum-bar{margin-top:14px;}
.stApp .sum-card .sum-pct{margin-top:10px;font-size:12px;}
@media(max-width:768px){.stApp .sum-card{padding:18px 18px 16px !important;}.stApp .sum-val{font-size:23px !important;margin:12px 0 6px !important;}}
/* 3. Panel filter: satu kesatuan (tahun, periode, bulan menyatu; reset ringan; status LIVE dikelompokkan) */
@media(min-width:1001px){
  .stApp .st-key-topbar [data-testid="stHorizontalBlock"]{gap:0 !important;align-items:center;}
  .stApp .st-key-topbar [data-testid="stColumn"]{padding:0 !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(1) [data-baseweb="select"]>div{border-radius:10px 0 0 10px !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(2) [data-baseweb="select"]>div{border-radius:0 !important;border-left-width:0 !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(3) [data-baseweb="select"]>div{border-radius:0 10px 10px 0 !important;border-left-width:0 !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(4){padding-left:10px !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(4) button[kind="secondary"]{background:transparent !important;border:0 !important;box-shadow:none !important;color:#0B3A5C !important;font-weight:600 !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(4) button[kind="secondary"]:hover{background:#EEF4FA !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(5){align-self:stretch !important;border-left:1px solid #E1E8EF;margin-left:10px;padding-left:14px !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(5) > [data-testid="stVerticalBlock"]{height:100%;justify-content:center;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(5) .tb-live-wrap{min-height:0 !important;transform:translateY(-8px);}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(6){padding-left:8px !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(6) button[kind="secondary"]{border-radius:999px !important;}
  .stApp .st-key-topbar [data-testid="stColumn"]:nth-child(7){padding-left:14px !important;}
}
/* ===== Tema Enterprise v3: navy, biru, emas; animasi halus; susunan HP ===== */
:root{--navy:#0B3A5C;--navy-d:#082F50;--biru:#1687C9;--emas:#C9971C;--emas-t:#E0A92E;--emas-m:#F2C14E;}
/* tampilan lebar di layar besar */
.stApp .block-container{max-width:1440px !important;}
/* banner: garis aksen emas */
.stApp .pf-judul::before{background:linear-gradient(90deg,#F2C14E,#C9971C) !important;}
/* judul bagian: garis navy, biru, emas */
.stApp .section-title{color:#0F2A43 !important;padding-bottom:10px !important;}
.stApp .section-title::after{width:56px !important;height:3px !important;bottom:-1px !important;
  background:linear-gradient(90deg,#0B3A5C 0%,#1687C9 55%,#E0A92E 100%) !important;}
/* kotak ringkasan biru: tepi atas emas halus */
.stApp .st-key-hero{border-top:2px solid rgba(224,169,46,.75) !important;}
/* kartu KPI: palet navy, biru, emas (menggantikan hijau, jingga, ungu) */
.stApp .sum-card.c1{--acc:#1687C9;--tint:#E8F2FB;}
.stApp .sum-card.c2{--acc:#0B3A5C;--tint:#E6EDF5;}
.stApp .sum-card.c3{--acc:#B8860B;--tint:#FBF3DC;}
.stApp .sum-card.c4{--acc:#3F74B0;--tint:#E9F0F9;}
/* animasi: masuk sekali, tanpa gerak berulang (kecuali titik LIVE) */
.stApp .sum-ic{animation:none !important;}
.stApp .st-key-hero{animation:naikMasuk .5s ease .05s backwards !important;}
.stApp .hs-bar:not(.kosong)::after{animation:kilau 3.8s ease-in-out 1.2s 1 !important;}
.stApp .sum-card{animation-duration:.5s !important;}
/* HP: kartu ringkasan dan hero tersusun vertikal */
@media(max-width:768px){
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .sum-card) > [data-testid="stColumn"]{
    flex:0 0 100% !important;width:100% !important;min-width:100% !important;}
  .stApp .sum-card{min-height:0 !important;}
  .stApp .sum-sub{min-height:0 !important;}
}
@media(max-width:560px){
  .stApp .hs-top{grid-template-columns:1fr !important;}
  .stApp .hs-box{padding:12px 14px;}
}
/* ===== Animasi pembuka saat halaman dimuat/di-refresh (hanya tampilan) ===== */
@keyframes splashMasuk{from{opacity:0;transform:translateY(16px) scale(.97);}to{opacity:1;transform:none;}}
@keyframes splashHilang{to{opacity:0;visibility:hidden;transform:scale(1.02);}}
.splash-s{position:fixed;inset:0;z-index:2000000;display:flex;align-items:center;justify-content:center;pointer-events:none;
  background:radial-gradient(760px 320px at 85% 0%,rgba(76,141,255,.32),transparent 62%),radial-gradient(560px 260px at 0% 100%,rgba(22,135,201,.28),transparent 64%),linear-gradient(135deg,#071A3D 0%,#0E2A5A 52%,#0A2B6A 100%);
  animation:splashHilang .55s ease 1.5s forwards;}
.splash-k{display:flex;flex-direction:column;align-items:center;gap:14px;padding:0 18px;animation:splashMasuk .6s cubic-bezier(.22,.8,.3,1) both;}
.splash-m{font-size:40px;font-weight:800;letter-spacing:4px;line-height:1.1;color:#FFFFFF;text-align:center;
  background:linear-gradient(180deg,#FFFFFF 40%,#BFD9F5 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.splash-m::before{content:"";display:block;width:56px;height:3px;border-radius:3px;margin:0 auto 16px;background:linear-gradient(90deg,#F2C14E,#C9971C);}
.splash-f{font-size:13px;font-weight:500;color:#A9C4DA;letter-spacing:.4px;text-align:center;line-height:1.4;}
.splash-t{display:flex;gap:10px;height:26px;align-items:flex-end;margin-top:6px;}
.splash-t i{width:12px;height:12px;border-radius:50%;background:linear-gradient(135deg,#F2C14E,#C9971C);animation:muatLompat 1s ease-in-out infinite;}
.splash-t i:nth-child(2){animation-delay:.15s;} .splash-t i:nth-child(3){animation-delay:.3s;}
.splash-b{position:relative;width:200px;max-width:70vw;height:4px;border-radius:999px;background:rgba(255,255,255,.16);overflow:hidden;}
.splash-b::after{content:"";position:absolute;inset:0;border-radius:999px;background:linear-gradient(90deg,#1687C9,#F2C14E);transform-origin:left center;animation:isiBar 1.5s cubic-bezier(.22,.8,.3,1) both;}
@media(max-width:560px){.splash-m{font-size:32px;letter-spacing:3px;}.splash-f{font-size:12px;}}
@media (prefers-reduced-motion:reduce){.splash-s{display:none !important;}}


/* ============================================================
   PENYEMPURNAAN SIPANDA — OVERRIDE VISUAL
   Logika data dan komponen Python tidak diubah.
   ============================================================ */
:root {
  --navy: #082F50;
  --teks: #102A43;
  --teks2: #52677B;
  --garis: #DCE5ED;
  --latar: #F4F7FA;
  --bayang: 0 2px 8px rgba(8,47,80,.055), 0 10px 24px rgba(8,47,80,.045);
}

/* Kanvas lebih bersih dan konsisten */
.stApp {
  background: #F4F7FA !important;
  color: var(--teks) !important;
}
.block-container {
  max-width: 1360px !important;
  padding: 1.15rem 2rem 2.5rem !important;
}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {
  gap: 1rem !important;
}

/* Navigasi */
.stApp section[data-testid="stSidebar"] {
  background: linear-gradient(180deg,#0B3A5C 0%,#082F50 58%,#061F35 100%) !important;
}
[data-testid="stSidebar"] a {
  border-radius: 9px !important;
  margin: 3px 8px !important;
  transition: background .16s ease !important;
}
[data-testid="stSidebar"] a:hover {
  background: rgba(255,255,255,.10) !important;
}
.nav-aktif {
  background: #1687C9 !important;
  box-shadow: none !important;
}

/* Banner: tetap berkarakter, tetapi tidak terlalu dramatis */
.pf-papan {
  height: 285px !important;
  border-radius: 14px !important;
  box-shadow: 0 8px 22px rgba(8,47,80,.13) !important;
}
.pf-papan::after {
  background: linear-gradient(90deg,rgba(5,27,47,.10),rgba(5,27,47,.76)) !important;
}
.pf-judul {
  font-size: clamp(25px,3.2vw,40px) !important;
  letter-spacing: -.8px !important;
}
.pf-sub { font-size: 14px !important; }

/* Filter dibuat ringan dan mudah dipindai */
.stApp .st-key-topbar {
  background: #FFFFFF !important;
  border: 1px solid var(--garis) !important;
  border-radius: 12px !important;
  box-shadow: var(--bayang) !important;
  padding: 12px 16px !important;
}

/* Hero APBN: pertahankan warna biru, kurangi glow berulang */
.stApp .st-key-hero {
  border-radius: 15px !important;
  box-shadow: 0 8px 22px rgba(8,47,80,.15) !important;
  animation: none !important;
}
.stApp .st-key-hero .hs-main b {
  -webkit-text-fill-color: #FFFFFF !important;
  background: none !important;
}
.stApp .hs-box {
  box-shadow: none !important;
}
.stApp .hs-bar > div {
  box-shadow: none !important;
}

/* KPI: tinggi dan jarak lebih konsisten */
.stApp .sum-card {
  min-height: 174px;
  border: 1px solid #E1E8EF !important;
  border-radius: 13px !important;
  box-shadow: 0 2px 9px rgba(8,47,80,.055) !important;
  padding: 17px 18px !important;
  transform: none !important;
  animation: none !important;
}
.stApp .sum-card:hover {
  transform: translateY(-1px) !important;
  box-shadow: 0 5px 14px rgba(8,47,80,.09) !important;
}
.stApp .sum-card .sum-val {
  font-size: clamp(13px,1.2vw,17px) !important;
  white-space: nowrap !important;
  letter-spacing: -.5px !important;
  background: none !important;
  -webkit-text-fill-color: #082F50 !important;
  overflow-wrap: anywhere;
}
.stApp .sum-card .sum-val small {
  -webkit-text-fill-color: #52677B !important;
}
.stApp .sum-ic {
  animation: none !important;
}

/* Grafik, tabel, dan detail tampil sebagai panel yang tenang */
.stApp .st-key-panel_grafik,
.stApp .st-key-panel_tabel,
.stApp .st-key-panel_detail {
  border: 1px solid var(--garis) !important;
  border-radius: 13px !important;
  box-shadow: var(--bayang) !important;
  animation: none !important;
}
.section-title {
  color: #082F50 !important;
  font-size: 17px !important;
  font-weight: 750 !important;
  letter-spacing: -.25px !important;
}
.panel-title { font-size: 15px !important; }

/* Kurangi animasi yang berulang agar halaman tidak terasa sibuk */
.st-key-topbar,
.hs-box,
.hs-main,
.hs-bar > div,
.sum-bar > div,
.section-title,
.stApp .sum-card,
.st-key-panel_grafik,
.st-key-panel_tabel,
.st-key-panel_detail,
.total-strip,
.dt-grid,
.footer,
.pf-papan {
  animation: none !important;
}
.hs-bar::after { display: none !important; }

/* Kontrol sentuh dan tampilan tablet */
@media (max-width: 900px) {
  .block-container { padding: .9rem 1rem 2rem !important; }
  .pf-papan { height: 235px !important; }
  .stApp .sum-card { min-height: 160px; }
}
@media (max-width: 560px) {
  .block-container { padding: .65rem .7rem 1.5rem !important; }
  .pf-papan { height: 185px !important; border-radius: 11px !important; }
  .pf-teks { right: 14px !important; max-width: 78% !important; }
  .pf-judul { font-size: 22px !important; }
  .pf-sub { font-size: 12px !important; }
  .stApp .sum-card { min-height: 145px; padding: 14px !important; }
  .stApp .sum-card .sum-val { font-size: 15px !important; white-space: normal !important; }
  .stApp .st-key-topbar { padding: 9px !important; }
}

/* Ikon kartu garis (SVG), perubahan dibanding bulan lalu, dan garis tren mini */
.stApp .sum-ic{color:var(--acc);font-size:0 !important;}
.stApp .sum-ic svg{display:block;}
.stApp .sum-trend{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:-4px 0 8px;}
.stApp .sum-dlt{font-size:12px;font-weight:500;color:#52677B;line-height:1.3;white-space:nowrap;}
.stApp .sum-dlt b{display:inline-block;font-weight:700;padding:2px 8px;border-radius:999px;margin-right:4px;}
.stApp .sum-dlt.up b{background:#E3F4EC;color:#0F7B4A;}
.stApp .sum-dlt.down b{background:#FDE9E7;color:#B42318;}
.stApp .sum-dlt.flat b{background:#EDF1F5;color:#52677B;}
.stApp .sum-spark{width:68px;height:28px;color:var(--acc);flex:none;}
@media(max-width:560px){.stApp .sum-dlt{font-size:11.5px;}.stApp .sum-spark{width:84px;}}

/* Hormati pengaturan aksesibilitas pengguna */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: .01ms !important;
    animation-iteration-count: 1 !important;
    scroll-behavior: auto !important;
    transition-duration: .01ms !important;
  }
}

/* ===== Penyempurnaan v4: angka pagu penuh, data per, aksi cepat, cetak, filter ===== */
.stApp .hs-main b{font-size:clamp(24px,2.7vw,34px) !important;letter-spacing:-.8px !important;white-space:nowrap;}
.stApp .hs-main i.hs-ringkas{font-style:normal;font-size:13px;color:#9DB6D6;margin-top:-2px;}
.stApp .hs-foot.hs-foot2{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 18px;}
.stApp .hs-foot2 .dp{font-family:'JetBrains Mono','IBM Plex Mono',ui-monospace,Consolas,monospace;font-size:12px;color:#9DB6D6;letter-spacing:.1px;}
.stApp .hs-foot2 .dp::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:#34D399;margin-right:8px;vertical-align:1px;}
.stApp .hs-foot2 .bl{color:#C9DAF0;}
@media(max-width:1000px){.stApp .hs-main b{white-space:normal;overflow-wrap:anywhere;}}
/* baris aksi cepat: Mode TV dan Cetak */
.stApp .st-key-aksi_cepat{margin:-4px 0 -2px;}
.stApp .st-key-aksi_cepat [data-testid="stHorizontalBlock"]{align-items:center;justify-content:flex-end;gap:10px !important;}
.stApp .st-key-aksi_cepat [data-testid="stToggle"] label p{font-size:13.5px;font-weight:700;color:#0B3A5C;white-space:nowrap;}
.stApp .st-key-aksi_cepat .st-key-mode_tv{background:#fff;border:1px solid #DCE5ED;border-radius:10px;padding:5px 12px;min-height:38px;display:flex;align-items:center;box-shadow:0 1px 2px rgba(8,47,80,.05);}
/* filter: satu kartu, tinggi seragam, kontrol bergaya sama */
.stApp .st-key-topbar{border-radius:14px !important;border:1px solid #DCE5ED !important;box-shadow:0 2px 9px rgba(8,47,80,.055) !important;}
.stApp .st-key-topbar [data-baseweb="select"]>div{min-height:42px !important;background:#FFFFFF !important;border:1px solid #D5DFE9 !important;font-weight:600;color:#0B3A5C;}
.stApp .st-key-topbar [data-baseweb="select"]>div:hover{border-color:#1687C9 !important;}
.stApp .st-key-topbar button[kind="secondary"]{min-height:42px !important;}
.stApp .st-key-topbar .tb-live-wrap{min-height:42px;}
@media(max-width:768px){.stApp .st-key-aksi_cepat{display:none !important;}}
/* lencana peringatan kinerja */
.stApp .st-key-topbar [class*="st-key-anom_"] div[data-testid="stPopover"] button{border-radius:999px !important;min-height:42px;}
.stApp .st-key-topbar .st-key-anom_ada div[data-testid="stPopover"] button{background:#FFF4E0 !important;border:1px solid #F0C27A !important;}
.stApp .st-key-topbar .st-key-anom_ada div[data-testid="stPopover"] button p{color:#8A4B00 !important;}
.stApp .st-key-topbar .st-key-anom_nol div[data-testid="stPopover"] button{background:#E8F6EF !important;border:1px solid #A9DCC3 !important;}
.stApp .st-key-topbar .st-key-anom_nol div[data-testid="stPopover"] button p{color:#0F5C42 !important;}
.anom-it{border-left:3px solid var(--w);padding:6px 0 6px 10px;margin:0 0 8px;font-size:13px;line-height:1.45;color:#102A43;}
.anom-it b{display:block;font-size:12px;letter-spacing:.4px;text-transform:uppercase;color:var(--w);margin-bottom:2px;}
.anom-it.turun{--w:#B42318;} .anom-it.lambat{--w:#B7791F;} .anom-it.besar{--w:#1D6FB8;}
/* cetak: hanya isi dasbor, warna tetap, tanpa animasi */
@media print{
  @page{size:A4 landscape;margin:10mm;}
  [data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stSidebarCollapseButton"],header[data-testid="stHeader"],
  .st-key-aksi_cepat,.st-key-topbar,[data-testid="stDownloadButton"],[data-testid="stPopover"],.splash-s,.muat-lapis{display:none !important;}
  .stApp,.stApp *{-webkit-print-color-adjust:exact !important;print-color-adjust:exact !important;animation:none !important;transition:none !important;}
  .stApp{background:#fff !important;}
  .block-container{max-width:100% !important;padding:0 !important;}
  .st-key-hero,.sum-card,.st-key-panel_grafik,.st-key-panel_tabel,.pf-papan{break-inside:avoid;page-break-inside:avoid;}
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 4. SIDEBAR
# =========================================================
TAHUN_ANGGARAN = (datetime.now(timezone.utc) + timedelta(hours=7)).year
NAMA_AKUN = "Administrator"   # nama yang tampil di pojok kanan atas setelah login (ubah di sini)

periksa_sesi_admin()

tampilkan_header()

tampilkan_sidebar("Home")



# =========================================================
# 6. AMBIL DATA
# =========================================================
# Animasi pembuka: tampil sebentar setiap kali halaman dimuat atau di-refresh (CSS saja; hilang sendiri)
if not st.session_state.get("_splash_sudah"):
    st.session_state["_splash_sudah"] = True
    st.markdown(
        '<div class="splash-s" aria-hidden="true"><div class="splash-k">'
        '<div class="splash-m">SIPANDA</div>'
        '<div class="splash-f">Sistem Informasi Pemantauan Anggaran dan Data</div>'
        '<div class="splash-t"><i></i><i></i><i></i></div><div class="splash-b"></div>'
        '</div></div>',
        unsafe_allow_html=True
    )

_muat = st.empty()
_muat.markdown(
    '<div class="muat-lapis"><div class="muat-kartu"><div class="muat-merek">SIPANDA</div>'
    '<div class="muat-teks" style="margin-top:-8px;font-size:12px;">Sistem Informasi Pemantauan Anggaran dan Data</div>'
    '<div class="muat-titik"><i></i><i></i><i></i></div><div class="muat-bar"></div>'
    '<div class="muat-teks">Memuat data kinerja APBN...</div></div></div>',
    unsafe_allow_html=True
)

df_belanja_awal = ambil_data("REALISASI BELANJA NEGARA")
df_kopdes_awal = ambil_data("KOPDES")
df_mbg_awal = ambil_data("MBG")


# =========================================================
# 7. FILTER
# =========================================================
tahun_tersedia = set()

for data in [df_belanja_awal, df_kopdes_awal, df_mbg_awal]:
    kolom_tahun = cari_kolom(data, ["Tahun", "Year"])

    if kolom_tahun:
        for value in data[kolom_tahun].dropna().unique():
            try:
                tahun_tersedia.add(int(float(value)))
            except (ValueError, TypeError):
                pass

tahun_tersedia = sorted(tahun_tersedia, reverse=True)

if not tahun_tersedia:
    tahun_tersedia = [2026]

# Tahun bawaan = tahun terbaru yang ada di data (tahun lama tetap bisa dipilih dari filter)
st.session_state["_tahun_default"] = tahun_tersedia[0]

if "filter_tahun" not in st.session_state:
    st.session_state["filter_tahun"] = tahun_tersedia[0]

if "filter_periode" not in st.session_state:
    st.session_state["filter_periode"] = "Semua"

if "filter_bulan" not in st.session_state:
    st.session_state["filter_bulan"] = "Semua"

if (
    st.session_state["filter_tahun"] != "Semua"
    and st.session_state["filter_tahun"] not in tahun_tersedia
):
    st.session_state["filter_tahun"] = tahun_tersedia[0]


_label_data = label_periode(filter_dataframe(df_belanja_awal))
_sub_topbar = "KPPN Lhokseumawe" + (f" · {_label_data}" if _label_data else "")

_sheet_home = ["REALISASI BELANJA NEGARA", "KOPDES", "MBG",
               "KINERJA PENDAPATAN APBN", "CAPAIAN PENYALURAN TKD"]
_sumber = sorted({sumber_data(n) for n in _sheet_home})
_teks_sumber = _sumber[0] if len(_sumber) == 1 else "Google Sheets + file unggahan"
# Waktu = saat data benar-benar berhasil diambil (bukan sekadar waktu halaman dibuka)
_info = [info_fetch(n) for n in _sheet_home]
_waktu_ok = [x["waktu"] for x in _info if x["waktu"] is not None]
_data_ok = len(_waktu_ok) > 0
_terakhir = max(_waktu_ok) if _waktu_ok else None
_jam = _terakhir.strftime("%H.%M") if _terakhir else "-"
_tgl = _terakhir.strftime("%d/%m/%Y") if _terakhir else "-"
_gagal = [n for n, x in zip(_sheet_home, _info) if x["waktu"] is None]
_teks_data_per = (f"{_terakhir.day} {BULAN[_terakhir.month - 1]} {_terakhir.year} pukul {_jam}" if _terakhir else "-")
st.session_state["_waktu_halaman"] = _terakhir
_badge = (
    f'<span class="tb-live" title="Sumber data: {_teks_sumber}. Terakhir berhasil diambil {_tgl} {_jam} WIB'
    + (f'. Gagal diambil: {", ".join(_gagal)}' if _gagal else '') + f'"><i></i>LIVE · {_jam} WIB</span>'
    if _data_ok else
    '<span class="tb-live mati" title="Belum ada data yang berhasil diambil"><i></i>OFFLINE</span>'
)

def _lencana_live():
    """Lencana LIVE: jam berjalan, diperiksa otomatis tiap 30 detik.
    Bila data di sumber ternyata sudah lebih baru dari yang tampil di halaman, halaman dimuat ulang otomatis."""
    sekarang = datetime.now(WIB)
    info = [info_fetch(n) for n in _sheet_home]
    waktu_ok = [x["waktu"] for x in info if x["waktu"] is not None]
    gagal = [n for n, x in zip(_sheet_home, info) if x["waktu"] is None]
    terakhir = max(waktu_ok) if waktu_ok else None

    if terakhir != st.session_state.get("_waktu_halaman"):
        # hindari muat ulang beruntun: paling cepat sekali per 60 detik
        _tr = st.session_state.get("_muat_ulang_otomatis")
        if _tr is None or (sekarang - _tr).total_seconds() >= 60:
            st.session_state["_muat_ulang_otomatis"] = sekarang
            st.rerun()

    if terakhir is None:
        st.markdown(
            '<div class="tb-live-wrap"><span class="tb-live mati" title="Belum ada data yang berhasil diambil"><i></i>OFFLINE</span></div>',
            unsafe_allow_html=True
        )
        return

    judul = (
        f"Sumber data: {_teks_sumber}. Data terakhir berhasil diambil "
        f"{terakhir.strftime('%d/%m/%Y %H.%M')} WIB. Diperiksa otomatis tiap 30 detik"
        + (f". Gagal diambil: {', '.join(gagal)}" if gagal else "")
    )
    st.markdown(
        f'<div class="tb-live-wrap"><span class="tb-live" title="{judul}"><i></i>LIVE · {sekarang.strftime("%H.%M")} WIB</span></div>',
        unsafe_allow_html=True
    )


_fragmen = getattr(st, "fragment", None)
if _fragmen is not None:
    try:
        _lencana_live = _fragmen(run_every=30)(_lencana_live)
    except TypeError:
        pass   # Streamlit lama tanpa run_every: lencana tampil statis


# Aksi cepat: Mode TV (tanpa menu samping, huruf besar) dan Cetak
_aksi = st.container(key="aksi_cepat")
with _aksi:
    _a0, _a1, _a2 = st.columns([6, 1.25, 1.0], gap="small")
    with _a1:
        mode_tv = st.toggle("Mode TV", key="mode_tv", help="Sembunyikan menu samping dan perbesar tampilan untuk layar ruang rapat.")
    with _a2:
        import streamlit.components.v1 as _komp
        _komp.html(
            '<style>body{margin:0}</style><button onclick="try{window.parent.print()}catch(e){window.print()}" '
            'style="width:100%;height:38px;margin:2px 0;border:1px solid #DCE5ED;border-radius:10px;background:#fff;color:#0B3A5C;'
            'font:700 13.5px Inter,Segoe UI,Arial,sans-serif;cursor:pointer;box-shadow:0 1px 2px rgba(8,47,80,.05)">'
            '&#128438;&nbsp;Cetak</button>', height=46)

if st.session_state.get("mode_tv"):
    st.markdown("""<style>
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"]{display:none !important;}
.stApp .block-container{max-width:100% !important;padding-left:3rem !important;padding-right:3rem !important;}
.stApp .hs-main b{font-size:clamp(34px,4vw,62px) !important;}
.stApp .hs-main span,.stApp .hs-box span{font-size:16px !important;}
.stApp .hs-box b{font-size:clamp(20px,2.1vw,32px) !important;}
.stApp .hs-box i,.stApp .hs-cap,.stApp .hs-foot,.stApp .hs-foot2 .dp,.stApp .hs-main i.hs-ringkas{font-size:16px !important;}
.stApp .hs-bar{height:14px !important;}
.stApp .hs-top{grid-template-columns:1fr 1fr !important;}
.stApp .hs-main{grid-column:1 / -1 !important;}
.stApp .section-title{font-size:26px !important;}
.stApp .sum-card .sum-top{font-size:14px !important;}
.stApp .sum-card .sum-val{font-size:clamp(18px,1.8vw,28px) !important;}
.stApp .sum-sub,.stApp .sum-pct,.stApp .sum-dlt{font-size:15px !important;}
.stApp .panel-title{font-size:21px !important;}
.stApp .panel-subtitle{font-size:15px !important;}
.stApp .total-strip b{font-size:clamp(13px,1.3vw,18px) !important;}
.stApp .total-strip span{font-size:13px !important;}
.stApp .pf-papan{height:300px !important;}
.stApp .pf-judul{font-size:clamp(34px,3.6vw,56px) !important;}
.stApp .pf-sub{font-size:20px !important;}
</style>""", unsafe_allow_html=True)

# Banner foto KPPN di puncak halaman (muncul bila folder data/foto_kppn berisi foto)
TAGLINE_BANNER = "Pantauan terpadu pendapatan, belanja, dan transfer ke daerah"   # ubah teks tagline di sini
_papan = papan_foto_html(f"Kinerja APBN {TAHUN_ANGGARAN}", _sub_topbar, TAGLINE_BANNER)
if _papan:
    st.markdown(_papan, unsafe_allow_html=True)

with st.container(key="topbar"):
    # Satu baris ringkas: filter di kiri; tombol reset, status data, segarkan, dan akun di kanan
    sudah_masuk = bool(st.session_state.get("admin_ok"))
    if sudah_masuk:
        f_tahun, f_periode, f_bulan, f_reset, f_live, f_segar, f_akun, f_anom = st.columns(
            [1.05, 1.05, 1.15, 0.6, 1.5, 0.42, 1.5, 1.2], gap="small")
    else:
        f_tahun, f_periode, f_bulan, f_reset, f_live, f_segar, f_anom = st.columns(
            [1.05, 1.05, 1.15, 0.6, 1.5, 0.42, 1.2], gap="small")
        f_akun = None

    with f_tahun:
        pilihan_tahun = st.selectbox(
            "Tahun",
            tahun_tersedia,
            key="filter_tahun",
            format_func=lambda x: str(x),
            label_visibility="collapsed"
        )

    with f_periode:
        _ada_periode = any(
            cari_kolom(d, ["Periode", "Triwulan", "TW", "Bulan", "Month"])
            for d in (df_belanja_awal, df_kopdes_awal, df_mbg_awal)
        )
        pilihan_periode = st.selectbox(
            "Periode",
            ["Semua", "Bulanan", "Triwulan", "Tahunan"],
            key="filter_periode",
            format_func=lambda x: str(x),
            label_visibility="collapsed",
            help=(
                "Bulanan: ikuti pilihan Bulan. Triwulan: posisi akhir triwulan terakhir. "
                "Tahunan: posisi bulan terakhir pada tahun itu."
                if _ada_periode else "Bulanan: ikuti pilihan Bulan. Triwulan/Tahunan memakai kolom Bulan pada data."
            )
        )

    with f_bulan:
        pilihan_bulan = st.selectbox(
            "Bulan",
            ["Semua"] + BULAN,
            key="filter_bulan",
            format_func=lambda x: str(x),
            label_visibility="collapsed",
            disabled=pilihan_periode in ("Triwulan", "Tahunan"),
            help="Bulan mengikuti Periode yang dipilih." if pilihan_periode in ("Triwulan", "Tahunan") else None
        )

    with f_reset:
        st.button(
            "Reset",
            on_click=reset_filter,
            use_container_width=True
        )

    with f_live:
        _lencana_live()

    with f_segar:
        st.button(
            "↻",
            on_click=segarkan_data,
            help=f"Segarkan data dari sumber (terakhir berhasil diambil {_tgl} {_jam} WIB)",
            use_container_width=True
        )

    # Lencana peringatan kinerja: diisi setelah data selesai dihitung (lihat "Deteksi anomali kinerja")
    with f_anom:
        _tempat_anomali = st.empty()

    # Nama akun yang sedang masuk (tampil hanya setelah login admin)
    if f_akun is not None:
        with f_akun:
            with st.popover(f":material/account_circle: {NAMA_AKUN}", use_container_width=True):
                st.caption("Anda masuk sebagai admin")
                tautan_admin("Kelola dan unggah data")
                st.button(
                    "Keluar",
                    on_click=keluar_admin,
                    use_container_width=True,
                    key="btn_keluar_topbar"
                )


# Satu peringatan ringkas bila ada sumber data yang gagal diambil
if _gagal:
    _penyebab = next((x["galat"] for x in _info if x.get("galat")), None)
    if sedang_admin():
        st.warning(
            f"{len(_gagal)} sumber data belum bisa diambil ({', '.join(_gagal)})."
            + (f" Penyebab: {str(_penyebab).rstrip('. ')}." if _penyebab else "")
            + " Tekan tombol segarkan setelah sumber dapat diakses."
        )
    else:
        st.info("Sebagian data sedang diperbarui. Tekan tombol segarkan atau coba lagi beberapa saat.")

# =========================================================
# 8. TERAPKAN FILTER
# =========================================================
df_belanja = filter_dataframe(df_belanja_awal)
df_kopdes = filter_dataframe(df_kopdes_awal)
df_mbg = filter_dataframe(df_mbg_awal)

_muat.empty()   # data sudah terbaca: animasi memuat dihilangkan


# =========================================================
# 9. HITUNG KPI BELANJA NEGARA
# =========================================================
# =========================================================
# 9A. KARTU HERO KONSOLIDASI (cakupan + total pagu)
# =========================================================
# Sheet REALISASI BELANJA NEGARA berisi baris Kategori:
# "Belanja Negara" (total), "Belanja K/L", dan "Transfer ke Daerah".
SCOPE_LABEL = {
    "semua": "Belanja Negara",
    "kl": "Belanja K/L",
    "tkd": "Transfer ke Daerah",
}

KATEGORI_SCOPE = {
    "semua": "Belanja Negara",
    "kl": "Belanja K/L",
    "tkd": "Transfer ke Daerah",
}


# Urutan baku kategori belanja di seluruh tampilan: Belanja Negara, Belanja K/L, lalu Transfer ke Daerah.
URUT_BELANJA = ["belanja negara", "belanja k/l", "transfer ke daerah"]


def urutkan_belanja(df, kolom):
    """Letakkan baris Belanja Negara, Belanja K/L, Transfer ke Daerah di urutan itu; baris lain tetap pada urutan semula sesudahnya."""
    if kolom is None or kolom not in df.columns or df.empty:
        return df
    rank = df[kolom].astype(str).str.strip().str.lower().map(
        lambda x: URUT_BELANJA.index(x) if x in URUT_BELANJA else len(URUT_BELANJA))
    return df.assign(_rank_urut=rank).sort_values("_rank_urut", kind="stable").drop(columns="_rank_urut").reset_index(drop=True)


def persen_id(value):
    if pd.isna(value):
        return "—"
    teks = f"{value:,.2f}"
    return teks.replace(",", "X").replace(".", ",").replace("X", ".") + "%"


def rupiah_penuh(value):
    if pd.isna(value):
        return "—"
    return "Rp " + f"{value:,.0f}".replace(",", ".")


df_belanja = df_belanja.copy()

kolom_kategori_hero = cari_kolom(df_belanja, ["Kategori"])

kolom_target = cari_kolom(
    df_belanja,
    ["Pagu (Rp)", "Pagu", "Target", "Anggaran (Rp)", "Anggaran"]
)

kolom_realisasi = cari_kolom(
    df_belanja,
    ["Realisasi (Rp)", "Realisasi", "Jumlah Realisasi"]
)

kolom_blokir = cari_kolom(df_belanja, ["Pagu Blokir", "Blokir"])

df_belanja["_target"] = (
    df_belanja[kolom_target].apply(angka)
    if kolom_target else np.nan
)

df_belanja["_realisasi"] = (
    df_belanja[kolom_realisasi].apply(angka)
    if kolom_realisasi else np.nan
)

df_belanja["_blokir"] = (
    df_belanja[kolom_blokir].apply(angka)
    if kolom_blokir else np.nan
)


def baris_kategori(df, nama):
    if df.empty or not kolom_kategori_hero:
        return df.iloc[0:0]
    return df[
        df[kolom_kategori_hero].astype(str).str.strip().str.lower()
        == nama.lower()
    ]


# Total Belanja Negara (dipakai kartu ringkasan), tanpa penghitungan ganda
df_total_bn = baris_kategori(df_belanja, KATEGORI_SCOPE["semua"])
if df_total_bn.empty:
    df_total_bn = df_belanja

bn_target = df_total_bn["_target"].sum(min_count=1)
bn_realisasi = df_total_bn["_realisasi"].sum(min_count=1)
bn_capaian = hitung_persentase(bn_realisasi, bn_target)

pagu_kl = baris_kategori(df_belanja, "Belanja K/L")["_target"].sum(min_count=1)
pagu_tkd = baris_kategori(df_belanja, "Transfer ke Daerah")["_target"].sum(min_count=1)

if st.session_state.get("filter_scope") not in SCOPE_LABEL:
    st.session_state["filter_scope"] = "semua"

with st.container(key="hero"):

    cakupan = st.radio(
        "Cakupan",
        list(SCOPE_LABEL),
        format_func=lambda k: SCOPE_LABEL[k],
        horizontal=True,
        key="filter_scope",
        label_visibility="collapsed"
    )

    df_scope = baris_kategori(df_belanja, KATEGORI_SCOPE[cakupan])
    if df_scope.empty and cakupan == "semua":
        df_scope = df_belanja

    total_target = df_scope["_target"].sum(min_count=1)
    total_realisasi = df_scope["_realisasi"].sum(min_count=1)
    total_blokir = df_scope["_blokir"].sum(min_count=1)

    total_sisa = (
        total_target - total_realisasi
        if pd.notna(total_target) and pd.notna(total_realisasi)
        else np.nan
    )

    capaian = hitung_persentase(total_realisasi, total_target)
    sisa_persen = (
        100 - capaian if pd.notna(capaian) else np.nan
    )

    lebar_biru = (
        0 if pd.isna(capaian) else min(max(float(capaian), 0), 100)
    )

    # Rincian "K/L ... · TKD ..." dihapus dari kartu ringkasan (catatan reviewer).
    baris_rincian = ""

    _bl_txt = ""
    if pd.notna(total_blokir):
        persen_blokir = hitung_persentase(total_blokir, total_target)
        _bl_txt = (
            'Pagu blokir '
            f'<b title="{format_rupiah(total_blokir)}">{rupiah_penuh(total_blokir)}</b>'
            f' ({persen_id(persen_blokir)} dari pagu)'
        )
    _dp_txt = f"Data per {_teks_data_per} WIB" if _data_ok else "Data belum berhasil diambil"
    foot_blokir = (
        f'<div class="hs-foot hs-foot2"><span class="bl">{_bl_txt}</span>'
        f'<span class="dp">{_dp_txt}</span></div>'
    )

    html_hero = f"""
<div class="hs">
<div class="hs-top">
<div class="hs-main">
<span>Total pagu · {SCOPE_LABEL[cakupan]}</span>
<b title="{format_rupiah(total_target)}">{rupiah_penuh(total_target)}</b>
<i class="hs-ringkas">≈ {format_rupiah(total_target)}</i>
{baris_rincian}
</div>
<div class="hs-box r"><span>Realisasi</span><b title="{format_rupiah(total_realisasi)}">{rupiah_penuh(total_realisasi)}</b><i>{persen_id(capaian)} dari pagu</i></div>
<div class="hs-box s"><span>Sisa pagu</span><b title="{format_rupiah(total_sisa)}">{rupiah_penuh(total_sisa)}</b><i>{persen_id(sisa_persen)} dari pagu</i></div>
</div>
<div class="hs-cap"><span class="a">Capaian realisasi<b>{persen_id(capaian)}</b></span><span class="b">Sisa anggaran<b>{persen_id(sisa_persen)}</b></span></div>
<div class="hs-bar{' kosong' if pd.isna(capaian) else ''}"><div style="width:{lebar_biru:.2f}%"></div></div>
{foot_blokir}
</div>
"""

    st.markdown(html_hero, unsafe_allow_html=True)


# =========================================================
# 9B. RINGKASAN UTAMA (4 KOTAK ANGKA PENTING)
# =========================================================


def kolom_nilai(df, kandidat):
    """Cari kolom angka, abaikan kolom persentase."""
    kolom_ok = [
        c for c in df.columns
        if "%" not in str(c) and "persen" not in str(c).lower()
    ]
    if not kolom_ok:
        return None
    return cari_kolom(df[kolom_ok], kandidat)


def ringkas_target_realisasi(df):
    """Kembalikan (target, realisasi) dari sheet apa pun yang punya
    kolom target/pagu dan realisasi. Baris 'Total/Jumlah' diabaikan
    supaya tidak terhitung dua kali."""
    if df is None or df.empty:
        return np.nan, np.nan

    data = df.copy()
    teks = data.select_dtypes(include=["object", "string"])

    if not teks.empty:
        baris_total = teks.apply(
            lambda s: s.astype(str).str.match(
                r"^\s*(total|jumlah)\b", case=False, na=False
            )
        ).any(axis=1)

        if (~baris_total).any():
            data = data[~baris_total]

    k_target = kolom_nilai(
        data, ["Target", "Pagu (Rp)", "Pagu", "Anggaran"]
    )
    k_real = kolom_nilai(
        data, ["Realisasi (Rp)", "Realisasi", "Penyaluran", "Salur"]
    )

    target = (
        data[k_target].apply(angka).sum(min_count=1)
        if k_target else np.nan
    )
    real = (
        data[k_real].apply(angka).sum(min_count=1)
        if k_real else np.nan
    )
    return target, real


IKON_KARTU = {
    "pendapatan": '<polyline points="3 17 9 11 13 15 21 7"/><polyline points="15 7 21 7 21 13"/>',
    "belanja": '<line x1="3" y1="21" x2="21" y2="21"/><line x1="6" y1="18" x2="6" y2="11"/><line x1="10" y1="18" x2="10" y2="11"/>'
               '<line x1="14" y1="18" x2="14" y2="11"/><line x1="18" y1="18" x2="18" y2="11"/><polygon points="12 3 20 8 4 8"/>',
    "tkd": '<polygon points="2 6 2 21 8 18 16 21 22 18 22 3 16 6 8 3 2 6"/><line x1="8" y1="3" x2="8" y2="18"/><line x1="16" y1="6" x2="16" y2="21"/>',
    "kopdes": '<path d="M3 21h18"/><path d="M5 21V8l7-4 7 4v13"/><path d="M9 21v-6h6v6"/><path d="M9 11h.01M15 11h.01"/>',
}


def ikon_kartu(nama):
    return ('<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + IKON_KARTU[nama] + '</svg>')


def seri_bulanan(df, fungsi):
    """Nilai per bulan (data kumulatif) pada tahun terpilih: [(nomor_bulan, nilai), ...] urut. fungsi(df_satu_bulan) -> angka."""
    try:
        if df is None or df.empty:
            return []
        kb = cari_kolom(df, ["Bulan", "Month"])
        if not kb:
            return []
        kt = cari_kolom(df, ["Tahun", "Year"])
        d = df.copy()
        if kt:
            tahun = st.session_state.get("filter_tahun", "Semua")
            if tahun == "Semua":
                tt = pd.to_numeric(d[kt], errors="coerce")
                tahun = int(tt.max()) if tt.notna().any() else None
            if tahun is not None:
                d = d[d[kt].astype(str).str.strip() == str(tahun)]
        d["_nb"] = d[kb].map(nomor_bulan)
        d = d[d["_nb"].notna()]
        hasil = []
        for nb, g in d.groupby("_nb"):
            try:
                v = fungsi(g)
            except Exception:
                v = np.nan
            if v is not None and pd.notna(v):
                hasil.append((int(nb), float(v)))
        return sorted(hasil)
    except Exception:
        return []


def html_tren(seri, df_tampil):
    """Panah perubahan dibanding bulan (atau triwulan) sebelumnya + garis tren mini. '' bila pembanding belum ada."""
    try:
        if len(seri) < 2:
            return ""
        kb = cari_kolom(df_tampil, ["Bulan", "Month"]) if df_tampil is not None and not df_tampil.empty else None
        aktif = df_tampil[kb].map(nomor_bulan).max() if kb else np.nan
        if pd.isna(aktif):
            aktif = seri[-1][0]
        titik = [x for x in seri if x[0] <= aktif]
        if len(titik) < 2:
            return ""
        triwulan = st.session_state.get("filter_periode") == "Triwulan"
        batas = aktif - 3 if triwulan else aktif - 1
        sebelum = [x for x in titik if x[0] <= batas]
        if not sebelum:
            return ""
        nb_skrg, v_skrg = titik[-1]
        nb_lalu, v_lalu = sebelum[-1]
        if v_lalu == 0:
            return ""
        p = (v_skrg - v_lalu) / abs(v_lalu) * 100
        arah, panah = ("up", "▲") if p > 0.05 else (("down", "▼") if p < -0.05 else ("flat", "■"))
        teks = f"{abs(p):.1f}".replace(".", ",") + "%"
        chip = (f'<span class="sum-dlt {arah}"><b>{panah} {"+" if p > 0.05 else ("−" if p < -0.05 else "")}{teks}</b>'
                f' vs {BULAN[nb_lalu - 1][:3]}</span>')
        nilai = [v for _, v in titik]
        lo, hi = min(nilai), max(nilai)
        rentang = (hi - lo) or 1.0
        n = len(nilai)
        xs = [2 + i * 80.0 / (n - 1) for i in range(n)]
        ys = [24 - (v - lo) / rentang * 20 for v in nilai]
        garis = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        spark = ('<svg class="sum-spark" viewBox="0 0 84 28" fill="none" aria-hidden="true">'
                 f'<polygon points="{garis} {xs[-1]:.1f},27 {xs[0]:.1f},27" fill="currentColor" fill-opacity=".10"/>'
                 f'<polyline points="{garis}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
                 f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="2.6" fill="currentColor"/></svg>')
        return f'<div class="sum-trend">{chip}{spark}</div>'
    except Exception:
        return ""


def kartu_ringkas(kelas, ikon, judul, nilai, sub, persen, bawah=None, tren=""):
    lebar = 0 if pd.isna(persen) else min(max(float(persen), 0), 100)
    teks_persen = bawah or (
        "Data belum tersedia" if pd.isna(persen)
        else f"Capaian {persen_id(persen)}"
    )
    st.markdown(f"""
<div class="sum-card {kelas}{'' if ikon else ' noic'}">
<div class="sum-top"><span>{judul}</span>{f'<span class="sum-ic">{ikon}</span>' if ikon else ''}</div>
<div class="sum-val">{nilai}</div>
{tren}
<div class="sum-sub">{sub}</div>
<div class="sum-bar"><div style="width:{lebar:.2f}%"></div></div>
<div class="sum-pct">{teks_persen}</div>
</div>
""", unsafe_allow_html=True)


# --- Data Pendapatan APBN (sheet KINERJA PENDAPATAN APBN) ---
df_pendapatan_awal = ambil_data("KINERJA PENDAPATAN APBN")
df_pendapatan = filter_dataframe(df_pendapatan_awal)

kolom_kat_pend = cari_kolom(df_pendapatan, ["kategori"])
kolom_nilai_pend = cari_kolom(df_pendapatan, ["anggaran (Rp)", "anggaran"])
kolom_yoy_pend = cari_kolom(df_pendapatan, ["% yoy", "yoy"])


def ambil_pend(nama, kolom):
    if df_pendapatan.empty or not kolom_kat_pend or not kolom:
        return np.nan
    baris = df_pendapatan[
        df_pendapatan[kolom_kat_pend].astype(str).str.strip().str.lower()
        == nama.lower()
    ]
    if baris.empty:
        return np.nan
    return angka(baris.iloc[0][kolom])


total_pend = ambil_pend("Penerimaan Dalam Negeri", kolom_nilai_pend)
pajak_pend = ambil_pend("Penerimaan Perpajakan", kolom_nilai_pend)
pnbp_pend = ambil_pend("Penerimaan Negara Bukan Pajak", kolom_nilai_pend)
yoy_pend = ambil_pend("Penerimaan Dalam Negeri", kolom_yoy_pend)


def dari_detail(df):
    """Ubah sheet PENDAPATAN DETAIL (per wilayah) menjadi ringkasan per kategori:
    kolom kategori, anggaran (Rp), % yoy. Dipakai bila sheet KINERJA PENDAPATAN APBN tidak terbaca."""
    kk = cari_kolom(df, ["kategori"])
    kr = cari_kolom(df, ["Realisasi (Rp)", "Anggaran (Rp)", "Realisasi"])
    kl = cari_kolom(df, ["Realisasi Tahun Lalu (Rp)", "Tahun Lalu"])
    if df is None or df.empty or not kk or not kr:
        return pd.DataFrame()
    d = pd.DataFrame({"kategori": df[kk].astype(str).str.strip(), "n": df[kr].apply(angka)})
    if kl:
        d["l"] = df[kl].apply(angka)
    g = d.groupby("kategori", sort=False).sum(min_count=1).reset_index()
    hasil = pd.DataFrame({"kategori": g["kategori"], "anggaran (Rp)": g["n"]})
    hasil["% yoy"] = (g["n"] / g["l"].replace(0, np.nan) - 1) * 100 if kl else np.nan
    return hasil


# Cadangan: bila ringkasan tidak terbaca, hitung dari sheet PENDAPATAN DETAIL
if pd.isna(pajak_pend):
    _det = dari_detail(filter_dataframe(ambil_data("PENDAPATAN DETAIL")))
    if not _det.empty:
        df_pendapatan = _det
        kolom_kat_pend, kolom_nilai_pend, kolom_yoy_pend = "kategori", "anggaran (Rp)", "% yoy"
        total_pend = ambil_pend("Penerimaan Dalam Negeri", kolom_nilai_pend)
        pajak_pend = ambil_pend("Penerimaan Perpajakan", kolom_nilai_pend)
        pnbp_pend = ambil_pend("Penerimaan Negara Bukan Pajak", kolom_nilai_pend)
        yoy_pend = ambil_pend("Penerimaan Dalam Negeri", kolom_yoy_pend)

porsi_pajak = hitung_persentase(pajak_pend, total_pend)

# --- Data TKD (sheet CAPAIAN PENYALURAN TKD) ---
df_tkd_awal = ambil_data("CAPAIAN PENYALURAN TKD")
df_tkd = filter_dataframe(df_tkd_awal)
target_tkd, real_tkd = ringkas_target_realisasi(df_tkd)
persen_tkd = hitung_persentase(real_tkd, target_tkd)

# --- Data KOPDES & MBG ---
kolom_total_desa = cari_kolom(
    df_kopdes,
    ["total_desa", "Total Desa", "TOTAL_DESA"]
)

kolom_terbentuk = cari_kolom(
    df_kopdes,
    ["terbentuk", "KOPDES Terbentuk", "Jumlah Terbentuk"]
)

kolom_penerima = cari_kolom(
    df_mbg,
    ["penerima", "Penerima", "Jumlah Penerima"]
)

total_desa = (
    df_kopdes[kolom_total_desa].apply(angka).sum(min_count=1)
    if kolom_total_desa else np.nan
)

total_terbentuk = (
    df_kopdes[kolom_terbentuk].apply(angka).sum(min_count=1)
    if kolom_terbentuk else np.nan
)

total_penerima = (
    df_mbg[kolom_penerima].apply(angka).sum(min_count=1)
    if kolom_penerima else np.nan
)

persen_kopdes = hitung_persentase(total_terbentuk, total_desa)

# Tren bulanan untuk kartu ringkasan (hanya tampilan; angka kartu tidak berubah)
def _f_pend(g):
    k_kat = cari_kolom(g, ["kategori"])
    k_val = cari_kolom(g, ["anggaran (Rp)", "anggaran"])
    if not k_kat or not k_val:
        return np.nan
    b = g[g[k_kat].astype(str).str.strip().str.lower() == "penerimaan dalam negeri"]
    return angka(b.iloc[0][k_val]) if not b.empty else np.nan


def _f_belanja(g):
    if not kolom_realisasi or kolom_realisasi not in g.columns:
        return np.nan
    if kolom_kategori_hero and kolom_kategori_hero in g.columns:
        b = g[g[kolom_kategori_hero].astype(str).str.strip().str.lower() == "belanja negara"]
        if not b.empty:
            g = b
    return g[kolom_realisasi].apply(angka).sum(min_count=1)


def _f_kopdes(g):
    if not kolom_terbentuk or kolom_terbentuk not in g.columns:
        return np.nan
    return g[kolom_terbentuk].apply(angka).sum(min_count=1)


tren_pend = html_tren(seri_bulanan(df_pendapatan_awal, _f_pend), df_pendapatan)
tren_belanja = html_tren(seri_bulanan(df_belanja_awal, _f_belanja), df_belanja)
tren_tkd = html_tren(seri_bulanan(df_tkd_awal, lambda g: ringkas_target_realisasi(g)[1]), df_tkd)
tren_kopdes = html_tren(seri_bulanan(df_kopdes_awal, _f_kopdes), df_kopdes)

# =========================================================
# 9C. DETEKSI ANOMALI KINERJA (hanya membaca data; angka di halaman tidak diubah)
# =========================================================
ANOMALI_TURUN = 10.0    # % penurunan nilai kumulatif dibanding bulan sebelumnya yang dianggap tidak wajar
ANOMALI_LAMBAT = 2.0    # % pertumbuhan dibanding bulan sebelumnya di bawah ini dianggap terlalu lambat
ANOMALI_BESAR = 25.0    # % kenaikan dibanding bulan sebelumnya yang dianggap perubahan signifikan (mulai bulan ke-4)


def cari_anomali(nama, seri, df_tampil, capaian=np.nan, rupiah=True):
    """Bandingkan bulan aktif dengan bulan sebelumnya pada data kumulatif. Mengembalikan [(jenis, teks), ...]."""
    try:
        kb = cari_kolom(df_tampil, ["Bulan", "Month"]) if df_tampil is not None and not df_tampil.empty else None
        aktif = df_tampil[kb].map(nomor_bulan).max() if kb else np.nan
        if pd.isna(aktif) and seri:
            aktif = seri[-1][0]
        titik = [x for x in seri if x[0] <= aktif]
        if len(titik) < 2:
            return []
        (nb0, v0), (nb1, v1) = titik[-2], titik[-1]
        if v0 <= 0:
            return []
        p = (v1 - v0) / abs(v0) * 100
        fmt = rupiah_penuh if rupiah else format_angka
        rincian = f"{fmt(v0)} → {fmt(v1)}"
        bln = BULAN[nb0 - 1][:3]
        angka_p = f"{abs(p):.1f}".replace(".", ",") + "%"
        if p <= -ANOMALI_TURUN:
            return [("turun", f"{nama}: turun {angka_p} dibanding {bln} ({rincian}). Nilai kumulatif seharusnya tidak turun; periksa data atau koreksi.")]
        if 0 <= p < ANOMALI_LAMBAT and not (pd.notna(capaian) and capaian >= 98):
            return [("lambat", f"{nama}: hanya tumbuh {angka_p} dibanding {bln} ({rincian}). Pertumbuhan terlalu lambat.")]
        if p >= ANOMALI_BESAR and nb1 >= 4:
            return [("besar", f"{nama}: naik {angka_p} dibanding {bln} ({rincian}). Perubahan signifikan; pastikan sesuai kegiatan.")]
    except Exception:
        pass
    return []


_anomali = (
    cari_anomali("Pendapatan APBN", seri_bulanan(df_pendapatan_awal, _f_pend), df_pendapatan)
    + cari_anomali("Belanja Negara", seri_bulanan(df_belanja_awal, _f_belanja), df_belanja, bn_capaian)
    + cari_anomali("Penyaluran TKD", seri_bulanan(df_tkd_awal, lambda g: ringkas_target_realisasi(g)[1]), df_tkd, persen_tkd)
    + cari_anomali("KOPDES terbentuk", seri_bulanan(df_kopdes_awal, _f_kopdes), df_kopdes, persen_kopdes, rupiah=False)
)
_judul_anomali = {"turun": "Penurunan tidak wajar", "lambat": "Pertumbuhan lambat", "besar": "Perubahan signifikan"}
_n_anomali = len(_anomali)

with _tempat_anomali.container():
    with st.container(key="anom_ada" if _n_anomali else "anom_nol"):
        with st.popover(
            f":material/notifications_active: {_n_anomali} peringatan" if _n_anomali else ":material/check_circle: Normal",
            use_container_width=True,
            help="Deteksi anomali kinerja: membandingkan bulan aktif dengan bulan sebelumnya."
        ):
            if _n_anomali:
                for _jenis, _teks in _anomali:
                    st.markdown(
                        f'<div class="anom-it {_jenis}"><b>{_judul_anomali[_jenis]}</b>{_esc_html(_teks)}</div>',
                        unsafe_allow_html=True
                    )
            else:
                st.caption("Tidak ada anomali pada periode yang ditampilkan.")
            st.caption(
                f"Batas: turun ≥ {ANOMALI_TURUN:g}% · tumbuh < {ANOMALI_LAMBAT:g}% · naik ≥ {ANOMALI_BESAR:g}% "
                "(dibanding bulan sebelumnya). Hanya penanda awal; tetap periksa penyebabnya."
            )

if _n_anomali and not st.session_state.get("_toast_anomali"):
    st.session_state["_toast_anomali"] = True
    st.toast(f"{_n_anomali} peringatan kinerja. Klik lencana di bilah filter untuk melihat.", icon="⚠️")


st.markdown(
    '<div class="section-title">Ringkasan Utama</div>',
    unsafe_allow_html=True
)


r1, r2, r3, r4 = st.columns(4, gap="medium")

with r1:
    kartu_ringkas(
        "c1", ikon_kartu("pendapatan"), "PENDAPATAN APBN",
        rupiah_penuh(total_pend),
        (
            f"Perpajakan {rupiah_penuh(pajak_pend)} · "
            f"PNBP {rupiah_penuh(pnbp_pend)}"
        )
        if pd.notna(pajak_pend) else "Belum terbaca: periksa kolom kategori dan anggaran (Rp)",
        porsi_pajak,
        bawah=(
            f"Porsi perpajakan {persen_id(porsi_pajak)}"
            + (f" · YoY {yoy_pend:+.1f}%".replace(".", ",") if pd.notna(yoy_pend) else "")
        ) if pd.notna(porsi_pajak) else None,
        tren=tren_pend
    )

with r2:
    kartu_ringkas(
        "c2", ikon_kartu("belanja"), "BELANJA NEGARA",
        rupiah_penuh(bn_realisasi),
        f"Pagu {rupiah_penuh(bn_target)}"
        if pd.notna(bn_target) else "Sheet belanja belum terbaca",
        bn_capaian,
        tren=tren_belanja
    )

with r3:
    kartu_ringkas(
        "c3", ikon_kartu("tkd"), "PENYALURAN TKD",
        rupiah_penuh(real_tkd),
        f"Pagu {rupiah_penuh(target_tkd)}"
        if pd.notna(target_tkd) else "Sheet TKD belum terbaca",
        persen_tkd,
        tren=tren_tkd
    )

with r4:
    kartu_ringkas(
        "c4", ikon_kartu("kopdes"), "KOPDES &amp; MBG",
        f"{format_angka(total_terbentuk)}<small>KOPDES</small>",
        f"dari {format_angka(total_desa)} desa · "
        f"{format_angka(total_penerima)} penerima MBG",
        persen_kopdes,
        tren=tren_kopdes
    )


# =========================================================
# 10. GRAFIK + TABEL RINCIAN (SATU TAMPILAN)
# =========================================================
st.markdown(
    '<div class="section-title">Grafik &amp; Rincian Data APBN</div>',
    unsafe_allow_html=True
)


kolom_kategori = cari_kolom(
    df_belanja,
    ["Kategori", "Jenis Belanja", "Uraian", "Komponen"]
)

grafik_col, tabel_col = st.columns([2, 3.3], gap="medium")
with grafik_col:
    with st.container(key="panel_grafik"):
        st.markdown(
            '<div class="panel-title">Pagu dan Realisasi Belanja Negara</div>'
            '<div class="panel-subtitle">Perbandingan pagu dengan realisasi per kategori.</div>',
            unsafe_allow_html=True
        )

        if (
            not df_belanja.empty
            and kolom_kategori
            and kolom_target
            and kolom_realisasi
        ):
            grafik = df_belanja[
                [kolom_kategori, "_target", "_realisasi"]
            ].copy()

            grafik = grafik.dropna(
                subset=["_target", "_realisasi"]
            )

            if not grafik.empty:
                grafik = grafik.groupby(
                    kolom_kategori,
                    as_index=False
                )[["_target", "_realisasi"]].sum()

                grafik = urutkan_belanja(grafik, kolom_kategori)
                maks_nilai = float(grafik[["_target", "_realisasi"]].max().max())
                satuan, bagi = ("T", 1e12) if maks_nilai >= 1e12 else (("M", 1e9) if maks_nilai >= 1e9 else ("Jt", 1e6))
                fmt_g = lambda v: f"{v / bagi:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")

                def _bungkus(t, maks=12):
                    kata, baris, cur = re.sub(r"[<>]", "", str(t)).split(), [], ""
                    for k in kata:
                        if cur and len(cur) + len(k) + 1 > maks:
                            baris.append(cur); cur = k
                        else:
                            cur = f"{cur} {k}".strip()
                    if cur:
                        baris.append(cur)
                    return "<br>".join(baris)
                grafik["_label"] = grafik[kolom_kategori].map(_bungkus)

                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=grafik["_label"], y=grafik["_target"] / bagi, name="Pagu",
                    marker_color="#38BDF8", text=grafik["_target"].map(fmt_g),
                    textposition="outside", textfont=dict(size=11, color="#0369A1"), cliponaxis=False,
                    hovertemplate="%{x}<br>Pagu: %{text} " + satuan + "<extra></extra>"
                ))
                fig.add_trace(go.Bar(
                    x=grafik["_label"], y=grafik["_realisasi"] / bagi, name="Realisasi",
                    marker_color="#0B3A5C", text=grafik["_realisasi"].map(fmt_g),
                    textposition="outside", textfont=dict(size=11, color="#0F2A43"), cliponaxis=False,
                    hovertemplate="%{x}<br>Realisasi: %{text} " + satuan + "<extra></extra>"
                ))
                fig.update_layout(
                    barmode="group", height=306, template="plotly_white", bargap=0.3, bargroupgap=0.06,
                    margin=dict(l=8, r=8, t=28, b=6),
                    legend=dict(orientation="h", y=1.12, x=0),
                    yaxis=dict(title=f"Rp {satuan}", title_font=dict(size=11), gridcolor="#EDF1F5",
                               zeroline=False, range=[0, max(maks_nilai / bagi * 1.18, 1)], tickformat=",.0f"),
                    xaxis=dict(tickfont=dict(size=11), tickangle=0),
                    font=dict(family="Inter, Arial", size=12, color="#334155"),
                    )

                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

                # Donut capaian untuk cakupan yang dipilih di kotak ringkasan biru
                if pd.notna(total_target) and pd.notna(total_realisasi) and total_target > 0:
                    _real_d = min(max(float(total_realisasi), 0.0), float(total_target))
                    _fd = go.Figure(go.Pie(
                        values=[_real_d, float(total_target) - _real_d], labels=["Realisasi", "Sisa pagu"],
                        hole=.72, sort=False, direction="clockwise", textinfo="none",
                        marker=dict(colors=["#0B3A5C", "#E0A92E"], line=dict(color="#FFFFFF", width=2)),
                        hovertemplate="%{label}: %{percent}<extra></extra>"
                    ))
                    _fd.update_layout(
                        height=250, margin=dict(l=0, r=0, t=6, b=6), showlegend=True,
                        legend=dict(orientation="h", y=-.02, x=.5, xanchor="center", font=dict(size=12)),
                        font=dict(family="Inter, Arial", color="#334155"),
                        annotations=[dict(text=f"<b>{persen_id(capaian)}</b><br><span style='font-size:11px;color:#52677B'>capaian</span>",
                                          x=.5, y=.54, showarrow=False, font=dict(size=22, color="#082F50"))],
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
                    )
                    _fd.update_traces(domain=dict(x=[.2, .8], y=[.1, 1]))
                    st.markdown('<div class="panel-subtitle" style="margin-top:4px;">Capaian realisasi · ' + SCOPE_LABEL[cakupan] + '</div>',
                                unsafe_allow_html=True)
                    st.plotly_chart(_fd, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Belum ada data pagu dan realisasi.")
        else:
            st.markdown(
                '<div class="empty-state"><b>Data grafik belum tersedia</b><br>'
                + ("Pastikan sheet BELANJA NEGARA memiliki kolom Kategori, Pagu (Rp), dan Realisasi (Rp)."
                   if sedang_admin() else "Data sedang diperbarui. Silakan kembali beberapa saat lagi.")
                + '</div>', unsafe_allow_html=True)



hasil_pilihan = None
tabel_interaktif = None

with tabel_col:
    with st.container(key="panel_tabel"):

        if not df_belanja.empty and kolom_kategori and kolom_target and kolom_realisasi:

            # Kolom tambahan yang mungkin tersedia di Google Sheets
            kolom_satker = cari_kolom(
                df_belanja,
                ["Satker", "Nama Satker", "Nama Kantor", "Satuan Kerja"]
            )

            kolom_jenis = cari_kolom(
                df_belanja,
                ["Jenis Belanja", "Jenis", "Kategori Belanja"]
            )

            kolom_wilayah = cari_kolom(
                df_belanja,
                ["Wilayah", "Kabupaten", "Kota", "Daerah"]
            )

            kolom_persen_sumber = cari_kolom(
                df_belanja,
                ["Persentase Realisasi", "% Realisasi", "Capaian (%)"]
            )

            # Simpan indeks asli untuk menghubungkan tabel dan detail
            data_tabel = df_belanja.copy().reset_index()
            data_tabel = data_tabel.rename(columns={"index": "_id_asli"})

            kolom_tampilan = []

            if kolom_satker:
                kolom_tampilan.append(kolom_satker)

            if kolom_jenis and kolom_jenis not in kolom_tampilan:
                kolom_tampilan.append(kolom_jenis)

            if kolom_kategori and kolom_kategori not in kolom_tampilan:
                kolom_tampilan.append(kolom_kategori)

            if kolom_wilayah and kolom_wilayah not in kolom_tampilan:
                kolom_tampilan.append(kolom_wilayah)

            tabel = data_tabel[
                ["_id_asli"] + kolom_tampilan + [
                    "_target", "_realisasi"
                ]
            ].copy()

            tabel["Sisa Anggaran"] = (
                tabel["_target"] - tabel["_realisasi"]
            )

            tabel["Capaian (%)"] = (
                tabel["_realisasi"]
                / tabel["_target"].replace(0, np.nan)
            ) * 100

            tabel = tabel.rename(columns={
                "_target": "Pagu (Rp)",
                "_realisasi": "Realisasi (Rp)"
            })

            # Urutkan capaian tertinggi
            tabel = tabel.sort_values(
                "Capaian (%)",
                ascending=False,
                na_position="last"
            ).reset_index(drop=True)
            tabel = urutkan_belanja(tabel, kolom_kategori)

            # Judul + unduh di baris pertama, pencarian di bawahnya
            judul_kiri, judul_kanan = st.columns([2.2, 1.2], gap="small")
            with judul_kiri:
                tempat_judul = st.empty()
            with judul_kanan:
                menu_unduh = st.popover("Unduh data", use_container_width=True)

            pencarian = st.text_input(
                "Cari data",
                placeholder="Cari kategori, jenis belanja, atau wilayah",
                label_visibility="collapsed"
            )

            tabel_filter = tabel.copy()

            if pencarian.strip():
                kolom_cari = [
                    kolom for kolom in kolom_tampilan
                    if kolom in tabel_filter.columns
                ]

                if kolom_cari:
                    mask = tabel_filter[kolom_cari].astype(str).apply(
                        lambda baris: baris.str.contains(
                            re.escape(pencarian.strip()),
                            case=False,
                            na=False
                        )
                    ).any(axis=1)

                    tabel_filter = tabel_filter[mask].copy()

            # Kolom yang ditampilkan
            kolom_display = (
                kolom_tampilan
                + [
                    "Pagu (Rp)",
                    "Realisasi (Rp)",
                    "Sisa Anggaran",
                    "Capaian (%)"
                ]
            )

            tabel_display = tabel_filter[kolom_display].copy()

            # Unduhan
            tempat_judul.markdown(
                '<div class="panel-title">Daftar Rincian Belanja Negara</div>'
                f'<div class="panel-subtitle">{len(tabel_display)} baris · '
                'klik satu baris untuk melihat detail</div>',
                unsafe_allow_html=True
            )
            unduh1 = unduh2 = unduh3 = menu_unduh

            with unduh1:
                try:
                    excel_data = buat_excel(netral_rumus(tabel_display), _sub_topbar, _waktu_unduh())

                    st.download_button(
                        "Excel (.xlsx)",
                        data=excel_data,
                        file_name="Rincian_APBN_KPPN_Lhokseumawe.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                except Exception as e:
                    st.warning(f"Excel tidak dapat dibuat: {e}" if sedang_admin() else "Unduhan Excel belum tersedia saat ini.")

            with unduh2:
                _csv_df = netral_rumus(tabel_display).copy()
                for _kc in _csv_df.columns:
                    _jk = _jenis_kolom(_kc)
                    if _jk == "rp":
                        _csv_df[_kc] = pd.to_numeric(_csv_df[_kc], errors="coerce").replace([np.inf, -np.inf], np.nan).round(0).astype("Int64")
                    elif _jk == "persen":
                        _csv_df[_kc] = pd.to_numeric(_csv_df[_kc], errors="coerce").replace([np.inf, -np.inf], np.nan).round(2)
                csv_data = _csv_df.to_csv(
                    index=False,
                    sep=";",
                    decimal=",",
                    float_format="%.2f",
                    encoding="utf-8-sig"
                )

                st.download_button(
                    "CSV (data mentah)",
                    data=csv_data,
                    file_name="Rincian_APBN_KPPN_Lhokseumawe.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            with unduh3:
                st.caption("Tampilan rapi: pilih Excel atau PDF. CSV berisi data mentah (tanpa warna dan lebar kolom) untuk diolah lagi.")
                try:
                    pdf_data = buat_pdf(tabel_display, _sub_topbar, _waktu_unduh())

                    st.download_button(
                        "PDF",
                        data=pdf_data,
                        file_name="Rincian_APBN_KPPN_Lhokseumawe.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                except ImportError:
                    st.warning(
                        "PDF memerlukan ReportLab. Jalankan: pip install reportlab"
                        if sedang_admin() else "Unduhan PDF belum tersedia saat ini."
                    )
                except Exception as e:
                    st.warning(f"PDF tidak dapat dibuat: {e}" if sedang_admin() else "Unduhan PDF belum tersedia saat ini.")

            # Tampilkan tabel interaktif

            tabel_interaktif = tabel_filter[
                ["_id_asli"] + kolom_display
            ].copy()

            tampil = tabel_interaktif.drop(columns=["_id_asli"]).copy()
            for kol_rp in ["Pagu (Rp)", "Realisasi (Rp)", "Sisa Anggaran"]:
                if kol_rp in tampil.columns:
                    tampil[kol_rp] = tampil[kol_rp].map(rupiah_penuh)
            tampil = tampil.rename(columns={
                "Pagu (Rp)": "Pagu (Rp)",
                "Realisasi (Rp)": "Realisasi (Rp)",
                "Sisa Anggaran": "Sisa (Rp)",
            })

            hasil_pilihan = st.dataframe(
                tampil,
                use_container_width=True,
                hide_index=True,
                height=int(min(250, 41 + 35 * max(len(tampil), 3))),
                on_select="rerun",
                selection_mode="single-row",
                column_config={
                    "Pagu (Rp)": st.column_config.TextColumn(width=150),
                    "Realisasi (Rp)": st.column_config.TextColumn(width=150),
                    "Sisa (Rp)": st.column_config.TextColumn(width=150),
                    "Capaian (%)": st.column_config.ProgressColumn("Capaian", format="%.1f%%", min_value=0, max_value=100, width=128),
                }
            )
            st.caption("Nilai pada tabel ditulis penuh dalam rupiah.")

            # Total keseluruhan
            # Baris "Belanja Negara" sudah memuat K/L + TKD; bila ada, hanya baris itu yang dijumlahkan (tanpa hitung ganda)
            _bn_tabel = (
                tabel_filter[tabel_filter[kolom_kategori].astype(str).str.strip().str.lower() == "belanja negara"]
                if kolom_kategori in tabel_filter.columns else tabel_filter.iloc[0:0]
            )
            _dasar_total = _bn_tabel if not _bn_tabel.empty else tabel_filter
            total_pagu_tabel = _dasar_total["Pagu (Rp)"].sum(min_count=1)
            total_realisasi_tabel = _dasar_total["Realisasi (Rp)"].sum(min_count=1)
            total_sisa_tabel = _dasar_total["Sisa Anggaran"].sum(min_count=1)

            total_capaian_tabel = hitung_persentase(
                total_realisasi_tabel,
                total_pagu_tabel
            )

            st.markdown(
                '<div class="total-strip">'
                f'<div><span>Jumlah data</span><b>{len(tabel_filter)}</b></div>'
                f'<div><span>Total pagu</span><b>{rupiah_penuh(total_pagu_tabel)}</b></div>'
                f'<div><span>Total realisasi</span><b>{rupiah_penuh(total_realisasi_tabel)}</b></div>'
                f'<div><span>Sisa dana</span><b>{rupiah_penuh(total_sisa_tabel)}</b></div>'
                f'<div><span>Capaian</span><b>{persen_id(total_capaian_tabel)}</b></div>'
                '</div>',
                unsafe_allow_html=True
            )

        else:
            st.markdown(
                '<div class="empty-state"><b>Data rincian belum tersedia</b><br>'
                + ("Pastikan sheet BELANJA NEGARA memiliki kolom Kategori, Pagu (Rp), dan Realisasi (Rp)."
                   if sedang_admin() else "Data sedang diperbarui. Silakan kembali beberapa saat lagi.")
                + '</div>', unsafe_allow_html=True)


# Detail baris terpilih (lebar penuh di bawah grafik & tabel)
if hasil_pilihan is not None:

    baris_terpilih = hasil_pilihan.selection.rows

    if baris_terpilih:
        st.markdown('<div class="section-title">Detail Data Terpilih</div>', unsafe_allow_html=True)
        nomor_baris = baris_terpilih[0]

        if nomor_baris < len(tabel_interaktif):
            id_asli = tabel_interaktif.iloc[nomor_baris]["_id_asli"]

            detail = df_belanja.loc[id_asli]

            with st.container(key="panel_detail"):
                st.markdown(
                    '<div class="panel-title">Informasi Lengkap Data</div>'
                    '<div class="panel-subtitle">Rincian berdasarkan baris yang dipilih pada tabel.</div>',
                    unsafe_allow_html=True
                )
                detail_dict = detail.to_dict()

                def _teks_detail(k, v):
                    if pd.isna(v):
                        return "-"
                    nama = str(k).lower()
                    # kolom rupiah (Pagu, Realisasi, Anggaran, Sisa, Blokir) diberi titik pemisah ribuan
                    if (any(x in nama for x in ("(rp", "pagu", "realisasi", "anggaran", "sisa", "blokir"))
                            and not any(x in nama for x in ("%", "persen", "yoy", "capaian"))):
                        n = angka(v)
                        if pd.notna(n):
                            return "Rp " + f"{n:,.0f}".replace(",", ".")
                    return str(v)

                detail_bersih = {
                    str(k): _teks_detail(k, v)
                    for k, v in detail_dict.items()
                    if not str(k).startswith("_")
                }

                # Keterangan singkatan
                kamus_singkatan = {
                    "APBN": "Anggaran Pendapatan dan Belanja Negara",
                    "K/L": "Kementerian/Lembaga",
                    "TKD": "Transfer ke Daerah",
                    "DAU": "Dana Alokasi Umum",
                    "DAK": "Dana Alokasi Khusus",
                    "DBH": "Dana Bagi Hasil",
                    "DID": "Dana Insentif Daerah",
                    "DS": "Dana Desa",
                    "UMi": "Pembiayaan Ultra Mikro",
                    "KUR": "Kredit Usaha Rakyat",
                    "Satker": "Satuan Kerja",
                    "Pagu": "Batas tertinggi anggaran yang dapat digunakan",
                    "Realisasi": "Jumlah anggaran yang telah digunakan atau disalurkan",
                    "KOPDES": "Koperasi Desa",
                    "MBG": "Makan Bergizi Gratis"
                }

                sel = "".join(
                    f'<div class="dt-item"><span>{_esc_html(k)}</span><b>{_esc_html(v)}</b></div>'
                    for k, v in detail_bersih.items()
                )
                st.markdown(f'<div class="dt-grid">{sel}</div>', unsafe_allow_html=True)

                istilah = [
                    f"**{sing}**: {kep}"
                    for sing, kep in kamus_singkatan.items()
                    if any(sing.lower() in str(k).lower() for k in detail_bersih)
                ]
                if istilah:
                    st.caption(" · ".join(istilah).replace("**", ""))

                with st.expander("Salin detail data"):
                    teks_salin = "\n".join(f"{k}: {v}" for k, v in detail_bersih.items())
                    st.code(teks_salin, language="text")



# =========================================================
# 12B. STATUS SUMBER DATA (diagnosa; hapus bila tidak diperlukan)
# =========================================================
masalah_sumber = [x for x in LOG_SUMBER if x["Status"] != "OK"]

if masalah_sumber and sedang_admin():
    with st.expander(f"{len(masalah_sumber)} sumber data tidak terbaca — klik untuk melihat", expanded=False):
        st.dataframe(
            pd.DataFrame(masalah_sumber),
            use_container_width=True,
            hide_index=True
        )
        st.caption(
            "Periksa nama sheet di Google Sheets dan pastikan file dapat diakses publik."
        )


# =========================================================
# 13. INFORMASI FILTER
# =========================================================


KONTAK_KPPN = ""   # isi bila ingin ditampilkan di footer, mis. "Jl. ... · (0645) ... · kppn.lhokseumawe@..."


# =========================================================
# 14. FOOTER
# =========================================================
_footer_info = f"Sumber data: {_esc_html(_teks_sumber)}" + (f" · Diperbarui {_tgl} {_jam} WIB" if _data_ok else "")
st.markdown(f"""
<div class="footer">
    © {TAHUN_ANGGARAN} KPPN Lhokseumawe · Dashboard Kinerja APBN<br>
    <span style="opacity:.85;">{_footer_info}</span>
    {('<br><span style="opacity:.85;">' + _esc_html(KONTAK_KPPN) + '</span>') if KONTAK_KPPN else ''}
</div>
""", unsafe_allow_html=True)
