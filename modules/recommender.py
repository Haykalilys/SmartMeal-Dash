import pandas as pd
import numpy as np
from modules.preprocessing import KOLOM_LABEL, kategori_bmi

# ── Peta penyakit → kolom label ──────────────────────────────────────
PENYAKIT_MAP = {
    'tidak ada penyakit': None,
    'diabetes':           'label_diabetes',
    'hipertensi':         'label_hipertensi',
    'gagal ginjal':       'label_gagal_ginjal',
    'jantung':            'label_jantung',
    'stroke':             'label_stroke',
}

# ── Bobot gizi per penyakit untuk scoring ────────────────────────────
# Nilai negatif = lebih rendah lebih baik
# Nilai positif = lebih tinggi lebih baik
BOBOT_PENYAKIT = {
    'diabetes': {
        'kalori':  -0.25,
        'karbo':   -0.30,
        'gula':    -0.30,
        'protein':  0.10,
        'serat':    0.05,
    },
    'hipertensi': {
        'natrium': -0.40,
        'lemak':   -0.30,
        'kalori':  -0.20,
        'serat':    0.10,
    },
    'gagal ginjal': {
        'protein': -0.35,
        'natrium': -0.35,
        'kalori':   0.15,
        'karbo':    0.15,
    },
    'jantung': {
        'lemak':   -0.35,
        'natrium': -0.30,
        'kalori':  -0.20,
        'serat':    0.15,
    },
    'stroke': {
        'natrium': -0.35,
        'lemak':   -0.25,
        'gula':    -0.25,
        'serat':    0.15,
    },
    'tidak ada penyakit': {
        'kalori':  -0.20,
        'protein':  0.25,
        'serat':    0.20,
        'lemak':   -0.15,
    },
}

# ── Target kalori per BMI ─────────────────────────────────────────────
def target_kalori_per_sajian(bmi: float) -> tuple:
    """Kembalikan (min_kal, max_kal) per sajian berdasarkan BMI."""
    if bmi < 18.5:
        return (400, 600)   # Perlu tinggi kalori
    elif bmi < 23.0:
        return (300, 500)   # Normal
    elif bmi < 25.0:
        return (250, 400)   # Lebih
    else:
        return (150, 350)   # Obesitas


def hitung_skor(row: pd.Series, penyakit: str, gizi_min: dict, gizi_range: dict) -> float:
    """
    Hitung skor rekomendasi berdasarkan bobot penyakit.
    Semua gizi dinormalisasi 0-1 terlebih dahulu.
    """
    bobot = BOBOT_PENYAKIT.get(penyakit, BOBOT_PENYAKIT['tidak ada penyakit'])
    skor = 0.0
    for gizi, w in bobot.items():
        val = row.get(gizi, 0)
        if pd.isna(val):
            continue
        min_v = gizi_min.get(gizi, 0)
        rng   = gizi_range.get(gizi, 1)
        if rng == 0:
            rng = 1
        normalized = (val - min_v) / rng  # 0–1
        skor += w * normalized
    return skor


def rekomendasi(
    df: pd.DataFrame,
    bmi: float,
    penyakit: str,
    top_n: int = 10,
    acak_sedikit: bool = True
) -> tuple:
    """
    Kembalikan (DataFrame rekomendasi, kategori_bmi_str).
    
    Alur:
    1. Filter label 'Aman' untuk penyakit dipilih
    2. Filter range kalori sesuai BMI
    3. Hitung skor berdasarkan bobot penyakit
    4. Kembalikan top_n + sedikit variasi acak
    """
    kat_bmi, _, _ = kategori_bmi(bmi)
    penyakit_key  = penyakit.lower()
    label_col     = PENYAKIT_MAP.get(penyakit_key)

    # Step 1: Filter label Aman
    filtered = df.copy()
    if label_col and label_col in filtered.columns:
        filtered = filtered[filtered[label_col] == 'Aman']

    if filtered.empty:
        filtered = df.copy()  # fallback: pakai semua data

    # Step 2: Filter kalori sesuai BMI
    kal_min, kal_max = target_kalori_per_sajian(bmi)
    filtered_kal = filtered[
        (filtered['kalori'].isna()) |
        ((filtered['kalori'] >= kal_min) & (filtered['kalori'] <= kal_max))
    ]
    if len(filtered_kal) < 5:
        filtered_kal = filtered  # fallback

    # Step 3: Hitung skor
    gizi_cols = ['kalori','karbo','protein','lemak','gula','natrium','serat']
    gizi_min  = {g: filtered_kal[g].min() for g in gizi_cols if g in filtered_kal.columns}
    gizi_range= {g: filtered_kal[g].max() - filtered_kal[g].min()
                 for g in gizi_cols if g in filtered_kal.columns}

    filtered_kal = filtered_kal.copy()
    filtered_kal['_skor'] = filtered_kal.apply(
        lambda r: hitung_skor(r, penyakit_key, gizi_min, gizi_range), axis=1
    )

    # Urutkan: skor tertinggi = paling cocok
    sorted_df = filtered_kal.sort_values('_skor', ascending=False)

    # Step 4: Ambil top_n dengan sedikit variasi
    pool = sorted_df.head(max(top_n * 2, 20))
    if acak_sedikit and len(pool) >= top_n:
        # Campurkan: 70% top picks + 30% acak dari pool
        n_top  = int(top_n * 0.7)
        n_rand = top_n - n_top
        top    = pool.head(n_top)
        rand   = pool.iloc[n_top:].sample(min(n_rand, len(pool) - n_top), random_state=None)
        result = pd.concat([top, rand]).sample(frac=1).reset_index(drop=True)
    else:
        result = sorted_df.head(top_n).reset_index(drop=True)

    return result, kat_bmi


def rekomendasi_per_waktu(df, bmi, penyakit):
    """
    Buat rencana makan 1 hari (sarapan, makan siang, makan malam, camilan).
    Kembalikan dict berisi DataFrame per waktu makan.
    """
    result, kat = rekomendasi(df, bmi, penyakit, top_n=30, acak_sedikit=True)
    if len(result) < 4:
        return None, kat

    result = result.sample(frac=1).reset_index(drop=True)
    n = len(result)

    rencana = {
        '🌅 Sarapan':     result.iloc[:max(1, n//4)],
        '☀️ Makan Siang': result.iloc[max(1,n//4):max(2,n//2)],
        '🌙 Makan Malam': result.iloc[max(2,n//2):max(3,3*n//4)],
        '🍎 Camilan':     result.iloc[max(3,3*n//4):],
    }
    return rencana, kat
