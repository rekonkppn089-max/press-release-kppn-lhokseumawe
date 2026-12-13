"""
Analisis lanjutan untuk Dashboard Kinerja APBN KPPN Lhokseumawe.

Satu fungsi, tampilkan_analisis(), dipanggil dari halaman-halaman dan menampilkan empat tab:
  1. Tren bulanan       : grafik Januari-Desember (kumulatif, penambahan per bulan, pembanding tahun lalu, pagu)
  2. Pertumbuhan (YoY)  : perbandingan dengan periode yang sama tahun lalu, nominal dan persen
  3. Peringatan         : realisasi rendah, data belum diperbarui, perubahan angka tidak wajar
  4. Laporan otomatis   : narasi siap salin untuk bahan laporan atau siaran pers

File ini berdiri sendiri (tidak memakai utils.py) dan tidak mengubah data apa pun; hanya membaca
tabel yang sudah dimuat halaman. Seluruh perhitungan memakai nilai KUMULATIF per bulan
(Januari s.d. bulan tersebut), sesuai format sheet yang dipakai dashboard.
"""
from datetime import datetime, timedelta, timezone
from html import escape as _e

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
BULAN_S = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
NO_BULAN = {b.lower(): i + 1 for i, b in enumerate(BULAN)}

NAVY, BIRU, ABU, JINGGA = "#0B3A5C", "#1687C9", "#B9CCDC", "#F59E0B"

# Batas peringatan (poin persentase / kali). Ubah di sini bila kebijakan berubah.
GAP_SEDANG = 10.0      # capaian di bawah target linear (bulan/12) sebesar ini -> perlu perhatian
GAP_TINGGI = 20.0      # ... sebesar ini -> perlu perhatian segera
LONJAKAN_X = 2.5       # penambahan bulan terakhir > 2,5x rata-rata bulan sebelumnya
MELAMBAT_X = 0.3       # penambahan bulan terakhir < 0,3x rata-rata bulan sebelumnya
YOY_NAIK_EKSTREM = 50.0
YOY_TURUN_TAJAM = -20.0
TELAT_SEDANG = 2       # data terakhir tertinggal 2 bulan dari bulan berjalan
TELAT_TINGGI = 3

WIB = timezone(timedelta(hours=7))


# ---------------------------------------------------------------------------
# Format angka (gaya Indonesia)
# ---------------------------------------------------------------------------
def _id(teks):
    return teks.replace(",", "X").replace(".", ",").replace("X", ".")


def rp(v, tanda=False):
    if v is None or pd.isna(v):
        return "-"
    n = abs(float(v))
    if n >= 1e12:
        isi = f"{_id(f'{n / 1e12:,.2f}')} T"
    elif n >= 1e9:
        isi = f"{_id(f'{n / 1e9:,.2f}')} M"
    elif n >= 1e6:
        isi = f"{_id(f'{n / 1e6:,.2f}')} Jt"
    else:
        isi = _id(f"{n:,.0f}")
    awal = "-" if v < 0 else ("+" if tanda and v > 0 else "")
    return f"{awal}Rp {isi}"


def pct(v, d=2, tanda=False):
    if v is None or pd.isna(v):
        return "-"
    awal = "+" if tanda and v > 0 else ""
    return awal + _id(f"{v:,.{d}f}") + "%"


def _satuan(maks):
    if maks >= 1e12:
        return "T", 1e12
    if maks >= 1e9:
        return "M", 1e9
    return "Jt", 1e6


def _galat(awal, e):
    """Rincian galat hanya untuk admin; pengunjung biasa melihat kalimat umum."""
    if st.session_state.get("admin_ok"):
        return f"{awal}: {e}"
    return "Bagian ini sedang tidak dapat ditampilkan."


def _admin():
    """Peringatan dan anomali adalah alat periksa data: hanya tampil untuk admin yang sudah masuk."""
    return bool(st.session_state.get("admin_ok"))


def _periode(tahun, bln):
    return f"{BULAN[int(bln) - 1]} {int(tahun)}"


