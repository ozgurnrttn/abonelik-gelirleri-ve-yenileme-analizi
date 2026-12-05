# -*- coding: utf-8 -*-
"""Islem kaydindan abonelik durumuna: temizlik, kapsama araliklari, aylik panel, yenileme olaylari.

Cikti:
  cikti/aylik.pkl    - (musteri, ay) duzeyinde aktiflik ve aylik tutar
  cikti/olay.pkl     - her abonelik bitisi icin yenilendi mi / kayip mi
  cikti/hazirlik.json- temizlik ve ayrim sayilari (rapor icin)
"""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
H = {}

t = pd.read_pickle(OUT / "islem.pkl")
H["ham_satir"] = int(len(t))
H["ham_musteri"] = int(t.msno.nunique())

# ---------------------------------------------------------------- 1) TEMIZLIK
t = t.drop_duplicates(subset=["msno", "transaction_date", "membership_expire_date",
                              "payment_plan_days", "actual_amount_paid", "is_cancel"])
H["mukerrer_satir_atildi"] = H["ham_satir"] - len(t)

t["td"] = pd.to_datetime(t.transaction_date, format="%Y%m%d")
t["me"] = pd.to_datetime(t.membership_expire_date, format="%Y%m%d", errors="coerce")
bozuk = t.me.isna() | (t.me < "2014-01-01") | (t.me > "2019-12-31")
H["bozuk_bitis_tarihi_atildi"] = int(bozuk.sum())
t = t[~bozuk].copy()

# plan suresi bos (0) ama odeme var: gercek sure bitis-islem farkindan geri kazanilir
tamir = (t.payment_plan_days == 0) & (t.actual_amount_paid > 0) & (t.is_cancel == 0)
fark = (t.me - t.td).dt.days
t.loc[tamir, "payment_plan_days"] = fark[tamir].clip(1, 450).fillna(30).astype("int16")
H["plan_suresi_tamir_edildi"] = int(tamir.sum())

# ---------------------------------------------------------------- 2) KAYIT TURLERI
t["iptal"] = t.is_cancel == 1
t["deneme"] = (~t.iptal) & (t.actual_amount_paid == 0) & (t.payment_plan_days > 0)
t["odeme"] = (~t.iptal) & (t.actual_amount_paid > 0) & (t.payment_plan_days > 0)
t["gecersiz"] = ~(t.iptal | t.deneme | t.odeme)
t["indirimli"] = t.odeme & (t.actual_amount_paid < t.plan_list_price) & (t.plan_list_price > 0)
t["indirim_orani"] = np.where(t.indirimli,
                              1 - t.actual_amount_paid / t.plan_list_price.replace(0, np.nan), 0.0)
t["ayni_gun_cok_islem"] = t.duplicated(subset=["msno", "transaction_date"], keep=False)
H["ayrim"] = {k: int(t[k].sum()) for k in
              ["iptal", "deneme", "odeme", "gecersiz", "indirimli", "ayni_gun_cok_islem"]}
H["temiz_satir"] = int(len(t))

# 30 gune normalize aylik tutar (MRR orani)
AY = 30.0
t["aylik_tutar"] = np.where(t.odeme, t.actual_amount_paid / t.payment_plan_days * AY, 0.0)
t.loc[t.aylik_tutar > 5000, "aylik_tutar"] = np.nan   # uc deger koruma
H["aylik_tutar_ucdeger"] = int(t.aylik_tutar.isna().sum())
t["aylik_tutar"] = t.aylik_tutar.fillna(0.0).astype("float32")

# ---------------------------------------------------------------- 3) SIRALAMA VE KAPSAMA
t["mk"], musteriler = pd.factorize(t.msno, sort=False)
t["mk"] = t.mk.astype("int32")
t = t.sort_values(["mk", "td", "iptal"], kind="stable").reset_index(drop=True)

t["td_o"] = t.td.values.astype("datetime64[D]").astype("int32")
t["me_o"] = t.me.values.astype("datetime64[D]").astype("int32")

# iptal, kapsamayi geri ceker: iptaller arasinda kalan parcalarda bitis tarihi kumulatif maksimum
t["parca"] = t.groupby("mk", sort=False).iptal.cumsum().astype("int32")
t["kapsam_son"] = t.groupby(["mk", "parca"], sort=False).me_o.cummax().astype("int32")
t.loc[t.iptal, "kapsam_son"] = t.loc[t.iptal, "me_o"]

