# -*- coding: utf-8 -*-
"""Yenileme/iptal davranisi: plan, fiyat, musteri suresi, edinim kanali, oto-yenileme.
Ayrica cohort tablolari ve deneme donusumu."""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
aylar = pd.period_range("2015-01", "2017-03", freq="M")
S = {}

o = pd.read_pickle(OUT / "olay.pkl")
print("olay:", len(o))
o = o[~o.sansurlu].copy()           # 30 gun takip edilemeyenler disarida
print("sansursuz olay:", len(o))

# musteri ozellikleri
t = pd.read_pickle(OUT / "islem_temiz.pkl")
ilk = t.groupby("mk", sort=False).agg(ilk_td=("td_o", "min"), msno=("msno", "first"))
uye = pd.read_pickle(OUT / "uye.pkl")[["msno", "registered_via", "city", "registration_init_time"]]
ilk = ilk.merge(uye, on="msno", how="left")
del t

o = o.merge(ilk[["ilk_td", "registered_via"]], left_on="mk", right_index=True, how="left")
o["sure_ay"] = ((o.kapsam_son - o.ilk_td) / 30.44).clip(0, 60)
o["sure_bant"] = pd.cut(o.sure_ay, [-1, 1, 3, 6, 12, 24, 100],
                        labels=["0-1 ay", "1-3 ay", "3-6 ay", "6-12 ay", "12-24 ay", "24+ ay"])
o["plan_bant"] = pd.cut(o.plan_ileri, [0, 7, 31, 100, 200, 500],
                        labels=["<=7 gun", "8-31 gun", "32-100 gun", "101-200 gun", "200+ gun"])
o["fiyat_bant"] = pd.cut(o.tutar_ileri, [-1, 0, 100, 140, 160, 300, 10000],
                         labels=["0 (deneme)", "1-100", "101-140", "141-160", "161-300", "300+"])
o["kanal"] = o.registered_via.fillna(-1).astype(int).astype(str)
o["oto"] = o.oto_ileri.fillna(0).astype(int)

# uye tablosu kapsami: islem kaydi olan her musterinin uye kaydi yok
_oa = set(o.msno.unique()); _ub = set(uye.msno.unique())
S["uye_kapsami"] = {"islemli_musteri": len(_oa), "uye_kaydi_yok": len(_oa - _ub),
                    "oran": round(len(_oa - _ub) / len(_oa) * 100, 1)}
print("--- UYE KAPSAMI"); print(S["uye_kapsami"])


# yururlukteki indirim: iptal satirlarinin degil, son odemenin indirimi
t2 = pd.read_pickle(OUT / "islem_temiz.pkl")[["mk", "odeme", "indirimli"]]
t2["ind_ileri"] = np.where(t2.odeme, t2.indirimli.astype(float), np.nan)
t2["ind_ileri"] = t2.groupby("mk", sort=False).ind_ileri.ffill()
o["indirimli_ileri"] = t2.ind_ileri.reindex(o.index).to_numpy()
del t2

# deneme / ucretli ayrimi: deneme olaylari oranlari bozuyor, hep ayri raporlanir
o["ucretli"] = o.tutar_ileri.fillna(0) > 0
op = o[o.ucretli]
print(f"ucretli olay: {len(op):,} | deneme olayi: {len(o)-len(op):,}")

def kir(kol, en_az=2000, df=None):
    g = (o if df is None else df).groupby(kol, observed=True).yenilendi.agg(["size", "mean"])
    g = g[g["size"] >= en_az]
    return [{"deger": str(i), "olay": int(r["size"]), "yenileme": round(r["mean"] * 100, 2)}
            for i, r in g.iterrows()]

for ad, kol in [("plan", "plan_bant"), ("fiyat", "fiyat_bant"), ("sure", "sure_bant"),
                ("kanal", "kanal"), ("oto_yenileme", "oto"), ("odeme_yontemi", "payment_method_id"),
                ("indirimli", "indirimli_ileri")]:
    S["yenileme_" + ad] = kir(kol, df=op)        # yalnizca ucretli abonelikler
    print("--- " + ad + " (ucretli)")
    print(pd.DataFrame(S["yenileme_" + ad]).to_string(index=False))

S["yenileme_genel"] = round(float(op.yenilendi.mean()) * 100, 2)
S["yenileme_deneme"] = round(float(o.loc[~o.ucretli, "yenilendi"].mean()) * 100, 2)
S["yenileme_karisik"] = round(float(o.yenilendi.mean()) * 100, 2)
S["olay_ucretli"] = int(len(op)); S["olay_deneme"] = int((~o.ucretli).sum())
print("yenileme: ucretli %s | deneme %s | karisik %s" % (
    S["yenileme_genel"], S["yenileme_deneme"], S["yenileme_karisik"]))

