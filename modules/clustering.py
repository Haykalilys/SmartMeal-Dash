import os
import re
import warnings
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, davies_bouldin_score
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

FILE_DATA = r"data/Dataset_Final_RefIndonesia.csv"
OUTPUT_DIR = "output"
RANDOM_STATE = 42
K_MIN = 2
K_MAX = 10

os.makedirs(OUTPUT_DIR, exist_ok=True)

def train_kmeans(X: np.ndarray, n_clusters: int = 5, random_state: int = 42) -> KMeans:
    kmeans = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    kmeans.fit(X)
    return kmeans

def read_csv_flexible(path):
    encodings = ["utf-8-sig", "utf-8", "cp1252", "latin1"]
    seps = [";", ",", "\t"]
    last_error = None
    for enc in encodings:
        for sep in seps:
            try:
                df = pd.read_csv(path, encoding=enc, sep=sep, engine="python", header=None)
                if df.shape[1] > 1:
                    return df
            except Exception as e:
                last_error = e
    raise last_error

def normalize(x):
    return str(x).strip().lower()

def find_header_row(raw):
    keywords = ["nama menu", "kategori", "sumber data", "kalori", "karbo", "protein", "lemak", "gula", "natrium", "serat"]
    for i in range(len(raw)):
        row_text = " | ".join(normalize(v) for v in raw.iloc[i].tolist())
        hits = sum(1 for k in keywords if k in row_text)
        if hits >= 5:
            return i
    raise ValueError("Baris header tabel tidak ditemukan.")


from sklearn.metrics import precision_score, recall_score, f1_score, classification_report

y_true = [1, 0, 1, 1, 0, 1]
y_pred = [1, 0, 0, 1, 0, 1]

precision = precision_score(y_true, y_pred)
recall = recall_score(y_true, y_pred)
f1 = f1_score(y_true, y_pred)

print("Precision:", precision)
print("Recall:", recall)
print("F1 Score:", f1)
print(classification_report(y_true, y_pred))

def make_columns_unique(cols):
    out = []
    seen = {}
    for c in cols:
        c = str(c).strip()
        if c in seen:
            seen[c] += 1
            out.append(f"{c}_{seen[c]}")
        else:
            seen[c] = 0
            out.append(c)
    return out

def clean_num(s):
    s = s.astype(str)
    s = s.str.replace("\xa0", " ", regex=False)
    s = s.str.replace(".", "", regex=False)
    s = s.str.replace(",", ".", regex=False)
    s = s.str.extract(r"(-?\d+\.?\d*)", expand=False)
    return pd.to_numeric(s, errors="coerce")

def load_clean_data():
    if not os.path.exists(FILE_DATA):
        raise FileNotFoundError(f"File tidak ditemukan: {FILE_DATA}")

    raw = read_csv_flexible(FILE_DATA)
    header_row = find_header_row(raw)

    df = pd.read_csv(FILE_DATA, header=header_row, sep=None, engine="python", encoding="utf-8-sig")
    df.columns = make_columns_unique(df.columns)

    df = df.loc[:, ~df.columns.astype(str).str.contains("^Unnamed")]
    df.columns = [str(c).strip() for c in df.columns]

    numeric_map = {}
    for col in df.columns:
        lc = col.lower()
        if "kalori" in lc:
            numeric_map["Kalori"] = col
        elif "karbo" in lc:
            numeric_map["Karbo"] = col
        elif "protein" in lc:
            numeric_map["Protein"] = col
        elif "lemak" in lc:
            numeric_map["Lemak"] = col
        elif "gula" in lc:
            numeric_map["Gula"] = col
        elif "natrium" in lc:
            numeric_map["Natrium"] = col
        elif "serat" in lc:
            numeric_map["Serat"] = col

    if len(numeric_map) == 0:
        raise ValueError(f"Kolom gizi tidak ditemukan. Kolom yang terbaca: {list(df.columns)}")

    for std, real in numeric_map.items():
        df[real] = clean_num(df[real])

    keep_cols = list(numeric_map.values())
    text_cols = [c for c in df.columns if any(k in c.lower() for k in ["nama menu", "kategori", "sumber data", "serving", "size"])]
    for c in text_cols:
        if c not in keep_cols:
            keep_cols.insert(0, c)

    out = df[keep_cols].copy()
    out = out.dropna(subset=list(numeric_map.values()), how="all")
    return out, list(numeric_map.values())

