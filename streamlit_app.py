"""ShopIntent (Streamlit): prediksi niat beli pengunjung online shop.

Semua halaman (Beranda, Prediksi, Evaluasi Model, Profil) memakai index.html + style.css yang sama dengan
versi Flask, dimuat di dalam bingkai (iframe). Saat tombol Prediksi ditekan, data sesi dikirim ke Python
lewat kolom tersembunyi (si_bridge), lalu hasil ketiga model dikembalikan ke halaman yang sama.

Jalankan: streamlit run streamlit_app.py
"""
import base64, json, os, sys, warnings

import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)  # fe_utils.py harus bisa diimpor saat memuat model

HALAMAN = ["Beranda", "Prediksi", "Evaluasi Model", "Profil"]
VIEW = {"Beranda": "beranda", "Prediksi": "prediksi", "Evaluasi Model": "model", "Profil": "profil"}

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
/* Di dalam bingkai Streamlit, ubah riwayat menjadi aman. */
["pushState","replaceState"].forEach(function(k){var o=history[k];history[k]=function(){try{return o.apply(history,arguments)}catch(e){}}});
</script>"""

# Bingkai menyesuaikan tinggi isinya, sehingga hanya ada satu scroll (milik Streamlit).
# Jika browser tidak mengizinkan, bingkai kembali memakai scroll di dalamnya.
AUTO = """<script>
(function(){
  var MODE='__MODE__';           /* full = Beranda (pas satu layar), page = Evaluasi/Profil, pred = Prediksi */
  var de=document.documentElement, pw=null, pd=null, f=null;
  try{ pw=window.parent; pd=pw.document; f=window.frameElement; }catch(e){ pw=null; }

  function gaya(id, css){
    var el=pd.getElementById(id);
    if(css===null){ if(el) el.remove(); return; }
    if(!el){ el=pd.createElement('style'); el.id=id; pd.head.appendChild(el); }
    el.textContent=css;
  }
  function testid(el){ return (el && el.getAttribute && el.getAttribute('data-testid')) || ''; }

  /* Tandai pembungkus Streamlit di sekitar bingkai: padding, jarak antarelemen, dan wadah scroll. */
  function tandai(){
    var scroller=null, p=f.parentElement;
    while(p && p!==pd.body && p!==pd.documentElement){
      var cs=pw.getComputedStyle(p);
      if(parseFloat(cs.paddingTop)>0||parseFloat(cs.paddingBottom)>0||parseFloat(cs.paddingLeft)>0) p.setAttribute('data-si-pad','');
      if(parseFloat(cs.rowGap)>0) p.setAttribute('data-si-gap','');
      if(!scroller && /(auto|scroll)/.test(cs.overflowY) && p.clientHeight>0) scroller=p;
      p=p.parentElement;
    }
    return scroller;
  }
  /* Pembungkus langsung bingkai tidak boleh punya tinggi tetap atau memotong isi. */
  function lepasBatas(){
    var p=f.parentElement, n=0;
    while(p && n<6 && !/stVerticalBlock|stMainBlockContainer|stMain$/.test(testid(p)) && p!==pd.body){
      p.style.setProperty('height','auto','important');
      p.style.setProperty('max-height','none','important');
      p.style.setProperty('min-height','0','important');
      p.style.setProperty('overflow','visible','important');
      p=p.parentElement; n++;
    }
  }
  /* Sembunyikan tombol Share, bintang, edit, GitHub di header Streamlit Cloud; tombol sidebar tetap. */
  function rapikanHeader(){
    var hd=pd.querySelector('header[data-testid="stHeader"]')||pd.querySelector('header');
    if(!hd) return;
    hd.querySelectorAll('button, a').forEach(function(b){
      var info=((b.getAttribute('aria-label')||'')+' '+(b.getAttribute('title')||'')+' '+testid(b)+' '+(b.textContent||'')).toLowerCase();
      var sidebar=/sidebar|keyboard_double_arrow|chevron/.test(info) || (b.closest && b.closest('[data-testid*="Sidebar"],[data-testid*="sidebar"]'));
      var kiri=b.getBoundingClientRect().left < pw.innerWidth/2;   /* tombol sidebar selalu di kiri */
      if(!sidebar && !kiri) b.style.setProperty('display','none','important');
    });
  }
  function keAtas(sc){
    try{ if(sc) sc.scrollTop=0; if(pd.scrollingElement) pd.scrollingElement.scrollTop=0; }catch(e){}
  }
  function atur(pertama){
    var sc=null;
    if(MODE==='pred'){ gaya('si-page',null); gaya('si-full',null); sc=tandai(); }
    else{
      sc=tandai();
      gaya('si-page','[data-si-pad]{padding:0!important}[data-si-gap]{gap:0!important}');
    }
    var tinggi=sc?sc.clientHeight:pw.innerHeight;
    de.style.setProperty('--ph',tinggi+'px');
    if(pertama){
      var adaHasil=window.SI_STATE && window.SI_STATE.reqRaw;
      if(MODE!=='pred' || !adaHasil) keAtas(sc);   /* halaman baru dibuka dari atas */
    }
    return {sc:sc,tinggi:tinggi};
  }
  var info=null, sudah=false;
  function tinggiIsi(){
    var r=document.body.getBoundingClientRect().height;
    return Math.ceil(Math.max(r, document.body.scrollHeight));
  }
  function fit(){
    try{
      if(!f) throw 0;
      if(!info){ info=atur(!sudah); sudah=true; }
      var h=tinggiIsi();
      if(h<50) return;
      f.style.height=h+'px'; f.setAttribute('height',h); de.classList.add('fit');
      lepasBatas(); rapikanHeader();
      if(MODE==='full'){
        if(h<=info.tinggi+2){
          gaya('si-full','html,body{overflow:hidden!important}[data-si-scroll]{overflow:hidden!important}');
          if(info.sc){ info.sc.setAttribute('data-si-scroll',''); info.sc.scrollTop=0; }
        } else gaya('si-full',null);
      } else { gaya('si-full',null); }
    }catch(e){ de.classList.add('inner-scroll'); }
  }
  function ulang(){ info=null; fit(); }
  window.addEventListener('load',fit);
  if(window.ResizeObserver) new ResizeObserver(fit).observe(document.body);
  if(pw){ try{ pw.addEventListener('resize',ulang); window.addEventListener('pagehide',function(){ pw.removeEventListener('resize',ulang); }); }catch(e){} }
  if(document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  setTimeout(fit,50); setTimeout(fit,600); setTimeout(fit,2000); setTimeout(fit,5000);
})();
</script>"""

TINGGI_OTOMATIS = """
html,body{height:auto!important;min-height:0!important;overflow:visible!important}
body{display:flow-root!important;margin:0!important}
html.fit,html.fit body{overflow:hidden!important}
html.inner-scroll,html.inner-scroll body{height:100%!important;overflow:auto!important}
"""


# Penghubung halaman Prediksi <-> Python.
# fetch("/compare") di index.html dicegat: data dikirim ke kolom tersembunyi Streamlit (si_bridge),
# Streamlit menjalankan ulang skrip, lalu hasilnya dikirim balik lewat window.SI_STATE.
JEMBATAN = """<script>
(function(){
  var S=window.SI_STATE||{}, memulihkan=false, asli=window.fetch;
  function balas(obj){
    return Promise.resolve(new Response(JSON.stringify(obj),{status:obj&&obj.error?400:200,headers:{'Content-Type':'application/json'}}));
  }
  function kirim(raw){
    return new Promise(function(ok,gagal){
      try{
        var pw=window.parent, pd=pw.document;
        var inp=pd.querySelector('input[aria-label="si_bridge"]')||pd.querySelector('.st-key-si_bridge input');
        if(!inp) throw new Error('Penghubung ke Python tidak ditemukan. Muat ulang halaman.');
        var setter=Object.getOwnPropertyDescriptor(pw.HTMLInputElement.prototype,'value').set;
        setter.call(inp, JSON.stringify({t:Date.now(), body:raw}));
        inp.dispatchEvent(new pw.Event('input',{bubbles:true}));
        var k={key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,cancelable:true};
        inp.dispatchEvent(new pw.KeyboardEvent('keydown',k));
        inp.dispatchEvent(new pw.KeyboardEvent('keypress',k));
        inp.dispatchEvent(new pw.KeyboardEvent('keyup',k));
        setTimeout(function(){ inp.dispatchEvent(new pw.FocusEvent('focusout',{bubbles:true})); inp.dispatchEvent(new pw.FocusEvent('blur')); },120);
        setTimeout(function(){ gagal(new Error('Server Streamlit belum merespons. Muat ulang halaman, lalu tekan Prediksi lagi.')); },20000);
      }catch(e){ gagal(e); }
    });
  }
  window.fetch=function(url,opt){
    var u=String(url), raw=(opt&&opt.body)||'';
    if(/compare$/.test(u)){
      if(S.res && (S.reqRaw===raw || memulihkan)){ memulihkan=false; return balas(S.res); }
      return kirim(raw);
    }
    if(/predict$/.test(u)) return balas({error:'tidak dipakai'});
    return asli.apply(this,arguments);
  };
  /* Setelah Streamlit memuat ulang bingkai: kembalikan isian dan tampilkan hasilnya. */
  window.addEventListener('load',function(){
    if(!S.reqRaw || !S.res) return;
    try{
      var req=JSON.parse(S.reqRaw), f=document.getElementById('form'), d=req.data||{};
      var b=document.querySelector('[data-variant="'+req.varian+'"]'); if(b) b.click();
      Object.keys(d).forEach(function(k){
        var el=f.elements[k]; if(!el) return;
        if(el.type==='checkbox') el.checked=!!d[k];
        else if(k==='BounceRates'||k==='ExitRates') el.value=String(+(d[k]*100).toFixed(6));
        else el.value=String(d[k]);
      });
      f.dispatchEvent(new Event('input',{bubbles:true}));
      memulihkan=true;
      document.getElementById('btn-predict').click();
    }catch(e){}
  });
})();
</script>"""


def dokumen(view, css, html, foto, hanya_hero=False, state=None):
    """Bangun halaman penuh dari index.html: hanya satu tampilan yang diperlihatkan, tanpa sidebar."""
    h = html.replace('<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>")
    h = h.replace('src="icon/foto.jpg"', f'src="{foto}"')
    extra = (TINGGI_OTOMATIS +
             ".side,.m-top,.side-toggle,.hero-cta{display:none!important}"
             ".deck,.deck>.track{position:static!important;left:0!important;height:auto!important;overflow:visible!important}"
             ".view{display:none!important}"
             f"#v-{view}{{display:block!important;position:static!important;inset:auto!important;overflow:visible!important;"
             "opacity:1!important;visibility:visible!important;transform:none!important;pointer-events:auto!important}"
             ".page.full,.page.full .hero-panel.home{min-height:var(--ph,860px)!important}")
    if hanya_hero:
        extra += (f"#v-{view} .page>:not(.hero-panel){{display:none!important}}"
                  f"#v-{view} .page{{width:100%!important;padding:24px 0 0!important}}"
                  "body{background:transparent!important;background-image:none!important}")
    if view == "prediksi" and not hanya_hero:
        # Pesan galat versi Flask diganti agar sesuai dengan Streamlit
        h = h.replace("Di folder proyek, jalankan: python app.py, lalu buka http://127.0.0.1:5000 di browser.",
                      "Muat ulang halaman, lalu tekan Prediksi lagi.")
        h = h.replace("Server prediksi tidak dapat dihubungi", "Prediksi tidak dapat diproses")
        jembatan = "<script>window.SI_STATE=" + json.dumps(state or {}).replace("</", "<\\/") + ";</script>" + JEMBATAN
    else:
        jembatan = ""
    h = h.replace("</head>", f"<style>{extra}</style>{SHIM}{jembatan}</head>", 1)
    # Router index.html memberi atribut inert pada tampilan yang tidak aktif; buka untuk tampilan ini.
    aktif = ("<script>(function(){var v=document.getElementById('v-" + view + "');if(!v)return;"
             "function buka(){if(v.hasAttribute('inert'))v.removeAttribute('inert');v.removeAttribute('aria-hidden');}"
             "buka();new MutationObserver(buka).observe(v,{attributes:true,attributeFilter:['inert','aria-hidden']});})();</script>")
    h = h.replace("</body>", aktif + "</body>", 1)
    mode = "pred" if hanya_hero else ("full" if view == "beranda" else "page")
    h = h.replace("</body>", AUTO.replace("__MODE__", mode) + "</body>", 1)
    return h


def halaman_statis(view, tinggi=900, hanya_hero=False, state=None):
    css, html, foto = aset()
    components.html(dokumen(view, css, html, foto, hanya_hero, state), height=tinggi, scrolling=True)


def bandingkan(semua, fitur, body):
    """Sama dengan endpoint /compare di app.py (Flask)."""
    try:
        varian, data = body.get("varian"), body.get("data")
        if varian not in ("lengkap", "tanpa_pagevalues"):
            raise ValueError("Varian model tidak dikenal.")
        if not isinstance(data, dict):
            raise ValueError("Field data tidak ada.")
        hilang = [k for k in fitur if k not in data]
        if hilang:
            raise ValueError("Fitur belum lengkap: " + ", ".join(hilang))
        df = pd.DataFrame([data])[fitur]
        hasil = []
        for kode in ["lr", "dt", "rf"]:
            m = semua[f"{kode}_{varian}"]
            p = float(m["model"].predict_proba(df)[0, 1])
            t = float(m["threshold"])
            hasil.append({"kode": kode, "nama": m["nama"], "probability": p, "threshold": t, "label": int(p >= t),
                          "f1_uji": m["metrik_uji"]["F1"], "prauc_uji": m["metrik_uji"]["PR-AUC"]})
        return {"varian": varian, "hasil": hasil}
    except Exception as e:  # pesan galat dikirim ke halaman
        return {"error": str(e)}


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
/* kolom penghubung disembunyikan dari tampilan */
.st-key-si_bridge,div[data-testid="stElementContainer"]:has(input[aria-label="si_bridge"]),div.element-container:has(input[aria-label="si_bridge"]){position:absolute!important;left:-10000px!important;top:0!important;width:10px!important;height:1px!important;overflow:hidden!important;opacity:0!important}
/* tombol Fork/GitHub di Streamlit Cloud */
[data-testid="stToolbarActions"],[data-testid="stToolbarActionButton"]{display:none!important}
section[data-testid="stSidebar"] .stButton>button [data-testid="stIconMaterial"]{color:inherit!important;font-size:20px;margin-right:6px}
</style>
"""
GAYA_PENUH = """<style>
.block-container,div[data-testid="stMainBlockContainer"]{padding:0!important}
section[data-testid="stMain"] div[data-testid="stVerticalBlock"],section.main div[data-testid="stVerticalBlock"]{gap:0!important}
</style>"""
GAYA_PREDIKSI = """<style>
.block-container,div[data-testid="stMainBlockContainer"]{padding:0 clamp(16px,3vw,40px) 48px!important}
</style>"""


IKON = {"Beranda": ":material/home:", "Prediksi": ":material/my_location:",
        "Evaluasi Model": ":material/bar_chart:", "Profil": ":material/person:"}


def main():
    st.set_page_config(page_title="ShopIntent", page_icon="🛒", layout="wide")
    st.markdown(GAYA, unsafe_allow_html=True)
    info, semua = muat_model()
    ss = st.session_state

    with st.sidebar:
        st.markdown('<div class="brand"><span class="logo"><svg viewBox="0 0 24 24"><path d="M3 4h2.2l2 11h10.4l2-8H6.3"/>'
                    '<circle cx="9" cy="19.5" r="1.4"/><circle cx="17" cy="19.5" r="1.4"/></svg></span>'
                    '<div><b>ShopIntent</b><small>Niat beli pengunjung</small></div></div>', unsafe_allow_html=True)
        if "halaman" not in ss:
            ss.halaman = HALAMAN[0]
        for nama in HALAMAN:
            if st.button(nama, key="nav_" + nama, icon=IKON[nama], use_container_width=True,
                         type="primary" if ss.halaman == nama else "secondary"):
                ss.halaman = nama
                st.rerun()
        st.markdown('<div class="sidecard"><b>Nasywa Widia Putri · 2455301143</b><br>Machine Learning<br>'
                    'Dosen: Assad Hidayat, S.Kom., M.Kom.<br>Politeknik Caltex Riau</div>', unsafe_allow_html=True)

    st.markdown(GAYA_PENUH, unsafe_allow_html=True)
    halaman = ss.halaman
    if halaman != "Prediksi":
        halaman_statis(VIEW[halaman], 900)
        return

    # Kolom tersembunyi penghubung halaman Prediksi dengan Python
    pesan = st.text_input("si_bridge", key="si_bridge", label_visibility="collapsed")
    if pesan and pesan != ss.get("si_terakhir"):
        ss.si_terakhir = pesan
        try:
            raw = json.loads(pesan)["body"]
            ss.si_state = {"reqRaw": raw, "res": bandingkan(semua, info["fitur_masukan"], json.loads(raw))}
        except Exception as e:
            ss.si_state = {"reqRaw": "", "res": {"error": f"Permintaan tidak valid: {e}"}}
    halaman_statis("prediksi", 1400, state=ss.get("si_state"))


main()