# ---------------------------------------------------------------------------
# Penyiapan data
# ---------------------------------------------------------------------------
def siapkan(df, kol_tahun, kol_bulan, kol_nilai, kol_grup=None, kol_target=None, kol_lalu=None,
            parse=None, lalu_dari_yoy=None):
    """Ubah tabel halaman menjadi tabel standar: tahun, bln, grup, nilai, target, lalu.

    parse         : fungsi pembaca angka (mis. parse_value dari utils); bila None dipakai pembaca bawaan.
    lalu_dari_yoy : nama kolom % YoY; bila diberikan dan kol_lalu kosong, nilai tahun lalu dihitung
                    dari nilai / (1 + yoy/100).
    """
    if df is None or df.empty or not (kol_tahun and kol_bulan and kol_nilai):
        return pd.DataFrame()

    def angka(v):
        if v is None:
            return np.nan
        if isinstance(v, (int, float, np.number)):
            return float(v)
        t = str(v).strip()
        if t in ("", "-", "none", "None", "nan", "NaN"):
            return np.nan
        if parse is not None:
            try:
                return float(parse(v))
            except Exception:
                return np.nan
        t = t.replace("Rp", "").replace("%", "").replace(" ", "").replace(".", "").replace(",", ".")
        try:
            return float(t)
        except ValueError:
            return np.nan

    out = pd.DataFrame({
        "tahun": pd.to_numeric(df[kol_tahun].astype(str).str.strip().str.replace(r"\.0$", "", regex=True),
                               errors="coerce"),
        "bln": df[kol_bulan].astype(str).str.strip().str.lower().map(NO_BULAN),
        "grup": df[kol_grup].astype(str).str.strip() if kol_grup else "Total",
        "nilai": df[kol_nilai].apply(angka),
        "target": df[kol_target].apply(angka) if kol_target else np.nan,
        "lalu": df[kol_lalu].apply(angka) if kol_lalu else np.nan,
    })
    if lalu_dari_yoy and not kol_lalu:
        yoy = df[lalu_dari_yoy].apply(angka)
        out["lalu"] = np.where(yoy.notna() & (yoy > -100), out["nilai"] / (1 + yoy / 100), np.nan)
    out = out.dropna(subset=["tahun", "bln"])
    out = out[out["grup"] != ""]
    out["tahun"] = out["tahun"].astype(int)
    out["bln"] = out["bln"].astype(int)
    return out.reset_index(drop=True)


def _agregat(d, total_dari, grup_pilih):
    """Jumlah per (tahun, bulan) untuk Total atau satu kelompok."""
    if grup_pilih != "Semua":
        sub = d[d["grup"] == grup_pilih]
    elif total_dari and (d["grup"].str.lower() == total_dari.lower()).any():
        sub = d[d["grup"].str.lower() == total_dari.lower()]
    else:
        sub = d
    g = sub.groupby(["tahun", "bln"], as_index=False).agg(
        nilai=("nilai", lambda s: s.sum(min_count=1)),
        target=("target", lambda s: s.sum(min_count=1)),
        lalu=("lalu", lambda s: s.sum(min_count=1)),
    )
    return g.sort_values(["tahun", "bln"]).reset_index(drop=True)


def _deret(tot, tahun, kolom="nilai"):
    s = tot[tot["tahun"] == tahun].set_index("bln")[kolom]
    return s.reindex(range(1, 13))


def _penambahan(kum):
    """Penambahan per bulan dari deret kumulatif; bulan pertama yang ada dihitung bila itu Januari."""
    inc = kum.diff()
    if pd.notna(kum.get(1)):
        inc.loc[1] = kum.loc[1]
    # bulan tanpa data sebelumnya (celah) tidak dihitung
    for m in range(2, 13):
        if pd.isna(kum.get(m - 1)):
            inc.loc[m] = np.nan
    return inc


def _nilai_lalu(tot, tahun, bln):
    """(nilai tahun lalu, sumber) untuk bulan tertentu; sumber 'kolom' atau 'baris'."""
    r = tot[(tot["tahun"] == tahun) & (tot["bln"] == bln)]
    if not r.empty and pd.notna(r.iloc[0]["lalu"]):
        return float(r.iloc[0]["lalu"]), "kolom"
    r2 = tot[(tot["tahun"] == tahun - 1) & (tot["bln"] == bln)]
    if not r2.empty and pd.notna(r2.iloc[0]["nilai"]):
        return float(r2.iloc[0]["nilai"]), "baris"
    return np.nan, ""


def _lalu_grup(d, grup, tahun, bln):
    r = d[(d["grup"] == grup) & (d["tahun"] == tahun) & (d["bln"] == bln)]
    if not r.empty and r["lalu"].notna().any():
        return float(r["lalu"].sum(min_count=1))
    r2 = d[(d["grup"] == grup) & (d["tahun"] == tahun - 1) & (d["bln"] == bln)]
    if not r2.empty and r2["nilai"].notna().any():
        return float(r2["nilai"].sum(min_count=1))
    return np.nan


