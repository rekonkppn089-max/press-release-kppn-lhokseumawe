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
    page_title="Penyaluran Pembiayaan UMi & KUR | KPPN Lhokseumawe",
    page_icon=None,
    initial_sidebar_state="auto",
)

SHEET_UMI_KUR = "PENYALURAN PEMBIAYAAN UMi & KUR"
REPORT_YEAR = 2026
WARNA_UMI = "#0B5394"
WARNA_KUR = "#B45309"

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
.br{padding:11px 0 12px;border-top:1px solid #EDF1F5;}
.br:first-of-type{border-top:0;}
.br-top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:6px;}
.br-n{font-weight:600;font-size:13px;color:var(--teks);line-height:1.3;}
.br-v{font-size:12.5px;color:var(--teks2);white-space:nowrap;font-variant-numeric:tabular-nums;text-align:right;}
.br-v b{color:var(--teks);font-weight:700;}
.br-r{height:8px;background:#EDF1F5;border-radius:4px;overflow:hidden;}
.br-r>div{height:100%;background:var(--a);border-radius:4px;}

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
/* kartu angka dan panel UMi/KUR */
.stApp .kk,.stApp .pn{position:relative;overflow:hidden;transition:transform .18s ease,box-shadow .18s ease;}
.stApp .kk:hover,.stApp .pn:hover{transform:translateY(-2px);box-shadow:inset 0 1px 0 #fff,0 2px 4px rgba(15,42,67,.06),0 22px 38px -16px rgba(15,42,67,.42) !important;}
.stApp .kk::before,.stApp .pn::before{content:"";position:absolute;left:0;top:0;right:0;height:4px;background:linear-gradient(90deg,var(--a) 0%,var(--a) 38%,rgba(255,255,255,0) 100%);}
.stApp .kk-v{background:linear-gradient(180deg,#082F50 25%,#1687C9 150%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.stApp .br-r{box-shadow:inset 0 1px 2px rgba(15,42,67,.08);}
.stApp .br-r>div{background:linear-gradient(90deg,var(--a) 0%,color-mix(in srgb,var(--a) 62%,#ffffff) 100%) !important;}
.stApp .pn-h b::before{background:linear-gradient(135deg,var(--a),color-mix(in srgb,var(--a) 55%,#ffffff));}
/* panel: kaca putih bergradien + kedalaman */
.stApp .kk,.stApp .pn,.stApp .cerita,.stApp .rt-wrap,.stApp .foot-p,.stApp .notis{
  background:linear-gradient(180deg,#FFFFFF 0%,#F8FAFD 100%) !important;
  box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(15,42,67,.05),0 16px 32px -22px rgba(15,42,67,.38) !important;}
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
@keyframes isiBar{from{transform:scaleX(0);}to{transform:scaleX(1);}}
.ph{animation:naikMasuk .5s ease backwards;}
.stApp .kk{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
.kg .kk:nth-child(1){animation-delay:.10s;} .kg .kk:nth-child(2){animation-delay:.18s;} .kg .kk:nth-child(3){animation-delay:.26s;} .kg .kk:nth-child(4){animation-delay:.34s;}
.stApp .pn{animation:naikMasuk .6s cubic-bezier(.22,.8,.3,1) backwards;}
.dua .pn:nth-child(1){animation-delay:.12s;} .dua .pn:nth-child(2){animation-delay:.22s;}
.br-r>div{transform-origin:left center;animation:isiBar 1.1s cubic-bezier(.22,.8,.3,1) .4s backwards;}
.cerita{animation:naikMasuk .6s ease .1s backwards;}
.rt-wrap{animation:munculHalus .7s ease .1s backwards;}
.foot-p{animation:munculHalus .8s ease .3s backwards;}
@media (prefers-reduced-motion:reduce){
  .ph,.stApp .kk,.stApp .pn,.br-r>div,.cerita,.rt-wrap,.foot-p{animation:none !important;}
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
    HALAMAN_INI = "Penyaluran UMi & KUR"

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


def daftar_batang(data, warna):
    """Daftar batang per wilayah, urut dari penyaluran terbesar."""
    if data.empty:
        return '<div class="sh" style="padding:12px 0">Belum ada data.</div>'
    maks = data["nilai"].max()
    out = ""
    for _, r in data.sort_values("nilai", ascending=False).iterrows():
        lebar = r["nilai"] / maks * 100 if maks > 0 else 0
        out += (f'<div class="br"><div class="br-top"><div class="br-n">{esc(r["wilayah"])}</div>'
                f'<div class="br-v"><b>{esc(format_otomatis(r["nilai"]))}</b> · {angka_id(r["debitur"])} debitur</div></div>'
                f'<div class="br-r"><div style="width:{lebar:.2f}%"></div></div></div>')
    return out


# =====================================================
# 5. HEADER
# =====================================================
tampilkan_header()

st.markdown(f"""
<div class="ph">
  <div>
    <div class="ph-k">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="ph-t">Penyaluran Pembiayaan UMi dan KUR</div>
    <div class="ph-s">Pembiayaan Ultra Mikro (UMi) dan Kredit Usaha Rakyat (KUR) per kabupaten/kota</div>
  </div>
  <div class="ph-chip">Januari – November {REPORT_YEAR}</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 6. DATA
# =====================================================
df = get_data(SHEET_UMI_KUR)
df = df if df is not None else pd.DataFrame()

kol = ({"jenis": cari_kolom(df, ["Jenis Pembiayaan", "Jenis"]),
        "wilayah": cari_kolom(df, ["Wilayah", "Kabupaten/Kota", "Pemda"]),
        "nilai": cari_kolom(df, ["Jumlah Pembiayaan (Rp)", "Jumlah Pembiayaan", "Pembiayaan"]),
        "debitur": cari_kolom(df, ["Jumlah Debitur", "Debitur"])} if not df.empty else {})

if not (kol and all(kol.values())):
    st.markdown(
        f'<div class="notis">Data belum dapat dibaca dari sheet <b>{esc(SHEET_UMI_KUR)}</b>. '
        'Pastikan kolom <b>Jenis Pembiayaan</b>, <b>Wilayah</b>, <b>Jumlah Pembiayaan (Rp)</b>, dan '
        '<b>Jumlah Debitur</b> tersedia dan file dapat diakses publik.</div>', unsafe_allow_html=True)
    st.stop()

d = pd.DataFrame({
    "jenis": df[kol["jenis"]].astype(str).str.strip().str.upper().replace({"UMI": "UMi"}),
    "wilayah": df[kol["wilayah"]].astype(str).str.strip(),
    "nilai": df[kol["nilai"]].apply(parse_value),
    "debitur": df[kol["debitur"]].apply(parse_value),
})
d = d[d["wilayah"] != ""]
umi = d[d["jenis"] == "UMi"].groupby("wilayah", as_index=False).agg(nilai=("nilai", "sum"), debitur=("debitur", "sum"))
kur = d[d["jenis"] == "KUR"].groupby("wilayah", as_index=False).agg(nilai=("nilai", "sum"), debitur=("debitur", "sum"))

if umi.empty and kur.empty:
    st.markdown('<div class="notis">Tidak ada baris berjenis UMi atau KUR pada kolom Jenis Pembiayaan.</div>',
                unsafe_allow_html=True)
    st.stop()

tot_umi, deb_umi = umi["nilai"].sum(), umi["debitur"].sum()
tot_kur, deb_kur = kur["nilai"].sum(), kur["debitur"].sum()

# gabungan per wilayah
gab = pd.merge(umi.rename(columns={"nilai": "umi", "debitur": "umi_d"}),
               kur.rename(columns={"nilai": "kur", "debitur": "kur_d"}),
               on="wilayah", how="outer").fillna(0)
gab["total"] = gab["umi"] + gab["kur"]
gab["total_d"] = gab["umi_d"] + gab["kur_d"]
gab = gab.sort_values("total", ascending=False).reset_index(drop=True)

# =====================================================
# 7. RINGKASAN ANGKA
# =====================================================
st.markdown(f"""
<div class="kg">
  <div class="kk" style="--a:{WARNA_UMI}">
    <div class="kk-t">Penyaluran UMi</div>
    <div class="kk-v">{esc(format_otomatis(tot_umi))}</div>
    <div class="kk-s">{len(umi)} kabupaten/kota</div>
  </div>
  <div class="kk" style="--a:{WARNA_UMI}">
    <div class="kk-t">Debitur UMi</div>
    <div class="kk-v">{angka_id(deb_umi)}</div>
    <div class="kk-s">rata-rata {esc(format_otomatis(tot_umi / deb_umi)) if deb_umi else "-"} per debitur</div>
  </div>
  <div class="kk" style="--a:{WARNA_KUR}">
    <div class="kk-t">Penyaluran KUR</div>
    <div class="kk-v">{esc(format_otomatis(tot_kur))}</div>
    <div class="kk-s">{len(kur)} kabupaten/kota</div>
  </div>
  <div class="kk" style="--a:{WARNA_KUR}">
    <div class="kk-t">Debitur KUR</div>
    <div class="kk-v">{angka_id(deb_kur)}</div>
    <div class="kk-s">rata-rata {esc(format_otomatis(tot_kur / deb_kur)) if deb_kur else "-"} per debitur</div>
  </div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 8. PANTAUAN PER KABUPATEN/KOTA
# =====================================================
st.markdown('<div class="sj">Pantauan per kabupaten/kota</div>', unsafe_allow_html=True)
st.markdown('<div class="sh">Penyaluran UMi dan KUR di setiap wilayah, urut dari yang terbesar. '
            'Skala batang dihitung terpisah untuk UMi dan KUR.</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="dua">'
    f'<div class="pn" style="--a:{WARNA_UMI}"><div class="pn-h"><b>UMi (Ultra Mikro)</b>'
    f'<span>Total {esc(format_otomatis(tot_umi))}</span></div>{daftar_batang(umi, WARNA_UMI)}</div>'
    f'<div class="pn" style="--a:{WARNA_KUR}"><div class="pn-h"><b>KUR (Kredit Usaha Rakyat)</b>'
    f'<span>Total {esc(format_otomatis(tot_kur))}</span></div>{daftar_batang(kur, WARNA_KUR)}</div>'
    '</div>', unsafe_allow_html=True)

# ---------- ringkasan cerita ----------
poin = []
if tot_umi + tot_kur > 0:
    poin.append(f"Total pembiayaan yang disalurkan <b>{esc(format_otomatis(tot_umi + tot_kur))}</b> kepada "
                f"<b>{angka_id(deb_umi + deb_kur)}</b> debitur: UMi {esc(format_otomatis(tot_umi))} dan "
                f"KUR {esc(format_otomatis(tot_kur))}.")
if not umi.empty:
    u = umi.sort_values("nilai", ascending=False).iloc[0]
    poin.append(f"UMi terbesar ada di <b>{esc(u['wilayah'])}</b> sebesar <b>{esc(format_otomatis(u['nilai']))}</b> "
                f"({angka_id(u['debitur'])} debitur, {persen_id(u['nilai'] / tot_umi * 100)} dari total UMi).")
if not kur.empty:
    k = kur.sort_values("nilai", ascending=False).iloc[0]
    poin.append(f"KUR terbesar ada di <b>{esc(k['wilayah'])}</b> sebesar <b>{esc(format_otomatis(k['nilai']))}</b> "
                f"({angka_id(k['debitur'])} debitur, {persen_id(k['nilai'] / tot_kur * 100)} dari total KUR).")
if len(gab) >= 2:
    t = gab.iloc[0]
    poin.append(f"Secara gabungan UMi dan KUR, wilayah dengan penyaluran tertinggi adalah "
                f"<b>{esc(t['wilayah'])}</b> ({esc(format_otomatis(t['total']))}); terendah "
                f"<b>{esc(gab.iloc[-1]['wilayah'])}</b> ({esc(format_otomatis(gab.iloc[-1]['total']))}).")

st.markdown('<div class="cerita"><h4>Ringkasan</h4><ul>' + "".join(f"<li>{x}</li>" for x in poin) + '</ul></div>',
            unsafe_allow_html=True)

# =====================================================
# 9. TABEL GABUNGAN PER WILAYAH
# =====================================================
st.markdown('<div class="sj">Tabel gabungan per wilayah</div>', unsafe_allow_html=True)

baris = ""
for _, r in gab.iterrows():
    baris += (f'<tr><td class="nm">{esc(r["wilayah"])}</td>'
              f'<td class="n u">{esc(format_otomatis(r["umi"]))}</td><td class="n">{angka_id(r["umi_d"])}</td>'
              f'<td class="n u">{esc(format_otomatis(r["kur"]))}</td><td class="n">{angka_id(r["kur_d"])}</td>'
              f'<td class="n u">{esc(format_otomatis(r["total"]))}</td><td class="n">{angka_id(r["total_d"])}</td></tr>')
baris += (f'<tr class="tot"><td class="nm">Total</td>'
          f'<td class="n u">{esc(format_otomatis(tot_umi))}</td><td class="n">{angka_id(deb_umi)}</td>'
          f'<td class="n u">{esc(format_otomatis(tot_kur))}</td><td class="n">{angka_id(deb_kur)}</td>'
          f'<td class="n u">{esc(format_otomatis(tot_umi + tot_kur))}</td><td class="n">{angka_id(deb_umi + deb_kur)}</td></tr>')

st.markdown(
    '<div class="rt-wrap"><table class="rt"><thead><tr><th>Kabupaten/Kota</th>'
    '<th class="n u">UMi (Rp)</th><th class="n">Debitur UMi</th>'
    '<th class="n u">KUR (Rp)</th><th class="n">Debitur KUR</th>'
    '<th class="n u">Total (Rp)</th><th class="n">Total debitur</th></tr></thead>'
    f'<tbody>{baris}</tbody></table></div>', unsafe_allow_html=True)

# =====================================================
# 10. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

st.markdown("""
<div class="foot-p"><b>Catatan</b><br>
• <b>Sumber:</b> SIKP UMi dan KUR 30 November 2026<br>
• Data yang disajikan adalah per tanggal 30 November 2026<br>
• UMi: Ultra Mikro · KUR: Kredit Usaha Rakyat
</div>
""", unsafe_allow_html=True)
