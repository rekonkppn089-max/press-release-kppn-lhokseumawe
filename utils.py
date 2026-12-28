import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import re
from urllib.parse import quote
from datetime import datetime, timedelta, timezone
import base64
import time
from html import escape as _esc_html
from pathlib import Path

# --- FUNGSI-FUNGSI HELPER ---

def parse_value(value):
    """
    PERBAIKAN: Menggunakan versi yang lebih andal untuk membaca berbagai format angka.
    """
    if isinstance(value, (int, float)):
        return float(value)
    try:
        s = str(value).strip()
        if not s: return 0.0
        if '%' in s:
            s = s.replace(',', '.'); s = re.sub(r'[^\d.-]', '', s)
            return float(s) if s else 0.0
        # Menghapus titik ribuan, lalu mengganti koma desimal
        s = s.replace('.', '').replace(',', '.')
        return float(s) if s else 0.0
    except (ValueError, TypeError):
        return 0.0

def format_otomatis(n, prefix="Rp"):
    """
    PERBAIKAN: Definisi fungsi diperbarui untuk menerima argumen 'prefix'.
    """
    if not isinstance(n, (int, float)):
        return f"{prefix} 0".strip()
    abs_n = abs(n)
    if abs_n >= 1_000_000_000_000:
        val, satuan = n / 1_000_000_000_000, "T"
    elif abs_n >= 1_000_000_000:
        val, satuan = n / 1_000_000_000, "M"
    elif abs_n >= 1_000_000:
        val, satuan = n / 1_000_000, "Jt"
    else:
        # Menambahkan spasi hanya jika prefix ada
        return f"{prefix} {n:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".").strip()

    # Menambahkan spasi hanya jika prefix ada
    formatted_val = f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{prefix} {formatted_val} {satuan}".strip()


# --- FUNGSI MEMUAT DATA ---
# Prioritas: file hasil unggahan admin (data/unggahan/NAMA_SHEET.csv), lalu Google Sheets.
DIR_UNGGAHAN = Path(__file__).resolve().parent / "data" / "unggahan"

# Daftar data yang bisa diperbarui admin: (nama sheet, nama yang mudah dibaca)
DAFTAR_DATA = [
    ("KINERJA PENDAPATAN APBN", "Kinerja Pendapatan APBN"),
    ("PENDAPATAN DETAIL", "Pendapatan APBN (rincian per bulan dan wilayah)"),
    ("REALISASI BELANJA KL", "Realisasi Belanja K/L"),
    ("REALISASI BELANJA NEGARA", "Realisasi Belanja Negara"),
    ("CAPAIAN PENYALURAN TKD", "Capaian Penyaluran TKD (per jenis dana)"),
    ("CAPAIAN PENYALURAN TKD WILAYAH", "Capaian Penyaluran TKD (per wilayah)"),
    ("PENYALURAN PEMBIAYAAN UMi & KUR", "Penyaluran UMi dan KUR"),
    ("KOPDES", "Monitoring KOPDES"),
    ("MBG", "Monitoring MBG"),
    ("CAPAIAN DIGITALISASI PEMBAYARAN", "Digitalisasi Pembayaran"),
    ("ANTI KORUPSI", "Anti Korupsi dan Integritas"),
    ("ARSIP PRESS RELEASE", "Arsip Press Release"),
]


def berkas_unggahan(sheet_name):
    """Lokasi file unggahan untuk satu sheet, mis. data/unggahan/REALISASI_BELANJA_NEGARA.csv"""
    return DIR_UNGGAHAN / (re.sub(r"[^A-Za-z0-9]+", "_", str(sheet_name)).strip("_") + ".csv")


SHEET_ID = "1MHvPog5TFyIx8lnUVV3mYJP0BZKCTHjkGe1zJ7Js8Ek"
_GAGAL_SHEETS = {}   # sheet -> (waktu gagal, pesan); hanya di memori proses


@st.cache_data(ttl=1200, show_spinner=False)
def _unduh_sheets(sheet_name):
    """Unduh sheet dari Google Sheets. Hanya hasil BERHASIL yang disimpan di cache (kegagalan melempar
    RuntimeError sehingga tidak ikut tersimpan dan langsung dicoba lagi pada permintaan berikutnya)."""
    import io
    import requests
    url = f'https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={quote(sheet_name)}'
    try:
        r = requests.get(url, timeout=8)
    except requests.RequestException as e:
        raise RuntimeError("Tidak bisa menghubungi Google Sheets: " + str(e)[:110])
    if r.status_code != 200:
        raise RuntimeError(f"Google Sheets menolak permintaan (kode {r.status_code}). "
                           "Pastikan file dibagikan 'Siapa saja yang memiliki link' dan nama sheet benar.")
    teks = r.content.decode("utf-8", errors="replace")
    if teks.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
        raise RuntimeError("Google Sheets mengembalikan halaman login. Bagikan file sebagai 'Siapa saja yang memiliki link'.")
    try:
        df = pd.read_csv(io.StringIO(teks), header=0)
    except Exception as e:
        raise RuntimeError("Isi sheet tidak bisa dibaca: " + str(e)[:110])
    df.columns = df.columns.str.strip()
    df = df.dropna(how='all')
    if df.empty:
        raise RuntimeError("Sheet terbaca tetapi kosong")
    return df, datetime.now(timezone(timedelta(hours=7)))


def _ambil_sheets(sheet_name):
    """Ambil sheet dari Google Sheets. Mengembalikan (df, waktu_berhasil, galat).
    waktu_berhasil hanya terisi bila pengambilan benar-benar berhasil dan datanya tidak kosong."""
    import time
    gagal = _GAGAL_SHEETS.get(sheet_name)
    if gagal and time.time() - gagal[0] < 30:          # jangan menekan jaringan tiap klik: coba lagi setelah 30 detik
        return pd.DataFrame(), None, gagal[1]
    try:
        df, waktu = _unduh_sheets(sheet_name)
        _GAGAL_SHEETS.pop(sheet_name, None)
        return df, waktu, None
    except RuntimeError as e:
        _GAGAL_SHEETS[sheet_name] = (time.time(), str(e)[:200])
        return pd.DataFrame(), None, str(e)[:200]


def _tampil_galat(awal, e=None):
    """Rincian teknis (nama sheet, teks galat) hanya untuk admin; pengunjung melihat satu pesan netral per muatan halaman."""
    if st.session_state.get("admin_ok"):
        st.error(f"{awal}: {e}" if e is not None else awal)
    elif not st.session_state.get("_pesan_data_tampil"):
        st.session_state["_pesan_data_tampil"] = True
        st.warning("Sebagian data sedang diperbarui. Silakan coba lagi beberapa saat.")


def _get_data_sheets(sheet_name):
    df, _, galat = _ambil_sheets(sheet_name)
    if galat and df.empty and "kosong" not in galat:
        _tampil_galat(f"Gagal memuat sheet '{sheet_name}'", galat)
    return df


# =====================================================
# PENYIMPANAN UNGGAHAN ADMIN: Supabase (bila diatur) atau file lokal
# Urutan sumber data dashboard: Supabase -> file lokal data/unggahan -> Google Sheets
# Kunci diisi di .streamlit/secrets.toml (SUPABASE_URL dan SUPABASE_KEY).
# =====================================================
WIB = timezone(timedelta(hours=7))
TABEL_DATA = "dashboard_data"
TABEL_RIWAYAT = "dashboard_riwayat"


def _sb_konfig():
    try:
        url = str(st.secrets.get("SUPABASE_URL", "") or "").strip().rstrip("/")
        kunci = str(st.secrets.get("SUPABASE_KEY", "") or "").strip()
    except Exception:
        return None
    return (url, kunci) if url and kunci else None


# Saklar Supabase. False = Supabase TIDAK dipakai sama sekali (tidak ada koneksi ke Supabase),
# walaupun SUPABASE_URL dan SUPABASE_KEY ada di secrets. Data dibaca dari file unggahan lalu Google Sheets.
# True = Supabase dipakai (diaktifkan atas permintaan). Ubah ke False untuk mematikannya; data kembali dibaca dari file unggahan lalu Google Sheets.
PAKAI_SUPABASE = True


def supabase_aktif():
    """True hanya bila PAKAI_SUPABASE = True dan SUPABASE_URL/SUPABASE_KEY sudah diisi di secrets."""
    return PAKAI_SUPABASE and _sb_konfig() is not None


def _sb(metode, tabel, params=None, json=None, prefer=None):
    """Panggilan REST ke Supabase (PostgREST). Melempar RuntimeError bila gagal."""
    import requests
    kf = _sb_konfig()
    if kf is None:
        raise RuntimeError("SUPABASE_URL dan SUPABASE_KEY belum diisi di secrets.toml")
    url, kunci = kf
    kepala = {"apikey": kunci, "Content-Type": "application/json"}
    if kunci.startswith("eyJ"):          # kunci lama berbentuk JWT
        kepala["Authorization"] = "Bearer " + kunci
    if prefer:
        kepala["Prefer"] = prefer
    try:
        r = requests.request(metode, f"{url}/rest/v1/{tabel}", headers=kepala, params=params, json=json, timeout=20)
    except requests.RequestException as e:
        raise RuntimeError("Tidak bisa menghubungi Supabase: " + str(e)[:120])
    if r.status_code >= 300:
        pesan = r.text[:200]
        if r.status_code == 404 or "PGRST205" in pesan or "does not exist" in pesan:
            pesan = "Tabel belum dibuat. Jalankan skrip SQL di SQL Editor Supabase. (" + pesan + ")"
        elif r.status_code in (401, 403):
            pesan = "Kunci Supabase ditolak. Pakai service_role / secret key. (" + pesan + ")"
        raise RuntimeError(f"Supabase {r.status_code}: {pesan}")
    return r.json() if r.text.strip() else None


def _waktu_wib(teks):
    try:
        return pd.Timestamp(teks).tz_convert(WIB).to_pydatetime()
    except Exception:
        try:
            return pd.Timestamp(teks).tz_localize("UTC").tz_convert(WIB).to_pydatetime()
        except Exception:
            return None


def _df_dari_json(kolom, baris):
    """Bangun DataFrame lalu baca ulang lewat CSV, supaya tipe angka sama seperti membaca file CSV."""
    import io
    d = pd.DataFrame(baris, columns=[str(c) for c in kolom])
    d = pd.read_csv(io.StringIO(d.to_csv(index=False)), header=0)
    d.columns = d.columns.str.strip()
    return d.dropna(how="all")


def _json_dari_df(df):
    kolom = [str(c) for c in df.columns]
    baris = [[None if pd.isna(v) else str(v) for v in r] for r in df.itertuples(index=False, name=None)]
    return kolom, baris


@st.cache_data(ttl=120, show_spinner=False)
@st.cache_data(ttl=120, show_spinner=False)
def _sb_data(sheet_name):
    """Data satu sheet dari Supabase. Mengembalikan (df atau None, waktu_diubah, galat)."""
    try:
        hasil = _sb("GET", TABEL_DATA, params={"sheet": "eq." + sheet_name, "select": "kolom,baris,diubah"})
    except RuntimeError as e:
        return None, None, str(e)
    if not hasil:
        return None, None, None
    r = hasil[0]
    return _df_dari_json(r["kolom"], r["baris"]), _waktu_wib(r.get("diubah")), None


@st.cache_data(ttl=120, show_spinner=False)
def _sb_daftar():
    """Ringkasan semua sheet di Supabase: {sheet: {diubah, baris, ada_sebelumnya}}."""
    try:
        hasil = _sb("GET", TABEL_DATA, params={"select": "sheet,jumlah_baris,diubah,kolom_sebelumnya"}) or []
    except RuntimeError:
        return {}
    return {r["sheet"]: {"diubah": _waktu_wib(r.get("diubah")), "baris": r.get("jumlah_baris", 0),
                         "ada_sebelumnya": r.get("kolom_sebelumnya") is not None} for r in hasil}


def status_supabase():
    """(terhubung: bool, pesan: str) untuk ditampilkan di halaman admin. Tidak memakai cache."""
    if not supabase_aktif():
        return False, "Belum diatur"
    try:
        _sb("GET", TABEL_DATA, params={"select": "sheet", "limit": "1"})
        return True, "Terhubung"
    except RuntimeError as e:
        return False, str(e)


def get_data_senyap(sheet_name):
    """Seperti get_data, tetapi tanpa menampilkan pesan error (untuk halaman pemantauan)."""
    if supabase_aktif():
        df, _, _ = _sb_data(sheet_name)
        if df is not None:
            return _bersihkan_df(df.copy())
    f = berkas_unggahan(sheet_name)
    if f.is_file():
        try:
            return _bersihkan_df(_baca_unggahan(str(f), f.stat().st_mtime).copy())
        except Exception:
            pass
    return _bersihkan_df(_ambil_sheets(sheet_name)[0])


def info_fetch(sheet_name):
    """Waktu pengambilan data yang sebenarnya berhasil.
    Mengembalikan dict: sumber, waktu (datetime WIB atau None), galat (teks atau None).
    - Supabase / file unggahan: waktu = saat admin terakhir menyimpan
    - Google Sheets: waktu = saat pengambilan berhasil terakhir; None bila gagal/kosong"""
    if supabase_aktif():
        df, waktu, _ = _sb_data(sheet_name)
        if df is not None:
            return {"sumber": "database Supabase", "waktu": waktu, "galat": None}
    f = berkas_unggahan(sheet_name)
    if f.is_file():
        return {"sumber": "file unggahan",
                "waktu": datetime.fromtimestamp(f.stat().st_mtime, WIB), "galat": None}
    _, waktu, galat = _ambil_sheets(sheet_name)
    return {"sumber": "Google Sheets", "waktu": waktu, "galat": galat}