# ---------------------------------------------------------------------------
# Deteksi anomali
# ---------------------------------------------------------------------------
def deteksi(d, tot, tahun, total_dari, ada_target, sekarang=None):
    """Kembalikan daftar peringatan: dict(level, judul, rinci). level: tinggi | sedang | info | aman."""
    hasil = []
    sekarang = sekarang or datetime.now(WIB)

    # 1. Data belum diperbarui (dinilai dari seluruh data, bukan hanya tahun terpilih)
    semua = d.sort_values(["tahun", "bln"])
    th_akhir, bl_akhir = int(semua.iloc[-1]["tahun"]), int(semua.iloc[-1]["bln"])
    telat = (sekarang.year * 12 + sekarang.month) - (th_akhir * 12 + bl_akhir)
    if telat < 0:
        hasil.append(dict(level="sedang", judul="Periode data melebihi bulan berjalan",
                          rinci=f"Data tercatat s.d. {_periode(th_akhir, bl_akhir)}, sedangkan hari ini "
                                f"{sekarang.day} {BULAN[sekarang.month - 1]} {sekarang.year}. Periksa kolom Tahun dan Bulan."))
    elif telat >= TELAT_TINGGI:
        hasil.append(dict(level="tinggi", judul="Data belum diperbarui",
                          rinci=f"Data terakhir s.d. {_periode(th_akhir, bl_akhir)}, tertinggal {telat} bulan dari bulan berjalan. "
                                "Unggah data terbaru melalui halaman admin."))
    elif telat >= TELAT_SEDANG:
        hasil.append(dict(level="sedang", judul="Data mulai tertinggal",
                          rinci=f"Data terakhir s.d. {_periode(th_akhir, bl_akhir)}, tertinggal {telat} bulan dari bulan berjalan."))
    else:
        hasil.append(dict(level="aman", judul="Data cukup mutakhir",
                          rinci=f"Data terakhir s.d. {_periode(th_akhir, bl_akhir)}."))

    # 2. Baris ganda (satu kelompok, satu bulan, lebih dari satu baris)
    ganda = d.duplicated(subset=["tahun", "bln", "grup"], keep=False)
    if ganda.any():
        n = int(d[ganda].groupby(["tahun", "bln", "grup"]).ngroups)
        hasil.append(dict(level="sedang", judul="Ada baris ganda pada data",
                          rinci=f"{n} kombinasi tahun, bulan, dan kelompok muncul lebih dari sekali sehingga nilainya bisa terhitung dua kali."))

    t = tot[tot["tahun"] == tahun]
    if t.empty:
        return hasil
    bl = int(t["bln"].max())
    baris = t[t["bln"] == bl].iloc[0]
    nilai = baris["nilai"]
    kum = _deret(tot, tahun)

    # 3. Nilai kumulatif turun
    turun = [m for m in range(2, 13) if pd.notna(kum[m]) and pd.notna(kum[m - 1]) and kum[m] < kum[m - 1]]
    if turun:
        hasil.append(dict(level="tinggi", judul="Nilai kumulatif turun dibanding bulan sebelumnya",
                          rinci="Terjadi pada " + ", ".join(BULAN[m - 1] for m in turun) +
                                ". Realisasi kumulatif seharusnya tidak turun; kemungkinan koreksi atau salah input."))

    # 4. Realisasi rendah terhadap pagu (acuan linear: bulan/12)
    if ada_target and pd.notna(baris["target"]) and baris["target"] > 0 and pd.notna(nilai):
        cap = nilai / baris["target"] * 100
        harap = bl / 12 * 100
        gap = harap - cap
        if cap > 100.5:
            hasil.append(dict(level="tinggi", judul="Realisasi melebihi pagu",
                              rinci=f"Capaian {pct(cap)} dari pagu. Periksa angka pagu atau realisasi."))
        elif gap >= GAP_TINGGI:
            hasil.append(dict(level="tinggi", judul="Realisasi rendah",
                              rinci=f"Capaian {pct(cap)} pada {BULAN[bl - 1]}, di bawah acuan {pct(harap, 1)} "
                                    f"(selisih {_id(f'{gap:.1f}')} poin)."))
        elif gap >= GAP_SEDANG:
            hasil.append(dict(level="sedang", judul="Realisasi di bawah acuan",
                              rinci=f"Capaian {pct(cap)} pada {BULAN[bl - 1]}, di bawah acuan {pct(harap, 1)}."))
        else:
            hasil.append(dict(level="aman", judul="Realisasi sesuai acuan",
                              rinci=f"Capaian {pct(cap)} pada {BULAN[bl - 1]} (acuan {pct(harap, 1)})."))

        # kelompok dengan capaian rendah
        sub = d[(d["tahun"] == tahun) & (d["bln"] == bl)]
        if total_dari:
            sub = sub[sub["grup"].str.lower() != total_dari.lower()]
        sub = sub[sub["target"] > 0].copy()
        if not sub.empty:
            sub["cap"] = sub["nilai"] / sub["target"] * 100
            rendah = sub[(harap - sub["cap"]) >= GAP_SEDANG].sort_values("cap").head(5)
            if not rendah.empty:
                hasil.append(dict(level="sedang", judul="Kelompok dengan capaian rendah",
                                  rinci="; ".join(f"{r['grup']} ({pct(r['cap'], 1)})" for _, r in rendah.iterrows())
                                        + f". Acuan {pct(harap, 1)}."))

    # 5. Pola penambahan bulanan
    inc = _penambahan(kum).dropna()
    inc = inc[inc.index <= bl]
    if len(inc) >= 3 and bl in inc.index:
        terakhir, lalu_ = inc.loc[bl], inc.drop(bl)
        rata = lalu_.mean()
        if rata > 0 and terakhir > LONJAKAN_X * rata:
            hasil.append(dict(level="sedang", judul="Lonjakan penambahan realisasi",
                              rinci=f"Penambahan {BULAN[bl - 1]} {rp(terakhir)} adalah {terakhir / rata:.1f} kali rata-rata bulan sebelumnya "
                                    f"({rp(rata)}). Pastikan bukan salah input atau penyaluran yang menumpuk."))
        elif rata > 0 and 0 <= terakhir < MELAMBAT_X * rata:
            hasil.append(dict(level="sedang", judul="Penambahan realisasi melambat",
                              rinci=f"Penambahan {BULAN[bl - 1]} {rp(terakhir)} hanya {terakhir / rata * 100:.0f}% dari rata-rata "
                                    f"bulan sebelumnya ({rp(rata)})."))
        elif terakhir == 0:
            hasil.append(dict(level="sedang", judul="Tidak ada penambahan realisasi",
                              rinci=f"Nilai {BULAN[bl - 1]} sama dengan bulan sebelumnya."))
    elif len(inc) < 3:
        hasil.append(dict(level="info", judul="Pola bulanan belum bisa dinilai",
                          rinci="Perlu minimal tiga bulan data berurutan pada tahun ini."))

    # 6. Pertumbuhan YoY ekstrem
    lalu, _ = _nilai_lalu(tot, tahun, bl)
    if pd.notna(lalu) and lalu > 0 and pd.notna(nilai):
        yoy = (nilai - lalu) / lalu * 100
        if yoy <= YOY_TURUN_TAJAM:
            hasil.append(dict(level="sedang", judul="Turun tajam dibanding tahun lalu",
                              rinci=f"{pct(yoy, 2, True)} (selisih {rp(nilai - lalu, True)})."))
        elif yoy >= YOY_NAIK_EKSTREM:
            hasil.append(dict(level="info", judul="Naik sangat tinggi dibanding tahun lalu",
                              rinci=f"{pct(yoy, 2, True)} (selisih {rp(nilai - lalu, True)}). Pastikan angka tahun lalu benar."))
    return hasil