# ---- aylik yenileme orani (bitis ayina gore)
o["bitis_ay"] = pd.to_datetime(o.kapsam_son.astype("int64"), unit="D").dt.to_period("M").astype(str)
op = op.assign(bitis_ay=o.loc[op.index, "bitis_ay"])
g1 = o.groupby("bitis_ay").yenilendi.agg(["size", "mean"])
g2 = op.groupby("bitis_ay").yenilendi.agg(["size", "mean"])
g3 = o[~o.ucretli].groupby("bitis_ay").yenilendi.agg(["size", "mean"])
S["yenileme_ay"] = [{"ay": i,
                     "olay": int(g1["size"].get(i, 0)),
                     "karisik": round(float(g1["mean"].get(i, np.nan)) * 100, 2),
                     "olay_ucretli": int(g2["size"].get(i, 0)),
                     "ucretli": round(float(g2["mean"].get(i, np.nan)) * 100, 2),
                     "olay_deneme": int(g3["size"].get(i, 0)),
                     "deneme": round(float(g3["mean"].get(i, np.nan)) * 100, 2)}
                    for i in g1.index if i >= "2015-01"]
print("--- AYLIK YENILEME (son 8)")
print(pd.DataFrame(S["yenileme_ay"]).tail(8).to_string(index=False))

# ---- indirim programi: 55 bin musteri, kisi basi ~5,5 indirimli odeme (tavan 10)
t3 = pd.read_pickle(OUT / "islem_temiz.pkl")[["mk", "indirimli", "indirim_orani"]]
ind_m = t3[t3.indirimli].groupby("mk").agg(ind_sayi=("indirimli", "size"),
                                           ind_oran=("indirim_orani", "mean"))
op = op.join(ind_m, on="mk")
op["ind_kullanan"] = op.ind_sayi.notna()
g = op.groupby("ind_kullanan").yenilendi.agg(["size", "mean"])
S["indirim"] = {
    "kullanan_musteri": int(len(ind_m)),
    "kisi_basi_indirimli_odeme": round(float(ind_m.ind_sayi.mean()), 2),
    "ortalama_indirim": round(float(t3.loc[t3.indirimli, "indirim_orani"].mean()) * 100, 2),
    "kullanan_yenileme": round(float(g["mean"].get(True, np.nan)) * 100, 2),
    "kullanmayan_yenileme": round(float(g["mean"].get(False, np.nan)) * 100, 2),
    "kullanan_olay": int(g["size"].get(True, 0)),
    "son_odemesi_indirimli_yenileme": round(
        float(op.loc[op.indirimli_ileri == 1, "yenilendi"].mean()) * 100, 2),
    "son_odemesi_indirimli_olay": int((op.indirimli_ileri == 1).sum()),
}
print("--- INDIRIM PROGRAMI"); print(S["indirim"])
del t3

# ---- cohort: ilk aktif aya gore musteri ve gelir tutma
a = pd.read_pickle(OUT / "aylik_tol.pkl")
ilk_ay = a.groupby("mk", sort=False).ay.min().rename("coh")
a = a.join(ilk_ay, on="mk")
a["yas"] = a.ay - a.coh
boy = a[a.yas == 0].groupby("coh").agg(n=("mk", "size"), mrr0=("tutar", "sum"))
c = a.groupby(["coh", "yas"]).agg(n=("mk", "size"), mrr=("tutar", "sum")).reset_index()
c = c.merge(boy, on="coh")
c["musteri_tutma"] = (c.n_x / c.n_y * 100).round(1)
c["gelir_tutma"] = (c.mrr / c.mrr0 * 100).round(1)
S["cohort"] = [{"cohort": str(aylar[int(r.coh)]), "yas": int(r.yas), "boy": int(r.n_y),
                "musteri_tutma": float(r.musteri_tutma), "gelir_tutma": float(r.gelir_tutma)}
               for r in c.itertuples() if r.yas <= 24]
p = c.pivot(index="coh", columns="yas", values="musteri_tutma")
print("\n--- COHORT musteri tutma (%), ilk 13 ay")
print(p.iloc[:, :13].round(0).to_string())

# ---- deneme donusumu
t = pd.read_pickle(OUT / "islem_temiz.pkl")[["mk", "td_o", "deneme", "odeme", "tutar_ileri"]]
dn = t[t.deneme].groupby("mk").td_o.min().rename("deneme_td")
od = t[t.odeme].groupby("mk").td_o.min().rename("ilk_odeme_td")
d = pd.concat([dn, od], axis=1).dropna(subset=["deneme_td"])
d["donustu"] = d.ilk_odeme_td.notna() & (d.ilk_odeme_td > d.deneme_td)
d["donustu_60"] = d.donustu & (d.ilk_odeme_td <= d.deneme_td + 60)
S["deneme"] = {"deneme_yapan": int(len(d)),
               "sonradan_odeyen": int(d.donustu.sum()),
               "oran": round(float(d.donustu.mean()) * 100, 2),
               "60_gun_icinde": round(float(d.donustu_60.mean()) * 100, 2)}
print("\n--- DENEME DONUSUMU"); print(S["deneme"])

json.dump(S, open(OUT / "segment.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\ncikti/segment.json yazildi")
