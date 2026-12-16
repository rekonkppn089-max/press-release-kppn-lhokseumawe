import base64
import html
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path

from utils import tampilkan_header, get_data, parse_value

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================
st.set_page_config(
    layout="wide",
    page_title="Monitoring KOPDES dan MBG | KPPN Lhokseumawe",
    page_icon=None,
    initial_sidebar_state="auto",
)

SHEET_KOPDES = "KOPDES"
SHEET_MBG = "MBG"
WARNA_KOPDES = "#0F766E"
WARNA_MBG = "#5B4BB5"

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
.stApp .br-r:not(.p)>div{background:linear-gradient(90deg,var(--a) 0%,color-mix(in srgb,var(--a) 62%,#ffffff) 100%) !important;}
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
    HALAMAN_INI = "Monitoring KOPDES dan MBG"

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
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]

st.markdown("""
<style>
/* ===== Pilihan periode dan pembanding ===== */
.st-key-filterbar{background:#fff;border:1px solid var(--garis);border-radius:14px;box-shadow:var(--bayang);padding:14px 18px 10px !important;}
.st-key-filterbar [data-testid="stVerticalBlock"]{gap:6px;}
.fb-t{font-size:11px;font-weight:700;letter-spacing:.8px;text-transform:uppercase;color:var(--teks2);}
.fb-s{font-size:12.5px;color:var(--teks2);margin:2px 0 10px;}
.st-key-filterbar [data-baseweb="select"]>div{min-height:40px;border-radius:10px;background:#F6F9FC;border:1px solid #E1E8EF;font-size:14px;font-weight:600;color:#0F2A43;}
/* perubahan dibanding periode pembanding */
.dl{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap;}
.dl.up{background:#E6F5EE;color:#0F5C42;} .dl.dn{background:#FDECEC;color:#8F2323;} .dl.nol{background:#EEF2F6;color:#5B6F82;}
.kk-d{margin-top:6px;font-size:12px;color:var(--teks2);display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
/* legenda dan batang pembanding */
.lg{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--teks2);margin:2px 0 6px;}
.lg i{display:inline-block;width:12px;height:8px;border-radius:3px;margin-right:6px;vertical-align:middle;}
.br-r.p{height:5px;margin-top:4px;background:#F3F6F9;}
.br-r.p>div{background:#B8C4D0;}
.br-p{font-size:12px;color:var(--teks2);margin-top:3px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;}
.br{padding:14px 0 14px !important;}
/* tabel: kolom pembanding dibedakan */
table.rt td.cmp,table.rt th.cmp{color:#5B6F82;background:#FAFBFD;}
table.rt td.n.cmp{color:#5B6F82;}
.cerita{border-left:4px solid #1687C9;margin-top:16px !important;}
.kg{margin-bottom:4px;}
.kk{min-height:150px;}
.ph{margin-top:18px;}
.cerita li{margin-bottom:6px;}
.sj{margin-top:22px !important;}
@media(max-width:700px){.kk-v{font-size:22px !important;}}
</style>
""", unsafe_allow_html=True)


def esc(t):
    return html.escape(str(t))


def angka_id(v):
    return f"{int(round(v)):,}".replace(",", ".")


def persen_id(v, desimal=2):
    if pd.isna(v):
        return "-"
    return f"{v:,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".") + "%"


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


def kolom_persis(df, nama):
    for c in df.columns:
        if str(c).strip().lower() == nama:
            return c
    return None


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
    if th:
        return str(th)
    return "Data terbaru"


def muat(raw, peta):
    """Ubah tabel mentah jadi tabel bersih berkolom pemda, nilai-nilai, dan kunci periode (tahun*100 + bulan; 0 bila tidak ada)."""
    d = pd.DataFrame({"pemda": raw[peta["pemda"]].astype(str).str.strip()})
    for k, c in peta.items():
        if k != "pemda":
            d[k] = raw[c].apply(parse_value)
    kt, kb = kolom_persis(raw, "tahun"), kolom_persis(raw, "bulan")
    th = pd.to_numeric(raw[kt], errors="coerce").fillna(0).astype(int) if kt else 0
    bl = raw[kb].map(nomor_bulan).astype(int) if kb else 0
    d["kunci"] = th * 100 + bl
    return d[d["pemda"] != ""]


def ambil_periode(d, kunci):
    """Baris satu periode; nama wilayah yang tercatat dua kali dalam satu periode dipakai yang terakhir."""
    if d.empty or kunci is None:
        return d.iloc[0:0]
    x = d[d["kunci"] == kunci].drop_duplicates("pemda", keep="last")
    return x.sort_values("pemda").reset_index(drop=True)


def selisih(now, prev, satuan="", desimal=0, baik_naik=True):
    """Penanda perubahan berwarna (hijau bila membaik, merah bila memburuk)."""
    if prev is None or pd.isna(now) or pd.isna(prev):
        return ""
    d = now - prev
    if abs(d) < 0.5 * 10 ** -desimal:
        return '<span class="dl nol">▬ tetap</span>'
    naik = d > 0
    kelas = "up" if naik == baik_naik else "dn"
    teks = f"{abs(d):,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f'<span class="dl {kelas}">{"▲ +" if naik else "▼ −"}{teks}{satuan}</span>'


def batang(cur, prev, kol_nilai, kol_pct, satuan, warna, skala_penuh=None, desimal_pct=0, label_pb=""):
    """Daftar batang per wilayah. Bila ada periode pembanding, batang tipis abu-abu di bawahnya menunjukkan posisi pembanding."""
    if cur.empty:
        return '<div class="sh" style="padding:12px 0">Belum ada data.</div>'
    pv = prev.set_index("pemda") if prev is not None and not prev.empty else None
    gabung_maks = cur[kol_nilai].max()
    if pv is not None:
        gabung_maks = max(gabung_maks, pv[kol_nilai].max())
    out = ""
    for _, r in cur.iterrows():
        penuh = r[skala_penuh] if skala_penuh else gabung_maks
        lebar = min(r[kol_nilai] / penuh * 100, 100) if penuh and penuh > 0 else 0
        sebelum = ""
        if pv is not None and r["pemda"] in pv.index:
            p = pv.loc[r["pemda"]]
            penuh_p = p[skala_penuh] if skala_penuh else gabung_maks
            lp = min(p[kol_nilai] / penuh_p * 100, 100) if penuh_p and penuh_p > 0 else 0
            sebelum = (f'<div class="br-r p"><div style="width:{lp:.2f}%"></div></div>'
                       f'<div class="br-p"><span>{label_pb}: {angka_id(p[kol_nilai])} {satuan} · {persen_id(p[kol_pct], desimal_pct)}</span>'
                       f'{selisih(r[kol_nilai], p[kol_nilai], " " + satuan)}</div>')
        elif pv is not None:
            sebelum = f'<div class="br-p"><span>{label_pb}: belum ada data</span></div>'
        out += (f'<div class="br"><div class="br-top"><div class="br-n">{esc(r["pemda"])}</div>'
                f'<div class="br-v"><b>{angka_id(r[kol_nilai])}</b> {satuan} · {persen_id(r[kol_pct], desimal_pct)}</div></div>'
                f'<div class="br-r"><div style="width:{lebar:.2f}%;background:{warna}"></div></div>{sebelum}</div>')
    return out


# =====================================================
# 5. HEADER
# =====================================================
tampilkan_header()

# =====================================================
# 6. DATA
# =====================================================
kop_raw, mbg_raw = get_data(SHEET_KOPDES), get_data(SHEET_MBG)
kop_raw = kop_raw if kop_raw is not None else pd.DataFrame()
mbg_raw = mbg_raw if mbg_raw is not None else pd.DataFrame()

kk_ = ({"pemda": cari_kolom(kop_raw, ["PEMDA", "Wilayah"]), "total": cari_kolom(kop_raw, ["total_desa", "total desa"]),
        "bentuk": cari_kolom(kop_raw, ["terbentuk"])} if not kop_raw.empty else {})
km_ = ({"pemda": cari_kolom(mbg_raw, ["PEMDA", "Wilayah"]), "penerima": cari_kolom(mbg_raw, ["penerima"]),
        "pct": cari_kolom(mbg_raw, ["persentase", "persen"])} if not mbg_raw.empty else {})
ok_k = bool(kk_ and all(kk_.values()))
ok_m = bool(km_ and all(km_.values()))

if not ok_k and not ok_m:
    st.markdown(
        '<div class="notis">Data belum dapat dibaca. Pastikan sheet <b>KOPDES</b> (kolom PEMDA, total_desa, terbentuk) '
        'dan sheet <b>MBG</b> (kolom PEMDA, penerima, persentase) tersedia dan dapat diakses publik.</div>',
        unsafe_allow_html=True)
    st.stop()

kop_all = muat(kop_raw, kk_) if ok_k else pd.DataFrame(columns=["pemda", "total", "bentuk", "kunci"])
mbg_all = muat(mbg_raw, km_) if ok_m else pd.DataFrame(columns=["pemda", "penerima", "pct", "kunci"])

semua_kunci = sorted(set(kop_all["kunci"]) | set(mbg_all["kunci"]), reverse=True)
if not semua_kunci:
    semua_kunci = [0]

# --- Pilihan tahun, bulan, dan pembanding ---
with st.container(key="filterbar"):
    st.markdown('<div class="fb-t">Periode data</div>'
                '<div class="fb-s">Pilih tahun dan bulan yang ditampilkan, lalu bandingkan dengan periode lain.</div>',
                unsafe_allow_html=True)
    f0, f1, f2, f3 = st.columns([0.8, 1.1, 1.4, 1.7], gap="medium")
    _tahun_ada = sorted({k // 100 for k in semua_kunci}, reverse=True)
    with f0:
        _th_pilih = st.selectbox("Tahun", _tahun_ada, index=0, key="kd_tahun",
                                 format_func=lambda t: str(t) if t else "Data terbaru")
    _bulan_ada = sorted({k % 100 for k in semua_kunci if k // 100 == _th_pilih}, reverse=True)
    with f1:
        _bl_pilih = st.selectbox("Bulan", _bulan_ada, index=0, key=f"kd_bulan_{_th_pilih}",
                                 format_func=lambda b: BULAN[b - 1] if b else "Semua bulan")
    kunci_ini = _th_pilih * 100 + _bl_pilih
    _lain = [k for k in semua_kunci if k != kunci_ini]
    with f2:
        _pilihan_pb = [None] + _lain
        _lebih_lama = [k for k in _lain if k < kunci_ini]
        _idx_pb = _pilihan_pb.index(_lebih_lama[0]) if _lebih_lama else 0
        kunci_pb = st.selectbox("Bandingkan dengan", _pilihan_pb, index=_idx_pb, key=f"kd_banding_{kunci_ini}",
                                format_func=lambda k: "Tanpa pembanding" if k is None else label_periode(k),
                                disabled=not _lain)
    with f3:
        st.markdown(
            f'<div class="fb-s" style="margin:6px 0 0">Menampilkan <b>{label_periode(kunci_ini)}</b>'
            + (f' dibandingkan dengan <b>{label_periode(kunci_pb)}</b>.' if kunci_pb is not None else '.')
            + ('' if _lain else ' Belum ada periode lain untuk dibandingkan. Unggah data periode lain lewat halaman admin.')
            + '</div>', unsafe_allow_html=True)

lab_ini = label_periode(kunci_ini)
lab_pb = label_periode(kunci_pb) if kunci_pb is not None else ""

kop = ambil_periode(kop_all, kunci_ini)
mbg = ambil_periode(mbg_all, kunci_ini)
kop_p = ambil_periode(kop_all, kunci_pb) if kunci_pb is not None else None
mbg_p = ambil_periode(mbg_all, kunci_pb) if kunci_pb is not None else None


def hitung_kop(d):
    if d is None or d.empty:
        return d
    d = d.copy()
    d["belum"] = (d["total"] - d["bentuk"]).clip(lower=0)
    d["pct"] = np.where(d["total"] > 0, d["bentuk"] / d["total"] * 100, np.nan)
    return d


kop, kop_p = hitung_kop(kop), hitung_kop(kop_p)


def jumlah(d, kol):
    return d[kol].sum() if d is not None and not d.empty else np.nan


tot_desa, tot_bentuk = jumlah(kop, "total"), jumlah(kop, "bentuk")
tot_desa = 0 if pd.isna(tot_desa) else tot_desa
tot_bentuk = 0 if pd.isna(tot_bentuk) else tot_bentuk
tot_belum = max(tot_desa - tot_bentuk, 0)
pct_kop = tot_bentuk / tot_desa * 100 if tot_desa > 0 else np.nan
tot_mbg = jumlah(mbg, "penerima")
tot_mbg = 0 if pd.isna(tot_mbg) else tot_mbg

pd_desa, pd_bentuk = jumlah(kop_p, "total"), jumlah(kop_p, "bentuk")
ada_pb = kunci_pb is not None and (pd.notna(pd_desa) or not (mbg_p is None or mbg_p.empty))
pd_belum = max(pd_desa - pd_bentuk, 0) if pd.notna(pd_desa) else np.nan
pd_pct = pd_bentuk / pd_desa * 100 if pd.notna(pd_desa) and pd_desa > 0 else np.nan
pd_mbg = jumlah(mbg_p, "penerima")

# --- Judul halaman ---
st.markdown(f"""
<div class="ph">
  <div>
    <div class="ph-k">KPPN LHOKSEUMAWE · DITJEN PERBENDAHARAAN</div>
    <div class="ph-t">Monitoring KOPDES dan MBG</div>
    <div class="ph-s">Koperasi Desa (KOPDES) dan penerima Makan Bergizi Gratis (MBG) per kabupaten/kota</div>
  </div>
  <div class="ph-chip">{esc(lab_ini)}</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 7. EMPAT KOTAK UTAMA (dengan perubahan terhadap pembanding)
# =====================================================
def kd(teks_d):
    return (f'<div class="kk-d">{teks_d} <span>vs {esc(lab_pb)}</span></div>' if teks_d else "")


d_desa = kd(selisih(tot_desa, pd_desa, " desa")) if ada_pb and pd.notna(pd_desa) else ""
d_bentuk = kd(selisih(tot_bentuk, pd_bentuk, " desa")) if ada_pb and pd.notna(pd_bentuk) else ""
d_belum = kd(selisih(tot_belum, pd_belum, " desa", baik_naik=False)) if ada_pb and pd.notna(pd_belum) else ""
d_mbg = kd(selisih(tot_mbg, pd_mbg, " penerima")) if ada_pb and pd.notna(pd_mbg) else ""
sub_mbg = f"di {len(mbg)} kabupaten/kota" if not mbg.empty else "-"

st.markdown(f"""
<div class="kg">
  <div class="kk" style="--a:#0B5394">
    <div class="kk-t">Total desa</div>
    <div class="kk-v">{angka_id(tot_desa)}</div>
    <div class="kk-s">di {len(kop)} kabupaten/kota</div>{d_desa}
  </div>
  <div class="kk" style="--a:{WARNA_KOPDES}">
    <div class="kk-t">Desa mendirikan KOPDES</div>
    <div class="kk-v">{angka_id(tot_bentuk)}</div>
    <div class="kk-s">{persen_id(pct_kop, 0) if pd.notna(pct_kop) else "-"} dari total desa</div>{d_bentuk}
  </div>
  <div class="kk" style="--a:#B45309">
    <div class="kk-t">Belum mendirikan KOPDES</div>
    <div class="kk-v">{angka_id(tot_belum)}</div>
    <div class="kk-s">{persen_id(100 - pct_kop, 0) if pd.notna(pct_kop) else "-"} dari total desa</div>{d_belum}
  </div>
  <div class="kk" style="--a:{WARNA_MBG}">
    <div class="kk-t">Penerima MBG</div>
    <div class="kk-v">{angka_id(tot_mbg)}</div>
    <div class="kk-s">{sub_mbg}</div>{d_mbg}
  </div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# 8. RINGKASAN PERUBAHAN (bahasa sederhana)
# =====================================================
if ada_pb:
    poin = []
    if pd.notna(pd_bentuk):
        d = tot_bentuk - pd_bentuk
        arah = "bertambah" if d > 0 else ("berkurang" if d < 0 else "tidak berubah")
        poin.append(f"Desa yang mendirikan KOPDES <b>{arah}{'' if d == 0 else ' ' + angka_id(abs(d)) + ' desa'}</b> "
                    f"dibanding {esc(lab_pb)} (dari {angka_id(pd_bentuk)} menjadi {angka_id(tot_bentuk)}"
                    + (f"; capaian {persen_id(pd_pct, 0)} menjadi {persen_id(pct_kop, 0)}" if pd.notna(pd_pct) and pd.notna(pct_kop) else "") + ").")
    if pd.notna(pd_mbg):
        d = tot_mbg - pd_mbg
        arah = "naik" if d > 0 else ("turun" if d < 0 else "tetap")
        poin.append(f"Penerima MBG <b>{arah}{'' if d == 0 else ' ' + angka_id(abs(d)) + ' orang'}</b> dibanding {esc(lab_pb)} "
                    f"({angka_id(pd_mbg)} menjadi {angka_id(tot_mbg)}).")
    if mbg_p is not None and not mbg_p.empty and not mbg.empty:
        m = mbg.merge(mbg_p[["pemda", "penerima"]], on="pemda", how="inner", suffixes=("", "_p"))
        if not m.empty:
            m["d"] = m["penerima"] - m["penerima_p"]
            t = m.loc[m["d"].idxmax()]
            if t["d"] > 0:
                poin.append(f"Kenaikan penerima MBG terbesar ada di <b>{esc(t['pemda'])}</b> (+{angka_id(t['d'])} orang).")
    if poin:
        st.markdown('<div class="cerita"><h4>Ringkasan perubahan</h4><ul>' + "".join(f"<li>{p}</li>" for p in poin) + '</ul></div>',
                    unsafe_allow_html=True)

# =====================================================
# 9. GRAFIK PER WILAYAH (KOPDES dan MBG berdampingan)
# =====================================================
st.markdown('<div class="sj">Grafik per wilayah</div>', unsafe_allow_html=True)
if ada_pb:
    st.markdown(f'<div class="lg"><span><i style="background:#0F766E"></i>{esc(lab_ini)}</span>'
                f'<span><i style="background:#B8C4D0"></i>{esc(lab_pb)} (pembanding)</span></div>', unsafe_allow_html=True)

kotak_kop = (f'<div class="pn" style="--a:{WARNA_KOPDES}"><div class="pn-h"><b>Desa yang telah mendirikan KOPDES</b>'
             f'<span>Batang = % dari total desa</span></div>'
             + batang(kop.assign(penuh=kop["total"]), kop_p.assign(penuh=kop_p["total"]) if kop_p is not None and not kop_p.empty else None,
                      "bentuk", "pct", "desa", WARNA_KOPDES, "penuh", 0, lab_pb)
             + '</div>') if not kop.empty else ""
kotak_mbg = (f'<div class="pn" style="--a:{WARNA_MBG}"><div class="pn-h"><b>Penerima Makan Bergizi Gratis</b>'
             f'<span>% = kontribusi terhadap seluruh Aceh</span></div>'
             + batang(mbg, mbg_p if mbg_p is not None and not mbg_p.empty else None, "penerima", "pct", "penerima", WARNA_MBG, None, 2, lab_pb)
             + '</div>') if not mbg.empty else ""
st.markdown(f'<div class="dua">{kotak_kop}{kotak_mbg}</div>', unsafe_allow_html=True)

# =====================================================
# 10. TABEL RINCIAN PER WILAYAH
# =====================================================
st.markdown('<div class="sj">Tabel rincian per wilayah</div>', unsafe_allow_html=True)

semua = pd.merge(kop, mbg, on="pemda", how="outer", suffixes=("", "_m")).sort_values("pemda").reset_index(drop=True)
for c in ("total", "bentuk", "belum", "penerima"):
    if c not in semua:
        semua[c] = np.nan
if ada_pb:
    pk = kop_p[["pemda", "bentuk"]].rename(columns={"bentuk": "bentuk_p"}) if kop_p is not None and not kop_p.empty else pd.DataFrame(columns=["pemda", "bentuk_p"])
    pm = mbg_p[["pemda", "penerima"]].rename(columns={"penerima": "penerima_p"}) if mbg_p is not None and not mbg_p.empty else pd.DataFrame(columns=["pemda", "penerima_p"])
    semua = semua.merge(pk, on="pemda", how="left").merge(pm, on="pemda", how="left")


def sel(v, fmt):
    return "-" if pd.isna(v) else fmt(v)


def sel_d(now, prev, baik_naik=True):
    if pd.isna(now) or pd.isna(prev):
        return "-"
    return selisih(now, prev, "", 0, baik_naik)


baris = ""
for _, r in semua.iterrows():
    baris += (f'<tr><td class="nm">{esc(r["pemda"])}</td>'
              f'<td class="n u">{sel(r["total"], angka_id)}</td>'
              f'<td class="n">{sel(r["bentuk"], angka_id)}</td>')
    if ada_pb:
        baris += (f'<td class="n cmp">{sel(r.get("bentuk_p"), angka_id)}</td>'
                  f'<td class="n">{sel_d(r["bentuk"], r.get("bentuk_p"))}</td>')
    baris += (f'<td class="n">{sel(r["belum"], angka_id)}</td>'
              f'<td class="n">{sel(r.get("pct"), lambda v: persen_id(v, 0))}</td>'
              f'<td class="n u">{sel(r["penerima"], angka_id)}</td>')
    if ada_pb:
        baris += (f'<td class="n cmp">{sel(r.get("penerima_p"), angka_id)}</td>'
                  f'<td class="n">{sel_d(r["penerima"], r.get("penerima_p"))}</td>')
    baris += f'<td class="n">{sel(r.get("pct_m"), lambda v: persen_id(v, 2))}</td></tr>'

baris += (f'<tr class="tot"><td class="nm">Total</td>'
          f'<td class="n u">{angka_id(tot_desa)}</td><td class="n">{angka_id(tot_bentuk)}</td>')
if ada_pb:
    baris += (f'<td class="n cmp">{sel(pd_bentuk, angka_id)}</td><td class="n">{sel_d(tot_bentuk, pd_bentuk)}</td>')
baris += (f'<td class="n">{angka_id(tot_belum)}</td><td class="n">{persen_id(pct_kop, 0) if pd.notna(pct_kop) else "-"}</td>'
          f'<td class="n u">{angka_id(tot_mbg)}</td>')
if ada_pb:
    baris += (f'<td class="n cmp">{sel(pd_mbg, angka_id)}</td><td class="n">{sel_d(tot_mbg, pd_mbg)}</td>')
baris += '<td class="n">-</td></tr>'

kepala = ('<th>Kabupaten/Kota</th><th class="n u">Total desa</th>'
          f'<th class="n">KOPDES {esc(lab_ini)}</th>'
          + (f'<th class="n cmp">KOPDES {esc(lab_pb)}</th><th class="n">Perubahan</th>' if ada_pb else '')
          + '<th class="n">Belum</th><th class="n">% KOPDES</th>'
          f'<th class="n u">MBG {esc(lab_ini)}</th>'
          + (f'<th class="n cmp">MBG {esc(lab_pb)}</th><th class="n">Perubahan</th>' if ada_pb else '')
          + '<th class="n">% MBG</th>')
st.markdown(f'<div class="rt-wrap"><table class="rt"><thead><tr>{kepala}</tr></thead><tbody>{baris}</tbody></table></div>',
            unsafe_allow_html=True)

# =====================================================
# 11. KEMBALI DAN CATATAN KAKI
# =====================================================
st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
if st.button("Kembali ke Menu Utama", type="secondary"):
    st.switch_page("Home.py")

st.markdown("""
<div class="foot-p"><b>Keterangan</b><br>
• <b>Sumber:</b> SINTESA<br>
• KOPDES: Koperasi Desa · MBG: Makan Bergizi Gratis<br>
• <b>% MBG:</b> kontribusi penerima MBG tiap kabupaten/kota terhadap total penerima MBG seluruh Aceh, bukan persentase terhadap jumlah penduduk atau sasaran wilayah itu sendiri. Angkanya mengikuti kolom persentase pada sumber data<br>
• <b>% KOPDES:</b> desa yang sudah mendirikan KOPDES dibagi total desa di kabupaten/kota yang sama
</div>
""", unsafe_allow_html=True)