# ---------------------------------------------------------------------------
# Laporan otomatis
# ---------------------------------------------------------------------------
def _tanggal_id(dt):
    return f"{dt.day} {BULAN[dt.month - 1]} {dt.year}"


def susun_laporan(judul, d, tot, tahun, total_dari, ada_target, peringatan, gaya="laporan", sekarang=None,
                  perhatian=True, hanya_paragraf=False):
    sekarang = sekarang or datetime.now(WIB)
    t = tot[tot["tahun"] == tahun]
    if t.empty:
        return "Belum ada data untuk disusun menjadi laporan."
    bl = int(t["bln"].max())
    baris = t[t["bln"] == bl].iloc[0]
    nilai, target = baris["nilai"], baris["target"]
    per = _periode(tahun, bl)
    kum = _deret(tot, tahun)
    inc = _penambahan(kum)
    lalu, _ = _nilai_lalu(tot, tahun, bl)

    par = []
    # 1. posisi realisasi
    k = f"Realisasi {judul} s.d. {per} tercatat sebesar {rp(nilai)}"
    if ada_target and pd.notna(target) and target > 0:
        k += f", atau {pct(nilai / target * 100)} dari pagu sebesar {rp(target)}; sisa pagu {rp(target - nilai)}"
    par.append(k + ".")

    # 2. pertumbuhan
    if pd.notna(lalu) and lalu > 0:
        sel = nilai - lalu
        par.append(f"Dibandingkan periode yang sama tahun lalu ({rp(lalu)}), realisasi {'naik' if sel >= 0 else 'turun'} "
                   f"{rp(abs(sel))} atau {pct(abs((nilai - lalu) / lalu * 100))}.")

    # 3. tren
    if pd.notna(inc.get(bl)):
        sebelum = inc[(inc.index < bl)].dropna()
        k = f"Pada {BULAN[bl - 1]} terdapat penambahan realisasi sebesar {rp(inc[bl])}"
        if len(sebelum) >= 2 and sebelum.mean() > 0:
            rata = sebelum.mean()
            k += (f", {'lebih tinggi' if inc[bl] >= rata else 'lebih rendah'} dari rata-rata penambahan "
                  f"bulan sebelumnya ({rp(rata)})")
        par.append(k + ".")

    # 4. komponen
    sub = d[(d["tahun"] == tahun) & (d["bln"] == bl)]
    if total_dari:
        sub = sub[sub["grup"].str.lower() != total_dari.lower()]
    sub = sub.groupby("grup", as_index=False).agg(nilai=("nilai", lambda s: s.sum(min_count=1)),
                                                 target=("target", lambda s: s.sum(min_count=1)))
    if len(sub) >= 2:
        if ada_target and (sub["target"] > 0).any():
            sub = sub[sub["target"] > 0].copy()
            sub["cap"] = sub["nilai"] / sub["target"] * 100
            if len(sub) >= 2:
                a, b = sub.sort_values("cap").iloc[-1], sub.sort_values("cap").iloc[0]
                par.append(f"Capaian tertinggi pada {a['grup']} ({pct(a['cap'])}) dan terendah pada "
                           f"{b['grup']} ({pct(b['cap'])}).")
        else:
            a, b = sub.sort_values("nilai").iloc[-1], sub.sort_values("nilai").iloc[0]
            par.append(f"Nilai terbesar pada {a['grup']} ({rp(a['nilai'])}) dan terkecil pada {b['grup']} ({rp(b['nilai'])}).")

    # 5. perhatian
    penting = [p for p in peringatan if p["level"] in ("tinggi", "sedang")] if perhatian else []
    if not perhatian:
        pass
    elif penting:
        par.append("Hal yang perlu mendapat perhatian: " + " ".join(f"({i}) {p['judul']}: {p['rinci']}"
                                                                   for i, p in enumerate(penting, 1)))
    else:
        par.append("Tidak terdapat hal yang memerlukan perhatian khusus pada periode ini.")

    if hanya_paragraf:
        return par
    if gaya == "siaran":
        kepala = (f"SIARAN PERS\nKinerja {judul} Wilayah Kerja KPPN Lhokseumawe\n\n"
                  f"Lhokseumawe, {_tanggal_id(sekarang)} - ")
        return kepala + "\n\n".join(par) + "\n\nKPPN Lhokseumawe, Direktorat Jenderal Perbendaharaan."
    kepala = f"LAPORAN SINGKAT KINERJA {judul.upper()}\nKPPN Lhokseumawe | Posisi s.d. {per}\n\n"
    isi = "\n\n".join(f"{i}. {p}" for i, p in enumerate(par, 1))
    return kepala + isi + f"\n\nDisusun otomatis dari data dashboard pada {_tanggal_id(sekarang)}."