@st.cache_data(show_spinner=False)
def _baca_unggahan(path_str, waktu_ubah):
    df = pd.read_csv(path_str, header=0, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    return df.dropna(how='all')


BERKAS_RIWAYAT = DIR_UNGGAHAN / "_riwayat.csv"


def catat_riwayat(sheet_name, aksi, baris=0, keterangan=""):
    """Tambah satu baris ke riwayat unggah admin (Supabase bila aktif, selain itu data/unggahan/_riwayat.csv)."""
    if supabase_aktif():
        try:
            _sb("POST", TABEL_RIWAYAT, json={"data": sheet_name, "aksi": aksi, "baris": int(baris or 0),
                                             "keterangan": keterangan}, prefer="return=minimal")
        except Exception:
            pass
        return
    try:
        DIR_UNGGAHAN.mkdir(parents=True, exist_ok=True)
        baru = pd.DataFrame([{
            "Waktu": datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S"),
            "Data": sheet_name, "Aksi": aksi, "Baris": baris, "Keterangan": keterangan,
        }])
        ada = BERKAS_RIWAYAT.is_file()
        baru.to_csv(BERKAS_RIWAYAT, mode="a", header=not ada, index=False, encoding="utf-8-sig")
    except Exception:
        pass


def baca_riwayat():
    kosong = pd.DataFrame(columns=["Waktu", "Data", "Aksi", "Baris", "Keterangan"])
    if supabase_aktif():
        try:
            h = _sb("GET", TABEL_RIWAYAT, params={"select": "waktu,data,aksi,baris,keterangan",
                                                  "order": "waktu.desc", "limit": "30"}) or []
            if not h:
                return kosong
            d = pd.DataFrame(h)
            d["waktu"] = d["waktu"].map(lambda t: (_waktu_wib(t) or datetime.now(WIB)).strftime("%Y-%m-%d %H:%M:%S"))
            d.columns = ["Waktu", "Data", "Aksi", "Baris", "Keterangan"]
            return d
        except Exception:
            return kosong
    try:
        if BERKAS_RIWAYAT.is_file():
            return pd.read_csv(BERKAS_RIWAYAT, encoding="utf-8-sig").iloc[::-1].reset_index(drop=True)
    except Exception:
        pass
    return kosong


def sumber_data(sheet_name):
    """'database Supabase', 'file unggahan' atau 'Google Sheets'."""
    if supabase_aktif() and sheet_name in _sb_daftar():
        return "database Supabase"
    return "file unggahan" if berkas_unggahan(sheet_name).is_file() else "Google Sheets"


def waktu_unggahan(sheet_name):
    """Waktu admin terakhir menyimpan data sheet ini (datetime WIB), atau None bila belum pernah."""
    if supabase_aktif():
        r = _sb_daftar().get(sheet_name)
        if r:
            return r["diubah"]
    f = berkas_unggahan(sheet_name)
    return datetime.fromtimestamp(f.stat().st_mtime, WIB) if f.is_file() else None


def ada_versi_sebelumnya(sheet_name):
    if supabase_aktif() and sheet_name in _sb_daftar():
        return _sb_daftar()[sheet_name]["ada_sebelumnya"]
    f = berkas_unggahan(sheet_name)
    return f.with_name(f.stem + "__sebelumnya.csv").is_file()


def simpan_unggahan(sheet_name, df):
    """Simpan data hasil unggah admin. Versi lama disimpan sebagai cadangan. Mengembalikan nama tempat penyimpanan."""
    import shutil
    if supabase_aktif():
        lama = _sb("GET", TABEL_DATA, params={"sheet": "eq." + sheet_name, "select": "kolom,baris"})
        kolom, baris = _json_dari_df(df)
        isi = {"sheet": sheet_name, "kolom": kolom, "baris": baris, "jumlah_baris": len(baris),
               "diubah": datetime.now(timezone.utc).isoformat()}
        if lama:
            isi["kolom_sebelumnya"], isi["baris_sebelumnya"] = lama[0]["kolom"], lama[0]["baris"]
        _sb("POST", TABEL_DATA, params={"on_conflict": "sheet"}, json=isi,
            prefer="resolution=merge-duplicates,return=minimal")
        return "Supabase"
    f = berkas_unggahan(sheet_name)
    DIR_UNGGAHAN.mkdir(parents=True, exist_ok=True)
    if f.is_file():
        shutil.copy2(f, f.with_name(f.stem + "__sebelumnya.csv"))
    df.to_csv(f, index=False, encoding="utf-8-sig")
    return "file lokal"


def kembalikan_unggahan(sheet_name):
    """Kembalikan versi sebelum unggahan terakhir."""
    import shutil
    if supabase_aktif():
        r = _sb("GET", TABEL_DATA, params={"sheet": "eq." + sheet_name, "select": "kolom_sebelumnya,baris_sebelumnya"})
        if not r or r[0].get("baris_sebelumnya") is None:
            raise RuntimeError("Belum ada versi sebelumnya")
        r = r[0]
        _sb("PATCH", TABEL_DATA, params={"sheet": "eq." + sheet_name},
            json={"kolom": r["kolom_sebelumnya"], "baris": r["baris_sebelumnya"],
                  "jumlah_baris": len(r["baris_sebelumnya"]), "kolom_sebelumnya": None, "baris_sebelumnya": None,
                  "diubah": datetime.now(timezone.utc).isoformat()}, prefer="return=minimal")
        return
    f = berkas_unggahan(sheet_name)
    cad = f.with_name(f.stem + "__sebelumnya.csv")
    shutil.copy2(cad, f)
    cad.unlink()


def hapus_unggahan(sheet_name):
    """Hapus data unggahan sehingga dashboard kembali memakai Google Sheets."""
    if supabase_aktif():
        _sb("DELETE", TABEL_DATA, params={"sheet": "eq." + sheet_name}, prefer="return=minimal")
    f = berkas_unggahan(sheet_name)
    for x in (f, f.with_name(f.stem + "__sebelumnya.csv")):
        if x.is_file():
            x.unlink()


def berkas_lokal_ada():
    """Daftar sheet yang masih punya file unggahan lokal (untuk dipindahkan ke Supabase)."""
    return [s for s, _ in DAFTAR_DATA if berkas_unggahan(s).is_file()]


def pindahkan_lokal_ke_supabase(timpa=False):
    """Salin file unggahan lokal ke Supabase. Sheet yang sudah ada di Supabase dilewati (kecuali timpa=True),
    supaya data yang lebih baru tidak tertimpa file lama. Mengembalikan jumlah sheet yang dipindahkan."""
    n = 0
    ada = {r["sheet"] for r in (_sb("GET", TABEL_DATA, params={"select": "sheet"}) or [])}
    for s in berkas_lokal_ada():
        if s in ada and not timpa:
            continue
        d = pd.read_csv(berkas_unggahan(s), dtype=str, encoding="utf-8-sig")
        d.columns = [str(c).strip() for c in d.columns]
        d = d.dropna(how="all")
        if d.empty:
            continue
        kolom, baris = _json_dari_df(d)
        _sb("POST", TABEL_DATA, params={"on_conflict": "sheet"},
            json={"sheet": s, "kolom": kolom, "baris": baris, "jumlah_baris": len(baris),
                  "diubah": datetime.now(timezone.utc).isoformat()},
            prefer="resolution=merge-duplicates,return=minimal")
        n += 1
    return n


_TAG_HTML = re.compile(r"<(?!/?(?:br|b|i|u|em|strong)\s*/?>)[^>]*>?", re.I)


def _bersihkan_df(df):
    """Lapisan pengaman: buang tag HTML/skrip dari sel teks, apa pun sumber datanya (Sheets, unggahan, Supabase).
    Angka dan teks biasa tidak berubah; hanya sel yang berisi tag yang dibersihkan."""
    try:
        if df is None or getattr(df, "empty", True):
            return df
        df = df.copy()
        for kol in df.columns:
            if not pd.api.types.is_numeric_dtype(df[kol]) and not pd.api.types.is_datetime64_any_dtype(df[kol]):
                df[kol] = df[kol].map(
                    lambda v: _TAG_HTML.sub("", v) if isinstance(v, str) and "<" in v else v)
        return df
    except Exception:
        return df


def get_data(sheet_name):
    if supabase_aktif():
        df, _, _ = _sb_data(sheet_name)
        if df is not None:
            return _bersihkan_df(df.copy())
    f = berkas_unggahan(sheet_name)
    if f.is_file():
        try:
            return _bersihkan_df(_baca_unggahan(str(f), f.stat().st_mtime).copy())
        except Exception:
            pass
    return _bersihkan_df(_get_data_sheets(sheet_name))


def img_to_base64(img_path):
    """Mengubah file gambar menjadi string base64."""
    path = Path(img_path)
    if not path.is_file():
        # Jika file tidak ditemukan, kembalikan None agar tidak error
        if st.session_state.get("admin_ok"):
            st.error(f"File logo tidak ditemukan di: {img_path}")
        return None
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

@st.cache_data(show_spinner=False)
def _logo_rapi_b64(img_path):
    """Baca logo, buang ruang kosong/transparan di tepinya agar ukuran tampak seragam, lalu base64."""
    path = Path(img_path)
    if not path.is_file():
        return None
    try:
        from PIL import Image
        import io
        im = Image.open(path).convert("RGBA")
        alfa = im.getchannel("A")
        kotak = alfa.point(lambda v: 255 if v > 8 else 0).getbbox()
        if kotak is None or kotak == (0, 0, im.width, im.height):
            # tanpa transparansi: coba buang tepi putih polos
            rgb = Image.new("RGB", im.size, (255, 255, 255))
            rgb.paste(im, mask=alfa)
            selisih = Image.eval(rgb.convert("L"), lambda v: 255 if v < 245 else 0)
            kotak = selisih.getbbox()
        if kotak:
            im = im.crop(kotak)
        # Logo hanya tampil setinggi 24-46 px; ukuran asli (ribuan piksel) membuat halaman berat setiap dimuat.
        # Dikecilkan ke maks. 480x120 px (tetap tajam di layar retina) dan tidak pernah diperbesar.
        im.thumbnail((480, 120), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()


def tampilkan_header(tinggi_kemenkeu=32, tinggi_intress=26, tinggi_djpb=30,
                     margin_atas='4rem', margin_bawah='5rem'):
    """
    Header berbentuk bar putih ringkas (gaya kartu, seragam dengan Home):
    - Kemenkeu di kiri; INTRESS dan DJPb di kanan, dipisah garis tipis
    - Ukuran diatur lewat TINGGI; ruang kosong di tepi gambar dibuang otomatis
    - Semua logo sejajar di tengah secara vertikal
    """
    st.markdown(
        f"""
        <style>
            /* sembunyikan ikon Share/bintang/GitHub (muncul untuk pemilik app di Streamlit Cloud). Jangan sembunyikan stToolbar: tombol buka sidebar ada di dalamnya */
            [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"] {{
                display: none !important;
            }}
            /* sidebar tertutup: lepaskan lebar paksaan (aturan lebar tiap halaman) agar konten melebar penuh */
            [data-testid="stSidebar"][data-collapsed="true"], [data-testid="stSidebar"][aria-expanded="false"] {{
                min-width: 1px !important;
                max-width: 1px !important;
            }}
            div.block-container {{
                padding-top: {margin_atas};
                padding-bottom: {margin_bawah};
                padding-left: 2rem;
                padding-right: 2rem;
            }}
            .hdr-logo {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 20px;
                background: #FFFFFF;
                border: 1px solid #DDE5EC;
                border-radius: 10px;
                box-shadow: 0 1px 2px rgba(15,42,67,.05);
                padding: 10px 20px;
                margin: 0 0 12px;
                min-height: 54px;
            }}
            .hdr-logo .kiri, .hdr-logo .kanan {{
                display: flex;
                align-items: center;
                gap: 16px;
                min-width: 0;
            }}
            .hdr-logo img {{
                width: auto;
                max-width: 100%;
                object-fit: contain;
                display: block;
                margin: 0;
            }}
            .hdr-logo .kanan img + img {{
                padding-left: 16px;
                border-left: 1px solid #DDE5EC;
            }}
            @media (max-width: 700px) {{
                .hdr-logo {{ flex-wrap: wrap; gap: 10px; padding: 10px 14px; }}
            }}
        </style>
        """,
        unsafe_allow_html=True
    )

    def _tag(path, tinggi, alt):
        b64 = _logo_rapi_b64(path)
        if not b64:
            st.caption(f"Logo tidak ditemukan: {path}")
            return ""
        return f'<img src="data:image/png;base64,{b64}" alt="{alt}" style="height:{tinggi}px;">'

    kiri = _tag("logo/KEMENKEU.png", tinggi_kemenkeu, "Kementerian Keuangan")
    kanan = _tag("logo/INTRESS.png", tinggi_intress, "INTRESS") + _tag("logo/DJPb.png", tinggi_djpb, "DJPb")

    st.markdown(
        f'<div class="hdr-logo"><div class="kiri">{kiri}</div><div class="kanan">{kanan}</div></div>',
        unsafe_allow_html=True
    )


# =====================================================
# GRAFIK RESPONSIF: satu aturan untuk semua grafik Plotly di semua halaman
# (label sumbu tidak saling tindih di HP, 
#  geser jari tidak menahan gulir halaman). Hanya tampilan; data dan angka tidak berubah.
# =====================================================
_plotly_chart_asli = st.plotly_chart


def _plotly_chart_responsif(figur, *args, **kwargs):
    try:
        _ua = ""
        try:
            _ua = str(st.context.headers.get("User-Agent", "")).lower()
        except Exception:
            pass
        if any(k in _ua for k in ("mobile", "android", "iphone", "ipad")):
            # HP/tablet: kosongkan sudut paksa supaya Plotly memiringkan label yang panjang sendiri; laptop tetap seperti semula
            figur.for_each_xaxis(lambda _x: _x.update(tickangle=None))
        figur.update_xaxes(automargin=True)
        figur.update_yaxes(automargin=True)
        figur.update_layout(
            autosize=True,
            dragmode=False,
            hoverlabel=dict(font=dict(size=12)),
        )
    except Exception:
        pass
    return _plotly_chart_asli(figur, *args, **kwargs)


if getattr(st.plotly_chart, "__name__", "") != "_plotly_chart_responsif":
    st.plotly_chart = _plotly_chart_responsif


# =====================================================
# SAMBUTAN PERANGKAT BARU: kartu beranimasi, tampil SEKALI per perangkat/peramban
# (penanda disimpan di localStorage peramban; tidak ada data yang dikirim atau disimpan di server).
# =====================================================
_SAMBUTAN_JS = """
<script>
(function(){
  try{
    var P = window.parent, D = P.document, KUNCI = "sipanda_sambutan_v1";
    try{ if (P.localStorage.getItem(KUNCI)) return; }catch(e){ return; }
    if (D.getElementById("sp-sambut")) return;
    var LANGKAH = [
      ["Pilih halaman di menu samping", "Pendapatan, belanja K/L, TKD, UMi &amp; KUR, dan lainnya. Di HP, buka menu lewat ikon di kiri atas.",
       '<path d="M4 6h16M4 12h16M4 18h10"/>'],
      ["Atur Tahun, Periode, dan Bulan", "Gunakan filter di bagian atas agar angka sesuai periode yang ingin dilihat.",
       '<path d="M3 5h18l-7 8v6l-4-2v-4z"/>'],
      ["Unduh atau cetak laporan", "Rincian tabel dapat diunduh sebagai Excel atau PDF dan dicetak.",
       '<path d="M12 4v11"/><path d="M7 11l5 5 5-5"/><path d="M5 20h14"/>']
    ];
    var css = D.createElement("style"); css.id = "sp-sambut-css";
    css.textContent = [
      "#sp-sambut{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:16px;",
      "background:rgba(6,28,50,.62);backdrop-filter:blur(3px);animation:spFade .35s ease both;font-family:'Plus Jakarta Sans','Inter','Segoe UI',system-ui,sans-serif;}",
      "#sp-sambut.tutup{animation:spFadeOut .28s ease both;}",
      "#sp-sambut .sp-kartu{position:relative;width:min(440px,100%);background:#fff;border-radius:20px;overflow:hidden;",
      "box-shadow:0 24px 70px rgba(4,20,40,.45);animation:spNaik .6s cubic-bezier(.2,.9,.3,1.15) both;}",
      "#sp-sambut .sp-atas{background:linear-gradient(135deg,#0A1F44 0%,#0E3A6E 60%,#1687C9 100%);padding:24px 24px 20px;text-align:center;color:#fff;position:relative;overflow:hidden;}",
      "#sp-sambut .sp-atas::before,#sp-sambut .sp-atas::after{content:'';position:absolute;border-radius:50%;border:1.5px solid rgba(224,169,46,.45);width:150px;height:150px;left:50%;top:40px;margin-left:-75px;animation:spGelombang 3.2s ease-out infinite;}",
      "#sp-sambut .sp-atas::after{animation-delay:1.6s;}",
      "#sp-sambut .sp-ikon{position:relative;z-index:1;width:60px;height:60px;margin:0 auto 10px;border-radius:17px;background:#fff;color:#0B3A5C;display:flex;align-items:center;justify-content:center;",
      "box-shadow:0 0 0 3px rgba(224,169,46,.7),0 8px 22px rgba(0,0,0,.3);animation:spPop .7s .25s cubic-bezier(.2,.9,.3,1.4) both;}",
      "#sp-sambut .sp-judul{position:relative;z-index:1;font-size:20px;font-weight:800;letter-spacing:-.3px;margin:0;animation:spTeks .5s .45s ease both;}",
      "#sp-sambut .sp-sub{position:relative;z-index:1;font-size:13px;color:#BCD3E8;margin-top:4px;line-height:1.45;animation:spTeks .5s .55s ease both;}",
      "#sp-sambut .sp-isi{position:relative;height:186px;overflow:hidden;}",
      "#sp-sambut .sp-slaid{position:absolute;inset:0;padding:22px 26px 0;text-align:center;opacity:0;transform:translateX(40px);pointer-events:none;transition:opacity .35s ease,transform .45s cubic-bezier(.2,.9,.3,1);}",
      "#sp-sambut .sp-slaid.aktif{opacity:1;transform:none;pointer-events:auto;}",
      "#sp-sambut .sp-slaid.lewat{transform:translateX(-40px);}",
      "#sp-sambut .sp-lingkar{width:46px;height:46px;margin:0 auto 10px;border-radius:50%;background:#E8F1FA;color:#0B3A5C;display:flex;align-items:center;justify-content:center;}",
      "#sp-sambut .sp-slaid.aktif .sp-lingkar{animation:spPop .55s .1s cubic-bezier(.2,.9,.3,1.4) both;}",
      "#sp-sambut .sp-slaid small{display:block;color:#5B6F82;font-size:11.5px;font-weight:700;letter-spacing:.8px;text-transform:uppercase;margin-bottom:2px;}",
      "#sp-sambut .sp-slaid b{display:block;color:#0F2A43;font-size:16px;font-weight:800;}",
      "#sp-sambut .sp-slaid span{display:block;color:#3A4F64;font-size:13.5px;line-height:1.5;font-weight:500;margin-top:4px;}",
      "#sp-sambut .sp-titik{display:flex;justify-content:center;gap:7px;padding:2px 0 12px;}",
      "#sp-sambut .sp-titik i{width:8px;height:8px;border-radius:999px;background:#D3DEE9;transition:all .3s ease;}",
      "#sp-sambut .sp-titik i.on{width:24px;background:#E0A92E;}",
      "#sp-sambut .sp-bawah{display:flex;gap:10px;padding:0 22px 22px;}",
      "#sp-sambut button{border:0;border-radius:12px;padding:12px 16px;font:700 14.5px 'Plus Jakarta Sans','Inter',sans-serif;cursor:pointer;transition:transform .15s ease,box-shadow .15s ease,opacity .2s ease;}",
      "#sp-sambut .sp-lanjut{flex:1;color:#082F50;background:linear-gradient(180deg,#F1C45A,#E0A92E);box-shadow:0 4px 14px rgba(224,169,46,.45);}",
      "#sp-sambut .sp-lanjut:hover{transform:translateY(-1px);box-shadow:0 6px 18px rgba(224,169,46,.55);}",
      "#sp-sambut .sp-balik{flex:none;color:#0B3A5C;background:#EAF1F8;}",
      "#sp-sambut .sp-balik[hidden]{display:none;}",
      "#sp-sambut button:focus-visible{outline:2px solid #1687C9;outline-offset:2px;}",
      "#sp-sambut .sp-x{position:absolute;top:10px;right:10px;z-index:2;width:32px;height:32px;padding:0;background:rgba(255,255,255,.16);color:#fff;border-radius:50%;font-size:18px;line-height:1;}",
      "@keyframes spFade{from{opacity:0}to{opacity:1}}@keyframes spFadeOut{to{opacity:0}}",
      "@keyframes spNaik{from{opacity:0;transform:translateY(34px) scale(.94)}to{opacity:1;transform:none}}",
      "@keyframes spPop{from{opacity:0;transform:scale(.4) rotate(-12deg)}to{opacity:1;transform:none}}",
      "@keyframes spTeks{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}",
      "@keyframes spGelombang{0%{transform:scale(.55);opacity:.9}100%{transform:scale(1.9);opacity:0}}",
      "@media (prefers-reduced-motion:reduce){#sp-sambut,#sp-sambut *{animation-duration:.01ms !important;animation-delay:0s !important;animation-iteration-count:1 !important;transition-duration:.01ms !important;}}"
    ].join("");
    D.head.appendChild(css);
    var slaid = "", titik = "";
    LANGKAH.forEach(function(L, n){
      slaid += '<div class="sp-slaid' + (n===0?' aktif':'') + '"><div class="sp-lingkar"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + L[2] + '</svg></div>' +
               '<small>Langkah ' + (n+1) + ' dari ' + LANGKAH.length + '</small><b>' + L[0] + '</b><span>' + L[1] + '</span></div>';
      titik += '<i' + (n===0?' class="on"':'') + '></i>';
    });
    var el = D.createElement("div"); el.id = "sp-sambut"; el.setAttribute("role","dialog"); el.setAttribute("aria-modal","true"); el.setAttribute("aria-labelledby","sp-judul");
    el.innerHTML =
      '<div class="sp-kartu"><button class="sp-x" aria-label="Tutup" type="button">&times;</button>' +
      '<div class="sp-atas"><div class="sp-ikon"><svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/></svg></div>' +
      '<h2 class="sp-judul" id="sp-judul">Selamat datang di SIPANDA</h2>' +
      '<div class="sp-sub">Sistem Informasi Pemantauan Anggaran dan Data<br>KPPN Lhokseumawe</div></div>' +
      '<div class="sp-isi">' + slaid + '</div><div class="sp-titik">' + titik + '</div>' +
      '<div class="sp-bawah"><button type="button" class="sp-balik" hidden>Kembali</button><button type="button" class="sp-lanjut">Lanjut</button></div></div>';
    D.body.appendChild(el);
    var no = 0, S = el.querySelectorAll(".sp-slaid"), T = el.querySelectorAll(".sp-titik i"),
        btnL = el.querySelector(".sp-lanjut"), btnB = el.querySelector(".sp-balik");
    function tampil(baru){
      S.forEach(function(x, k){ x.classList.toggle("aktif", k===baru); x.classList.toggle("lewat", k<baru); });
      T.forEach(function(x, k){ x.classList.toggle("on", k===baru); });
      btnB.hidden = baru===0;
      btnL.textContent = baru===S.length-1 ? "Mulai Jelajah" : "Lanjut";
      no = baru;
    }
    function tutup(){
      try{ P.localStorage.setItem(KUNCI, "1"); }catch(e){}
      el.classList.add("tutup");
      setTimeout(function(){ try{ el.remove(); css.remove(); }catch(e){} }, 300);
      D.removeEventListener("keydown", tombol);
    }
    function tombol(e){
      if(e.key==="Escape") tutup();
      else if(e.key==="ArrowRight" && no<S.length-1) tampil(no+1);
      else if(e.key==="ArrowLeft" && no>0) tampil(no-1);
    }
    btnL.addEventListener("click", function(){ if(no<S.length-1) tampil(no+1); else tutup(); });
    btnB.addEventListener("click", function(){ if(no>0) tampil(no-1); });
    el.querySelector(".sp-x").addEventListener("click", tutup);
    el.addEventListener("click", function(e){ if(e.target===el) tutup(); });
    D.addEventListener("keydown", tombol);
    btnL.focus();
  }catch(e){}
})();
</script>
"""


def tampilkan_sambutan():
    """Kartu sambutan beranimasi; hanya muncul pada perangkat/peramban yang belum pernah menutupnya."""
    try:
        import streamlit.components.v1 as _komp
        _komp.html(_SAMBUTAN_JS, height=0)
    except Exception:
        pass


# =====================================================
# CATATAN KAKI OTOMATIS: tanggal "30 November 2026" yang tertulis manual di halaman
# diganti tanggal akhir bulan data terbaru pada sheet halaman itu. Bila data tidak terbaca,
# tulisan semula dibiarkan. Hanya mengubah teks catatan kaki; angka tidak disentuh.
# =====================================================
_SHEET_HALAMAN = {
    "Kinerja Pendapatan APBN": "KINERJA PENDAPATAN APBN",
    "Realisasi Belanja K/L": "REALISASI BELANJA KL",
    "Capaian Penyaluran TKD": "CAPAIAN PENYALURAN TKD",
    "Realisasi Belanja Negara": "REALISASI BELANJA NEGARA",
}
_BULAN_PANJANG = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
                  "Agustus", "September", "Oktober", "November", "Desember"]
_LITERAL_TANGGAL = "30 November 2026"


def tanggal_akhir_data(nama_sheet):
    """'30 November 2026' dari bulan dan tahun terbaru di sheet; None bila tidak dapat ditentukan."""
    try:
        import calendar
        df = get_data(nama_sheet)
        if df is None or df.empty:
            return None
        kt = next((c for c in df.columns if str(c).strip().lower() in ("tahun", "year")), None)
        kb = next((c for c in df.columns if str(c).strip().lower() in ("bulan", "month")), None)
        if not kt or not kb:
            return None
        def nb(v):
            t = str(v).strip().lower()
            for i, n in enumerate(_BULAN_PANJANG, 1):
                if t == n.lower():
                    return i
            try:
                x = int(float(t))
                return x if 1 <= x <= 12 else None
            except (ValueError, TypeError):
                return None
        pasangan = []
        for t, b in zip(df[kt], df[kb]):
            try:
                th = int(float(str(t).strip()))
            except (ValueError, TypeError):
                continue
            bl = nb(b)
            if bl:
                pasangan.append((th, bl))
        if not pasangan:
            return None
        th, bl = max(pasangan)
        return "%d %s %d" % (calendar.monthrange(th, bl)[1], _BULAN_PANJANG[bl - 1], th)
    except Exception:
        return None


_markdown_asli = st.markdown


def _markdown_catatan_otomatis(body, *args, **kwargs):
    try:
        if isinstance(body, str) and 'class="foot-p"' in body and _LITERAL_TANGGAL in body:
            sheet = _SHEET_HALAMAN.get(st.session_state.get("_halaman_aktif_sipanda"))
            tgl = tanggal_akhir_data(sheet) if sheet else None
            if tgl:
                body = body.replace(_LITERAL_TANGGAL, tgl)
    except Exception:
        pass
    return _markdown_asli(body, *args, **kwargs)


if getattr(st.markdown, "__name__", "") != "_markdown_catatan_otomatis":
    st.markdown = _markdown_catatan_otomatis


# =====================================================
# SIDEBAR SERAGAM (dipakai Home dan semua halaman)
# Ubah tampilan/menu sidebar CUKUP di sini, semua halaman ikut berubah.
# =====================================================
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

# Ikon Material per menu (tampil di samping label; bila nama tidak dikenal Streamlit, ikon kosong dan menu tetap berfungsi)
IKON_NAV = {
    "Home": "home",
    "Kinerja Pendapatan APBN": "trending_up",
    "Realisasi Belanja K/L": "account_balance",
    "Capaian Penyaluran TKD": "payments",
    "Realisasi Belanja Negara": "receipt_long",
    "Penyaluran UMi & KUR": "handshake",
    "Monitoring KOPDES dan MBG": "monitoring",
    "Digitalisasi Pembayaran": "contactless",
    "Press Release": "campaign",
    "Anti Korupsi": "gpp_good",
}

TAJAM_CSS = """
<style>
/* ===== Tulisan lebih tajam di seluruh halaman (hanya huruf: tebal, kontras, penghalusan) ===== */
.stApp{--teks:#0A1F33;--teks2:#3A4F64;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;text-rendering:optimizeLegibility;}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] li,
[data-testid="stMain"] label,[data-testid="stMain"] label p{font-weight:500;}
[data-testid="stMain"] [data-testid="stCaptionContainer"],[data-testid="stMain"] [data-testid="stCaptionContainer"] p,
[data-testid="stMain"] .panel-subtitle,[data-testid="stMain"] .sum-sub,[data-testid="stMain"] .tb-sub,
[data-testid="stMain"] .footer{color:#3A4F64 !important;font-weight:500 !important;}
[data-testid="stMain"] .sum-top,[data-testid="stMain"] .total-strip span,[data-testid="stMain"] .dt-item span{color:#33485D !important;font-weight:700 !important;}
[data-testid="stMain"] [data-baseweb="select"] *,[data-testid="stMain"] input,[data-testid="stMain"] textarea{font-weight:500;}
[data-testid="stMain"] [data-testid="stTabs"] button p{font-weight:600 !important;}
[data-testid="stMain"] table th{font-weight:700 !important;}
[data-testid="stMain"] table td{font-weight:500;}
</style>
"""

PREMIUM_CSS = """
<style>
/* ===== Sentuhan premium: bayangan berlapis, garis emas, gerak halus (hanya tampilan; data tidak berubah) ===== */
.stApp{background:linear-gradient(180deg,#F5F8FC 0%,#EDF2F8 100%) !important;}
::selection{background:#F1C45A;color:#082F50;}
/* bilah gulir tipis */
[data-testid="stMain"]{scrollbar-width:thin;scrollbar-color:#B8C7D6 transparent;}
[data-testid="stMain"]::-webkit-scrollbar{width:9px;}
[data-testid="stMain"]::-webkit-scrollbar-thumb{background:#B8C7D6;border-radius:999px;border:2px solid transparent;background-clip:content-box;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{scrollbar-width:thin;scrollbar-color:rgba(255,255,255,.25) transparent;}
/* bar atas: garis emas tipis di bawahnya */
.stElementContainer:has(.hdr-logo)::before{border-bottom:0 !important;box-shadow:0 1px 0 rgba(224,169,46,.85),0 6px 18px rgba(8,47,80,.07) !important;}
/* kartu: bayangan berlapis, garis atas bergradasi, naik halus saat disorot */
.sum-card{position:relative;overflow:hidden;background:linear-gradient(180deg,#FFFFFF 0%,#FBFCFE 100%) !important;
  box-shadow:0 1px 2px rgba(8,47,80,.05),0 8px 22px rgba(8,47,80,.07) !important;transition:transform .25s cubic-bezier(.2,.8,.3,1),box-shadow .25s ease;}
.sum-card::before{content:"";position:absolute;left:0;right:0;top:0;height:3px;background:linear-gradient(90deg,var(--acc),rgba(224,169,46,.9));}
.sum-card:hover{transform:translateY(-3px);box-shadow:0 2px 4px rgba(8,47,80,.06),0 16px 34px rgba(8,47,80,.13) !important;}
.st-key-topbar,.st-key-panel_grafik,.st-key-panel_tabel,.st-key-panel_detail{
  box-shadow:0 1px 2px rgba(8,47,80,.05),0 8px 22px rgba(8,47,80,.06) !important;}
/* ringkasan pagu: kilau halus dan garis emas di tepi atas */
.st-key-hero{background-image:radial-gradient(120% 90% at 100% 0%,rgba(59,130,246,.28) 0%,transparent 55%),radial-gradient(80% 70% at 0% 100%,rgba(224,169,46,.10) 0%,transparent 60%),linear-gradient(135deg,#0A1F44 0%,#0E2A5A 55%,#0B2350 100%) !important;
  border-top:2px solid rgba(224,169,46,.85) !important;box-shadow:0 18px 44px rgba(8,25,60,.30) !important;}
.hs-box{backdrop-filter:blur(2px);transition:transform .25s ease,background .25s ease;}
.hs-box:hover{transform:translateY(-2px);background:rgba(255,255,255,.09);}
.hs-bar>div{background:linear-gradient(90deg,#2F6FE4,#5B9BFF) !important;}
/* judul bagian: penanda emas */
.section-title{display:flex;align-items:center;gap:10px;}
.section-title::before{content:"";flex:none;width:4px;height:20px;border-radius:3px;background:linear-gradient(180deg,#F1C45A,#C98A12);}
/* tombol */
.stApp button[kind="secondary"],.stApp div[data-testid="stPopover"] button,.stApp div[data-testid="stDownloadButton"] button{
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease,background .18s ease;}
.stApp button[kind="secondary"]:hover,.stApp div[data-testid="stDownloadButton"] button:hover{
  transform:translateY(-1px);box-shadow:0 6px 16px rgba(8,47,80,.12) !important;border-color:#E0A92E !important;}
.stApp button[kind="primary"]{background:linear-gradient(180deg,#1687C9,#0F6CA8) !important;border:0 !important;box-shadow:0 4px 14px rgba(22,135,201,.35) !important;}
/* tab: garis bawah emas */
[data-testid="stMain"] [data-testid="stTabs"] [aria-selected="true"]{color:#082F50 !important;}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-highlight"]{background:linear-gradient(90deg,#F1C45A,#E0A92E) !important;height:3px !important;border-radius:3px;}
/* catatan kaki seperti kartu */
.foot-p{background:#fff;border:1px solid var(--garis);border-left:4px solid #E0A92E;border-radius:12px;padding:14px 18px;
  box-shadow:0 1px 2px rgba(8,47,80,.04),0 6px 18px rgba(8,47,80,.05);color:#33485D;font-size:13px;line-height:1.7;}
/* menu samping: item aktif bercahaya, garis pembatas halus */
[data-testid="stSidebar"] .nav-aktif{box-shadow:0 4px 16px rgba(22,135,201,.42),inset 0 1px 0 rgba(255,255,255,.18) !important;}
[data-testid="stSidebar"] a{transition:background .2s ease,transform .2s ease;}
[data-testid="stSidebar"] a:hover{transform:translateX(2px);}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.10) !important;}
@media (prefers-reduced-motion:reduce){.sum-card,.hs-box,[data-testid="stSidebar"] a{transition:none !important;}.sum-card:hover,.hs-box:hover{transform:none !important;}}
@media (hover:none){.sum-card:hover,.hs-box:hover{transform:none !important;}}
</style>
"""

SIDEBAR_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
[data-testid="stSidebarNav"]{display:none !important;}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0A3558 0%,#082F50 100%);border-right:1px solid rgba(255,255,255,.06);}
[data-testid="stSidebar"],[data-testid="stSidebar"] *:not([data-testid="stIconMaterial"]){
  font-family:'Inter','Segoe UI',system-ui,-apple-system,Roboto,'Helvetica Neue',Arial,sans-serif !important;
  -webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;text-rendering:optimizeLegibility;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] span,[data-testid="stSidebar"] strong,
[data-testid="stSidebar"] a,[data-testid="stSidebar"] label,[data-testid="stSidebar"] li{color:#EAF2F9 !important;}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.14);margin:.9rem 0;}

/* Judul kelompok menu */
[data-testid="stSidebar"] p strong{font-size:12px !important;font-weight:700 !important;letter-spacing:1.2px !important;
  text-transform:uppercase;color:#B8CFE3 !important;opacity:1 !important;}

/* Butir menu: 14,5 px, tinggi sentuh nyaman, teks panjang boleh turun baris (tidak terpotong) */
[data-testid="stSidebar"] a{border-radius:8px !important;padding:10px 12px !important;margin:2px 0;min-height:42px;
  display:flex;align-items:center;transition:background .15s ease;}
[data-testid="stSidebar"] a p,[data-testid="stSidebar"] a span:not([data-testid="stIconMaterial"]){
  font-size:14.5px !important;font-weight:600 !important;letter-spacing:.15px;line-height:1.35;color:#F4F9FD !important;
  white-space:normal !important;overflow:visible !important;text-overflow:clip !important;}
[data-testid="stSidebar"] a:hover{background:rgba(255,255,255,.09) !important;}
[data-testid="stSidebar"] a:hover p,[data-testid="stSidebar"] a:hover span:not([data-testid="stIconMaterial"]){color:#FFFFFF !important;}
[data-testid="stSidebar"] a:focus-visible,[data-testid="stSidebar"] button:focus-visible{outline:2px solid #8CC8F2 !important;outline-offset:2px;}

/* Butir menu aktif */
[data-testid="stSidebar"] .stMarkdownBadge{font-weight:800 !important;font-size:11px !important;padding:1px 7px !important;border-radius:999px !important;color:#fff !important;}
[data-testid="stSidebar"] .stMarkdownBadge[style*="255, 241, 242"]{background:#DC2626 !important;}
[data-testid="stSidebar"] .stMarkdownBadge[style*="255, 246, 237"]{background:#D97706 !important;}
.nav-lcn{margin-left:auto;min-width:20px;height:20px;padding:0 6px;border-radius:999px;font-size:11px;font-weight:800;display:inline-flex;align-items:center;justify-content:center;color:#fff;}
.nav-lcn.k{background:#DC2626;}
.nav-lcn.w{background:#D97706;margin-left:4px;}
.nav-lcn.k+.nav-lcn.w{margin-left:4px;}
.nav-aktif{display:flex;align-items:center;gap:10px;background:rgba(255,255,255,.14);border-radius:8px;min-height:42px;
  padding:10px 12px;margin:2px 0 12px;color:#FFFFFF;font-size:14px;font-weight:600;letter-spacing:.1px;line-height:1.35;
  box-shadow:inset 3px 0 0 #5AB0E8;}

/* Kartu akun dan tombol di sidebar */
[data-testid="stSidebar"] .ak-nama{color:#FFFFFF !important;font-size:13.5px;font-weight:600;}
[data-testid="stSidebar"] span.ak-ok{color:#86E8B2 !important;}
[data-testid="stSidebar"] span.ak-no{color:#A9C4DA !important;}
[data-testid="stSidebar"] button{background:rgba(255,255,255,.09) !important;border:1px solid rgba(255,255,255,.22) !important;
  border-radius:8px !important;min-height:40px;}
[data-testid="stSidebar"] button p{color:#FFFFFF !important;font-size:14px !important;font-weight:600 !important;}
[data-testid="stSidebar"] button:hover{background:rgba(255,255,255,.17) !important;}
.stApp [data-testid="stSidebar"] button[kind="secondary"]{background:rgba(255,255,255,.09) !important;border:1px solid rgba(255,255,255,.22) !important;box-shadow:none !important;}
.stApp [data-testid="stSidebar"] button[kind="secondary"]:hover{background:rgba(255,255,255,.17) !important;border-color:rgba(255,255,255,.3) !important;}

[data-testid="stSidebarUserContent"]{padding-bottom:16px !important;}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]{gap:clamp(.25rem,.7vh,.5rem);}
[data-testid="stSidebarContent"]{overflow-x:hidden;}

/* Layar lebar: naikkan judul sidebar ke area header yang kosong */
@media (min-width:769px){
  [data-testid="stSidebarUserContent"]{margin-top:-48px !important;}
}
/* HP: sidebar menjadi panel geser (diatur Streamlit) */
@media (max-width:768px){
  [data-testid="stSidebarUserContent"]{margin-top:0 !important;padding-top:8px !important;}
  [data-testid="stSidebar"] a{min-height:46px;}
}
/* Ringkas di layar sempit (HP dan tablet kecil); desktop di atas 900 px tidak berubah */
@media (max-width:900px){
  .stApp [data-testid="stSidebar"] .sb-merek{padding:2px 2px 6px !important;gap:10px !important;}
  .stApp [data-testid="stSidebar"] .sb-merek > div:first-child:not(.sb-nama){width:38px !important;height:38px !important;border-radius:10px !important;}
  .stApp [data-testid="stSidebar"] .sb-merek img{width:28px !important;height:28px !important;}
  .stApp [data-testid="stSidebar"] .sb-nama{font-size:16px !important;}
  .stApp [data-testid="stSidebar"] .sb-sub{font-size:11px !important;}
  .stApp [data-testid="stSidebar"] hr{margin:.5rem 0 !important;}
  .stApp [data-testid="stSidebar"] p strong{font-size:11px !important;letter-spacing:1px !important;}
  .stApp [data-testid="stSidebar"] a{padding:6px 10px !important;min-height:38px !important;margin:1px 0 !important;}
  .stApp [data-testid="stSidebar"] a p,.stApp [data-testid="stSidebar"] a span:not([data-testid="stIconMaterial"]){font-size:13.5px !important;}
  .stApp .nav-aktif{min-height:38px !important;padding:6px 10px !important;font-size:13.5px !important;margin:1px 0 8px !important;}
  .stApp [data-testid="stSidebar"] button{min-height:36px !important;}
  .stApp [data-testid="stSidebar"] button p{font-size:13px !important;}
}
@media (min-width:769px) and (max-width:900px){
  .stApp section[data-testid="stSidebar"]:not([data-collapsed="true"]):not([aria-expanded="false"]){min-width:272px !important;max-width:272px !important;}
}
</style>
"""


SIDEBAR_PREMIUM_CSS = """
<style>
/* kartu akun admin menempel di dasar panel menu (HP, tablet, dan laptop) */
@media (min-width:1px){
  .stApp section[data-testid="stSidebar"] [data-testid="stSidebarContent"]{display:flex !important;flex-direction:column !important;}
  .stApp section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{flex:1 1 auto !important;display:flex !important;flex-direction:column !important;}
  .stApp section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div{flex:1 1 auto !important;display:flex !important;flex-direction:column !important;}
  .stApp section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"]{flex:1 1 auto !important;}
  .stApp section[data-testid="stSidebar"] [data-testid="stLayoutWrapper"]:has(> .st-key-kartu_admin){margin-top:auto !important;margin-bottom:12px;}
  .stApp section[data-testid="stSidebar"] .st-key-kartu_admin{margin-top:auto !important;}
}
/* Blok <style> yang tidak berisi tampilan tetap memakan jarak antarelemen; disembunyikan supaya judul halaman tidak turun jauh. Gayanya tetap berlaku. */
[data-testid="stMainBlockContainer"] .stElementContainer:has([data-testid="stMarkdownContainer"] > style:only-child){display:none !important;}
/* =====================================================================
   SIDEBAR PREMIUM (navy, biru, emas). Dimuat terakhir supaya menimpa gaya lama.
   ===================================================================== */
.stApp section[data-testid="stSidebar"]{
  background:
    radial-gradient(360px 240px at 0% 0%,rgba(29,155,224,.32),transparent 70%),
    radial-gradient(300px 220px at 100% 100%,rgba(224,169,46,.10),transparent 70%),
    linear-gradient(180deg,#0B4070 0%,#082F50 40%,#051E36 100%) !important;
  border-right:1px solid rgba(224,169,46,.18) !important;
  box-shadow:6px 0 28px -14px rgba(5,30,54,.55) !important;}

/* garis emas tipis di bawah merek */
.sb-garis-emas{height:1px;margin:6px 2px 14px;
  background:linear-gradient(90deg,rgba(224,169,46,0) 0%,rgba(224,169,46,.85) 35%,rgba(240,205,120,.9) 50%,rgba(224,169,46,.85) 65%,rgba(224,169,46,0) 100%);}
.stApp .sb-merek > div:first-child:not(.sb-nama){box-shadow:0 0 0 2px rgba(224,169,46,.55),0 6px 16px rgba(0,0,0,.35) !important;}

/* judul kelompok: aksen emas */
.stApp section[data-testid="stSidebar"] p strong{
  display:flex;align-items:center;gap:8px;color:#E9C46A !important;font-size:11.5px !important;letter-spacing:1.8px !important;font-weight:700 !important;}
.stApp section[data-testid="stSidebar"] p strong::before{content:"";width:14px;height:2px;border-radius:2px;background:#E0A92E;flex:none;}

/* butir menu */
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a{
  position:relative;gap:12px;padding:10px 14px !important;margin:3px 0 !important;min-height:44px;border-radius:12px !important;
  border:1px solid transparent;transition:background .2s ease,transform .2s ease,border-color .2s ease,box-shadow .2s ease !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a [data-testid="stIconMaterial"]{
  flex:none;width:30px;height:30px;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;
  background:rgba(255,255,255,.07);color:#9CC9EA !important;font-size:19px !important;transition:background .2s ease,color .2s ease;}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{
  background:linear-gradient(90deg,rgba(255,255,255,.12),rgba(255,255,255,.03)) !important;
  border-color:rgba(255,255,255,.10);transform:translateX(4px);box-shadow:0 6px 16px -10px rgba(0,0,0,.6);}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover [data-testid="stIconMaterial"]{
  background:rgba(224,169,46,.20);color:#F0CD78 !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover p{color:#FFFFFF !important;}

/* butir aktif: pil biru bergradien, bar emas di kiri, cahaya lembut */
.stApp section[data-testid="stSidebar"] .nav-aktif{
  position:relative;display:flex;align-items:center;gap:12px;min-height:44px;padding:10px 14px !important;margin:3px 0 12px !important;
  border-radius:12px !important;color:#FFFFFF !important;font-size:14px !important;font-weight:600 !important;
  background:linear-gradient(135deg,#2AA7EC 0%,#1687C9 55%,#1273B3 100%) !important;
  border:1px solid rgba(255,255,255,.22);
  box-shadow:0 10px 22px -10px rgba(22,135,201,.85),0 0 0 1px rgba(5,30,54,.25),inset 0 1px 0 rgba(255,255,255,.28) !important;}
.stApp section[data-testid="stSidebar"] .nav-aktif::before{
  content:"";position:absolute;left:-1px;top:9px;bottom:9px;width:4px;border-radius:0 4px 4px 0;
  background:linear-gradient(180deg,#F5D47A,#E0A92E);box-shadow:0 0 10px rgba(224,169,46,.7);}
.stApp section[data-testid="stSidebar"] .nav-ikon{
  flex:none;width:30px;height:30px;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;
  background:rgba(255,255,255,.20);color:#FFFFFF;font-family:'Material Symbols Rounded','Material Symbols Outlined' !important;
  font-size:19px;font-weight:400;line-height:1;letter-spacing:normal;text-transform:none;white-space:nowrap;
  font-feature-settings:'liga';-webkit-font-feature-settings:'liga';}
.stApp section[data-testid="stSidebar"] .nav-teks{color:#FFFFFF !important;line-height:1.35;}

/* kartu akun: kaca bening serasi dengan halaman masuk */
.stApp section[data-testid="stSidebar"] hr{border:0 !important;height:1px;background:linear-gradient(90deg,transparent,rgba(224,169,46,.55),transparent) !important;margin:.9rem 0 !important;}
.stApp section[data-testid="stSidebar"] .ak-nama{letter-spacing:.2px;}
.stApp section[data-testid="stSidebar"] .ak-nama{color:#FFFFFF !important;}
.stApp section[data-testid="stSidebar"] .ak-kartu{
  background:linear-gradient(135deg,rgba(255,255,255,.12),rgba(255,255,255,.04)) !important;
  border:1px solid rgba(255,255,255,.18) !important;border-radius:14px !important;
  box-shadow:0 10px 24px -14px rgba(0,0,0,.7),inset 0 1px 0 rgba(255,255,255,.16);
  -webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);}
.stApp section[data-testid="stSidebar"] .ak-kartu .ak-avatar{
  background:linear-gradient(135deg,#E0A92E,#B8821A) !important;color:#082F50 !important;font-weight:700 !important;}
.stApp section[data-testid="stSidebar"] button{border-radius:12px !important;}

.sb-dataper{display:flex;align-items:center;gap:9px;margin:6px 2px 18px;font-family:'JetBrains Mono',ui-monospace,Consolas,monospace;font-size:11.5px;letter-spacing:.1px;line-height:1.5;color:#A9C8E0;}
.sb-dataper::before{content:"";width:7px;height:7px;border-radius:50%;background:#34D399;flex:none;}
@media (max-width:900px){
  .stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a{min-height:44px !important;padding:8px 12px !important;}
  .stApp section[data-testid="stSidebar"] .nav-aktif{min-height:44px !important;padding:8px 12px !important;}
  .stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{transform:none;}
}
@media (prefers-reduced-motion:reduce){
  .stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a{transition:none !important;}
  .stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{transform:none;}
}
</style>

"""


def jumlah_peringatan():
    """(kritis, waspada) dari Pusat Keputusan untuk lencana menu. None bila belum bisa dihitung.
    Dihitung ulang paling cepat tiap 2 menit per sesi; kegagalan tidak boleh mengganggu menu."""
    try:
        sekarang = time.time()
        c = st.session_state.get("_lencana_pk")
        if c and sekarang - c[0] < 120:
            return c[1]
        from keputusan import hitung
        h = hitung(get_data_senyap("REALISASI BELANJA NEGARA"), get_data_senyap("KINERJA PENDAPATAN APBN"))
        hasil = (h["n"][0], h["n"][1]) if h.get("ok") else None
        st.session_state["_lencana_pk"] = (sekarang, hasil)
        return hasil
    except Exception:
        return None


def _lencana_md(label):
    """Label menu Pusat Keputusan + lencana jumlah peringatan (markdown badge Streamlit)."""
    n = jumlah_peringatan() if label == "Pusat Keputusan" else None
    if not n:
        return label
    sisip = f" :red-badge[{n[0] + n[1]}]" if n[0] else f" :orange-badge[{n[1]}]"
    return label + sisip


def _lencana_html(label):
    n = jumlah_peringatan() if label == "Pusat Keputusan" else None
    if not n:
        return ""
    h = '<span class="nav-lcn %s" title="%d kritis, %d waspada">%d</span>' % ("k" if n[0] else "w", n[0], n[1], n[0] + n[1])
    return h


def _tautan_halaman(path, label, ikon=None):
    """st.page_link yang tidak menjatuhkan halaman bila file tujuan tidak ditemukan."""
    try:
        if ikon:
            try:
                st.page_link(path, label=label, icon=":material/%s:" % ikon)
                return
            except Exception:
                pass
        st.page_link(path, label=label)
    except Exception:
        st.caption(f"{label} (file {path} tidak ditemukan)")


TEMA_CSS = """
<style>
/* =====================================================================
   TEMA BERSAMA (halaman 2-11): rapi di HP, tablet, dan laptop.
   Dimuat otomatis oleh tampilkan_sidebar(), jadi halaman tidak perlu diubah.
   ===================================================================== */
:root{--teks2:#4B6075 !important;}                         /* kontras teks kedua >= 6:1 di atas putih */
html{-webkit-text-size-adjust:100%;}
.stApp{-webkit-font-smoothing:antialiased;}
.stApp :is(button,input,select,[role="tab"],[role="option"],a):focus-visible{outline:2px solid #1D6FB8 !important;outline-offset:2px;}

/* ---------- Kerangka: lebar, jarak, dan sudut sama dengan Home ---------- */
.stApp .block-container{max-width:1440px !important;padding:1rem 32px 32px !important;}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:16px;}
.stApp [data-testid="stMainBlockContainer"]{padding-top:0 !important;}
.ph,.kk,.pc,.rc,.ic,.zc,.sc,.rt-wrap,.tb-wrap,.notis,.cerita,.banner,.st-key-grafik,.st-key-peta,.st-key-filterbar,
.st-key-naskah,.st-key-panel_tabel,.st-key-panel_grafik,.st-key-panel_detail{border-radius:12px !important;}
.kk{padding:14px 18px !important;}

/* ---------- Skala huruf tunggal (sama dengan Home) ---------- */
/* judul halaman */
.ph-k,.hero-p-kicker{font-size:12px !important;letter-spacing:.7px !important;font-weight:700 !important;}
.ph-t,.hero-p-title{font-size:22px !important;line-height:1.25 !important;font-weight:700 !important;letter-spacing:-.3px !important;}
.ph-s,.hero-p-sub{font-size:13px !important;line-height:1.45 !important;}
.ph-chip,.hero-p-chip{font-size:12.5px !important;font-weight:600 !important;}
/* judul bagian */
.sj,.sec-title{font-size:13px !important;font-weight:700 !important;letter-spacing:.7px !important;text-transform:uppercase;
  color:var(--teks2) !important;margin:8px 0 0 !important;padding-bottom:8px !important;border-bottom:1px solid #D9E2EA;line-height:1.4;}
.sh,.sec-help{font-size:13px !important;line-height:1.5 !important;}
/* kartu angka */
.kk-t,.kpi-top,.rc-judul,.ic-t,.sc-t,.fb-judul{font-size:12px !important;font-weight:700 !important;letter-spacing:.6px !important;text-transform:uppercase;}
.kk-v,.kpi-nilai,.rc-nilai,.pc-v{font-size:24px !important;font-weight:700 !important;letter-spacing:-.3px !important;line-height:1.2 !important;font-variant-numeric:tabular-nums;}
.kk-s,.kpi-bawah,.pc-m span{font-size:13px !important;line-height:1.45 !important;}
/* judul panel, grafik, dan daftar */
.pt,.pn-h b,.pj-h b,.pc-h b{font-size:16px !important;font-weight:700 !important;line-height:1.3 !important;}
.pst,.pn-h span,.pj-h span{font-size:13px !important;}
.legenda,.pn-legenda,.pn-legenda span{font-size:12.5px !important;}
.br-n{font-size:14px !important;}
.br-v,.br-s{font-size:13px !important;}
/* tabel */
table.rt,table.tb,table.rk{font-size:14px !important;}
table.rt th,table.tb th,table.rk th{font-size:12px !important;letter-spacing:.6px !important;}
.tb-num{font-size:13px !important;}
/* teks isi */
.cerita,.cerita li,.cerita p,.ringkas{font-size:14px !important;line-height:1.6 !important;}
.cerita h4,.ringkas h4{font-size:14px !important;font-weight:700 !important;}
.notis,.foot-p{font-size:13px !important;line-height:1.5 !important;}
/* komponen Streamlit */
.stApp [data-testid="stWidgetLabel"] p,.stApp .st-key-filterbar label p,.stApp .st-key-peta label p{font-size:13px !important;font-weight:600 !important;color:var(--teks2) !important;}
.stApp [data-baseweb="select"] > div,.stApp [data-testid="stTextInput"] input{font-size:14px !important;}
.stApp button p,.stApp [data-testid="stPageLink"] p{font-size:14px !important;}
.stApp .stTabs [data-baseweb="tab"] p{font-size:14px !important;font-weight:600 !important;}

/* ---------- Sidebar tegas: sama di semua halaman (menimpa CSS lama di halaman) ---------- */
.stApp section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0A3558 0%,#082F50 100%) !important;}
.stApp section[data-testid="stSidebar"] a{padding:10px 12px !important;border-radius:8px !important;font-size:14px !important;min-height:42px;}
.stApp section[data-testid="stSidebar"] a p,.stApp section[data-testid="stSidebar"] a span:not([data-testid="stIconMaterial"]){
  font-size:14px !important;font-weight:500 !important;color:#D4E3F0 !important;line-height:1.35 !important;}
.stApp section[data-testid="stSidebar"] p strong{font-size:12px !important;letter-spacing:1.2px !important;opacity:1 !important;color:#9CBAD3 !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stCheckbox"] label p,.stApp section[data-testid="stSidebar"] [data-testid="stToggle"] label p{color:#D4E3F0 !important;font-size:13.5px !important;font-weight:500 !important;}
.stApp section[data-testid="stSidebar"] .nav-aktif{font-size:14px !important;}
@media (min-width:769px){
  .stApp section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{margin-top:0 !important;padding-top:0 !important;}
  /* ikon SIPANDA sejajar dengan logo Kemenkeu di bar atas (tinggi bar 56 px, pusat 28 px) */
  .stApp section[data-testid="stSidebar"] .sb-merek{padding-top:12px !important;}
  .stApp section[data-testid="stSidebar"] .sb-merek > div:first-child:not(.sb-nama){width:40px !important;height:40px !important;}
  .stApp section[data-testid="stSidebar"] .sb-merek img{width:30px !important;height:30px !important;}
  /* tulisan SIPANDA tidak boleh menempel atau terpotong di tepi atas layar */
  .stApp section[data-testid="stSidebar"] .sb-merek{align-items:center !important;}
  .stApp section[data-testid="stSidebar"] .sb-merek > div:first-child:not(.sb-nama){margin-top:0 !important;}
  .stApp section[data-testid="stSidebar"] .sb-merek > div:last-child{margin-top:0 !important;}
  /* tombol tutup sidebar tetap bisa diklik */
  .stApp section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{position:absolute !important;top:0 !important;right:0 !important;left:auto !important;width:auto !important;height:auto !important;padding:8px 10px !important;z-index:5;}
}

/* ukuran huruf terkecil dinaikkan sedikit agar terbaca */
.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stCaptionContainer"] p{font-size:12.5px;}

/* isi grid tidak boleh melebihi kolomnya */
.kg>*,.kpi-grid>*,.sl>*,.pf>*,.ik>*,.bl-grid>*,.dua>*,.rc-grid>*,.pj-grid>*,.zn>*,.tot>*,.br>*{min-width:0;}
.stApp [data-testid="stMarkdownContainer"] img,.stApp .js-plotly-plot,.stApp .plot-container{max-width:100%;}

/* ---------- Tablet dan laptop kecil ---------- */
@media (max-width:1000px){
  .kg,.kpi-grid{grid-template-columns:1fr 1fr !important;gap:12px !important;}
  .pf,.sl{grid-template-columns:1fr 1fr !important;}
  .br{grid-template-columns:1fr !important;gap:6px !important;}
}

/* ---------- HP ---------- */
@media (max-width:768px){
  .block-container{padding:3.25rem 14px 24px !important;}
  .bl-grid,.dua,.rc-grid,.pj-grid,.zn{grid-template-columns:1fr !important;gap:12px !important;}
  .kamus-r{grid-template-columns:1fr !important;gap:4px !important;}
  .tot{grid-template-columns:1fr 1fr !important;}
  .kk-v,.pc-v{white-space:normal !important;overflow-wrap:anywhere;font-size:20px !important;line-height:1.25;}
  .ph{padding:12px 14px !important;gap:10px !important;}
  .ph-t{font-size:18px !important;line-height:1.3;}
  .ph-chip{white-space:normal !important;}
  .sec-title,.sj{font-size:13px !important;}
  .pn-legenda{flex-wrap:wrap;gap:8px 16px !important;}
  .stApp [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:12px;}
}
@media (max-width:560px){
  .kg,.kpi-grid,.pf,.sl{grid-template-columns:1fr 1fr !important;gap:10px !important;}
  .kk{padding:10px 12px !important;}
  .kk-v,.pc-v{font-size:18px !important;}
  /* kolom st.columns ditumpuk; baris yang berisi kolom pilihan (filter) tetap dua per baris */
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:not(.st-key-topbar [data-testid="stHorizontalBlock"]){flex-wrap:wrap !important;gap:12px !important;}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:not(.st-key-topbar [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]{
    flex:1 1 100% !important;width:100% !important;min-width:100% !important;}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([data-baseweb="select"]):not(.st-key-topbar [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]{
    flex:1 1 calc(50% - 6px) !important;width:calc(50% - 6px) !important;min-width:calc(50% - 6px) !important;}
}
@media (max-width:380px){
  .kg,.kpi-grid,.pf,.sl{grid-template-columns:1fr !important;}
}
/* ---------- Layar sentuh ---------- */
@media (pointer:coarse){
  .stApp button,.stApp [data-baseweb="select"] > div,.stApp input{min-height:44px;}
}

/* ===== Tema Enterprise v3 (navy, biru, emas): berlaku di semua halaman yang memuat sidebar bersama ===== */
:root{--navy:#0B3A5C;--navy-d:#082F50;--biru:#1687C9;--emas:#C9971C;--emas-t:#E0A92E;--emas-m:#F2C14E;}
/* penanda menu aktif: biru dengan aksen emas di tepi kiri */
.nav-aktif{box-shadow:inset 3px 0 0 #E0A92E !important;}
.stApp .nav-aktif{box-shadow:inset 3px 0 0 #E0A92E,0 2px 10px rgba(22,135,201,.30) !important;}
/* judul bagian: aksen garis navy, biru, emas */
.stApp .sj,.stApp .sec-title{position:relative;color:#0F2A43 !important;border-bottom:1px solid #DDE5EC !important;}
.stApp .sj::after,.stApp .sec-title::after{content:"";position:absolute;left:0;bottom:-1px;width:56px;height:3px;border-radius:3px;
  background:linear-gradient(90deg,#0B3A5C 0%,#1687C9 55%,#E0A92E 100%);}
/* kartu dan panel: bayangan dan garis tepi seragam */
.stApp .ph,.stApp .kk,.stApp .pc,.stApp .rc,.stApp .ic,.stApp .zc,.stApp .sc,.stApp .rt-wrap,.stApp .tb-wrap,.stApp .cerita,
.stApp .st-key-grafik,.stApp .st-key-peta,.stApp .st-key-filterbar,.stApp .st-key-naskah{border-color:#DDE5EC !important;}
/* gerak halus: kartu masuk sekali, tanpa gerak berulang */
@keyframes masukHalus{from{opacity:0;transform:translateY(8px);}to{opacity:1;transform:none;}}
.stApp .kk,.stApp .pc,.stApp .rc,.stApp .ic,.stApp .zc,.stApp .sc,.stApp .ph{animation:masukHalus .45s ease backwards;}
@media (prefers-reduced-motion:reduce){.stApp .kk,.stApp .pc,.stApp .rc,.stApp .ic,.stApp .zc,.stApp .sc,.stApp .ph{animation:none !important;}}
/* HP: kartu angka tersusun vertikal */
@media (max-width:480px){
  .kg,.kpi-grid,.pf,.sl{grid-template-columns:1fr !important;gap:10px !important;}
  .kk-v,.pc-v{font-size:22px !important;}
}
/* ---------- Penyeragaman akhir dengan Home (judul bagian, jarak, kartu, panel) ---------- */
.stApp .sj,.stApp .sec-title{position:relative;font-size:17px !important;font-weight:700 !important;letter-spacing:-.25px !important;text-transform:none !important;
  color:#082F50 !important;border-bottom:0 !important;margin:22px 0 14px !important;padding-bottom:10px !important;line-height:1.3 !important;}
.stApp .sj::after,.stApp .sec-title::after{content:"";position:absolute;left:0;bottom:-1px;width:56px;height:3px;border-radius:3px;
  background:linear-gradient(90deg,#0B3A5C 0%,#1687C9 55%,#E0A92E 100%);}
.stApp .sj + .sh,.stApp .sec-title + .sec-help{margin-top:-6px !important;}
.stApp .kk,.stApp .pc,.stApp .rc,.stApp .ic,.stApp .zc,.stApp .sc,.stApp .rt-wrap,.stApp .tb-wrap,
.stApp .st-key-grafik,.stApp .st-key-peta,.stApp .st-key-filterbar,.stApp .st-key-naskah,
.stApp .st-key-panel_tabel,.stApp .st-key-panel_grafik,.stApp .st-key-panel_detail{
  border:1px solid #E1E8EF !important;border-radius:14px !important;box-shadow:0 2px 9px rgba(8,47,80,.055) !important;}
@media(max-width:768px){.stApp .sj,.stApp .sec-title{font-size:16px !important;margin:18px 0 12px !important;}}
</style>
"""

def merek_sidebar_html():
    """HTML merek di atas menu samping: logo SIPANDA (bila file ada) + tulisan SIPANDA.
    File logo dicari otomatis di folder utama, logo/, assets/, data/ (SIPANDA.png/.jpg/.jpeg/.webp).
    Ditulis satu rangkaian tanpa baris kosong agar tidak dibaca sebagai blok kode."""
    lg = None
    akar = Path(__file__).resolve().parent
    for fd in (akar, akar / "logo", akar / "assets", akar / "data"):
        try:
            for fl in (sorted(fd.glob("*")) if fd.is_dir() else []):
                if fl.is_file() and fl.name.lower() in ("sipanda.png", "sipanda.jpg", "sipanda.jpeg", "sipanda.webp"):
                    lg = _logo_rapi_b64(str(fl))
                    break
        except Exception:
            lg = None
        if lg:
            break
    img = ('<div style="flex:none;width:46px;height:46px;border-radius:11px;background:#FFFFFF;display:flex;'
           'align-items:center;justify-content:center;box-shadow:0 1px 4px rgba(0,0,0,.25);">'
           '<img src="data:image/png;base64,%s" alt="SIPANDA" style="width:34px;height:34px;object-fit:contain;display:block;"></div>' % lg
           if lg else "")
    return ('<div class="sb-merek" style="padding:10px 2px 14px;display:flex;align-items:center;gap:12px;">' + img +
            '<div style="min-width:0;">'
            '<div class="sb-nama" style="font-size:18px;font-weight:700;color:#FFFFFF;letter-spacing:.6px;line-height:1.3;">SIPANDA</div>'
            '<div class="sb-sub" style="font-size:11.5px;font-weight:500;color:#A9C4DA;margin-top:3px;letter-spacing:0;line-height:1.4;">Sistem Informasi<br>Pemantauan Anggaran<br>dan Data</div>'
            '</div></div>')


def _label_aman(seri):
    """Label sumbu grafik dari data: buang < dan > supaya tidak dibaca Plotly sebagai tag HTML atau tautan."""
    return seri.astype(str).str.replace("<", "", regex=False).str.replace(">", "", regex=False)


def _keluar_sidebar():
    st.session_state["admin_ok"] = False
    for _k in ("admin_email", "admin_nama", "admin_masuk_pada", "admin_terakhir"):
        st.session_state.pop(_k, None)


def periksa_sesi_admin():
    """Sesi admin berakhir otomatis di semua halaman: 30 menit tanpa aktivitas atau 8 jam sejak masuk."""
    if not st.session_state.get("admin_ok"):
        return
    skrg = time.time()
    m, t = st.session_state.get("admin_masuk_pada"), st.session_state.get("admin_terakhir")
    if m is None or t is None or skrg - m > 8 * 3600 or skrg - t > 30 * 60:
        _keluar_sidebar()
    else:
        st.session_state["admin_terakhir"] = skrg


SIDEBAR_TERANG_CSS = """
<style>
.stApp section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#FFFFFF 0%,#EEF4FA 55%,#E3EDF7 100%) !important;
  border-right:1px solid rgba(11,64,112,.14) !important;box-shadow:6px 0 28px -16px rgba(11,64,112,.30) !important;}
.stApp section[data-testid="stSidebar"] .sb-nama{color:#000000 !important;}
.stApp section[data-testid="stSidebar"] .sb-sub{color:#222222 !important;}
.stApp section[data-testid="stSidebar"] p strong{color:#9A6A0C !important;}
.stApp section[data-testid="stSidebar"] p strong::before{background:#C58A12;}
.stApp section[data-testid="stSidebar"] a p,.stApp section[data-testid="stSidebar"] a span:not([data-testid="stIconMaterial"]){color:#000000 !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover p{color:#000000 !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{background:rgba(11,64,112,.08) !important;border-color:rgba(11,64,112,.12) !important;box-shadow:0 6px 16px -12px rgba(11,64,112,.5) !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a > span:first-child{background:rgba(11,64,112,.08) !important;color:#1E5A86 !important;}
.stApp section[data-testid="stSidebar"] .ak-kartu{background:rgba(11,64,112,.07) !important;border-color:rgba(11,64,112,.16) !important;}
.stApp section[data-testid="stSidebar"] .ak-nama{color:#000000 !important;}
.stApp section[data-testid="stSidebar"] .ak-no{color:#222222 !important;}
.stApp section[data-testid="stSidebar"] .ak-ok{color:#0F7B4A !important;}
.stApp section[data-testid="stSidebar"] hr{background:linear-gradient(90deg,transparent,rgba(197,138,18,.6),transparent) !important;}
.stApp section[data-testid="stSidebar"] .sb-dataper{color:#52677B !important;}
.stApp section[data-testid="stSidebar"] [data-testid="stCheckbox"] label p,.stApp section[data-testid="stSidebar"] [data-testid="stToggle"] label p{color:#000000 !important;}
</style>
"""

SIDEBAR_TEGAS_CSS = """
<style>
/* Menu samping mode gelap: teks lebih tegas di atas foto */
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a p,
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a span:not([data-testid="stIconMaterial"]){
  color:#F4F9FE !important;font-weight:600 !important;font-size:14.5px !important;text-shadow:0 1px 2px rgba(3,18,33,.55);}
.stApp section[data-testid="stSidebar"] [data-testid="stPageLink"] a [data-testid="stIconMaterial"]{
  background:rgba(255,255,255,.14) !important;color:#CFE8FA !important;}
.stApp section[data-testid="stSidebar"] .nav-teks{font-weight:700 !important;text-shadow:0 1px 2px rgba(3,18,33,.35);}
.stApp section[data-testid="stSidebar"] p strong{color:#F0CD78 !important;text-shadow:0 1px 2px rgba(3,18,33,.5);}
.stApp section[data-testid="stSidebar"] [data-testid="stToggle"] label p{color:#F4F9FE !important;font-weight:600 !important;}
.stApp section[data-testid="stSidebar"] .sb-dataper{color:#CFE3F3;}
</style>
"""

_BLN_PENDEK = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


@st.cache_data(show_spinner=False, ttl=120)
def _waktu_data_terbaru():
    """Waktu data terbaru yang berhasil dibaca (datetime WIB) atau None. Dipakai keterangan 'Data per' di menu samping."""
    try:
        waktu = []
        if supabase_aktif():
            waktu = [r["diubah"] for r in _sb_daftar().values() if r.get("diubah")]
        if not waktu:
            for n in ("REALISASI BELANJA NEGARA", "KINERJA PENDAPATAN APBN", "CAPAIAN PENYALURAN TKD", "KOPDES", "MBG"):
                w = info_fetch(n).get("waktu")
                if w:
                    waktu.append(w)
        return max(waktu) if waktu else None
    except Exception:
        return None


def _data_per_html():
    w = _waktu_data_terbaru()
    if not w:
        return ""
    return ('<div class="sb-dataper">Data per %d %s %d &middot; %s WIB</div>'
            % (w.day, _BLN_PENDEK[w.month - 1], w.year, w.strftime("%H.%M")))


@st.cache_data(show_spinner=False)
def _css_foto_sidebar(path_str, waktu_ubah, terang=False):
    """Foto KPPN sebagai latar menu samping (dipotong tegak, dikecilkan, ditimpa lapisan navy supaya tulisan tetap terbaca)."""
    try:
        from PIL import Image, ImageOps
        from io import BytesIO
        g = ImageOps.exif_transpose(Image.open(path_str)).convert("RGB")
        w, h = g.size
        lebar = int(h * 0.42)
        kiri = max(0, min(w - lebar, int(w * 0.5 - lebar / 2)))
        g = g.crop((kiri, 0, kiri + lebar, h))
        g.thumbnail((420, 1000))
        buf = BytesIO()
        g.save(buf, format="JPEG", quality=62, optimize=True)
        uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ""
    if terang:
        lapis = "linear-gradient(180deg,rgba(255,255,255,.80) 0%,rgba(243,248,253,.88) 45%,rgba(232,241,250,.95) 100%)"
    else:
        lapis = "linear-gradient(180deg,rgba(11,64,112,.90) 0%,rgba(8,47,80,.93) 45%,rgba(5,30,54,.97) 100%)"
    return ("<style>.stApp section[data-testid=\"stSidebar\"]{background:" + lapis + ","
            "url(" + uri + ") center top/cover no-repeat !important;}</style>")


def _foto_sidebar(terang=False):
    akar = Path(__file__).resolve().parent
    for folder in (akar / "data" / "foto_kppn", akar / "foto_kppn", akar / "assets" / "foto_kppn", akar / "data" / "foto"):
        try:
            if folder.is_dir():
                for f in sorted(folder.iterdir(), key=lambda x: x.name.lower()):
                    if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                        return _css_foto_sidebar(str(f), f.stat().st_mtime, terang)
        except OSError:
            continue
    return ""


NOTIF_CSS = """
/* Pesan sistem (info, peringatan, galat, sukses): kartu lembut berikon, seragam di semua halaman */
.stApp [data-testid="stAlertContainer"]{
  --ab:#BFD9F2;--abg:#F1F7FD;--ak:#1687C9;
  --ik:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='10'/><line x1='12' y1='16' x2='12' y2='12'/><line x1='12' y1='8' x2='12.01' y2='8'/></svg>");
  position:relative;background:var(--abg) !important;border:1px solid var(--ab) !important;overflow:hidden;
  border-radius:12px !important;padding:13px 16px 13px 48px !important;box-shadow:inset 4px 0 0 var(--ak),0 8px 18px -14px rgba(15,42,67,.25);}
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]){
  --ab:#EBD9A6;--abg:#FFF9E8;--ak:#B8860B;
  --ik:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z'/><line x1='12' y1='9' x2='12' y2='13'/><line x1='12' y1='17' x2='12.01' y2='17'/></svg>");}
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){
  --ab:#F2C4BF;--abg:#FEF3F2;--ak:#B42318;
  --ik:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='10'/><line x1='15' y1='9' x2='9' y2='15'/><line x1='9' y1='9' x2='15' y2='15'/></svg>");}
.stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]){
  --ab:#BFE3CF;--abg:#EFFAF4;--ak:#0F7B4A;
  --ik:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M22 11.08V12a10 10 0 1 1-5.93-9.14'/><polyline points='22 4 12 14.01 9 11.01'/></svg>");}
.stApp [data-testid="stAlertContainer"]::before{content:"";position:absolute;left:15px;top:13px;width:20px;height:20px;
  background:var(--ak);-webkit-mask:var(--ik) center/contain no-repeat;mask:var(--ik) center/contain no-repeat;}
.stApp [data-testid="stAlertContainer"] p{color:#2D3E50 !important;font-size:13.5px !important;font-weight:500 !important;line-height:1.5 !important;margin:0 !important;}
"""


def tampilkan_sidebar(halaman_aktif="Home", admin_nama="Administrator", admin_peran="Admin Dashboard"):
    """Sidebar seragam. halaman_aktif = 'Home' atau salah satu nama menu di MENU_NAV."""
    periksa_sesi_admin()
    st.session_state["_pesan_data_tampil"] = False
    st.session_state["_halaman_aktif_sipanda"] = halaman_aktif
    st.markdown(SIDEBAR_CSS, unsafe_allow_html=True)
    st.markdown(TEMA_CSS, unsafe_allow_html=True)
    st.markdown(SIDEBAR_PREMIUM_CSS, unsafe_allow_html=True)
    _terang = bool(st.session_state.get("sb_mode_terang", False))
    st.markdown("<style>" + NOTIF_CSS + "</style>", unsafe_allow_html=True)
    st.markdown(TAJAM_CSS, unsafe_allow_html=True)
    st.markdown(PREMIUM_CSS, unsafe_allow_html=True)
    tampilkan_sambutan()
    _fs = _foto_sidebar(_terang)
    if _fs:
        st.markdown(_fs, unsafe_allow_html=True)
    if _terang:
        st.markdown(SIDEBAR_TERANG_CSS, unsafe_allow_html=True)
    else:
        st.markdown(SIDEBAR_TEGAS_CSS, unsafe_allow_html=True)
    def kotak_aktif_html(label):
        ik = IKON_NAV.get(label)
        ikon_html = ('<span class="nav-ikon">%s</span>' % ik) if ik else ""
        return '<div class="nav-aktif">%s<span class="nav-teks">%s</span>%s</div>' % (ikon_html, _esc_html(label), _lencana_html(label))
    with st.sidebar:
        st.markdown(merek_sidebar_html(), unsafe_allow_html=True)
        st.markdown('<div class="sb-garis-emas"></div>', unsafe_allow_html=True)
        _dp = _data_per_html()
        if _dp:
            st.markdown(_dp, unsafe_allow_html=True)
        st.markdown("**NAVIGASI DASHBOARD**")

        if halaman_aktif == "Home":
            st.markdown(kotak_aktif_html("Home"), unsafe_allow_html=True)
        else:
            _tautan_halaman("Home.py", "Home", IKON_NAV.get("Home"))
        for label, page in MENU_NAV:
            if label == halaman_aktif:
                st.markdown(kotak_aktif_html(label), unsafe_allow_html=True)
            else:
                _tautan_halaman(page, _lencana_md(label), IKON_NAV.get(label))

        st.divider()

        def _ganti_mode():
            st.session_state["sb_mode_terang"] = bool(st.session_state.get("sb_mode_terang_w", False))
        st.toggle("Mode terang", value=_terang, key="sb_mode_terang_w", on_change=_ganti_mode)

        # Kartu admin (foto opsional: data/admin.png, admin.jpg, admin.webp)
        if st.session_state.get("admin_ok") and st.session_state.get("admin_nama"):
            admin_nama = str(st.session_state["admin_nama"])[:40]
        foto = None
        akar = Path(__file__).resolve().parent
        for folder in (akar / "data", akar / "assets", akar):
            for ext, mime in ((".png", "image/png"), (".jpg", "image/jpeg"), (".jpeg", "image/jpeg"), (".webp", "image/webp")):
                f = folder / ("admin" + ext)
                if foto is None and f.is_file():
                    foto = "data:%s;base64," % mime + base64.b64encode(f.read_bytes()).decode()
        avatar = ('<img src="%s" style="width:100%%;height:100%%;object-fit:cover;">' % foto
                  if foto else _esc_html(admin_nama[:1].upper()))
        aktif = (halaman_aktif == "Admin Unggah Data")
        masuk = bool(st.session_state.get("admin_ok"))
        latar = "rgba(255,255,255,.14)" if aktif else "rgba(255,255,255,.06)"
        status = ('<span class="ak-ok">&#9679; Sedang masuk</span>' if masuk
                  else '<span class="ak-no">Belum masuk</span>')
        # Kartu akun (tampil di semua halaman). Saat belum masuk, seluruh kartu menjadi tautan ke halaman admin
        # (st.page_link supaya sesi tidak terputus); tidak ada lagi tulisan "Masuk sebagai admin".
        kartu = """
        <div class="ak-kartu" style="display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;
                    background:%s;border:1px solid rgba(255,255,255,.10);margin-bottom:6px;">
            <div class="ak-avatar" style="width:34px;height:34px;border-radius:50%%;flex:none;background:#1E5A86;color:#fff;
                        font-weight:600;font-size:14px;display:flex;align-items:center;justify-content:center;
                        overflow:hidden;">%s</div>
            <div style="flex:1;">
                <div style="font-size:13px;font-weight:600;line-height:1.25;" class="ak-nama">%s</div>
                <div style="font-size:12.5px;font-weight:500;line-height:1.3;">%s</div>
            </div>
        </div>
        """ % (latar, avatar, _esc_html(admin_nama) if masuk else "Akun admin", status)
        if masuk or aktif:
            st.markdown(kartu, unsafe_allow_html=True)
        else:
            st.markdown("""
            <style>
            .st-key-kartu_admin{position:relative;}
            .st-key-kartu_admin .stElementContainer:has([data-testid="stPageLink"]){position:absolute;inset:0;z-index:2;}
            .st-key-kartu_admin [data-testid="stPageLink"],.st-key-kartu_admin [data-testid="stPageLink"] a{height:100%%;width:100%%;opacity:0;cursor:pointer;}
            .st-key-kartu_admin:hover > div > .stElementContainer:first-child > div{filter:brightness(1.25);}
            </style>
            """.replace("%%", "%"), unsafe_allow_html=True)
            with st.container(key="kartu_admin"):
                st.markdown(kartu, unsafe_allow_html=True)
                _tautan_halaman("pages/11_Admin_Unggah_Data.py", "Akun admin")
        if masuk:
            if not aktif:
                _tautan_halaman("pages/11_Admin_Unggah_Data.py", "Kelola dan unggah data")
            st.button("Keluar", key="sb_keluar_admin", use_container_width=True,
                      on_click=_keluar_sidebar)


# --- FUNGSI-FUNGSI VISUALISASI LENGKAP ---

def display_pendapatan_infographic():
    SHEET_NAME = 'KINERJA PENDAPATAN APBN'
    df = get_data(SHEET_NAME)
    if df is None or df.empty: return

    st.markdown("""
    <style>
        .pend-row { display: flex; align-items: center; border-bottom: 1px solid #f0f0f0; padding: 15px 5px; }
        .pend-row:last-child { border-bottom: none; }
        .pend-icon { font-size: 2.5em; width: 60px; text-align: center; }
        .pend-details { flex-grow: 1; padding-left: 15px; }
        .pend-details-sub { padding-left: 85px; }
        .pend-category { font-size: 1.05em; color: #333; font-weight: 600; }
        .pend-amount { font-size: 1.2em; color: #003366; font-weight: 700; }
        .pend-yoy { display: inline-block; padding: 4px 10px; border-radius: 20px; font-weight: 600; font-size: 0.95em; margin-left: 10px; }
        .pend-yoy-positive { background-color: #e6f7ec; color: #008744; }
        .pend-yoy-negative { background-color: #fdecea; color: #d93025; }
    </style>
    """, unsafe_allow_html=True)
    try:
        df['anggaran_num'] = df['anggaran (Rp)'].apply(parse_value)
        df['yoy_num'] = df['% yoy'].apply(parse_value)
        perpajakan = df[df['kategori'] == 'Penerimaan Perpajakan'].iloc[0]
        pajak_dn = df[df['kategori'] == 'Pajak Dalam Negeri'].iloc[0]
        pajak_pi = df[df['kategori'] == 'Pajak Perdagangan Internasional'].iloc[0]
        pnbp = df[df['kategori'] == 'Penerimaan Negara Bukan Pajak'].iloc[0]
        pnbp_lain = df[df['kategori'] == 'PNBP Lainnya'].iloc[0]
        pnbp_blu = df[df['kategori'] == 'Pendapatan BLU'].iloc[0]
        penerimaan_dn = df[df['kategori'] == 'Penerimaan Dalam Negeri'].iloc[0]

        display_data = [
            {'level': 1, 'icon': '💰', 'cat': '1. Penerimaan Perpajakan', 'amount': perpajakan['anggaran_num'], 'yoy': perpajakan['yoy_num']},
            {'level': 2, 'icon': '', 'cat': 'a) Pajak Dalam Negeri', 'amount': pajak_dn['anggaran_num'], 'yoy': pajak_dn['yoy_num']},
            {'level': 2, 'icon': '', 'cat': 'b) Pajak Perdagangan Internasional', 'amount': pajak_pi['anggaran_num'], 'yoy': pajak_pi['yoy_num']},
            {'level': 1, 'icon': '🏦', 'cat': '2. Penerimaan Negara Bukan Pajak', 'amount': pnbp['anggaran_num'], 'yoy': pnbp['yoy_num']},
            {'level': 2, 'icon': '', 'cat': 'a) PNBP Lainnya', 'amount': pnbp_lain['anggaran_num'], 'yoy': pnbp_lain['yoy_num']},
            {'level': 2, 'icon': '', 'cat': 'b) Pendapatan BLU', 'amount': pnbp_blu['anggaran_num'], 'yoy': pnbp_blu['yoy_num']},
            {'level': 1, 'icon': '🧾', 'cat': '3. Penerimaan Dalam Negeri', 'amount': penerimaan_dn['anggaran_num'], 'yoy': penerimaan_dn['yoy_num']},
        ]

        for item in display_data:
            details_class = "pend-details-sub" if item['level'] == 2 else "pend-details"
            #if item['yoy'] > 0: yoy_class, yoy_symbol = "pend-yoy-positive", "▲"
            #elif item['yoy'] < 0: yoy_class, yoy_symbol = "pend-yoy-negative", "▼"
            #else: yoy_class, yoy_symbol = "pend-yoy-zero", "▬"
            st.markdown(f"""
            <div class="pend-row"><div class="pend-icon">{item['icon']}</div><div class="{details_class}">
            <div class="pend-category">{item['cat']}</div><div><span class="pend-amount">{format_otomatis(item['amount'])}</span>
            </div></div></div>
            """, unsafe_allow_html=True)
    except Exception as e:
        _tampil_galat("Gagal memproses visualisasi Pendapatan", e)

def display_belanja_kl_chart():
    SHEET_NAME = 'REALISASI BELANJA KL'
    df = get_data(SHEET_NAME)
    if df is None or df.empty: return

    st.markdown("""
    <style>
        .bkl-summary-box { background-color: #FFFBEA; border: 1px solid #FFECB3; border-radius: 10px; padding: 15px; text-align: center; width: 250px; height: fit-content; margin: 30px auto 0 auto; }
        .bkl-summary-title { font-size: 1.1em; font-weight: 600; }
        .bkl-summary-percent { font-size: 2.5em; font-weight: 700; color: #003366; margin: 5px 0; }
        .bkl-summary-pagu { font-size: 0.9em; }
        .bkl-item { display: flex; align-items: center; margin-bottom: 25px; }
        .bkl-cat-label { width: 120px; font-weight: 600; text-align: right; padding-right: 15px; }
        .bkl-bars-container { flex-grow: 1; }
        .bkl-bar-wrapper { margin-bottom: 4px; position: relative; }
        .bkl-bar { height: 20px; border-radius: 4px; }
        .bkl-bar-realisasi { background-color: #f7d702; }
        .bkl-bar-pagu { background-color: #77abfc; }
        .bkl-bar-label { position: absolute; left: 8px; top: 50%; transform: translateY(-50%); color: #000000; font-size: 0.8em; font-weight: 600; text-shadow: 1px 1px 2px rgba(0,0,0,0.5); }
        .bkl-stats { width: 180px; text-align: left; padding-left: 15px; font-size: 0.95em; }
        .bkl-yoy-pos { color: #2E7D32; font-weight: 600; }
        .bkl-yoy-neg { color: #C62828; font-weight: 600; }
        .bkl-legend { display: flex; justify-content: center; gap: 20px; margin-top: 20px; font-size: 0.9em; }
        .bkl-legend-item { display: flex; align-items: center; gap: 5px; }
        .bkl-legend-color { width: 15px; height: 15px; border-radius: 3px; }
    </style>
    """, unsafe_allow_html=True)
    try:
        df['pagu_num'] = df['Pagu (Rp)'].apply(parse_value)
        df['realisasi_num'] = df['Realisasi (Rp)'].apply(parse_value)
        df['yoy_num'] = df['%yoy'].apply(parse_value)
        df['persen_realisasi'] = (df['realisasi_num'] / df['pagu_num'].replace(0, np.nan) * 100).fillna(0)
        total_pagu = df['pagu_num'].sum()
        total_realisasi = df['realisasi_num'].sum()
        total_persen_realisasi = (total_realisasi / total_pagu) * 100 if total_pagu > 0 else 0
        max_val = df['pagu_num'].max()

        for _, row in df.sort_values('pagu_num', ascending=False).iterrows():
            width_realisasi = (row['realisasi_num'] / max_val) * 100 if max_val > 0 else 0
            width_pagu = (row['pagu_num'] / max_val) * 100 if max_val > 0 else 0
            if row['yoy_num'] > 0: yoy_class, yoy_symbol = "bkl-yoy-pos", "▲"
            elif row['yoy_num'] < 0: yoy_class, yoy_symbol = "bkl-yoy-neg", "▼"
            else: yoy_class, yoy_symbol = "bkl-yoy-zero", "▬"
            st.markdown(f"""
            <div class="bkl-item">
                <div class="bkl-cat-label">{_esc_html(row['Jenis Belanja'])}</div>
                <div class="bkl-bars-container">
                    <div class="bkl-bar-wrapper"><div class="bkl-bar bkl-bar-realisasi" style="width: {width_realisasi}%;"><span class="bkl-bar-label">{format_otomatis(row['realisasi_num'])}</span></div></div>
                    <div class="bkl-bar-wrapper"><div class="bkl-bar bkl-bar-pagu" style="width: {width_pagu}%;"><span class="bkl-bar-label">{format_otomatis(row['pagu_num'])}</span></div></div>
                </div>
                <div class="bkl-stats"><div><b>{row['persen_realisasi']:.2f}%</b></div><div class="{yoy_class}">{yoy_symbol} {row['yoy_num']:.2f}% yoy</div></div>
            </div>""", unsafe_allow_html=True)
        st.markdown("""<div class="bkl-legend"><div class="bkl-legend-item"><div class="bkl-legend-color" style="background-color: #FFC107;"></div> Realisasi</div><div class="bkl-legend-item"><div class="bkl-legend-color" style="background-color: #0D47A1;"></div> Pagu</div></div>""", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="bkl-summary-box">
            <div class="bkl-summary-title">Realisasi Total</div>
            <div class="bkl-summary-percent">{total_persen_realisasi:.2f}%</div>
            <div class="bkl-summary-pagu">dari pagu <b>{format_otomatis(total_pagu)}</b></div>
        </div>""", unsafe_allow_html=True)
    except Exception as e:
        _tampil_galat("Gagal memproses visualisasi Belanja K/L", e)

def display_tkd_chart():
    SHEET_NAME = 'CAPAIAN PENYALURAN TKD'
    df = get_data(SHEET_NAME)
    if df is None or df.empty: return

    st.markdown("""
    <div style="background-color: #0D47A1; border-radius: 10px; padding: 20px; margin-bottom: 25px; text-align: center;">
        <div style="color: white; font-size: 26px; font-weight: bold; font-family: 'Arial', sans-serif;">
            CAPAIAN PENYALURAN TRANSFER KE DAERAH
        </div>
        <div style="color: #B0C4DE; font-size: 18px; font-family: 'Arial', sans-serif; margin-top: 5px;">
            BERDASARKAN JENIS DANA
        </div>
    </div>
    """, unsafe_allow_html=True)

    try:
        df['pagu_num'] = df['Pagu (Rp)'].apply(parse_value)
        df['realisasi_num'] = df['Realisasi (Rp)'].apply(parse_value)
        df['persentase'] = (df['realisasi_num'] / df['pagu_num'].replace(0, np.nan) * 100).fillna(0)

        max_val = df['pagu_num'].max()
        if max_val >= 1_000_000_000:
            divisor, unit, yaxis_title = 1_000_000_000, "M", "dalam Miliar Rupiah"
        else:
            divisor, unit, yaxis_title = 1_000_000, "Jt", "dalam Juta Rupiah"
        df['pagu_display'] = df['pagu_num'] / divisor
        df['realisasi_display'] = df['realisasi_num'] / divisor

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        fig.add_trace(go.Bar(
            x=_label_aman(df['Jenis Dana']), y=df['pagu_display'], name='Pagu', marker_color='#0056b3',
            text=df['pagu_display'].apply(lambda x: f"<b>{x:,.2f}</b>"),
            textposition='outside',
            textfont=dict(color='black', size=11, family="Arial")
        ), secondary_y=False)

        fig.add_trace(go.Bar(
            x=_label_aman(df['Jenis Dana']), y=df['realisasi_display'], name='Realisasi', marker_color='#ffc107',
            text=df['realisasi_display'].apply(lambda x: f"<b>{x:,.2f}</b>"),
            textposition='outside',
            textfont=dict(color='black', size=11, family="Arial")
        ), secondary_y=False)

        fig.add_trace(go.Scatter(
            x=_label_aman(df['Jenis Dana']), y=df['persentase'], name='Persentase',
            mode='lines+markers+text',
            line=dict(color='black', width=3),
            marker=dict(color='black', size=8),
            text=df['persentase'].apply(lambda x: f'<b>{x:.2f}%</b>'),
            textposition="top center",
            textfont=dict(color='black', size=12, family="Arial")
        ), secondary_y=True)

        # PERUBAHAN: Mengatur warna sumbu, tick, dan judul menjadi hitam
        fig.update_layout(
            barmode='group',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            uniformtext_minsize=8,
            uniformtext_mode='hide',
            margin=dict(t=50),
            xaxis=dict(
                tickfont=dict(color='black', size=12),
                linecolor='black'
            ),
            yaxis=dict(
                title=yaxis_title,
                title_font=dict(color='black', size=12),
                tickfont=dict(color='black', size=12),
                linecolor='black'
            ),
            yaxis2=dict(
                title='Persentase (%)',
                title_font=dict(color='black', size=12),
                tickfont=dict(color='black', size=12),
                linecolor='black'
            )
        )

        st.plotly_chart(fig, use_container_width=True)

    except Exception as e:
        _tampil_galat("Gagal memproses data untuk visualisasi TKD", e)


def display_transfer_daerah_wilayah_chart():
    """
    Menampilkan visualisasi data Transfer ke Daerah per PEMDA
    dengan warna biru-kuning dan ringkasan total.
    """
    SHEET_NAME = 'CAPAIAN PENYALURAN TKD WILAYAH'
    df = get_data(SHEET_NAME)
    if df is None or df.empty:
        st.warning(f"Tidak ada data untuk ditampilkan di sheet '{SHEET_NAME}'.")
        return

    # Menambahkan judul untuk chart
    st.markdown("""
    <div style="background-color: #0D47A1; border-radius: 10px; padding: 20px; margin-bottom: 25px; text-align: center;">
        <div style="color: white; font-size: 26px; font-weight: bold; font-family: 'Arial', sans-serif;">
            CAPAIAN PENYALURAN TRANSFER KE DAERAH
        </div>
        <div style="color: #B0C4DE; font-size: 18px; font-family: 'Arial', sans-serif; margin-top: 5px;">
            BERDASARKAN PEMERINTAH DAERAH
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- CSS Styles ---
    # Warna diubah menjadi biru dan kuning
    st.markdown("""
    <style>
        .tkd-w-summary-box { background-color: #f8f9fa; border-radius: 10px; padding: 20px; text-align: center; margin-top: 20px; border: 1px solid #dee2e6;}
        .tkd-w-summary-title { font-size: 1.1em; color: #000000; margin-bottom: 8px; font-weight: 600; }
        .tkd-w-summary-amount { font-size: 2em; font-weight: 700; color: #ffc107; line-height: 1.2; }
        .tkd-w-summary-pagu { font-size: 1em; color: #6c757d; }
        .tkd-w-summary-footer { border-top: 1px solid #dee2e6; padding-top: 15px; margin-top: 15px; display: flex; align-items: center; justify-content: center; gap: 15px; }
        .tkd-w-summary-percent-label { font-size: 1.2em; color: #000000; font-weight: 600; }
        .tkd-w-summary-percent-val { font-size: 2em; font-weight: 700; color: #0056b3; background-color: #e7f1ff; padding: 5px 12px; border-radius: 8px; }
        .tkd-w-item { display: flex; align-items: center; margin-bottom: 25px; }
        .tkd-w-cat-label { width: 120px; font-weight: 600; text-align: right; padding-right: 15px; }
        .tkd-w-bars-container { flex-grow: 1; }
        .tkd-w-bar-wrapper { margin-bottom: 4px; position: relative; }
        .tkd-w-bar { height: 20px; border-radius: 4px; }
        .tkd-w-bar-realisasi { background-color: #ffc107; } /* Warna kuning untuk realisasi */
        .tkd-w-bar-pagu { background-color: #0056b3; } /* Warna biru untuk pagu */
        .tkd-w-bar-label { position: absolute; left: 8px; top: 50%; transform: translateY(-50%); color: white; font-size: 0.8em; font-weight: 600; text-shadow: 1px 1px 2px rgba(0,0,0,0.5); }
        .tkd-w-stats { width: 120px; text-align: center; padding-left: 15px; font-size: 1.1em; font-weight: bold; }
        .tkd-w-legend { display: flex; justify-content: center; gap: 20px; margin-top: 20px; font-size: 0.9em; }
        .tkd-w-legend-item { display: flex; align-items: center; gap: 5px; }
        .tkd-w-legend-color { width: 15px; height: 15px; border-radius: 3px; }
    </style>
    """, unsafe_allow_html=True)

    try:
        df['pagu_num'] = df['PAGU'].apply(parse_value)
        df['realisasi_num'] = df['REALISASI'].apply(parse_value)
        df['persen_realisasi'] = (df['realisasi_num'] / df['pagu_num'].replace(0, np.nan) * 100).fillna(0)

        total_pagu = df['pagu_num'].sum()
        total_realisasi = df['realisasi_num'].sum()
        total_persen_realisasi = (total_realisasi / total_pagu) * 100 if total_pagu > 0 else 0
        max_val = df['pagu_num'].max()

        for _, row in df.sort_values('pagu_num', ascending=False).iterrows():
            width_realisasi = (row['realisasi_num'] / max_val) * 100 if max_val > 0 else 0
            width_pagu = (row['pagu_num'] / max_val) * 100 if max_val > 0 else 0

            st.markdown(f"""
            <div class="tkd-w-item">
                <div class="tkd-w-cat-label">{_esc_html(row['WILAYAH'])}</div>
                <div class="tkd-w-bars-container">
                    <div class="tkd-w-bar-wrapper">
                        <div class="tkd-w-bar tkd-w-bar-realisasi" style="width: {width_realisasi}%;">
                            <span class="tkd-w-bar-label">{format_otomatis(row['realisasi_num'])}</span>
                        </div>
                    </div>
                    <div class="tkd-w-bar-wrapper">
                        <div class="tkd-w-bar tkd-w-bar-pagu" style="width: {width_pagu}%;">
                            <span class="tkd-w-bar-label">{format_otomatis(row['pagu_num'])}</span>
                        </div>
                    </div>
                </div>
                <div class="tkd-w-stats">
                    <div>{row['persen_realisasi']:.2f}%</div>
                </div>
            </div>""", unsafe_allow_html=True)

        # --- Legenda ---
        st.markdown("""
        <div class="tkd-w-legend">
            <div class="tkd-w-legend-item"><div class="tkd-w-legend-color" style="background-color: #ffc107;"></div> Realisasi</div>
            <div class="tkd-w-legend-item"><div class="tkd-w-legend-color" style="background-color: #0056b3;"></div> Pagu</div>
        </div>
        """, unsafe_allow_html=True)

        # --- Kotak Ringkasan Total (dipindahkan ke sini) ---
        summary_html = f"""
        <div class="tkd-w-summary-box">
            <div class="tkd-w-summary-title">Total Dana Transfer ke Daerah (TKD) disalurkan sebesar</div>
            <div class="tkd-w-summary-amount">{format_otomatis(total_realisasi)}</div>
            <div class="tkd-w-summary-pagu">dari total pagu {format_otomatis(total_pagu)}</div>
            <div class="tkd-w-summary-footer">
                <span class="tkd-w-summary-percent-label">Tingkat Realisasi</span>
                <span class="tkd-w-summary-percent-val">{total_persen_realisasi:.2f}%</span>
            </div>
        </div>
        """
        st.markdown(summary_html, unsafe_allow_html=True)

    except Exception as e:
        _tampil_galat("Gagal memproses visualisasi TKD per Wilayah", e)

def display_belanja_negara_chart():
    SHEET_NAME = 'REALISASI BELANJA NEGARA'
    df = get_data(SHEET_NAME)
    if df is None or df.empty: return

    try:
        df['pagu_num'] = df['Pagu (Rp)'].apply(parse_value)
        df['realisasi_num'] = df['Realisasi (Rp)'].apply(parse_value)
        df['persentase'] = (df['realisasi_num'] / df['pagu_num'].replace(0, np.nan) * 100).fillna(0)

        max_val = df['pagu_num'].max()
        if max_val >= 1_000_000_000_000:
            divisor, unit, yaxis_title = 1_000_000_000_000, "T", "dalam Triliun Rupiah"
        else:
            divisor, unit, yaxis_title = 1_000_000_000, "M", "dalam Miliar Rupiah"
        df['pagu_display'] = df['pagu_num'] / divisor
        df['realisasi_display'] = df['realisasi_num'] / divisor

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        fig.add_trace(go.Bar(
            x=_label_aman(df['Kategori']), y=df['pagu_display'], name='Pagu', marker_color='#2962FF',
            text=df['pagu_display'].apply(lambda x: f"<b>{x:,.2f}</b>"),
            textposition='outside',
            textfont=dict(color='black', size=11, family="Arial")
        ), secondary_y=False)

        fig.add_trace(go.Bar(
            x=_label_aman(df['Kategori']), y=df['realisasi_display'], name='Realisasi', marker_color='#FFC107',
            text=df['realisasi_display'].apply(lambda x: f"<b>{x:,.2f}</b>"),
            textposition='outside',
            textfont=dict(color='black', size=11, family="Arial")
        ), secondary_y=False)

        fig.add_trace(go.Scatter(
            x=_label_aman(df['Kategori']), y=df['persentase'], name='Persentase',
            mode='lines+markers',
            line=dict(color='black', width=3),
            marker=dict(color='black', size=8)
        ), secondary_y=True)

        for i, row in df.iterrows():
            fig.add_annotation(
                x=row['Kategori'], y=row['persentase'], text=f"<b>{row['persentase']:.2f}%</b>",
                font=dict(color="black", size=12, family="Arial"),
                showarrow=False, yshift=15, yref="y2"
            )

        # PERUBAHAN: Mengatur warna sumbu, tick, dan judul menjadi hitam
        fig.update_layout(
            barmode='group',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(t=50),
            xaxis=dict(
                tickfont=dict(color='black', size=12),
                linecolor='black'
            ),
            yaxis=dict(
                title=yaxis_title,
                title_font=dict(color='black', size=12),
                tickfont=dict(color='black', size=12),
                linecolor='black'
            ),
            yaxis2=dict(
                title='Persentase (%)',
                title_font=dict(color='black', size=12),
                tickfont=dict(color='black', size=12),
                linecolor='black'
            )
        )

        st.plotly_chart(fig, use_container_width=True)

        total_data = df[df['Kategori'] == 'Belanja Negara'].iloc[0]
        summary_text = (f"Belanja Negara yang dikelola ➔ Realisasi <b>{format_otomatis(total_data['realisasi_num'])}</b> dari Pagu <b>{format_otomatis(total_data['pagu_num'])}</b> ({total_data['persentase']:.2f}%)")
        st.markdown(f'<div style="background-color: #E8F5E9; border-radius: 10px; padding: 15px; text-align: center; margin-top: -20px; position: relative; z-index: 1; border: 1px solid #A5D6A7;"><p style="font-size: 1.1em; color: #1B5E20;">{summary_text}</p></div>', unsafe_allow_html=True)

    except Exception as e:
        _tampil_galat("Gagal memproses data untuk visualisasi Belanja Negara", e)


def display_umi_kur_chart():
    SHEET_NAME = "PENYALURAN PEMBIAYAAN UMi & KUR"
    df = get_data(SHEET_NAME)
    if df is None or df.empty:
        st.warning("Data tidak ditemukan.")
        return

    # --- INJEKSI CSS ---
    # Perubahan: Memperbesar font UMi dan mengubah target warna pada KUR
    st.markdown("""
    <style>
        /* Kartu Ringkasan */
        .summary-card { padding: 18px; border-radius: 10px; text-align: center; margin-bottom: 20px; box-shadow: 0 4px 8px rgba(0,0,0,0.05); }
        .umi-card { background-color: #E7F5FF; border: 1px solid #B3E5FC; }
        .kur-card { background-color: #FFF8E1; border: 1px solid #FFECB3; }
        .summary-title { font-size: 1.1em; font-weight: 600; color: #333; }
        .summary-amount { font-size: 2em; font-weight: 700; color: #0D47A1; margin: 5px 0; }
        .kur-card .summary-amount { color: #FF6F00; }
        .summary-debitur { font-size: 1em; color: #555; }

        /* Visualisasi UMi */
        /* <-- PERUBAHAN: Ukuran font diperbesar --> */
        .umi-item { display: flex; align-items: center; margin-bottom: 15px; font-size: 1.2em; }
        .umi-label { width: 120px; text-align: right; padding-right: 15px; font-weight: 600; color: #333; }
        .umi-bar-container { flex-grow: 1; margin-right: 8px;  }
        .umi-bar {
            height: 35px; /* Sedikit lebih tinggi */
            border-radius: 5px; color: white; display: flex;
            align-items: center; justify-content: center; font-weight: 700; /* Font lebih tebal */
            text-shadow: 1px 1px 1px rgba(0,0,0,0.4); margin: 0 auto;
            font-size: 0.9em; /* Ukuran font di dalam bar disesuaikan */
            padding: 3px; 
        }
        .umi-bar-0 { background: linear-gradient(45deg, #ffc107, #ffca2c); }
        .umi-bar-1 { background: linear-gradient(45deg, #007bff, #3395ff); }
        .umi-bar-2 { background: linear-gradient(45deg, #28a745, #34ce57); }
        .umi-debitur-details {
            width: 150px; /* Sedikit lebih lebar */
            text-align: left; padding-left: 3px;
            font-weight: 600; color: #333; white-space: nowrap;
        }

        /* Visualisasi KUR */
        .kur-item {
            display: flex;
            align-items: center;
            font-size: 1.25em;
            margin-bottom: 18px;
            padding: 10px;
            border-radius: 8px;
            background-color: #f8f9fa;
        }
        .kur-label { width: 140px; text-align: right; padding-right: 15px; font-weight: 700; color: #343a40; }
        
        /* <-- PERUBAHAN: Target pewarnaan diubah ke .kur-amount --> */
        .kur-amount { font-weight: 700; }
        .kur-amount-0 { color: #007bff; } /* Biru */
        .kur-amount-1 { color: #28a745; } /* Hijau */
        .kur-amount-2 { color: #dc3545; } /* Merah */

        .kur-arrow { font-size: 1.5em; color: #6c757d; margin: 0 15px; }
        .kur-debitur { font-weight: 600; color: #343a40; }
    </style>
    """, unsafe_allow_html=True)

    try:
        # Konversi kolom ke numerik
        df['pembiayaan_num'] = df['Jumlah Pembiayaan (Rp)'].apply(parse_value)
        df['debitur_num'] = df['Jumlah Debitur'].apply(parse_value)

        # Pisahkan data UMi dan KUR
        umi_df = df[df['Jenis Pembiayaan'] == 'UMi'].copy()
        kur_df = df[df['Jenis Pembiayaan'] == 'KUR'].copy()

        # Kalkulasi Total
        total_umi_val = umi_df['pembiayaan_num'].sum()
        total_umi_debitur = umi_df['debitur_num'].sum()
        total_kur_val = kur_df['pembiayaan_num'].sum()
        total_kur_debitur = kur_df['debitur_num'].sum()
        max_umi_val = umi_df['pembiayaan_num'].max() if not umi_df.empty else 0

        # --- TAMPILAN UMi ---
        st.subheader("Penyaluran Pembiayaan UMi")
        st.markdown(f"""
        <div class="summary-card umi-card">
            <div class="summary-title">Total Penyaluran UMi</div>
            <div class="summary-amount">{format_otomatis(total_umi_val)}</div>
            <div class="summary-debitur">untuk <b>{int(total_umi_debitur):,}</b> debitur</div>
        </div>
        """, unsafe_allow_html=True)

        for i, row in umi_df.reset_index().iterrows():
            bar_width = (row['pembiayaan_num'] / max_umi_val) * 60 if max_umi_val > 0 else 0
            st.markdown(f"""
            <div class="umi-item">
                <div class="umi-label">{_esc_html(row['Wilayah'])}</div>
                <div class="umi-bar-container">
                    <div class="umi-bar umi-bar-{i % 3}" style="width: {bar_width}%; min-width: 120px;">{format_otomatis(row['pembiayaan_num'])}</div>
                </div>
                <div class="umi-debitur-details">
                    ➔ <b>{int(row['debitur_num']):,}</b> Debitur
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<hr>", unsafe_allow_html=True)

        # --- TAMPILAN KUR ---
        st.subheader("Penyaluran Pembiayaan KUR")
        st.markdown(f"""
        <div class="summary-card kur-card">
            <div class="summary-title">Total Penyaluran KUR</div>
            <div class="summary-amount">{format_otomatis(total_kur_val)}</div>
            <div class="summary-debitur">untuk <b>{int(total_kur_debitur):,}</b> debitur</div>
        </div>
        """, unsafe_allow_html=True)

        for i, row in kur_df.reset_index().iterrows():
            # <-- PERUBAHAN: Class warna dipindahkan dari kur-label ke kur-amount -->
            st.markdown(f"""
            <div class="kur-item">
                <div class="kur-label">{_esc_html(row['Wilayah'])}</div>
                <div class="kur-amount kur-amount-{i % 3}">{format_otomatis(row['pembiayaan_num'])}</div>
                <div class="kur-arrow">➔</div>
                <div class="kur-debitur">{int(row['debitur_num']):,} Debitur</div>
            </div>
            """, unsafe_allow_html=True)

    except Exception as e:
        _tampil_galat("Gagal memproses data untuk visualisasi UMi & KUR", e)


def display_digitalisasi_chart():
    SHEET_NAME = "CAPAIAN DIGITALISASI PEMBAYARAN"
    df = get_data(SHEET_NAME)
    if df is None or df.empty: return

    st.markdown("""
    <style>
        /* TEMA KEMENKEU/DJPB */
        :root {
            --djpb-blue: #03045e;
            --djpb-blue-light: #03045e;
            --djpb-red: #0077b6;
            --djpb-red-light: #0077b6;
            --djpb-gold: #00b4d8;
            --djpb-gold-light: #00b4d8;
            --djpb-green: #90e0ef;
            --djpb-green-light: #90e0ef;
            --djpb-dark: #184e77;
            --djpb-light: #caf0f8;
        }
        
        .digi-card { 
            background-color: white; 
            border-radius: 12px; 
            padding: 20px; 
            border-left: 6px solid; 
            box-shadow: 0 4px 12px rgba(0,0,0,0.05); 
            border: 1px solid #e9ecef; 
            height: 100%; 
            margin-bottom: 20px; 
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        .digi-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 16px rgba(0,0,0,0.1);
        }
        .digi-header { 
            display: flex; 
            align-items: center; 
            margin-bottom: 18px; 
        }
        .digi-icon { 
            font-size: 2.2rem; 
            margin-right: 15px; 
            width: 50px; 
            height: 50px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: var(--djpb-light);
            border-radius: 50%;
            padding: 10px;
        }
        .digi-title { 
            font-size: 1.5rem; 
            font-weight: 800; 
            color: var(--djpb-dark);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .digi-metrics-grid { 
            display: grid; 
            grid-template-columns: 1fr 1fr; 
            gap: 15px; 
        }
        .digi-metric-item { 
            padding: 18px; 
            border-radius: 10px; 
            text-align: center; 
            border: 1px solid #e9ecef;
            transition: all 0.3s ease;
        }
        .digi-metric-item:hover {
            transform: scale(1.02);
        }
        .digi-metric-label { 
            font-size: 1rem; 
            color: #ffffff; 
            margin-bottom: 10px; 
            font-weight: 600;
        }
        .digi-value-container { 
            display: flex; 
            justify-content: center; 
            align-items: baseline; 
            gap: 8px; 
            flex-wrap: wrap; 
        }
        .digi-metric-value { 
            font-size: 1.8rem; 
            font-weight: 800; 
            color: #ffffff; 
            line-height: 1.2; 
        }
        .digi-yoy { 
            font-size: 0.9rem; 
            font-weight: 700; 
            padding: 4px 8px;
            border-radius: 12px;
        }
        .digi-yoy-pos { 
            background-color:#ddf0b2;
            color: #143601;
        }
        .digi-yoy-neg { 
            background-color: #ffe1c8;
            color: #e34234;
        }
        .digi-yoy-zero { 
            background-color: #f2f7f7;
            color: #2b2827;
        }
    </style>
    """, unsafe_allow_html=True)

    def get_yoy_html(yoy_value):
        if yoy_value is None or str(yoy_value).strip().lower() == 'none':
            return ""
        yoy_val = parse_value(yoy_value)
        if yoy_val > 0:
            return f'<div class="digi-yoy digi-yoy-pos">▲ +{abs(yoy_val):.1f}%</div>'
        elif yoy_val < 0:
            return f'<div class="digi-yoy digi-yoy-neg">▼ {abs(yoy_val):.1f}%</div>'
        else:
            return f'<div class="digi-yoy digi-yoy-zero">▬ 0.0%</div>'

    try:
        df['nilai_transaksi_num'] = df['Nilai Transaksi (Rp)'].apply(parse_value)
        df['jumlah_transaksi_num'] = df['Jumlah Transaksi'].apply(parse_value)

        platforms = {
            'digipay': {
                'name': 'DIGIPAY', 
                'color': 'var(--djpb-blue)', 
                'icon': '📱',
                'box_colors': [
                    'var(--djpb-blue)',    # SATKER - Biru
                    'var(--djpb-red-light)',    # VENDOR - Merah
                    'var(--djpb-gold-light)',   # TRANSAKSI - Emas
                    'var(--djpb-green-light)'   # NILAI TRANSAKSI - Hijau
                ]
            },
            'KKP': {
                'name': 'KARTU KREDIT PEMERINTAH', 
                'color': 'var(--djpb-gold)', 
                'icon': '💳',
                'box_colors': [
                    'var(--djpb-gold-light)',  # SATKER PENGGUNA - Emas
                    'var(--djpb-green-light)',    # NILAI TRANSAKSI - Merah
                    'var(--djpb-blue-light)',   # (Jika ada metrik tambahan) - Biru
                    'var(--djpb-green-light)'   # (Jika ada metrik tambahan) - Hijau
                ]
            },
            'CMS': {
                'name': 'CASH MANAGEMENT SYSTEM', 
                'color': 'var(--djpb-green)', 
                'icon': '🖥️',
                'box_colors': [
                    'var(--djpb-red-light)',  # SATKER PENGGUNA - Hijau
                    'var(--djpb-blue-light)',   # NILAI TRANSAKSI - Biru
                    'var(--djpb-red-light)',    # (Jika ada metrik tambahan) - Merah
                    'var(--djpb-gold-light)'    # (Jika ada metrik tambahan) - Emas
                ]
            }
        }

        for platform_key, data in platforms.items():
            platform_df = df[df['Platform'] == platform_key]

            if not platform_df.empty:
                row = platform_df.iloc[0]
                metrik_values = re.findall(r'\d+', str(row['Metrik Utama']))
                yoy_nilai_html = get_yoy_html(row['Pertumbuhan YoY (%)'])

                card_html = f'<div class="digi-card" style="border-left-color: {data["color"]};">'
                card_html += f'<div class="digi-header"><div class="digi-icon">{data["icon"]}</div><div class="digi-title">{data["name"]}</div></div>'
                card_html += '<div class="digi-metrics-grid">'

                if platform_key == 'digipay' and len(metrik_values) >= 2:
                    card_html += f"""
                        <div class="digi-metric-item" style="background-color: {data['box_colors'][0]};">
                            <div class="digi-metric-label">SATKER</div>
                            <div class="digi-metric-value">{metrik_values[0]}</div>
                        </div>
                        <div class="digi-metric-item" style="background-color: {data['box_colors'][1]};">
                            <div class="digi-metric-label">VENDOR</div>
                            <div class="digi-metric-value">{metrik_values[1]}</div>
                        </div>
                        <div class="digi-metric-item" style="background-color: {data['box_colors'][2]};">
                            <div class="digi-metric-label">TRANSAKSI</div>
                            <div class="digi-metric-value">{int(row['jumlah_transaksi_num']):,}</div>
                        </div>
                        <div class="digi-metric-item" style="background-color: {data['box_colors'][3]};">
                            <div class="digi-metric-label">NILAI TRANSAKSI</div>
                            <div class="digi-value-container">
                                <div class="digi-metric-value">{format_otomatis(row['nilai_transaksi_num'])}</div>
                                {yoy_nilai_html}
                            </div>
                        </div>
                    """
                elif len(metrik_values) >= 2: # Untuk KKP dan CMS
                    card_html += f"""
                        <div class="digi-metric-item" style="background-color: {data['box_colors'][0]};">
                            <div class="digi-metric-label">SATKER PENGGUNA</div>
                            <div class="digi-metric-value">{metrik_values[0]} DARI {metrik_values[1]}</div>
                        </div>
                        <div class="digi-metric-item" style="background-color: {data['box_colors'][1]};">
                            <div class="digi-metric-label">NILAI TRANSAKSI</div>
                            <div class="digi-value-container">
                                <div class="digi-metric-value">{format_otomatis(row['nilai_transaksi_num'])}</div>
                                {yoy_nilai_html}
                            </div>
                        </div>
                    """
                card_html += '</div></div>'
                st.markdown(card_html, unsafe_allow_html=True)
    except Exception as e:
        _tampil_galat("GAGAL MEMPROSES DATA DIGITALISASI", e)

def generate_press_release():
    """
    FUNGSI YANG DIPERBARUI:
    Menghasilkan siaran pers detail dengan mengadopsi logika terstruktur
    dari class APBNSheetWisePressRelease.
    """
    press_sections = []
    today = "Rabu, 23 Juli 2025"

    # --- 1. BAGIAN PENDAPATAN ---
    pendapatan_df = get_data('KINERJA PENDAPATAN APBN')
    if not pendapatan_df.empty:
        try:
            pendapatan_df['anggaran_num'] = pendapatan_df['anggaran (Rp)'].apply(parse_value)

            press_sections.append("## 1. KINERJA PENDAPATAN NEGARA\n---\n")
            # --- Main Categories ---
            penerimaan_dalam_negeri = pendapatan_df[pendapatan_df['kategori'] == 'Penerimaan Dalam Negeri'].iloc[0]
            perpajakan = pendapatan_df[pendapatan_df['kategori'] == 'Penerimaan Perpajakan'].iloc[0]
            pnbp = pendapatan_df[pendapatan_df['kategori'] == 'Penerimaan Negara Bukan Pajak'].iloc[0]

            # --- Total Pendapatan ---
            press_sections.append(
                f"**Total Pendapatan Negara** mencapai **{format_otomatis(penerimaan_dalam_negeri['anggaran_num'])}**."
            )

            # --- Perpajakan Detail ---
            press_sections.append("\n### **Penerimaan Perpajakan**")
            press_sections.append(
                f"- Kontribusi total: **{format_otomatis(perpajakan['anggaran_num'])}**"
            )

            pajak_dalam_negeri = pendapatan_df[pendapatan_df['kategori'] == 'Pajak Dalam Negeri'].iloc[0]
            pajak_perdagangan = pendapatan_df[pendapatan_df['kategori'] == 'Pajak Perdagangan Internasional'].iloc[0]

            press_sections.append("  - Rincian:")
            press_sections.append(
                f"    - **Pajak Dalam Negeri**: {format_otomatis(pajak_dalam_negeri['anggaran_num'])}"
            )
            press_sections.append(
                f"    - **Pajak Perdagangan Internasional**: {format_otomatis(pajak_perdagangan['anggaran_num'])}"
            )

            # --- PNBP Detail ---
            press_sections.append("\n### **Penerimaan Negara Bukan Pajak (PNBP)**")
            press_sections.append(
                f"- Kontribusi total: **{format_otomatis(pnbp['anggaran_num'])}**"
            )

            pnbp_lainnya = pendapatan_df[pendapatan_df['kategori'] == 'PNBP Lainnya'].iloc[0]
            pendapatan_blu = pendapatan_df[pendapatan_df['kategori'] == 'Pendapatan BLU'].iloc[0]

            press_sections.append("  - Rincian:")
            press_sections.append(
                f"    - **PNBP Lainnya**: {format_otomatis(pnbp_lainnya['anggaran_num'])}"
            )
            press_sections.append(
                f"    - **Pendapatan BLU**: {format_otomatis(pendapatan_blu['anggaran_num'])}"
            )

            # --- Analysis Commentary ---
            press_sections.append("\n### **Analisis**")
            # Bagian analisis YoY dihapus
            press_sections.append("- Kinerja pendapatan negara yang solid menjadi penopang utama APBN.")


        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data pendapatan**: {str(e)}")


    # --- 2. BAGIAN BELANJA KL---
    belanja_df = get_data('REALISASI BELANJA KL')
    if not belanja_df.empty:
        try:
            # --- Data Processing ---
            belanja_df['pagu_num'] = belanja_df['Pagu (Rp)'].apply(parse_value)
            belanja_df['realisasi_num'] = belanja_df['Realisasi (Rp)'].apply(parse_value)
            belanja_df['persentase'] = (belanja_df['realisasi_num'] / belanja_df['pagu_num'].replace(0, np.nan) * 100).fillna(0)
            belanja_df['yoy_num'] = belanja_df['%yoy'].apply(parse_value)

            press_sections.append("## 2. REALISASI BELANJA K/L\n---\n")

            # --- Total Belanja ---
            total_pagu = belanja_df['pagu_num'].sum()
            total_realisasi = belanja_df['realisasi_num'].sum()
            total_persen = (total_realisasi / total_pagu * 100) if total_pagu > 0 else 0

            press_sections.append(
                f"**Total Belanja K/L** telah mencapai realisasi **{format_otomatis(total_realisasi)}** "
                f"({total_persen:.2f}% dari pagu {format_otomatis(total_pagu)})."
            )

            # --- Detail per Jenis Belanja ---
            press_sections.append("\n### **Rincian Realisasi per Jenis Belanja**")

            for _, row in belanja_df.iterrows():
                trend_icon = "↑" if row['yoy_num'] >= 0 else "↓"
                press_sections.append(
                    f"- **{row['Jenis Belanja']}**:\n"
                    f"  - Realisasi: {format_otomatis(row['realisasi_num'])} ({row['persentase']:.2f}% dari pagu)\n"
                    f"  - YoY: {abs(row['yoy_num']):.2f}% {trend_icon} "
                    f"({'naik' if row['yoy_num'] >= 0 else 'turun'})"
                )

            # --- Analisis Kinerja ---
            press_sections.append("\n### **Analisis Kinerja**")

            # Analisis capaian realisasi
            if total_persen > 75:
                press_sections.append("- Secara keseluruhan, realisasi belanja menunjukkan penyerapan anggaran yang baik.")
            elif total_persen > 50:
                press_sections.append("- Realisasi belanja cukup namun masih perlu optimalisasi.")
            else:
                press_sections.append("- Terdapat tantangan serius dalam penyerapan anggaran.")

            # Highlight performa terbaik dan terburuk
            max_real = belanja_df.loc[belanja_df['persentase'].idxmax()]
            min_real = belanja_df.loc[belanja_df['persentase'].idxmin()]

            press_sections.append(
                f"\n- **Penyerapan Tertinggi**: {max_real['Jenis Belanja']} ({max_real['persentase']:.2f}%)\n"
                f"- **Penyerapan Terendah**: {min_real['Jenis Belanja']} ({min_real['persentase']:.2f}%)"
            )

            # Analisis tren pertumbuhan
            growing = belanja_df[belanja_df['yoy_num'] > 0]
            declining = belanja_df[belanja_df['yoy_num'] < 0]

            if not growing.empty:
                press_sections.append("\n**Jenis Belanja yang Tumbuh**:")
                for _, row in growing.iterrows():
                    press_sections.append(f"- {row['Jenis Belanja']} (+{row['yoy_num']:.2f}%)")

            if not declining.empty:
                press_sections.append("\n**Jenis Belanja yang Menurun**:")
                for _, row in declining.iterrows():
                    press_sections.append(f"- {row['Jenis Belanja']} ({row['yoy_num']:.2f}%)")

        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data belanja**: {str(e)}")

 # --- 3. BAGIAN TRANSFER KE DAERAH ---
    tkd_df = get_data('CAPAIAN PENYALURAN TKD')
    tkd_wilayah_df = get_data('CAPAIAN PENYALURAN TKD WILAYAH')

    if not tkd_df.empty and not tkd_wilayah_df.empty:
        try:
            # --- Data Processing ---
            # Proses data jenis dana
            tkd_df['pagu_num'] = tkd_df['Pagu (Rp)'].apply(parse_value)
            tkd_df['realisasi_num'] = tkd_df['Realisasi (Rp)'].apply(parse_value)
            tkd_df['persentase'] = (tkd_df['realisasi_num'] / tkd_df['pagu_num'].replace(0, np.nan) * 100).fillna(0)

            press_sections.append("## 3. PENYALURAN TRANSFER KE DAERAH (TKD)\n---\n")
            # Proses data wilayah
            tkd_wilayah_df['pagu_num'] = tkd_wilayah_df['PAGU'].apply(parse_value)
            tkd_wilayah_df['realisasi_num'] = tkd_wilayah_df['REALISASI'].apply(parse_value)
            tkd_wilayah_df['persentase'] = (tkd_wilayah_df['realisasi_num'] / tkd_wilayah_df['pagu_num'].replace(0, np.nan) * 100).fillna(0)

            # --- Total TKD ---
            total_pagu = tkd_df['pagu_num'].sum()
            total_realisasi = tkd_df['realisasi_num'].sum()
            total_persen = (total_realisasi / total_pagu * 100) if total_pagu > 0 else 0

            press_sections.append(
                f"**Total Transfer ke Daerah** yang telah disalurkan mencapai "
                f"**{format_otomatis(total_realisasi)}** ({total_persen:.2f}% dari pagu "
                f"{format_otomatis(total_pagu)})."
            )

            # --- Analisis per Jenis Dana ---
            press_sections.append("\n### **Analisis Penyaluran per Jenis Dana**")

            # Urutkan dari realisasi terbesar
            tkd_sorted = tkd_df.sort_values('realisasi_num', ascending=False)

            for _, row in tkd_sorted.iterrows():
                press_sections.append(
                    f"- **{row['Jenis Dana']}**: "
                    f"{format_otomatis(row['realisasi_num'])} "
                    f"({row['persentase']:.2f}% dari pagu)"
                )

            # Highlight 3 jenis dana dengan realisasi tertinggi
            top3 = tkd_sorted.head(3)
            press_sections.append("\n**Top 3 Dana dengan Realisasi Tertinggi**:")
            for i, (_, row) in enumerate(top3.iterrows(), 1):
                press_sections.append(
                    f"{i}. **{row['Jenis Dana']}**: "
                    f"{format_otomatis(row['realisasi_num'])} "
                    f"({row['persentase']:.2f}%)"
                )

            # --- Analisis per Wilayah (Diganti dari tabel menjadi narasi) ---
            press_sections.append("\n### **Distribusi per Wilayah**")

            # Urutkan berdasarkan persentase tertinggi
            tkd_wilayah_sorted = tkd_wilayah_df.sort_values('persentase', ascending=False)

            press_sections.append("\nPenyaluran dana per wilayah adalah sebagai berikut:")
            for _, row in tkd_wilayah_sorted.iterrows():
                press_sections.append(
                    f"- **{row['WILAYAH']}** mencatat realisasi sebesar **{format_otomatis(row['realisasi_num'])}**, "
                    f"atau mencapai **{row['persentase']:.2f}%** dari pagu."
                )

            # Highlight wilayah terbaik dan terburuk
            best_wilayah = tkd_wilayah_sorted.iloc[0]
            worst_wilayah = tkd_wilayah_sorted.iloc[-1]

            press_sections.append("\n**Kinerja Wilayah:**")
            press_sections.append(
                f"- **Wilayah Terbaik**: **{best_wilayah['WILAYAH']}** dengan penyerapan "
                f"**{best_wilayah['persentase']:.2f}%**."
            )
            press_sections.append(
                f"- **Wilayah Terendah**: **{worst_wilayah['WILAYAH']}** dengan penyerapan "
                f"**{worst_wilayah['persentase']:.2f}%**."
            )

            # --- Analisis Kinerja ---
            press_sections.append("\n### **Analisis Kinerja**")

            avg_penyerapan = tkd_df['persentase'].mean()
            if avg_penyerapan > 60:
                press_sections.append("- Rata-rata penyaluran TKD menunjukkan kinerja yang baik.")
            elif avg_penyerapan > 30:
                press_sections.append("- Penyaluran TKD masih perlu ditingkatkan.")
            else:
                press_sections.append("- Terdapat kendala serius dalam penyaluran TKD.")

            if (tkd_wilayah_df['persentase'] < 30).any():
                press_sections.append("- Beberapa wilayah mengalami keterlambatan penyerapan yang signifikan.")

        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data TKD**: {str(e)}")


    # --- 4. BAGIAN BELANJA NEGARA ---
    belanja_n_df = get_data('REALISASI BELANJA NEGARA')
    if not belanja_n_df.empty:
        try:
            # --- Data Processing ---
            belanja_n_df['pagu_num'] = belanja_n_df['Pagu (Rp)'].apply(parse_value)
            belanja_n_df['realisasi_num'] = belanja_n_df['Realisasi (Rp)'].apply(parse_value)
            belanja_n_df['persentase'] = (belanja_n_df['realisasi_num'] / belanja_n_df['pagu_num'].replace(0, np.nan) * 100).fillna(0)

            press_sections.append("## 4. REALISASI BELANJA NEGARA\n---\n")

            # --- Total Belanja Negara ---
            total = belanja_n_df[belanja_n_df['Kategori'] == 'Belanja Negara'].iloc[0]
            press_sections.append(
                f"**Total Belanja Negara** telah mencapai realisasi **{format_otomatis(total['realisasi_num'])}** "
                f"({total['persentase']:.2f}% dari pagu {format_otomatis(total['pagu_num'])})."
            )

            # --- Belanja K/L ---
            kl = belanja_n_df[belanja_n_df['Kategori'] == 'Belanja K/L'].iloc[0]
            press_sections.append("\n### **Belanja Kementerian/Lembaga**")
            press_sections.append(
                f"- Realisasi: **{format_otomatis(kl['realisasi_num'])}** "
                f"({kl['persentase']:.2f}% dari pagu)"
            )

            # --- Transfer ke Daerah ---
            tkd = belanja_n_df[belanja_n_df['Kategori'] == 'Transfer ke Daerah'].iloc[0]
            press_sections.append("\n### **Transfer ke Daerah**")
            press_sections.append(
                f"- Realisasi: **{format_otomatis(tkd['realisasi_num'])}** "
                f"({tkd['persentase']:.2f}% dari pagu)"
            )

            # --- Analisis Komparatif ---
            press_sections.append("\n### **Analisis Komparatif**")

            # Hitung kontribusi masing-masing komponen
            kontrib_kl = (kl['realisasi_num'] / total['realisasi_num']) * 100
            kontrib_tkd = (tkd['realisasi_num'] / total['realisasi_num']) * 100

            press_sections.append(
                f"- Kontribusi Belanja K/L: {kontrib_kl:.2f}% dari total realisasi\n"
                f"- Kontribusi Transfer ke Daerah: {kontrib_tkd:.2f}% dari total realisasi"
            )

            # --- Analisis Kinerja ---
            press_sections.append("\n### **Evaluasi Kinerja**")

            if total['persentase'] > 75:
                press_sections.append("- Secara keseluruhan, penyerapan anggaran menunjukkan kinerja yang baik.")
            elif total['persentase'] > 50:
                press_sections.append("- Capaian realisasi cukup namun masih perlu optimalisasi.")
            else:
                press_sections.append("- Terdapat tantangan serius dalam penyerapan anggaran.")

            if kl['persentase'] < tkd['persentase']:
                press_sections.append("- Penyerapan Transfer ke Daerah lebih baik dibanding Belanja K/L.")
            else:
                press_sections.append("- Belanja K/L menunjukkan penyerapan yang lebih baik.")

            # --- Rekomendasi ---
            press_sections.append("\n### **Rekomendasi**")
            if kl['persentase'] < 50:
                press_sections.append("- Perlu percepatan realisasi belanja di Kementerian/Lembaga.")
            if tkd['persentase'] < 50:
                press_sections.append("- Perlu evaluasi proses penyaluran Transfer ke Daerah.")

        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data belanja negara**: {str(e)}")


    # --- 5. BAGIAN PEMBIAYAAN ---
    pembiayaan_df = get_data('PENYALURAN PEMBIAYAAN UMi & KUR')
    if not pembiayaan_df.empty:
        try:
            # --- Data Processing ---
            pembiayaan_df['pembiayaan_num'] = pembiayaan_df['Jumlah Pembiayaan (Rp)'].apply(parse_value)
            pembiayaan_df['debitur_num'] = pembiayaan_df['Jumlah Debitur'].apply(parse_value)

            press_sections.append("## 5. PENYALURAN PEMBIAYAAN UMi & KUR\n---\n")

            # --- Total Pembiayaan ---
            total_umi = pembiayaan_df[pembiayaan_df['Jenis Pembiayaan'] == 'UMi']['pembiayaan_num'].sum()
            total_kur = pembiayaan_df[pembiayaan_df['Jenis Pembiayaan'] == 'KUR']['pembiayaan_num'].sum()
            total_all = total_umi + total_kur

            total_debitur_umi = pembiayaan_df[pembiayaan_df['Jenis Pembiayaan'] == 'UMi']['debitur_num'].sum()
            total_debitur_kur = pembiayaan_df[pembiayaan_df['Jenis Pembiayaan'] == 'KUR']['debitur_num'].sum()
            total_debitur_all = total_debitur_umi + total_debitur_kur

            press_sections.append(
                f"**Total Pembiayaan UMKM** yang telah disalurkan mencapai **{format_otomatis(total_all)}** "
                f"kepada **{int(total_debitur_all):,} debitur**."
            )

            # --- UMi Detail ---
            press_sections.append("\n### **Pembiayaan Ultra Mikro (UMi)**")
            press_sections.append(
                f"- Total penyaluran: **{format_otomatis(total_umi)}** ({total_umi/total_all*100:.1f}% dari total)\n"
                f"- Jumlah debitur: **{int(total_debitur_umi):,}** ({total_debitur_umi/total_debitur_all*100:.1f}% dari total)"
            )

            # Detail per wilayah UMi
            umi_wilayah = pembiayaan_df[pembiayaan_df['Jenis Pembiayaan'] == 'UMi']
            if not umi_wilayah.empty:
                press_sections.append("\n  **Penyaluran per Wilayah**:")
                for _, row in umi_wilayah.iterrows():
                    avg_per_debitur = row['pembiayaan_num'] / row['debitur_num'] if row['debitur_num'] > 0 else 0
                    press_sections.append(
                        f"  - **{row['Wilayah']}**: {format_otomatis(row['pembiayaan_num'])} "
                        f"(kepada {int(row['debitur_num']):,} debitur, "
                        f"rata-rata {format_otomatis(avg_per_debitur)}/debitur)"
                    )

            # --- KUR Detail ---
            press_sections.append("\n### **Kredit Usaha Rakyat (KUR)**")
            press_sections.append(
                f"- Total penyaluran: **{format_otomatis(total_kur)}** ({total_kur/total_all*100:.1f}% dari total)\n"
                f"- Jumlah debitur: **{int(total_debitur_kur):,}** ({total_debitur_kur/total_debitur_all*100:.1f}% dari total)"
            )

            # Detail per wilayah KUR
            kur_wilayah = pembiayaan_df[pembiayaan_df['Jenis Pembiayaan'] == 'KUR']
            if not kur_wilayah.empty:
                press_sections.append("\n  **Penyaluran per Wilayah**:")
                for _, row in kur_wilayah.iterrows():
                    avg_per_debitur = row['pembiayaan_num'] / row['debitur_num'] if row['debitur_num'] > 0 else 0
                    press_sections.append(
                        f"  - **{row['Wilayah']}**: {format_otomatis(row['pembiayaan_num'])} "
                        f"(kepada {int(row['debitur_num']):,} debitur, "
                        f"rata-rata {format_otomatis(avg_per_debitur)}/debitur)"
                    )

            # --- Analisis Komparatif ---
            press_sections.append("\n### **Analisis Komparatif**")


            # Wilayah dengan penyaluran tertinggi
            max_umi = umi_wilayah.loc[umi_wilayah['pembiayaan_num'].idxmax()] if not umi_wilayah.empty else None
            max_kur = kur_wilayah.loc[kur_wilayah['pembiayaan_num'].idxmax()] if not kur_wilayah.empty else None

            if max_umi is not None:
                press_sections.append(f"\n- **Wilayah penyaluran UMi terbesar**: {max_umi['Wilayah']} ({format_otomatis(max_umi['pembiayaan_num'])})")
            if max_kur is not None:
                press_sections.append(f"- **Wilayah penyaluran KUR terbesar**: {max_kur['Wilayah']} ({format_otomatis(max_kur['pembiayaan_num'])})")

        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data pembiayaan**: {str(e)}")


    # --- 6. BAGIAN KOPDES & MBG ---
    kopdes_df = get_data('KOPDES')
    mbg_df = get_data('MBG')

    if not kopdes_df.empty and not mbg_df.empty:
        try:
            # Proses data KOPDES
            kopdes_df['total_desa'] = kopdes_df['total_desa'].apply(parse_value)
            kopdes_df['terbentuk'] = kopdes_df['terbentuk'].apply(parse_value)
            kopdes_df['persentase'] = (kopdes_df['terbentuk'] / kopdes_df['total_desa'].replace(0, np.nan) * 100).fillna(0)

            # Proses data MBG
            mbg_df['penerima'] = mbg_df['penerima'].apply(parse_value)
            mbg_df['persentase'] = mbg_df['persentase'].apply(parse_value)

            # Hitung total
            total_desa = int(kopdes_df['total_desa'].sum())
            total_terbentuk = int(kopdes_df['terbentuk'].sum())
            total_penerima_mbg = int(mbg_df['penerima'].sum())
            overall_kopdes_percentage = (total_terbentuk / total_desa * 100) if total_desa > 0 else 0

            press_sections.append("## 6. CAPAIAN KOPDES & MBG\n---\n")

            # --- Ringkasan Utama ---
            press_sections.append(
                f"**Pembentukan KOPDES** telah mencapai **{total_terbentuk:,} desa** dari total **{total_desa:,} desa** "
                f"di wilayah kerja (**{overall_kopdes_percentage:.0f}%**). Sementara itu, "
                f"**Program MBG** telah menjangkau **{total_penerima_mbg:,} penerima** manfaat."
            )

            # --- Detail KOPDES ---
            press_sections.append("\n### **Detail Pembentukan KOPDES**")
            for _, row in kopdes_df.sort_values(by='PEMDA').iterrows():
                press_sections.append(
                    f"- **{row['PEMDA']}**: {int(row['terbentuk']):,} desa "
                    f"(**{row['persentase']:.0f}%** dari total {int(row['total_desa']):,} desa)"
                )

            # --- Detail MBG ---
            press_sections.append("\n### **Detail Penerima MBG**")
            for _, row in mbg_df.sort_values(by='PEMDA').iterrows():
                press_sections.append(
                    f"- **{row['PEMDA']}**: {int(row['penerima']):,} penerima "
                    f"(**{row['persentase']:.2f}%** dari total penerima MBG se-Provinsi Aceh)"
                )

            # --- Analisis Kinerja ---
            press_sections.append("\n### **Analisis Kinerja**")

            # Highlight wilayah dengan pencapaian terbaik
            best_mbg = mbg_df.loc[mbg_df['persentase'].idxmax()]
            press_sections.append(
                f"\n- **Wilayah dengan penyerapan MBG tertinggi**: "
                f"{best_mbg['PEMDA']} ({best_mbg['persentase']:.2f}%)"
            )

        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data KOPDES & MBG**: {str(e)}")

    # --- 7. BAGIAN DIGITALISASI ---
    digital_df = get_data('CAPAIAN DIGITALISASI PEMBAYARAN')
    if not digital_df.empty:
        try:
            # --- Data Processing ---
            digital_df['nilai_num'] = digital_df['Nilai Transaksi (Rp)'].apply(parse_value)
            digital_df['yoy_num'] = digital_df['Pertumbuhan YoY (%)'].apply(parse_value)

            press_sections.append("## 7. CAPAIAN DIGITALISASI PEMBAYARAN\n---\n")
            # --- Total Digitalisasi ---
            total_transaksi = digital_df['Jumlah Transaksi'].sum() if 'Jumlah Transaksi' in digital_df.columns else None
            total_nilai = digital_df['nilai_num'].sum()

            press_sections.append(
                f"**Total Nilai Transaksi Digital** mencapai **{format_otomatis(total_nilai)}**"
            )
            if total_transaksi is not None:
                press_sections[-1] += f" dari **{int(total_transaksi):,} transaksi**."

            # --- Detail per Platform ---
            press_sections.append("\n### **Analisis per Platform Digital**")

            for _, row in digital_df.iterrows():
                platform_info = [
                    f"\n**{row['Platform'].upper()}**:",
                    f"- {row['Metrik Utama']}",
                ]

                if pd.notna(row['Jumlah Transaksi']) and row['Jumlah Transaksi'] != '-':
                    platform_info.append(f"- Jumlah transaksi: {int(row['Jumlah Transaksi']):,}")

                platform_info.append(f"- Nilai transaksi: {format_otomatis(row['nilai_num'])}")

                trend = "↑" if row['yoy_num'] >= 0 else "↓"
                platform_info.append(
                    f"- Pertumbuhan YoY: {abs(row['yoy_num']):.2f}% {trend} "
                    f"({'naik' if row['yoy_num'] >= 0 else 'turun'})"
                )

                press_sections.append("\n".join(platform_info))

            # --- Analisis Kinerja ---
            press_sections.append("\n### **Analisis Kinerja**")

            # Platform dengan nilai transaksi tertinggi
            max_platform = digital_df.loc[digital_df['nilai_num'].idxmax()]
            press_sections.append(
                f"- Platform dominan: **{max_platform['Platform']}** "
                f"(kontribusi {max_platform['nilai_num']/total_nilai*100:.1f}% dari total)."
            )

            # Platform dengan pertumbuhan terbaik
            growing = digital_df[digital_df['yoy_num'] > 0]
            if not growing.empty:
                press_sections.append("\n**Platform dengan Pertumbuhan Positif**:")
                for _, row in growing.iterrows():
                    press_sections.append(f"- {row['Platform']} (+{row['yoy_num']:.2f}%)")

            # Platform dengan penurunan
            declining = digital_df[digital_df['yoy_num'] < 0]
            if not declining.empty:
                press_sections.append("\n**Platform yang Mengalami Penurunan**:")
                for _, row in declining.iterrows():
                    press_sections.append(
                        f"- {row['Platform']} ({row['yoy_num']:.2f}%) "
                        f"{'*perlu evaluasi*' if row['yoy_num'] < -30 else ''}"
                    )

        except Exception as e:
            press_sections.append(f"\n**Gagal memproses data digitalisasi**: {str(e)}")

    # --- GABUNGKAN SEMUA BAGIAN ---
    if press_sections:
        # Note: Markdown does not support text color like yellow.
        # The title is formatted as a large header instead.
        header = ["<font color='grey'>---</font>"]

        final_report = header + press_sections
        return "\n\n".join(final_report)


def display_kopdes_mbg_chart():
    """
    PERUBAHAN TERBARU:
    - Warna angka (bukan nama PEMDA) yang berbeda untuk tiap daerah
    - Format jumlah KOPDES tanpa garis miring (/)
    - Teks diperbesar dan ditebalkan
    - Kolom total MBG dihapus persentasenya
    - Jarak dan alignment diperbaiki
    """
    # --- Memuat Data dari Google Sheets ---
    try:
        kopdes_df = get_data('KOPDES')
        mbg_df = get_data('MBG')

        if kopdes_df is None or kopdes_df.empty or mbg_df is None or mbg_df.empty:
            st.warning("Data untuk KOPDES atau MBG tidak ditemukan/kosong. Visualisasi dilewati.")
            return
    except Exception as e:
        _tampil_galat("Gagal memuat data awal untuk KOPDES/MBG", e)
        return

    # --- Injeksi CSS untuk Styling Final ---
    st.markdown("""
    <style>
        /* Palet Warna */
        :root {
            --djpb-blue-dark: #005FAC;
            --djpb-blue-medium: #1E488F;
            --djpb-blue-light: #EFF5FC;
            --djpb-gold: #FFD700;
            --djpb-gold-light: #FFF9E6;
            --text-dark: #212529;
            --text-light: #FFFFFF;
            --border-color: #DEE2E6;
            
            /* Warna angka untuk tiap daerah */
            --num-lhokseumawe: #4E79A7;
            --num-bireuen: #F28E2B;
            --num-aceh-utara: #E15759;
        }

        /* Container Kartu */
        .summary-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 25px;
            margin-bottom: 30px;
        }

        /* Kartu Statistik */
        .summary-card-v5 {
            background-color: var(--djpb-blue-dark);
            color: var(--text-light);
            padding: 25px;
            border-radius: 15px;
            border: 2px solid var(--djpb-gold);
            box-shadow: 0 6px 20px rgba(10, 42, 94, 0.3);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        .summary-card-v5:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(10, 42, 94, 0.4);
        }
        .summary-header-v5 {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 8px;
            margin-bottom: 15px;
            text-align: center;
        }
        .summary-title-v5 {
            font-size: 1.3em;
            font-weight: 700;
            letter-spacing: 0.5px;
        }
        .summary-icon-v5 {
            font-size: 1.8em;
            opacity: 0.9;
            margin-bottom: 5px;
        }
        /* Angka besar dengan warna emas */
        .summary-value-v5 {
            font-size: 3.5em;
            font-weight: 900;
            color: var(--djpb-gold);
            line-height: 1;
            margin: 15px 0;
            text-align: center;
        }
        .summary-footer-v5 {
            margin-top: 10px;
            font-size: 1em;
            font-weight: 500;
            opacity: 0.9;
            text-align: center;
        }
        .progress-container-v5 {
            background-color: rgba(255, 255, 255, 0.15);
            border-radius: 10px;
            height: 8px;
            margin-top: 12px;
            overflow: hidden;
        }
        .progress-bar-v5 {
            background-color: var(--djpb-gold);
            height: 100%;
            border-radius: 10px;
        }

        /* Desain Detail Section */
        .data-section-v5 {
            background-color: #FFFFFF;
            border: 1px solid var(--border-color);
            border-radius: 15px;
            padding: 25px;
            margin-top: 25px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        }
        .data-title-v5 {
            font-size: 1.7em;
            font-weight: 800;
            color: var(--djpb-blue-dark);
            text-align: center;
            margin-bottom: 25px;
            border-bottom: 3px solid var(--djpb-gold);
            padding-bottom: 15px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        /* Grid layout untuk detail data */
        .data-row-v5 {
            display: grid;
            grid-template-columns: 2fr 1.5fr 1fr;
            gap: 15px;
            align-items: center;
            padding: 18px 10px;
            border-bottom: 1px solid var(--djpb-blue-light);
        }
        .data-row-v5:last-of-type { border-bottom: none; }
        .total-row-v5 {
            background-color: var(--djpb-blue-light);
            border-top: 2px solid var(--djpb-blue-medium);
            font-weight: 700;
            color: var(--djpb-blue-dark);
            border-radius: 0 0 10px 10px;
        }
        /* Teks lebih besar dan tebal */
        .pemda-name-v5 { 
            font-weight: 700; 
            font-size: 1.2em;
            letter-spacing: 0.3px;
            color: var(--djpb-blue-medium);
        }
        
        /* Warna angka untuk tiap daerah */
        .num-lhokseumawe { color: var(--num-lhokseumawe); }
        .num-bireuen { color: var(--num-bireuen); }
        .num-aceh-utara { color: var(--num-aceh-utara); }
        
        .data-value-v5 { 
            text-align: right; 
            font-family: "Consolas", "Menlo", monospace; 
            font-size: 1.3em; 
            font-weight: 700;
        }
        .percentage-v5 { 
            text-align: center; 
            font-weight: 800; 
            padding: 8px 12px; 
            border-radius: 20px; 
            color: var(--text-dark); 
            font-size: 1.1em; 
        }
        .p-high { background-color: #A8D5BA; }
        .p-mid { background-color: #FEEFB3; }
        .p-low { background-color: #F5C6CB; }
        .p-100 { background-color: #B4D7F5; color: var(--djpb-blue-dark); }
    </style>
    """, unsafe_allow_html=True)

    try:
        # --- Proses dan Kalkulasi Data ---
        kopdes_df['total_desa'] = kopdes_df['total_desa'].apply(parse_value)
        kopdes_df['terbentuk'] = kopdes_df['terbentuk'].apply(parse_value)
        kopdes_df['persentase'] = (kopdes_df['terbentuk'] / kopdes_df['total_desa'].replace(0, np.nan) * 100).fillna(0)

        mbg_df['penerima'] = mbg_df['penerima'].apply(parse_value)
        mbg_df['persentase'] = mbg_df['persentase'].apply(parse_value)

        total_desa = int(kopdes_df['total_desa'].sum())
        total_terbentuk = int(kopdes_df['terbentuk'].sum())
        total_penerima_mbg = int(mbg_df['penerima'].sum())
        overall_kopdes_percentage = (total_terbentuk / total_desa * 100) if total_desa > 0 else 0

        # --- Tampilan Visualisasi Baru ---
        st.markdown('<div class="summary-container">', unsafe_allow_html=True)
        
        # Kartu Total Desa
        st.markdown(f"""
            <div class="summary-card-v5">
                <div class="summary-header-v5">
                    <span class="summary-title-v5">TOTAL DESA</span>
                </div>
                <div class="summary-value-v5">{total_desa:,}</div>
            </div>
        """, unsafe_allow_html=True)
        
        # Kartu KOPDES Terbentuk
        st.markdown(f"""
            <div class="summary-card-v5">
                <div class="summary-header-v5">
                    <span class="summary-title-v5">Desa Yang Telah Mendirikan Kopdes</span>
                </div>
                <div class="summary-value-v5">{total_terbentuk:,}</div>
                <div class="summary-footer-v5">
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        # Kartu Penerima MBG
        st.markdown(f"""
            <div class="summary-card-v5">
                <div class="summary-header-v5">
                    <span class="summary-icon-v5">👥</span>
                    <span class="summary-title-v5">PENERIMA MBG</span>
                </div>
                <div class="summary-value-v5">{total_penerima_mbg:,}</div>
                <div class="summary-footer-v5">Total Penerima</div>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)

        # Bagian Detail KOPDES
        st.markdown('<div class="data-section-v5"><div class="data-title-v5">Desa Yang Telah Mendirikan Kopdes</div>', unsafe_allow_html=True)
        
        # Class warna angka untuk tiap daerah
        num_classes = {
            "Kota Lhokseumawe": "num-lhokseumawe",
            "Kab. Bireuen": "num-bireuen",
            "Kab. Aceh Utara": "num-aceh-utara"
        }
        
        for _, row in kopdes_df.sort_values(by='PEMDA').iterrows():
            num_class = num_classes.get(row['PEMDA'], '')
            st.markdown(f"""
            <div class="data-row-v5">
                <span class="pemda-name-v5">{_esc_html(row['PEMDA'])}</span>
                <span class="data-value-v5 {num_class}">{int(row['terbentuk']):,} <span style="color: var(--text-dark); font-weight: 500;">dari</span> {int(row['total_desa']):,} desa</span>
                <span class="percentage-v5 p-100">{row['persentase']:.0f}%</span>
            </div>
            """, unsafe_allow_html=True)
            
        st.markdown(f"""
            <div class="data-row-v5 total-row-v5">
                <span class="pemda-name-v5">TOTAL</span>
                <span class="data-value-v5">{total_terbentuk:,} <span style="color: var(--text-dark); font-weight: 500;">dari</span> {total_desa:,} desa</span>
                <span class="percentage-v5 p-100">{overall_kopdes_percentage:.0f}%</span>
            </div></div>
        """, unsafe_allow_html=True)

        # Bagian Detail MBG
        st.markdown('<div class="data-section-v5"><div class="data-title-v5">PENERIMA MAKANAN BERGIZI GRATIS (MBG)</div>', unsafe_allow_html=True)
        st.caption("Persentase = porsi penerima MBG daerah terhadap total penerima MBG se-Provinsi Aceh.")
        
        for _, row in mbg_df.sort_values(by='PEMDA').iterrows():
            num_class = num_classes.get(row['PEMDA'], '')
            if row['persentase'] >= 7: percentage_class = "p-high"
            elif row['persentase'] >= 5: percentage_class = "p-mid"
            else: percentage_class = "p-low"
            
            st.markdown(f"""
            <div class="data-row-v5">
                <span class="pemda-name-v5">{_esc_html(row['PEMDA'])}</span>
                <span class="data-value-v5 {num_class}">{int(row['penerima']):,} Penerima</span>
                <span class="percentage-v5 {percentage_class}">{row['persentase']:.2f}%</span>
            </div>
            """, unsafe_allow_html=True)
            
        # Total tanpa persentase
        st.markdown(f"""
            <div class="data-row-v5 total-row-v5">
                <span class="pemda-name-v5">TOTAL</span>
                <span class="data-value-v5">{total_penerima_mbg:,} Penerima</span>
                <span></span>
            </div></div>
        """, unsafe_allow_html=True)

    except KeyError as e:
        _tampil_galat("Terjadi kesalahan: kolom tidak ditemukan di Google Sheet. Periksa nama kolom pada sheet 'KOPDES' atau 'MBG'", e)
    except Exception as e:
        _tampil_galat("Gagal memproses visualisasi KOPDES & MBG", e)
