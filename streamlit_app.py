"""ShopIntent (Streamlit): prediksi niat beli pengunjung online shop.

Tampilan Beranda, Evaluasi Model, dan Profil memakai index.html + style.css yang sama dengan versi Flask,
dimuat di dalam bingkai (iframe). Halaman Prediksi memakai form Streamlit dengan gaya yang disesuaikan.

Jalankan: streamlit run streamlit_app.py
"""
import base64, json, os, re, sys, warnings

import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)  # fe_utils.py harus bisa diimpor saat memuat model

HALAMAN = ["Beranda", "Prediksi", "Evaluasi Model", "Profil"]
VIEW = {"Beranda": "beranda", "Prediksi": "prediksi", "Evaluasi Model": "model", "Profil": "profil"}
VARIAN = {"Model lengkap": "lengkap", "Tanpa PageValues": "tanpa_pagevalues"}
VARIAN_META = {"lengkap": "Model lengkap · threshold 0,614 · F1 uji 0,68 · PR-AUC uji 0,74",
               "tanpa_pagevalues": "Tanpa PageValues · threshold 0,448 · F1 uji 0,42 · PR-AUC uji 0,37 · Kinerja jauh lebih rendah daripada model lengkap."}
SPECIAL = ["0", "0.2", "0.4", "0.6", "0.8", "1"]
DEFAULTS = dict(Administrative=1, Administrative_Duration=30.0, Informational=0, Informational_Duration=0.0,
                ProductRelated=18, ProductRelated_Duration=600.0, BounceRates=0.3, ExitRates=2.5, PageValues=0.0,
                SpecialDay="0", Month="May", VisitorType="Returning_Visitor", Weekend=False,
                OperatingSystems="2", Browser="2", Region="1", TrafficType="2")
PRESETS = {
    "intens": ("Contoh: sesi intens", dict(Administrative=2, Administrative_Duration=60.0, Informational=1, Informational_Duration=40.0,
               ProductRelated=30, ProductRelated_Duration=1200.0, BounceRates=1.0, ExitRates=2.0, PageValues=25.0, SpecialDay="0",
               Month="Nov", VisitorType="Returning_Visitor", Weekend=False, OperatingSystems="2", Browser="2", Region="1", TrafficType="2")),
    "singkat": ("Contoh: sesi singkat", dict(Administrative=0, Administrative_Duration=0.0, Informational=0, Informational_Duration=0.0,
                ProductRelated=2, ProductRelated_Duration=30.0, BounceRates=20.0, ExitRates=20.0, PageValues=0.0, SpecialDay="0",
                Month="May", VisitorType="Returning_Visitor", Weekend=False, OperatingSystems="1", Browser="1", Region="3", TrafficType="1")),
    "baru": ("Contoh: pengunjung baru", dict(Administrative=1, Administrative_Duration=20.0, Informational=0, Informational_Duration=0.0,
             ProductRelated=8, ProductRelated_Duration=250.0, BounceRates=4.0, ExitRates=8.0, PageValues=0.0, SpecialDay="0",
             Month="Sep", VisitorType="New_Visitor", Weekend=True, OperatingSystems="2", Browser="2", Region="1", TrafficType="2")),
}


