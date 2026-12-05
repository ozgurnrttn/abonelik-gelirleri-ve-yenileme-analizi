# -*- coding: utf-8 -*-
"""Iptal (yenilememe) tahmini, iki cerceve.

A) SATIN ALMA ANINDA  - her ucretli odeme bir karar ani. Soru: bu donemin bitisinden
   30 gun sonra musteri hala var mi? Erken yenileyenler de icinde; uygulanabilir model.
B) DONEM BITISINDE    - yalnizca gercekten sona eren donemler. Daha dar bir kitle:
   kimin donemi sona erecegi ancak sonradan bilinir, bu yuzden teshis amaclidir.

SIZINTI KURALLARI
 1) Ozellikler yalnizca o ana kadar bilinenlerden olusur; sonraki islem hic kullanilmaz.
 2) Egitim/test takvime gore ayrilir (bitis tarihi kesimden once / sonra).
 3) Kategorik kodlamalar yalnizca egitim penceresinde ogrenilir (test'te gorulmeyen -> yok sayilir).
 4) Takibi 30 gun tamamlanmayan (sansurlu) kayitlar tamamen disarida.
"""
import pathlib, json
import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance

OUT = pathlib.Path("cikti")
rng = np.random.default_rng(42)
SON_GUN = int(np.datetime64("2017-03-31", "D").astype("int32"))
KES = int(np.datetime64("2016-12-01", "D").astype("int32"))
S = {}

t = pd.read_pickle(OUT / "islem_temiz.pkl")
g = t.groupby("mk", sort=False)
t["n_islem"] = g.cumcount() + 1
t["n_iptal"] = g.iptal.cumsum()
t["n_deneme"] = g.deneme.cumsum()
t["n_indirim"] = g.indirimli.cumsum()
t["toplam_odeme"] = g.actual_amount_paid.cumsum()
t["ilk_td"] = g.td_o.transform("min")
t["onceki_td"] = g.td_o.shift(1)
t["sonraki_td"] = g.td_o.shift(-1)
t["sansurlu"] = t.kapsam_son + 30 > SON_GUN
t["yenilendi"] = t.sonraki_td.notna() & (t.sonraki_td <= t.kapsam_son + 30)
t["donem_sonu"] = t.sonraki_td.isna() | (t.sonraki_td > t.kapsam_son)

UYE = pd.read_pickle(OUT / "uye.pkl")[["msno", "registered_via", "city", "bd",
                                       "registration_init_time", "gender"]]
SAYISAL = ["tutar", "plan", "n_islem", "n_iptal", "n_deneme", "n_indirim", "sure_gun",
           "uyelik_yasi", "son_islemden_gun", "onceki_arasi", "ort_odeme", "iptal_payi",
           "bitis_ay_no", "bitis_gun", "bd"]
KATEGORIK = ["payment_method_id", "registered_via", "city", "gender"]
BOOL = ["oto", "indirimli"]
AD = {"tutar": "Aylik tutar", "plan": "Plan uzunlugu (gun)", "n_islem": "Gecmis islem sayisi",
      "n_iptal": "Gecmis iptal sayisi", "n_deneme": "Gecmis deneme sayisi",
      "n_indirim": "Gecmis indirimli odeme", "sure_gun": "Musteri suresi (gun)",
      "uyelik_yasi": "Kayittan bu yana gun", "son_islemden_gun": "Odemeden bitise gun",
      "onceki_arasi": "Onceki odemeyle arasi (gun)", "ort_odeme": "Ortalama odeme",
      "iptal_payi": "Iptal islemi payi", "bitis_ay_no": "Bitis ayi", "bitis_gun": "Ayin gunu",
      "bd": "Yas", "payment_method_id": "Odeme yontemi", "registered_via": "Edinim kanali",
      "city": "Sehir", "gender": "Cinsiyet", "oto": "Oto-yenileme acik",
      "indirimli": "Odeme indirimli"}

def kume(hangi):
    m = t.odeme & ~t.sansurlu
    if hangi == "B":
        m = m & t.donem_sonu
    o = t.loc[m, ["msno", "mk", "kapsam_son", "td_o", "ilk_td", "onceki_td", "n_islem",
                  "n_iptal", "n_deneme", "n_indirim", "toplam_odeme", "aylik_tutar",
                  "payment_plan_days", "is_auto_renew", "indirimli", "yenilendi",
                  "payment_method_id"]].copy()
    o = o.rename(columns={"aylik_tutar": "tutar", "payment_plan_days": "plan",
                          "is_auto_renew": "oto"})
    o = o.merge(UYE, on="msno", how="left")
    kayit = pd.to_datetime(o.registration_init_time, format="%Y%m%d", errors="coerce")
    o["kayit_o"] = kayit.values.astype("datetime64[D]").astype("float32")
    o["sure_gun"] = (o.kapsam_son - o.ilk_td).clip(0, 5000)
    o["uyelik_yasi"] = (o.kapsam_son - o.kayit_o).clip(0, 8000)
    o["son_islemden_gun"] = (o.kapsam_son - o.td_o).clip(-60, 500)
    o["onceki_arasi"] = (o.td_o - o.onceki_td).clip(0, 500)
    o["ort_odeme"] = o.toplam_odeme / o.n_islem
    o["iptal_payi"] = o.n_iptal / o.n_islem
    bit = pd.to_datetime(o.kapsam_son.astype("int64"), unit="D")
    o["bitis_ay_no"] = bit.dt.month; o["bitis_gun"] = bit.dt.day
    o["indirimli"] = o.indirimli.astype(float)
    o["hedef"] = (~o.yenilendi).astype(int)
    return o

