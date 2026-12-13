"""
Melatih ulang semua model ShopIntent dari data Progres 1/2 di komputer ini.

Jalankan jika app.py gagal memuat model karena versi scikit-learn berbeda:
    python -m pip install scikit-learn pandas joblib
    python train_models.py
Hasilnya: 6 file .joblib (3 algoritma x 2 varian) dan model_info.json.
Parameter sama dengan notebook Progres 2 (hasil tuning).
"""
import json, os, sys, warnings
import numpy as np
import pandas as pd
import joblib
import sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import fe_utils

warnings.filterwarnings("ignore")
RS = 42
KODE = ["OperatingSystems", "Browser", "Region", "TrafficType"]
NUM = ["Administrative", "Administrative_Duration", "Informational", "Informational_Duration", "ProductRelated",
       "ProductRelated_Duration", "BounceRates", "ExitRates", "PageValues", "SpecialDay",
       "Total_Pages", "Total_Duration", "Avg_Time_per_Page", "ProductRelated_Ratio"]
NUM_LR = [f for f in NUM if f not in ("Total_Pages", "Total_Duration")]
CAT = ["Month", "VisitorType"] + KODE
BIN = ["Weekend", "Is_Near_SpecialDay", "Has_Informational"]
MENTAH = ["Administrative", "Administrative_Duration", "Informational", "Informational_Duration", "ProductRelated",
          "ProductRelated_Duration", "BounceRates", "ExitRates", "PageValues", "SpecialDay", "Month",
          "OperatingSystems", "Browser", "Region", "TrafficType", "VisitorType", "Weekend"]

NAMA = {"lr": "Logistic Regression", "dt": "Decision Tree", "rf": "Random Forest"}
BERKAS = {("rf", "lengkap"): "model_lengkap.joblib", ("rf", "tanpa_pagevalues"): "model_tanpa_pagevalues.joblib",
          ("lr", "lengkap"): "model_lr_lengkap.joblib", ("lr", "tanpa_pagevalues"): "model_lr_tanpa_pagevalues.joblib",
          ("dt", "lengkap"): "model_dt_lengkap.joblib", ("dt", "tanpa_pagevalues"): "model_dt_tanpa_pagevalues.joblib"}


def prep(num, scale):
    return ColumnTransformer([
        ("num", StandardScaler() if scale else "passthrough", num),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30, sparse_output=False), CAT),
        ("bin", "passthrough", BIN)])


def bangun(kode, buang):
    if kode == "lr":
        p = prep([f for f in NUM_LR if f not in buang], True)
        m = LogisticRegression(max_iter=3000, class_weight="balanced", random_state=RS, C=0.1)
    elif kode == "dt":
        p = prep([f for f in NUM if f not in buang], False)
        m = DecisionTreeClassifier(class_weight="balanced", random_state=RS,
                                   criterion="entropy", max_depth=8, min_samples_leaf=100)
    else:
        p = prep([f for f in NUM if f not in buang], False)
        m = RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=RS, n_jobs=-1,
                                   min_samples_leaf=5, max_features=0.3, max_depth=None)
    return Pipeline([("fe", FunctionTransformer(fe_utils.tambah_fitur)), ("prep", p), ("model", m)])


def baca(nama):
    d = pd.read_csv(os.path.join(BASE, nama))
    d[KODE] = d[KODE].astype(str)
    return d.drop(columns="Revenue"), d["Revenue"]


def main():
    X_tr, y_tr = baca("train_raw_fe.csv")
    X_te, y_te = baca("test_raw_fe.csv")
    Xr_tr, Xr_te = X_tr[MENTAH], X_te[MENTAH]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RS)
    info = {"model": "Random Forest", "fitur_masukan": MENTAH, "varian": {}, "semua": {}}
    for (kode, varian), berkas in BERKAS.items():
        buang = () if varian == "lengkap" else ("PageValues",)
        pipe = bangun(kode, buang)
        oof = cross_val_predict(clone(pipe), Xr_tr, y_tr, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
        p, r, t = precision_recall_curve(y_tr, oof)
        f1 = 2 * p * r / (p + r + 1e-12)
        thr = float(t[int(np.argmax(f1[:-1]))])
        pipe.fit(Xr_tr, y_tr)
        proba = pipe.predict_proba(Xr_te)[:, 1]
        pred = (proba >= thr).astype(int)
        met = {"Accuracy": accuracy_score(y_te, pred), "Precision": precision_score(y_te, pred),
               "Recall": recall_score(y_te, pred), "F1": f1_score(y_te, pred),
               "ROC-AUC": roc_auc_score(y_te, proba), "PR-AUC": average_precision_score(y_te, proba)}
        met = {k: round(float(v), 4) for k, v in met.items()}
        joblib.dump(pipe, os.path.join(BASE, berkas))
        rec = {"berkas": berkas, "nama": NAMA[kode], "fitur_dibuang": list(buang),
               "threshold": round(thr, 4), "metrik_uji": met}
        info["semua"][f"{kode}_{varian}"] = rec
        if kode == "rf":
            info["varian"][berkas] = {k: rec[k] for k in ("fitur_dibuang", "threshold", "metrik_uji")}
        print(f"{berkas:<34} threshold = {thr:.3f} | F1 uji = {met['F1']:.3f} | PR-AUC uji = {met['PR-AUC']:.3f}")
    info["opsi_kategori"] = {c: sorted(X_tr[c].unique().tolist(), key=str) for c in ["Month", "VisitorType"] + KODE}
    info["rentang_numerik"] = {c: [float(X_tr[c].min()), float(X_tr[c].max())]
                               for c in MENTAH if c not in info["opsi_kategori"] and c != "Weekend"}
    info["versi"] = {"scikit-learn": sklearn.__version__, "python": sys.version.split()[0]}
    with open(os.path.join(BASE, "model_info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)
    print("Selesai: 6 model dan model_info.json tersimpan.")


if __name__ == "__main__":
    main()