# ---------------------------------------------------------------------------
# Tampilan
# ---------------------------------------------------------------------------
_CSS = """
<style>
.an-item{display:flex;gap:12px;align-items:flex-start;background:#fff;border:1px solid #DDE5EC;border-left:4px solid var(--an,#5B6F82);
  border-radius:12px;padding:12px 16px;margin:0 0 10px;}
.an-tag{flex:none;font-size:10.5px;font-weight:700;letter-spacing:.7px;text-transform:uppercase;color:#fff;background:var(--an,#5B6F82);
  border-radius:6px;padding:3px 8px;margin-top:2px;white-space:nowrap;}
.an-j{font-weight:700;color:#0F2A43;font-size:14px;line-height:1.35;}
.an-r{color:#5B6F82;font-size:13px;line-height:1.5;margin-top:2px;}
[data-testid="stMetric"]{background:#fff;border:1px solid #DDE5EC;border-radius:14px;padding:16px 18px;
  box-shadow:0 1px 2px rgba(15,42,67,.05),0 6px 16px rgba(15,42,67,.04);}
[data-testid="stMetricLabel"] p{font-size:12px !important;font-weight:700 !important;letter-spacing:.6px;color:#5B6F82 !important;}
[data-testid="stMetricValue"]{font-family:'JetBrains Mono',ui-monospace,Consolas,monospace !important;font-size:22px !important;
  font-weight:700 !important;color:#082F50 !important;letter-spacing:-.4px;}
[data-testid="stMetricDelta"]{font-size:12.5px !important;}
.an-ket{color:#5B6F82;font-size:12.5px;margin:2px 0 8px;}
div[data-baseweb="tab-highlight"]{background:#1687C9 !important;}
button[data-baseweb="tab"][aria-selected="true"],button[data-baseweb="tab"][aria-selected="true"] p{color:#1687C9 !important;}
div[role="radiogroup"] label[data-baseweb="radio"] > div:first-child{border-color:#1687C9 !important;}
@media(max-width:560px){.an-item{flex-direction:column;gap:6px;}}
</style>
"""
_LEVEL = {"tinggi": ("#B42318", "Perlu perhatian"), "sedang": ("#B54708", "Catatan"),
          "info": ("#175CD3", "Informasi"), "aman": ("#13783A", "Aman")}


def _kartu(peringatan):
    urut = {"tinggi": 0, "sedang": 1, "info": 2, "aman": 3}
    html = ""
    for p in sorted(peringatan, key=lambda x: urut[x["level"]]):
        warna, label = _LEVEL[p["level"]]
        html += (f'<div class="an-item" style="--an:{warna}"><span class="an-tag">{label}</span>'
                 f'<div><div class="an-j">{_e(str(p["judul"]))}</div><div class="an-r">{_e(str(p["rinci"]))}</div></div></div>')
    return html


def _tampil_grafik(fig):
    try:
        versi = tuple(int(x) for x in st.__version__.split(".")[:2])
    except ValueError:
        versi = (0, 0)
    if versi >= (1, 50):
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    else:
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _fig_tren(tot, tahun, ada_target):
    kum = _deret(tot, tahun)
    lalu_kum = _deret(tot, tahun - 1)
    maks = np.nanmax(pd.concat([kum, lalu_kum, _deret(tot, tahun, "target")]).values)
    sat, bagi = _satuan(maks if pd.notna(maks) and maks > 0 else 1)
    inc = _penambahan(kum)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=BULAN_S, y=inc / bagi, name="Penambahan per bulan", marker_color=ABU,
                         hovertemplate="%{x}: %{y:,.2f} " + sat + "<extra>Penambahan</extra>"))
    if lalu_kum.notna().any():
        fig.add_trace(go.Scatter(x=BULAN_S, y=lalu_kum / bagi, name=f"Kumulatif {tahun - 1}", mode="lines+markers",
                                 line=dict(color=BIRU, width=2, dash="dash"), marker=dict(size=6),
                                 hovertemplate="%{x}: %{y:,.2f} " + sat + f"<extra>{tahun - 1}</extra>"))
    fig.add_trace(go.Scatter(x=BULAN_S, y=kum / bagi, name=f"Kumulatif {tahun}", mode="lines+markers",
                             line=dict(color=NAVY, width=3), marker=dict(size=8),
                             hovertemplate="%{x}: %{y:,.2f} " + sat + f"<extra>{tahun}</extra>"))
    tg = _deret(tot, tahun, "target").dropna()
    if ada_target and not tg.empty:
        fig.add_hline(y=float(tg.iloc[-1]) / bagi, line_dash="dot", line_color=JINGGA,
                      annotation_text="Pagu", annotation_position="top left", annotation_font_color="#B45309")
    fig.update_layout(height=380, template="plotly_white", margin=dict(l=10, r=10, t=20, b=10),
                      plot_bgcolor="white", yaxis_title=f"Rp {sat}",
                      legend=dict(orientation="h", y=-0.15, x=0), font=dict(size=12, color="#334155"),
                      bargap=0.35)
    fig.update_yaxes(gridcolor="#EDF1F5", zeroline=False)
    return fig