def baca(nama, mode="r"):
    with open(os.path.join(BASE, nama), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


@st.cache_resource
def muat_model():
    info = json.loads(baca("model_info.json"))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        semua = {k: dict(v, model=joblib.load(os.path.join(BASE, v["berkas"]))) for k, v in info["semua"].items()}
    return info, semua


@st.cache_data
def aset():
    css = baca("style.css")
    html = baca("index.html")
    foto = "data:image/jpeg;base64," + base64.b64encode(baca("icon/foto.jpg", "rb")).decode()
    return css, html, foto


SHIM = """<script>
/* Di dalam bingkai Streamlit, ubah riwayat/penyimpanan menjadi aman. */
["pushState","replaceState"].forEach(function(k){var o=history[k];history[k]=function(){try{return o.apply(history,arguments)}catch(e){}}});
</script>"""


def dokumen(view, css, html, foto, hanya_hero=False):
    """Bangun halaman penuh dari index.html: hanya satu tampilan yang diperlihatkan, tanpa sidebar."""
    h = html.replace('<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>")
    h = h.replace('src="icon/foto.jpg"', f'src="{foto}"')
    extra = (".side,.m-top,.side-toggle{display:none!important}"
             ".deck{left:0!important;position:fixed;inset:0}"
             ".view{opacity:0!important;visibility:hidden!important;pointer-events:none!important}"
             f"#v-{view}{{opacity:1!important;visibility:visible!important;transform:none!important;pointer-events:auto!important}}"
             ".hero-cta{display:none!important}")
    if hanya_hero:
        extra += (f"#v-{view} .page>:not(.hero-panel){{display:none!important}}"
                  f"#v-{view} .page{{width:100%!important;padding:24px 0 0!important}}"
                  "body{background:transparent!important;background-image:none!important}.view{overflow:hidden!important}")
    h = h.replace("</head>", f"<style>{extra}</style>{SHIM}</head>", 1)
    return h


def halaman_statis(view, tinggi=900, hanya_hero=False):
    css, html, foto = aset()
    components.html(dokumen(view, css, html, foto, hanya_hero), height=tinggi, scrolling=not hanya_hero)


def persen(x):
    return f"{x * 100:.1f}".replace(".", ",") + "%"


def prediksi(semua, fitur, varian, nilai):
    d = dict(nilai)
    d["BounceRates"] = float(d["BounceRates"]) / 100
    d["ExitRates"] = float(d["ExitRates"]) / 100
    d["SpecialDay"] = float(d["SpecialDay"])
    if varian == "tanpa_pagevalues":
        d["PageValues"] = 0.0
    df = pd.DataFrame([d])[fitur]
    out = []
    for kode in ["lr", "dt", "rf"]:
        m = semua[f"{kode}_{varian}"]
        p = float(m["model"].predict_proba(df)[0, 1])
        t = float(m["threshold"])
        out.append(dict(kode=kode, nama=m["nama"], probability=p, threshold=t, label=int(p >= t), f1_uji=float(m["metrik_uji"]["F1"])))
    return out


def html_hasil(varian_label, varian, hasil):
    """Kartu hasil + perbandingan tiga model, memakai kelas CSS yang sama dengan versi Flask."""
    rf = next(x for x in hasil if x["kode"] == "rf")
    yes = rf["label"] == 1
    circ = 364.42
    off = circ * (1 - rf["probability"])
    judul = "Sesi ini diprediksi berakhir dengan pembelian" if yes else "Sesi ini diprediksi tidak berakhir dengan pembelian"
    teks = ("Probabilitas pembelian mencapai atau melampaui threshold model." if yes
            else "Probabilitas pembelian berada di bawah threshold model.")
    fine = ("Varian tanpa PageValues kurang akurat (F1 uji 0,42). Perlakukan hasil ini sebagai perkiraan kasar."
            if varian == "tanpa_pagevalues" else "Prediksi menggambarkan pola pada data historis dan bukan kepastian perilaku pengunjung.")
    n_yes = sum(x["label"] for x in hasil)
    ringkas = ("Ketiga model sepakat: sesi ini diprediksi membeli." if n_yes == 3 else
               "Ketiga model sepakat: sesi ini diprediksi tidak membeli." if n_yes == 0 else
               f"{n_yes} dari 3 model memprediksi membeli, jadi model berbeda pendapat.")
    catatan = ("Kesepakatan ketiga model membuat hasil lebih meyakinkan. Random Forest tetap menjadi acuan karena kinerjanya terbaik pada data uji."
               if n_yes in (0, 3) else
               "Jika model berbeda pendapat, utamakan Random Forest karena kinerjanya terbaik pada data uji (F1 dan PR-AUC tertinggi).")
    baris = "".join(
        f'<div class="cmp-row"><div class="cmp-name">{x["nama"]}{"<em>dipakai</em>" if x["kode"] == "rf" else ""}</div>'
        f'<div class="cmp-track"><i class="{"yes" if x["label"] else "no"}" style="width:{x["probability"] * 100:.1f}%"></i>'
        f'<b style="left:{x["threshold"] * 100:.1f}%"></b></div>'
        f'<div class="cmp-val"><strong>{persen(x["probability"])}</strong><span>thr {persen(x["threshold"])}</span></div></div>' for x in hasil)
    tabel = "".join(
        f'<tr class="{"pick" if x["kode"] == "rf" else ""}"><td>{x["nama"]}</td><td class="num">{persen(x["probability"])}</td>'
        f'<td><span class="dec {"yes" if x["label"] else "no"}">{"Membeli" if x["label"] else "Tidak"}</span></td>'
        f'<td class="num">{x["f1_uji"]:.3f}'.replace(".", ",") + '</td></tr>' for x in hasil)
    return f"""<div class="page" style="padding:8px 0 24px;width:100%">
<div class="result" data-state="{"yes" if yes else "no"}">
  <div class="gauge"><svg viewBox="0 0 140 140"><circle class="bg" cx="70" cy="70" r="58"/>
    <circle class="fg" cx="70" cy="70" r="58" stroke-dasharray="364.4" style="stroke-dashoffset:{off:.1f}"/>
    <line class="tick" x1="70" y1="6" x2="70" y2="22" transform="rotate({rf["threshold"] * 360:.1f} 70 70)"/></svg>
    <div class="gauge-center"><b>{persen(rf["probability"])}</b><span>peluang beli</span></div></div>
  <div><span class="verdict">{"Berpotensi membeli" if yes else "Belum berpotensi membeli"}</span>
    <h3>{judul}</h3><p>{teks}</p>
    <div class="facts"><div class="fact"><b>{persen(rf["probability"])}</b>Probabilitas beli</div>
      <div class="fact"><b>{persen(rf["threshold"])}</b>Threshold</div>
      <div class="fact"><b>{varian_label}</b>Random Forest</div></div>
    <p class="fine{" warn" if varian == "tanpa_pagevalues" else ""}">{fine}</p></div>
</div>
<section class="cmp"><div class="block-head"><h2>Bandingkan ketiga model</h2><p>{ringkas}</p></div>
<div class="two-col" style="grid-template-columns:1.25fr 1fr">
  <div class="card"><h3 class="t">Probabilitas pembelian per model</h3>
    <p class="sub-t">Batang = peluang beli menurut model. Garis hitam = threshold: batang yang melewatinya berarti model memprediksi membeli.</p>
    <div class="cmp-rows">{baris}</div>
    <div class="cmp-legend"><span><i class="lg yes"></i>Membeli</span><span><i class="lg no"></i>Tidak membeli</span><span><i class="lg thr"></i>Threshold model</span></div></div>
  <div class="card"><h3 class="t">Ringkasan</h3>
    <div class="table-wrap"><table class="data cmp-table"><thead><tr><th>Model</th><th class="num">Peluang</th><th>Keputusan</th><th class="num">F1 uji</th></tr></thead><tbody>{tabel}</tbody></table></div>
    <p class="note" style="margin:0">{catatan}</p></div>
</div></section></div>"""


def iframe_hasil(varian_label, varian, hasil, sempit=False):
    css, _, _ = aset()
    doc = (f"<!doctype html><html lang='id'><head><meta charset='utf-8'>"
           f"<link href='https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap' rel='stylesheet'>"
           f"<style>{css}body{{height:auto!important;overflow:auto!important;background-image:none!important;background:transparent!important}}</style></head>"
           f"<body>{html_hasil(varian_label, varian, hasil)}</body></html>")
    components.html(doc, height=1000 if sempit else 800, scrolling=True)


GAYA = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root{--leaf:#2f5a3a;--green:#4f8c32;--sand:#efe3cf;--sheet:#f4f1e9;--card:#fffdf9;--ink:#1f2b22;--ink2:#4b5650;--line:#e6e0d2}
html,body,.stApp,.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp h1,.stApp h2,.stApp h3,.stApp li,.stApp small,.stApp b,.stApp div[data-testid="stMarkdownContainer"]{font-family:'Plus Jakarta Sans','Segoe UI',system-ui,sans-serif}
[data-testid="stIconMaterial"],span[class*="material-symbols"],.material-symbols-rounded{font-family:'Material Symbols Rounded'!important;color:var(--ink2)}
.stApp{background:var(--sheet)!important}
.stApp,.stApp p,.stApp label,.stApp span,.stApp li,.stApp h1,.stApp h2,.stApp h3,.stApp small,.stApp div[data-testid="stMarkdownContainer"]{color:var(--ink)}
header[data-testid="stHeader"]{background:transparent!important;box-shadow:none!important;pointer-events:none}
header[data-testid="stHeader"] button,header[data-testid="stHeader"] a{pointer-events:auto}
[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],[data-testid="stStatusWidget"],div[data-testid="stDecoration"],footer{display:none!important}
[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapseButton"]{visibility:visible!important;opacity:1!important}
[data-testid="stSidebarCollapsedControl"] button,[data-testid="stExpandSidebarButton"]{background:#fff!important;border:1px solid var(--line)!important;border-radius:50%!important;box-shadow:0 6px 16px -8px rgba(0,0,0,.35)}
div[data-testid="stElementContainer"]:has(> div > div > style),div.element-container:has(style){display:none!important}
.block-container,div[data-testid="stMainBlockContainer"]{padding:0 0 40px 0!important;max-width:100%!important}
section[data-testid="stSidebar"]{background:#fdfcf7!important;border-right:1px solid var(--line)}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"],section[data-testid="stSidebar"] .block-container{padding:24px 16px!important}
.brand{display:flex;align-items:center;gap:12px;margin-bottom:22px}
.brand .logo{width:46px;height:46px;border-radius:14px;background:var(--leaf);display:grid;place-items:center}
.brand .logo svg{width:24px;height:24px;stroke:#fff;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.brand b{font-size:20px;display:block;line-height:1.15;color:var(--ink)}.brand small{color:var(--ink2)!important;font-size:12px}
/* Tombol umum */
.stButton>button,button[data-testid^="stBaseButton"]{border-radius:14px;border:1px solid var(--line);background:#fff;color:var(--ink);font-weight:600;padding:9px 18px;box-shadow:none}
.stButton>button p,button[data-testid^="stBaseButton"] p{color:inherit!important;font-weight:inherit}
.stButton>button:hover{border-color:var(--green);color:var(--green)}
/* Tombol utama = hijau */
.stButton>button[kind="primary"],button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"],div[data-testid="stFormSubmitButton"]>button{background:var(--green)!important;border-color:var(--green)!important;color:#fff!important;font-weight:700}
.stButton>button[kind="primary"] *,button[data-testid="stBaseButton-primary"] *,button[data-testid="stBaseButton-primaryFormSubmit"] *,div[data-testid="stFormSubmitButton"]>button *{color:#fff!important}
div[data-testid="stFormSubmitButton"]>button{padding:11px 34px;border-radius:999px}
/* Menu sidebar */
section[data-testid="stSidebar"] .stButton>button{width:100%;justify-content:flex-start;text-align:left;border:0;background:transparent;color:var(--ink2);padding:13px 16px;border-radius:14px;font-size:15px;font-weight:500}
section[data-testid="stSidebar"] .stButton>button>div{justify-content:flex-start}
section[data-testid="stSidebar"] .stButton>button:hover{background:#f3efe5;color:var(--ink)}
section[data-testid="stSidebar"] .stButton>button[kind="primary"],section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]{background:var(--leaf)!important;border:0!important;font-weight:700;box-shadow:0 12px 22px -16px rgba(35,69,48,.9)}
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]{margin-bottom:-8px}
.sidecard{margin-top:36px;padding:14px 16px;border-radius:16px;background:var(--sand);font-size:12px;color:var(--ink2);line-height:1.6}
.sidecard b{color:var(--ink)!important;font-size:12.5px}.sidecard,.sidecard *{color:var(--ink2)}
div[data-testid="stForm"]{border:0!important;padding:0!important;background:transparent}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:22px}
div[data-testid="stColumn"] div[data-testid="stVerticalBlockBorderWrapper"]{background:var(--card);border:1px solid var(--line);border-radius:22px;padding:6px 8px}
.kartu{display:flex;align-items:center;gap:12px;margin-bottom:8px}
.kartu span{width:40px;height:40px;border-radius:12px;background:var(--leaf);display:grid;place-items:center;font-size:18px}
.kartu b{font-size:16px;display:block}.kartu small{color:var(--ink2)!important;font-size:12.5px}
div[data-baseweb="input"],div[data-baseweb="select"]>div,div[data-baseweb="base-input"]{border-radius:12px!important;background:#fff!important;border-color:var(--line)!important}
div[data-baseweb="input"] input,div[data-baseweb="select"] *{color:var(--ink)!important}
label[data-testid="stWidgetLabel"] p{font-size:13px;font-weight:600;color:var(--ink2)!important}
.meta{color:var(--ink2);font-size:13px;margin:6px 0 14px}
iframe{border:0;width:100%;display:block}
</style>
"""
GAYA_PENUH = """<style>
.block-container,div[data-testid="stMainBlockContainer"]{padding:0!important}
section[data-testid="stMain"],section.main{overflow:hidden!important}
section[data-testid="stMain"] div[data-testid="stVerticalBlock"],section.main div[data-testid="stVerticalBlock"]{gap:0!important}
section[data-testid="stMain"] iframe,section.main iframe{height:100vh!important;height:100dvh!important}
</style>"""
GAYA_PREDIKSI = """<style>
.block-container,div[data-testid="stMainBlockContainer"]{padding:0 clamp(16px,3vw,40px) 48px!important}
</style>"""


def main():
    st.set_page_config(page_title="ShopIntent", page_icon="🛒", layout="wide")
    st.markdown(GAYA, unsafe_allow_html=True)
    info, semua = muat_model()
    fitur, opsi = info["fitur_masukan"], info["opsi_kategori"]

    with st.sidebar:
        st.markdown('<div class="brand"><span class="logo"><svg viewBox="0 0 24 24"><path d="M3 4h2.2l2 11h10.4l2-8H6.3"/><circle cx="9" cy="19.5" r="1.4"/><circle cx="17" cy="19.5" r="1.4"/></svg></span><div><b>ShopIntent</b><small>Niat beli pengunjung</small></div></div>',
                    unsafe_allow_html=True)
        if "halaman" not in st.session_state:
            st.session_state.halaman = HALAMAN[0]
        for nama in HALAMAN:
            if st.button(nama, key="nav_" + nama, use_container_width=True,
                         type="primary" if st.session_state.halaman == nama else "secondary"):
                st.session_state.halaman = nama
                st.rerun()
        halaman = st.session_state.halaman
        st.markdown('<div class="sidecard"><b>Nasywa Widia Putri · 2455301143</b><br>Machine Learning<br>'
                    'Dosen: Assad Hidayat, S.Kom., M.Kom.<br>Politeknik Caltex Riau</div>', unsafe_allow_html=True)

    if halaman != "Prediksi":
        st.markdown(GAYA_PENUH, unsafe_allow_html=True)
        halaman_statis(VIEW[halaman], 900)
        return

    st.markdown(GAYA_PREDIKSI, unsafe_allow_html=True)
    halaman_statis("prediksi", 250, hanya_hero=True)
    ss = st.session_state
    if "v" not in ss:
        ss.v = dict(DEFAULTS)
    if "varian_label" not in ss:
        ss.varian_label = "Model lengkap"
    c = st.columns([1.2, 1.2, 1.3, 1.3, 1.5, 0.7])
    for col, nama in zip(c[:2], VARIAN):
        if col.button(nama, key="var_" + nama, use_container_width=True,
                      type="primary" if ss.varian_label == nama else "secondary"):
            ss.varian_label = nama; ss.pop("hasil", None); st.rerun()
    for col, kode in zip(c[2:5], PRESETS):
        if col.button(PRESETS[kode][0], key="p_" + kode, use_container_width=True):
            ss.v = dict(PRESETS[kode][1]); ss.pop("hasil", None); st.rerun()
    if c[5].button("Reset", key="reset", use_container_width=True):
        ss.v = dict(DEFAULTS); ss.pop("hasil", None); st.rerun()
    label = ss.varian_label
    varian = VARIAN[label]
    st.markdown(f'<p class="meta"><b>{VARIAN_META[varian].split(" · ")[0]}</b> · ' + " · ".join(VARIAN_META[varian].split(" · ")[1:]) + "</p>",
                unsafe_allow_html=True)
    v = ss.v
    with st.form("form"):
        k1, k2, k3 = st.columns(3)
        x = {}
        with k1, st.container(border=True):
            st.markdown('<div class="kartu"><span style="color:#fff">▤</span><div><b>Aktivitas Halaman</b><small>Jumlah halaman dan durasi</small></div></div>', unsafe_allow_html=True)
            x["Administrative"] = st.number_input("Administrative (halaman)", 0, 100, int(v["Administrative"]))
            x["Administrative_Duration"] = st.number_input("Administrative_Duration (detik)", 0.0, 10000.0, float(v["Administrative_Duration"]))
            x["Informational"] = st.number_input("Informational (halaman)", 0, 100, int(v["Informational"]))
            x["Informational_Duration"] = st.number_input("Informational_Duration (detik)", 0.0, 10000.0, float(v["Informational_Duration"]))
            x["ProductRelated"] = st.number_input("ProductRelated (halaman)", 0, 1000, int(v["ProductRelated"]))
            x["ProductRelated_Duration"] = st.number_input("ProductRelated_Duration (detik)", 0.0, 100000.0, float(v["ProductRelated_Duration"]))
        with k2, st.container(border=True):
            st.markdown('<div class="kartu"><span style="color:#fff">◔</span><div><b>Perilaku Sesi</b><small>Indikator dari alat analitik</small></div></div>', unsafe_allow_html=True)
            x["BounceRates"] = st.number_input("BounceRates (%)", 0.0, 100.0, float(v["BounceRates"]))
            x["ExitRates"] = st.number_input("ExitRates (%)", 0.0, 100.0, float(v["ExitRates"]))
            x["PageValues"] = st.number_input("PageValues", 0.0, 500.0, float(v["PageValues"]), disabled=(varian == "tanpa_pagevalues"),
                                              help="Tidak dipakai pada varian Tanpa PageValues." if varian == "tanpa_pagevalues" else None)
            x["SpecialDay"] = st.selectbox("SpecialDay (0 sampai 1)", SPECIAL, SPECIAL.index(str(v["SpecialDay"])))
        with k3, st.container(border=True):
            st.markdown('<div class="kartu"><span style="color:#fff">◎</span><div><b>Konteks Kunjungan</b><small>Waktu, pengunjung, perangkat</small></div></div>', unsafe_allow_html=True)
            x["Month"] = st.selectbox("Month", opsi["Month"], opsi["Month"].index(v["Month"]))
            x["VisitorType"] = st.selectbox("VisitorType", opsi["VisitorType"], opsi["VisitorType"].index(v["VisitorType"]))
            x["OperatingSystems"] = st.selectbox("OperatingSystems", opsi["OperatingSystems"], opsi["OperatingSystems"].index(str(v["OperatingSystems"])))
            x["Browser"] = st.selectbox("Browser", opsi["Browser"], opsi["Browser"].index(str(v["Browser"])))
            x["Region"] = st.selectbox("Region", opsi["Region"], opsi["Region"].index(str(v["Region"])))
            x["TrafficType"] = st.selectbox("TrafficType", opsi["TrafficType"], opsi["TrafficType"].index(str(v["TrafficType"])))
            x["Weekend"] = st.toggle("Akhir pekan", bool(v["Weekend"]))
        st.caption("Periksa isian, lalu tekan Prediksi. Hasil berupa probabilitas pembelian dan keputusan berdasarkan threshold model.")
        kirim = st.form_submit_button("Prediksi", type="primary")
    if kirim:
        ss.v = {**x}
        ss.hasil = (label, varian, prediksi(semua, fitur, varian, x))
    if "hasil" in ss:
        lbl, vr, hasil = ss.hasil
        iframe_hasil(lbl, vr, hasil)


main()
