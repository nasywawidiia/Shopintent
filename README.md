# ShopIntent (Streamlit)

Jalankan lokal:
1. `pip install -r requirements.txt`
2. `streamlit run streamlit_app.py`

Deploy gratis: unggah isi folder ini ke GitHub, lalu di share.streamlit.io pilih repository dan isi Main file path `streamlit_app.py`.

Catatan: semua halaman memakai `index.html` dan `style.css` yang sama dengan versi Flask (dimuat di dalam bingkai).
Saat Prediksi ditekan, data dikirim ke Python lewat kolom tersembunyi `si_bridge`, lalu hasil tiga model ditampilkan di halaman yang sama. Jika scikit-learn berbeda versi dengan model, jalankan `python train_models.py`.