def tampilkan_analisis(d, judul, kunci, total_dari=None, kelas_judul="sj",
                       judul_bagian="Analisis lanjutan: tren, pertumbuhan, peringatan, laporan",
                       nama_nilai="Realisasi"):
    """Tampilkan empat tab analisis. d = hasil siapkan(). Tidak pernah menghentikan halaman bila terjadi galat."""
    st.markdown(f'<div class="{kelas_judul}">{judul_bagian}</div>', unsafe_allow_html=True)
    st.markdown(_CSS, unsafe_allow_html=True)
    try:
        if d is None or d.empty:
            st.markdown('<div class="an-ket">Analisis aktif setelah sheet memiliki kolom <b>Tahun</b> dan <b>Bulan</b> '
                        '(nilai kumulatif per bulan).</div>', unsafe_allow_html=True)
            return
        _isi(d, judul, kunci, total_dari, nama_nilai)
    except Exception as e:   # analisis tidak boleh merusak halaman
        st.caption(_galat("Analisis tidak dapat ditampilkan", e))


def _isi(d, judul, kunci, total_dari, nama_nilai):
    ada_target = bool(d["target"].notna().any())
    daftar_grup = sorted(g for g in d["grup"].unique() if not (total_dari and g.lower() == total_dari.lower()))
    tahun_ada = sorted(d["tahun"].unique(), reverse=True)

    c1, c2 = st.columns([1, 2], gap="small")
    with c1:
        tahun = st.selectbox("Tahun", tahun_ada, key=f"an_tahun_{kunci}")
    with c2:
        opsi = ["Semua"] + daftar_grup if len(daftar_grup) > 1 else ["Semua"]
        grup_pilih = st.selectbox("Kelompok", opsi, key=f"an_grup_{kunci}",
                                  format_func=lambda x: "Semua (total)" if x == "Semua" else x)
    tot = _agregat(d, total_dari, grup_pilih)
    tahun = int(tahun)
    peringatan = deteksi(d if grup_pilih == "Semua" else d[d["grup"] == grup_pilih], tot, tahun,
                         total_dari if grup_pilih == "Semua" else None, ada_target)
    n_pent = sum(1 for p in peringatan if p["level"] in ("tinggi", "sedang"))

    admin = _admin()
    if admin:
        tab_tren, tab_yoy, tab_war, tab_lap = st.tabs(
            ["Tren bulanan", "Pertumbuhan (YoY)", f"Peringatan ({n_pent})" if n_pent else "Peringatan", "Laporan otomatis"])
    else:
        tab_tren, tab_yoy, tab_lap = st.tabs(["Tren bulanan", "Pertumbuhan (YoY)", "Laporan otomatis"])
        tab_war = None

    # ---------------- 1. Tren bulanan ----------------
    with tab_tren:
        kum = _deret(tot, tahun)
        if kum.notna().sum() == 0:
            st.info("Belum ada data untuk tahun ini.")
        else:
            fig = _fig_tren(tot, tahun, ada_target)
            _tampil_grafik(fig)
            ada_bln = [BULAN[m - 1] for m in range(1, 13) if pd.notna(kum[m])]
            st.markdown(f'<div class="an-ket">Data tersedia: {", ".join(ada_bln)}. Batang = penambahan realisasi per bulan '
                        f'(selisih nilai kumulatif); garis = nilai kumulatif. Penambahan tidak dihitung untuk bulan yang '
                        f'bulan sebelumnya tidak ada datanya.</div>', unsafe_allow_html=True)

    # ---------------- 2. YoY ----------------
    with tab_yoy:
        t = tot[tot["tahun"] == tahun]
        if t.empty:
            st.info("Belum ada data untuk tahun ini.")
        else:
            bl = int(t["bln"].max())
            nilai = float(t[t["bln"] == bl].iloc[0]["nilai"])
            lalu, sumber = _nilai_lalu(tot, tahun, bl)
            if pd.isna(lalu):
                st.info(f"Pembanding tahun lalu belum tersedia untuk {_periode(tahun, bl)}. Tambahkan baris {BULAN[bl - 1]} {tahun - 1} "
                        "pada sheet, atau isi kolom realisasi tahun lalu, agar pertumbuhan dapat dihitung.")
            else:
                sel = nilai - lalu
                yoy = sel / lalu * 100 if lalu else np.nan
                m1, m2, m3 = st.columns(3, gap="small")
                m1.metric(f"{nama_nilai} s.d. {_periode(tahun, bl)}", rp(nilai))
                m2.metric(f"Periode sama {tahun - 1}", rp(lalu))
                m3.metric("Perubahan", rp(sel, True), pct(yoy, 2, True))
                # tabel per kelompok
                grups = [g for g in daftar_grup if g != "Total"]
                if len(grups) >= 1 and grup_pilih == "Semua":
                    baris = []
                    for g in grups:
                        rg = d[(d["grup"] == g) & (d["tahun"] == tahun) & (d["bln"] == bl)]
                        if rg.empty:
                            continue
                        v = float(rg["nilai"].sum(min_count=1)) if rg["nilai"].notna().any() else np.nan
                        lg = _lalu_grup(d, g, tahun, bl)
                        baris.append({"Kelompok": g, "v": v, "l": lg,
                                      "s": v - lg if pd.notna(lg) and pd.notna(v) else np.nan,
                                      "y": (v - lg) / lg * 100 if pd.notna(lg) and lg > 0 and pd.notna(v) else np.nan})
                    if baris:
                        tb = pd.DataFrame(baris).sort_values("y", ascending=False, na_position="last")
                        sat, bagi = _satuan(max(abs(tb["v"]).max(), abs(tb["l"]).max(), 1))
                        tampil = pd.DataFrame({
                            "Kelompok": tb["Kelompok"],
                            f"{nama_nilai} (Rp {sat})": tb["v"] / bagi,
                            f"{tahun - 1} (Rp {sat})": tb["l"] / bagi,
                            f"Selisih (Rp {sat})": tb["s"] / bagi,
                            "YoY (%)": tb["y"]})
                        kc = st.column_config
                        kw = dict(hide_index=True, column_config={
                            f"{nama_nilai} (Rp {sat})": kc.NumberColumn(format="%.2f"),
                            f"{tahun - 1} (Rp {sat})": kc.NumberColumn(format="%.2f"),
                            f"Selisih (Rp {sat})": kc.NumberColumn(format="%+.2f"),
                            "YoY (%)": kc.NumberColumn(format="%+.2f%%")})
                        try:
                            st.dataframe(tampil, width="stretch", **kw)
                        except TypeError:
                            st.dataframe(tampil, use_container_width=True, **kw)
                st.markdown('<div class="an-ket">Pembanding diambil dari kolom realisasi tahun lalu bila ada; bila tidak, '
                            'dari baris bulan yang sama pada tahun sebelumnya.</div>', unsafe_allow_html=True)

    # ---------------- 3. Peringatan ----------------
    if tab_war is not None:
        with tab_war:
            st.markdown(_kartu(peringatan), unsafe_allow_html=True)
            st.markdown(f'<div class="an-ket">Aturan: data tertinggal {TELAT_SEDANG}+ bulan; capaian di bawah acuan linear '
                        f'(bulan/12) sebesar {GAP_SEDANG:.0f}/{GAP_TINGGI:.0f} poin; penambahan bulan terakhir lebih dari {LONJAKAN_X:g} kali '
                        f'atau kurang dari {MELAMBAT_X:g} kali rata-rata; nilai kumulatif turun; realisasi melebihi pagu; YoY ≤ {YOY_TURUN_TAJAM:.0f}% '
                        f'atau ≥ +{YOY_NAIK_EKSTREM:.0f}%. Acuan linear hanya perkiraan kasar; belanja bisa sengaja menumpuk di akhir tahun.</div>',
                        unsafe_allow_html=True)

    # ---------------- 4. Laporan otomatis ----------------
    with tab_lap:
        gaya = st.radio("Gaya", ["Bahan laporan", "Siaran pers"], horizontal=True, key=f"an_gaya_{kunci}")
        teks = susun_laporan(judul if grup_pilih == "Semua" else f"{judul} - {grup_pilih}", d if grup_pilih == "Semua"
                             else d[d["grup"] == grup_pilih], tot, tahun, total_dari if grup_pilih == "Semua" else None,
                             ada_target, peringatan, "siaran" if gaya == "Siaran pers" else "laporan", perhatian=admin)
        try:
            st.code(teks, language="text", wrap_lines=True)
        except TypeError:
            st.code(teks, language="text")
        st.download_button("Unduh (.txt)", teks.encode("utf-8"), file_name=f"laporan_{kunci}_{tahun}.txt",
                           mime="text/plain", key=f"an_unduh_{kunci}")
        st.markdown('<div class="an-ket">Narasi disusun otomatis dari angka pada sheet. Baca ulang dan sesuaikan '
                    'sebelum dipakai sebagai laporan resmi.</div>', unsafe_allow_html=True)


