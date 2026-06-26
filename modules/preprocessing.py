import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler

KOLOM_GIZI = ['kalori', 'karbo', 'protein', 'lemak', 'gula', 'natrium', 'serat']

KOLOM_LABEL = {
    'diabetes':     'label_diabetes',
    'hipertensi':   'label_hipertensi',
    'gagal_ginjal': 'label_gagal_ginjal',
    'jantung':      'label_jantung',
    'stroke':       'label_stroke',
}

def load_data(path: str) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Dataset Lengkap", header=3)

    # Normalisasi nama kolom
    rename = {}
    for col in df.columns:
        col_clean = col.lower().replace('\n', ' ').strip()
        if 'nama menu' in col_clean:       rename[col] = 'nama_menu'
        elif 'kategori' in col_clean:      rename[col] = 'kategori'
        elif 'sumber' in col_clean:        rename[col] = 'sumber'
        elif 'serving' in col_clean:       rename[col] = 'serving_size'
        elif 'kalori' in col_clean:        rename[col] = 'kalori'
        elif 'karbo' in col_clean:         rename[col] = 'karbo'
        elif 'protein' in col_clean:       rename[col] = 'protein'
        elif 'lemak' in col_clean:         rename[col] = 'lemak'
        elif 'gula' in col_clean:          rename[col] = 'gula'
        elif 'natrium' in col_clean:       rename[col] = 'natrium'
        elif 'serat' in col_clean:         rename[col] = 'serat'
        elif 'diabetes' in col_clean:      rename[col] = 'label_diabetes'
        elif 'hipertensi' in col_clean:    rename[col] = 'label_hipertensi'
        elif 'ginjal' in col_clean:        rename[col] = 'label_gagal_ginjal'
        elif 'jantung' in col_clean:       rename[col] = 'label_jantung'
        elif 'stroke' in col_clean:        rename[col] = 'label_stroke'
        elif col.lower() == 'no':          rename[col] = 'no'

    df = df.rename(columns=rename)

    # Pastikan kolom gizi numerik
    for k in KOLOM_GIZI:
        if k in df.columns:
            df[k] = pd.to_numeric(df[k], errors='coerce')

    # Drop baris tanpa nama menu
    df = df[df['nama_menu'].notna()].reset_index(drop=True)

    return df


def normalize_data(df: pd.DataFrame):
    cols = [k for k in KOLOM_GIZI if k in df.columns]
    X = df[cols].fillna(0).values
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    return X_scaled, scaler, cols


def hitung_bmi(berat_kg: float, tinggi_m: float) -> float:
    if tinggi_m <= 0:
        return 0
    return berat_kg / (tinggi_m ** 2)


def kategori_bmi(bmi: float) -> tuple:
    """Kembalikan (kategori, warna, saran)"""
    if bmi < 18.5:
        return ("Berat Badan Kurang", "#3B82F6",
                "Pilih menu tinggi kalori dan protein untuk menambah berat badan.")
    elif bmi < 23.0:
        return ("Normal", "#10B981",
                "Pertahankan pola makan seimbang. Semua menu tersedia.")
    elif bmi < 25.0:
        return ("Berat Badan Lebih", "#F59E0B",
                "Pilih menu rendah kalori dan lemak untuk menjaga berat badan.")
    elif bmi < 30.0:
        return ("Obesitas I", "#EF4444",
                "Prioritaskan menu rendah kalori, lemak, dan gula.")
    else:
        return ("Obesitas II", "#7C2D12",
                "Sangat disarankan konsultasi ahli gizi. Pilih menu sangat rendah kalori.")
