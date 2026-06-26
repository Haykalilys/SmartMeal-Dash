# SmartMeal Health — Migrasi Streamlit → Dash

## Struktur Folder

```
smartmeal-dash/
├── app.py                  # Entry point
├── requirements.txt
├── assets/
│   └── custom.css          # CSS penuh kontrol, tidak ada konflik
├── data/
│   └── Dataset_Final_RefIndonesia.xlsx
├── pages/
│   ├── login.py
│   ├── rekomendasi.py
│   ├── analisis.py
│   ├── favorit.py
│   └── riwayat.py
└── modules/                # ← SALIN DARI PROYEK LAMA (tidak perlu diubah)
    ├── preprocessing.py
    ├── clustering.py
    ├── recommender.py
    ├── database.py
    └── evaluation.py
```

## Cara Instalasi

```bash
# 1. Buat virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Salin folder modules/ dan data/ dari proyek Streamlit lama

# 4. Jalankan
python app.py
# Buka http://localhost:8050
```

## Keunggulan vs Streamlit

| Aspek              | Streamlit           | Dash                        |
|--------------------|---------------------|-----------------------------|
| CSS control        | Terbatas, sering bentrok | Penuh, pakai assets/       |
| Sidebar mobile     | Bug hamburger menu  | Responsive native via CSS  |
| Multi-page         | Experimental        | Built-in, stabil            |
| Callback           | Rerun seluruh app   | Granular, hanya komponen terkait |
| Deployment         | Streamlit Cloud     | Render, Railway, Heroku, VPS|

## Deploy ke Render (gratis)

1. Push ke GitHub
2. Buat Web Service di render.com
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:server`

## Catatan Migrasi

- **Modul Python** (`modules/`) tidak perlu diubah sama sekali
- **Dataset** (`data/`) langsung salin
- **Database SQLite** langsung salin jika sudah ada data
- CSS tidak lagi memakai `st.markdown(..., unsafe_allow_html=True)`
  → semua tulis di `assets/custom.css`, otomatis dimuat Dash