# yururlukteki aylik tutar: yalnizca odeme/deneme satirlari belirler, sonrasina tasinir
t["tutar_ileri"] = np.where(t.odeme | t.deneme, t.aylik_tutar, np.nan)
t["plan_ileri"] = np.where(t.odeme | t.deneme, t.payment_plan_days, np.nan)
t["oto_ileri"] = np.where(t.odeme | t.deneme, t.is_auto_renew, np.nan)
t["deneme_ileri"] = np.where(t.odeme | t.deneme, t.deneme.astype(float), np.nan)
g = t.groupby("mk", sort=False)
for k in ["tutar_ileri", "plan_ileri", "oto_ileri", "deneme_ileri"]:
    t[k] = g[k].ffill()

t.to_pickle(OUT / "islem_temiz.pkl")
print(f"temiz islem: {len(t):,} satir, {t.mk.nunique():,} musteri")

# ---------------------------------------------------------------- 4) AYLIK PANEL
aylar = pd.period_range("2015-01", "2017-03", freq="M")
ay_sonu = np.array([p.end_time.normalize().to_datetime64().astype("datetime64[D]").astype("int32")
                    for p in aylar])

anahtar = t.mk.to_numpy("int64") * 1_000_000 + t.td_o.to_numpy("int64")
mk_arr = t.mk.to_numpy("int32")
kaps = t.kapsam_son.to_numpy("int32")
tutar = t.tutar_ileri.to_numpy("float32")
plan = t.plan_ileri.to_numpy("float32")
oto = t.oto_ileri.to_numpy("float32")
dnm = t.deneme_ileri.to_numpy("float32")
tum_mk = np.arange(t.mk.max() + 1, dtype="int64")

parcalar = []
for ai, me_o in enumerate(ay_sonu):
    sorgu = tum_mk * 1_000_000 + int(me_o)
    i = np.searchsorted(anahtar, sorgu, side="right") - 1
    var = (i >= 0) & (mk_arr[np.maximum(i, 0)] == tum_mk.astype("int32"))
    i = i[var]
    aktif = kaps[i] >= me_o
    i = i[aktif]
    if len(i) == 0:
        continue
    parcalar.append(pd.DataFrame({
        "mk": mk_arr[i], "ay": np.int16(ai), "tutar": tutar[i],
        "plan": plan[i], "oto": oto[i], "deneme": dnm[i]}))
    print(f"  {aylar[ai]}: {len(i):,} aktif", flush=True)

a = pd.concat(parcalar, ignore_index=True)
a["tutar"] = a.tutar.fillna(0).astype("float32")
a.to_pickle(OUT / "aylik.pkl")
print(f"\naylik panel: {len(a):,} satir")

# ---------------------------------------------------------------- 5) YENILEME OLAYLARI
# her musteri icin kapsamanin bittigi anlar; 30 gun icinde yeni islem var mi?
son = t.groupby("mk", sort=False).agg(son_kapsam=("kapsam_son", "max"))
t["sonraki_td"] = t.groupby("mk", sort=False).td_o.shift(-1)
bitis = t[(t.sonraki_td.isna()) | (t.sonraki_td > t.kapsam_son)].copy()
bitis["yenilendi"] = (bitis.sonraki_td.notna() &
                      (bitis.sonraki_td <= bitis.kapsam_son + 30))
# gozlem penceresi sonuna yakin bitisler sansurlu: 30 gun takip edilemez
SON_GUN = int(np.datetime64("2017-03-31", "D").astype("int32"))
bitis["sansurlu"] = bitis.kapsam_son + 30 > SON_GUN
H["olay_toplam"] = int(len(bitis))
H["olay_sansurlu"] = int(bitis.sansurlu.sum())
bitis.to_pickle(OUT / "olay.pkl")
print(f"bitis olayi: {len(bitis):,} (sansurlu {bitis.sansurlu.sum():,})")

json.dump(H, open(OUT / "hazirlik.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\ncikti/hazirlik.json yazildi")
print(json.dumps(H, ensure_ascii=False, indent=1))