def preprocess_features(X_df):
    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X = imputer.fit_transform(X_df)
    X = scaler.fit_transform(X)
    return X

def score_silhouette(X, labels):
    if len(set(labels)) < 2:
        return 0.0
    return silhouette_score(X, labels)

def score_db(X, labels):
    if len(set(labels)) < 2:
        return float("inf")
    return davies_bouldin_score(X, labels)

def cari_k_optimal(X, k_min=K_MIN, k_max=K_MAX):
    hasil = []
    n_samples = X.shape[0]
    k_max = min(k_max, n_samples - 1)
    for k in range(k_min, k_max + 1):
        if k >= n_samples:
            continue
        km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        labels = km.fit_predict(X)
        hasil.append({
            "k": k,
            "inertia": round(km.inertia_, 4),
            "silhouette": round(score_silhouette(X, labels), 4),
            "davies_bouldin": round(score_db(X, labels), 4),
        })
    return hasil

def save_plot(dfk):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dfk["k"], y=dfk["inertia"], mode="lines+markers", name="Inertia"))
    fig.add_trace(go.Scatter(x=dfk["k"], y=dfk["silhouette"], mode="lines+markers", name="Silhouette"))
    fig.add_trace(go.Scatter(x=dfk["k"], y=dfk["davies_bouldin"], mode="lines+markers", name="Davies-Bouldin"))
    fig.update_layout(
        title="Evaluasi K-Means terhadap k",
        xaxis_title="k",
        yaxis_title="nilai",
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="center", x=0.5),
    )
    fig.write_image(os.path.join(OUTPUT_DIR, "evaluasi_kmeans.png"))
    with open(os.path.join(OUTPUT_DIR, "evaluasi_kmeans.png.meta.json"), "w", encoding="utf-8") as f:
        f.write('{"caption":"Evaluasi K-Means terhadap k","description":"Line chart of inertia, silhouette, and Davies-Bouldin across k."}')

def main():
    df, feature_cols = load_clean_data()
    X_df = df[feature_cols].copy()
    X = preprocess_features(X_df)

    hasil_k = cari_k_optimal(X, K_MIN, K_MAX)
    if len(hasil_k) == 0:
        raise ValueError("Data terlalu sedikit untuk clustering.")

    dfk = pd.DataFrame(hasil_k)
    dfk.to_csv(os.path.join(OUTPUT_DIR, "hasil_k_optimal.csv"), index=False)

    best_row = dfk.sort_values(["silhouette", "davies_bouldin"], ascending=[False, True]).iloc[0]
    best_k = int(best_row["k"])

    model = KMeans(n_clusters=best_k, random_state=RANDOM_STATE, n_init=10)
    labels = model.fit_predict(X)

    result = df.copy()
    result["cluster"] = labels
    result.to_csv(os.path.join(OUTPUT_DIR, "hasil_clustering.csv"), index=False)

    summary = result.groupby("cluster")[feature_cols].mean(numeric_only=True).round(2).reset_index()
    summary["jumlah_menu"] = result.groupby("cluster").size().values
    summary.to_csv(os.path.join(OUTPUT_DIR, "ringkasan_cluster.csv"), index=False)

    save_plot(dfk)

    print("\n=== HASIL EVALUASI K ===")
    print(dfk.to_string(index=False))
    print(f"\nK terbaik: {best_k}")
    print("\n=== RINGKASAN CLUSTER ===")
    print(summary.to_string(index=False))
    print(f"\nFile tersimpan di folder: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()