def tampilkan_ringkasan_home(d, judul, kunci, total_dari=None, tahun=None, kelas_judul="section-title",
                             tampil_judul_ringkasan=True, tampil_judul_tren=True):
    """Untuk Home: pertumbuhan YoY, tren bulanan, dan (khusus admin) peringatan, ditampilkan berurutan (tanpa tab/menu).
    Angka realisasi dan capaian sudah ada di bagian atas Home, narasi ada di halaman Press Release."""
    st.markdown(_CSS, unsafe_allow_html=True)
    try:
        if d is None or d.empty:
            st.markdown(f'<div class="{kelas_judul}">Ringkasan Eksekutif</div>', unsafe_allow_html=True)
            st.markdown('<div class="an-ket">Aktif setelah sheet memiliki kolom <b>Tahun</b> dan <b>Bulan</b> '
                        '(nilai kumulatif per bulan).</div>', unsafe_allow_html=True)
            return
        ada_target = bool(d["target"].notna().any())
        ada = sorted(d["tahun"].unique())
        tahun = int(tahun) if tahun in ada else int(ada[-1])
        tot = _agregat(d, total_dari, "Semua")
        t = tot[tot["tahun"] == tahun]
        if t.empty:
            return
        bl = int(t["bln"].max())
        baris = t[t["bln"] == bl].iloc[0]
        nilai, target = baris["nilai"], baris["target"]
        lalu, _ = _nilai_lalu(tot, tahun, bl)
        peringatan = deteksi(d, tot, tahun, total_dari, ada_target)

        # ---- Pertumbuhan YoY (dan hitungan peringatan untuk admin)
        if tampil_judul_ringkasan:
            st.markdown(f'<div class="{kelas_judul}">Ringkasan Eksekutif</div>', unsafe_allow_html=True)
        admin = _admin()
        m = st.columns(3, gap="small")
        if pd.notna(lalu) and lalu > 0:
            m[0].metric(f"Pertumbuhan vs {_periode(tahun - 1, bl)}", pct((nilai - lalu) / lalu * 100, 2, True),
                        rp(nilai - lalu, True))
        else:
            m[0].metric("Pertumbuhan YoY", "-", "data tahun lalu belum ada", delta_color="off")
        if admin:
            n_pent = sum(1 for p in peringatan if p["level"] in ("tinggi", "sedang"))
            m[1].metric("Peringatan", f"{n_pent} butir", "perlu dicermati" if n_pent else "tidak ada", delta_color="off")

        # ---- Tren bulanan
        if tampil_judul_tren:
            st.markdown(f'<div class="{kelas_judul}">Tren Realisasi Bulanan</div>', unsafe_allow_html=True)
        if _deret(tot, tahun).notna().sum():
            _tampil_grafik(_fig_tren(tot, tahun, ada_target))
            st.markdown('<div class="an-ket">Batang = penambahan per bulan (selisih nilai kumulatif); '
                        'garis = nilai kumulatif.</div>', unsafe_allow_html=True)

        # ---- Peringatan (admin) / status data (pengunjung)
        if admin:
            st.markdown(f'<div class="{kelas_judul}">Peringatan dan Anomali</div>', unsafe_allow_html=True)
            st.markdown(_kartu(peringatan), unsafe_allow_html=True)
        else:
            status = f"Data s.d. {_periode(tahun, bl)}"
            if ada_target and pd.notna(target) and target > 0 and pd.notna(nilai):
                status += (f" · Capaian {pct(nilai / target * 100)} terhadap pagu "
                           f"(acuan linear {pct(bl / 12 * 100, 1)})")
            st.markdown(f'<div class="an-ket">{_e(status)}</div>', unsafe_allow_html=True)
    except Exception as e:
        st.caption(_galat("Ringkasan tidak dapat ditampilkan", e))