def hazirla(d, med=None):
    X = d[SAYISAL].astype("float32").copy()
    for b in BOOL:
        X[b] = d[b].astype(float)
    for c in KATEGORIK:
        X[c] = d[c].where(d[c].notna(), "bilinmiyor").astype(str)
    return X

def calistir(hangi, ad):
    o = kume(hangi)
    eg_tam = o[o.kapsam_son < KES]; te = o[o.kapsam_son >= KES]
    print(f"\n=== {ad} ===")
    print(f"egitim {len(eg_tam):,} | test {len(te):,} | iptal orani egitim "
          f"%{eg_tam.hedef.mean()*100:.2f} test %{te.hedef.mean()*100:.2f}")
    eg = eg_tam.sample(1_500_000, random_state=42) if len(eg_tam) > 1_500_000 else eg_tam
    Xe, Xt = hazirla(eg), hazirla(te)
    ye, yt = eg.hedef.to_numpy(), te.hedef.to_numpy()
    taban = float(yt.mean())
    med = Xe.median(numeric_only=True)

    p0 = np.full(len(yt), ye.mean())
    p1 = 1 - Xt["oto"].to_numpy()
    lr = make_pipeline(ColumnTransformer(
            [("k", OneHotEncoder(handle_unknown="ignore", min_frequency=200), KATEGORIK),
             ("s", StandardScaler(), SAYISAL + BOOL)]),
        LogisticRegression(max_iter=1000, C=0.5))
    lr.fit(Xe.fillna(med), ye)
    p2 = lr.predict_proba(Xt.fillna(med))[:, 1]
    gb = make_pipeline(
        ColumnTransformer([("k", OneHotEncoder(handle_unknown="ignore", min_frequency=200,
                                               sparse_output=False), KATEGORIK)],
                          remainder="passthrough"),
        HistGradientBoostingClassifier(max_iter=400, learning_rate=0.06, max_leaf_nodes=31,
                                       min_samples_leaf=100, l2_regularization=1.0,
                                       early_stopping=True, validation_fraction=0.12,
                                       random_state=42))
    gb.fit(Xe, ye)
    p3 = gb.predict_proba(Xt)[:, 1]

    sonuc = {}
    for etk, p in [("Genel ortalama (temel)", p0), ("Oto-yenileme bayragi (temel)", p1),
                   ("Lojistik regresyon", p2), ("Gradyan artirma", p3)]:
        sonuc[etk] = {"auc": round(float(roc_auc_score(yt, p)), 4) if len(np.unique(p)) > 1 else None,
                      "pr_auc": round(float(average_precision_score(yt, p)), 4),
                      "brier": round(float(brier_score_loss(yt, p)), 5)}
    for etk, p in [("Lojistik regresyon", p2), ("Gradyan artirma", p3)]:
        sr = pd.Series(p)
        for q, aq in [(0.90, "ust10"), (0.80, "ust20")]:
            m = (sr >= sr.quantile(q)).to_numpy()
            sonuc[etk][aq] = {"oran": round(float(yt[m].mean()) * 100, 2),
                              "lift": round(float(yt[m].mean()) / taban, 2),
                              "yakalanan": round(float(yt[m].sum()) / float(yt.sum()) * 100, 1)}
    for k, v in sonuc.items():
        print(f"  {k:30s} AUC {v['auc']}  PR-AUC {v['pr_auc']}  Brier {v['brier']}"
              + (f"  ust%10 lift {v['ust10']['lift']}" if "ust10" in v else ""))

    dil = pd.qcut(pd.Series(p3).rank(method="first"), 10, labels=False)
    dilim = [{"dilim": int(10 - d), "oran": round(float(yt[(dil == d).to_numpy()].mean()) * 100, 2),
              "lift": round(float(yt[(dil == d).to_numpy()].mean()) / taban, 2)}
             for d in range(9, -1, -1)]
    frac, ort = calibration_curve(yt, p3, n_bins=10, strategy="quantile")
    kal = [{"tahmin": round(float(x) * 100, 2), "gerceklesen": round(float(y) * 100, 2)}
           for x, y in zip(ort, frac)]
    alt = rng.choice(len(Xt), size=min(50000, len(Xt)), replace=False)
    pi = permutation_importance(gb, Xt.iloc[alt], yt[alt], n_repeats=4, random_state=42,
                                scoring="roc_auc", n_jobs=1)
    onem = sorted([{"ozellik": AD.get(c, c), "onem": round(float(m), 5)}
                   for c, m in zip(Xt.columns, pi.importances_mean)], key=lambda x: -x["onem"])[:12]
    print("  en onemli:", ", ".join(x["ozellik"] for x in onem[:5]))
    return {"dilim": dilim, "taban": round(taban * 100, 2), "egitim": int(len(eg)), "egitim_tam": int(len(eg_tam)), "test": int(len(te)),
            "egitim_oran": round(float(ye.mean()) * 100, 2), "test_oran": round(taban * 100, 2),
            "sonuc": sonuc, "kalibrasyon": kal, "onem": onem}

S["kesim"] = "2016-12-01"
S["ozellik_sayisi"] = len(SAYISAL) + len(KATEGORIK) + len(BOOL)
S["A"] = calistir("A", "A) SATIN ALMA ANINDA (uygulanabilir)")
S["B"] = calistir("B", "B) DONEM BITISINDE (teshis)")
json.dump(S, open(OUT / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\ncikti/model.json yazildi")
