# -*- coding: utf-8 -*-
"""Ham dosyalari oku, yapi/kalite/tarih araligi/anahtar butunlugu raporu yaz.

Buyuk dosya (transactions.csv ~1,7 GB) parca parca okunur.
Calistirma: proje kokunden  python kod/01_incele.py
"""
import pathlib, sys
import pandas as pd, numpy as np

VERI = pathlib.Path("veri")
OUT = pathlib.Path("cikti"); OUT.mkdir(exist_ok=True)

GEREKLI = ["transactions.csv", "transactions_v2.csv", "members_v3.csv"]
eksik = [d for d in GEREKLI if not (VERI / d).exists()]
if eksik:
    sys.exit("eksik dosya: " + ", ".join(eksik) + "\nVERI.md'ye bak.")

TIP_ISLEM = {"msno": "string", "payment_method_id": "int16", "payment_plan_days": "int16",
             "plan_list_price": "int32", "actual_amount_paid": "int32",
             "is_auto_renew": "int8", "transaction_date": "int32",
             "membership_expire_date": "int32", "is_cancel": "int8"}

def islemleri_oku():
    parcalar = []
    for ad in ["transactions.csv", "transactions_v2.csv"]:
        yol = VERI / ad
        print(f"okunuyor: {ad} ({yol.stat().st_size/1e6:,.0f} MB)")
        for p in pd.read_csv(yol, dtype=TIP_ISLEM, chunksize=2_000_000):
            p["kaynak"] = ad
            parcalar.append(p)
    return pd.concat(parcalar, ignore_index=True)

t = islemleri_oku()
print(f"\ntoplam islem satiri: {len(t):,}")
print(f"tekil musteri       : {t.msno.nunique():,}")
print(f"mukerrer satir      : {t.duplicated().sum():,}")

for k in ["transaction_date", "membership_expire_date"]:
    g = pd.to_datetime(t[k], format="%Y%m%d", errors="coerce")
    print(f"{k:24s} {g.min().date()} - {g.max().date()}  (okunamayan: {g.isna().sum():,})")

print("\n--- plan uzunlugu (payment_plan_days) en sik 12")
print(t.payment_plan_days.value_counts().head(12).to_string())
print("\n--- liste fiyati ozet")
print(t.plan_list_price.describe().to_string())
print(f"sifir fiyatli islem : {(t.plan_list_price == 0).sum():,}")
print(f"indirimli islem     : {(t.actual_amount_paid < t.plan_list_price).sum():,}")
print(f"fazla odeme         : {(t.actual_amount_paid > t.plan_list_price).sum():,}")
print(f"\nis_cancel=1         : {t.is_cancel.sum():,}  (%{t.is_cancel.mean()*100:.2f})")
print(f"is_auto_renew=1     : {t.is_auto_renew.sum():,}  (%{t.is_auto_renew.mean()*100:.2f})")
print("\n--- odeme yontemi en sik 10")
print(t.payment_method_id.value_counts().head(10).to_string())

m = pd.read_csv(VERI / "members_v3.csv", dtype={"msno": "string", "city": "int16",
                "bd": "int16", "gender": "string", "registered_via": "int16",
                "registration_init_time": "int32"})
print(f"\n--- members_v3: {len(m):,} satir, {m.msno.nunique():,} tekil")
rg = pd.to_datetime(m.registration_init_time, format="%Y%m%d", errors="coerce")
print(f"kayit tarihi araligi: {rg.min().date()} - {rg.max().date()}")
print("\nedinim kanali (registered_via):")
print(m.registered_via.value_counts().to_string())
print(f"\ncinsiyet bos: %{m.gender.isna().mean()*100:.1f}")
print(f"yas (bd) makul araligin disinda (<13 veya >100): "
      f"%{(~m.bd.between(13, 100)).mean()*100:.1f}")

ortak = t.msno.isin(set(m.msno))
print(f"\nislemi olup members'ta bulunmayan musteri orani: %{(~ortak).mean()*100:.2f}")

t.to_pickle(OUT / "islem.pkl")
m.to_pickle(OUT / "uye.pkl")
print("\ncikti/islem.pkl ve cikti/uye.pkl yazildi")