def tampilkan_tren(d, judul="", total_dari=None, tahun=None, kelas_judul="section-title", catatan="", tampil_judul=True):
    """Grafik tren bulanan saja (dipakai Home bila ringkasan eksekutif belum bisa dibuat dari sheet belanja)."""
    st.markdown(_CSS, unsafe_allow_html=True)
    try:
        if d is None or d.empty:
            return
        ada_target = bool(d["target"].notna().any())
        ada = [int(x) for x in sorted(d["tahun"].unique())]
        try:
            tahun = int(tahun)
        except (TypeError, ValueError):
            tahun = ada[-1]
        if tahun not in ada:
            tahun = ada[-1]
        tot = _agregat(d, total_dari, "Semua")
        if _deret(tot, tahun).notna().sum() == 0:
            return
        if tampil_judul:
            st.markdown(f'<div class="{_e(str(kelas_judul))}">Tren Realisasi Bulanan'
                        + (f" - {_e(str(judul))}" if judul else "") + "</div>", unsafe_allow_html=True)
        _tampil_grafik(_fig_tren(tot, tahun, ada_target))
        st.markdown('<div class="an-ket">Batang = penambahan per bulan (selisih nilai kumulatif); garis = nilai kumulatif.'
                    + (f" {_e(str(catatan))}" if catatan else "") + "</div>", unsafe_allow_html=True)
    except Exception as e:
        st.caption(_galat("Tren tidak dapat ditampilkan", e))

