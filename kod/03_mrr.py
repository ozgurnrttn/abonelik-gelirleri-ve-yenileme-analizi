# -*- coding: utf-8 -*-
"""MRR serisi ve gelir koprusu, iki aktiflik tanimiyla.

SIKI      : musteri ay sonunda odenmis kapsama sahipse aktif.
TOLERANSLI: 30 gunluk tolerans; tek ay sureyle kopan kapsama kesinti sayilmaz
            (veri setinin kendi kayip tanimi da 30 gun toleransli).
Ikisi de ayri ayri raporlanir; karistirilmaz.
"""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
aylar = pd.period_range("2015-01", "2017-03", freq="M")
N = len(aylar)
S = {}

ham = pd.read_pickle(OUT / "aylik.pkl")
ham["tutar"] = ham.tutar.astype("float64")

def bosluk_doldur(a):
    """tek ay kopan kapsamayi onceki tutarla doldurur (30 gun tolerans yaklasimi)"""
    a = a.sort_values(["mk", "ay"], kind="stable")
    g = a.groupby("mk", sort=False)
    onc_ay, onc_tut = g.ay.shift(1), g.tutar.shift(1)
    bosluk = (a.ay - onc_ay == 2)
    ek = a.loc[bosluk, ["mk", "plan", "oto", "deneme"]].copy()
    ek["ay"] = (a.loc[bosluk, "ay"] - 1).astype("int16")
    ek["tutar"] = onc_tut[bosluk].to_numpy()
    ek["dolgu"] = True
    a = a.assign(dolgu=False)
    return pd.concat([a, ek], ignore_index=True)

def hesapla(a, ad):
    a = a.sort_values(["mk", "ay"], kind="stable").reset_index(drop=True)
    g = a.groupby("mk", sort=False)
    onc_ay = g.ay.shift(1); onc_tut = g.tutar.shift(1); son_ay = g.ay.shift(-1)

    ilk = onc_ay.isna()
    devam = (~ilk) & (onc_ay == a.ay - 1)
    geri = (~ilk) & (onc_ay < a.ay - 1)
    tur = np.select([ilk, geri, devam & (a.tutar > onc_tut), devam & (a.tutar < onc_tut)],
                    ["yeni", "yeniden", "genisleme", "daralma"], default="sabit")
    delta = np.where(devam, a.tutar - onc_tut.fillna(0), a.tutar)

    mrr = a.groupby("ay").tutar.sum().reindex(range(N), fill_value=0.0)
    aktif = a.groupby("ay").size().reindex(range(N), fill_value=0)
    odeyen = a[a.tutar > 0].groupby("ay").size().reindex(range(N), fill_value=0)

    kayip_m = (son_ay.isna() | (son_ay > a.ay + 1)) & (a.ay < N - 1)
    kayip_mrr = a.loc[kayip_m].groupby("ay").tutar.sum().reindex(range(N), fill_value=0.0)
    kayip_n = a.loc[kayip_m].groupby("ay").size().reindex(range(N), fill_value=0)

    hd = pd.DataFrame({"ay": a.ay, "tur": tur, "delta": delta})
    h = hd.pivot_table(index="ay", columns="tur", values="delta", aggfunc="sum").reindex(range(N))
    for k in ["yeni", "yeniden", "genisleme", "daralma"]:
        if k not in h: h[k] = 0.0
    h = h.fillna(0.0)

    kopru, oran = [], []
    for i in range(1, N):
        k = float(kayip_mrr.get(i - 1, 0.0))      # i-1'de kaybedilen, i'de eksilir
        s = {"ay": str(aylar[i]), "baslangic": float(mrr[i - 1]),
             "yeni": float(h.yeni[i]), "yeniden": float(h.yeniden[i]),
             "genisleme": float(h.genisleme[i]), "daralma": float(h.daralma[i]),
             "kayip": -k, "bitis": float(mrr[i])}
        s["fark"] = s["bitis"] - (s["baslangic"] + s["yeni"] + s["yeniden"] +
                                  s["genisleme"] + s["daralma"] + s["kayip"])
        kopru.append({x: (round(v, 1) if isinstance(v, float) else v) for x, v in s.items()})
        bas_mrr, bas_n = float(mrr[i - 1]), int(aktif[i - 1])
        dar = -float(h.daralma[i]); gen = float(h.genisleme[i])
        oran.append({"ay": str(aylar[i]),
                     "musteri_kaybi": round(int(kayip_n[i - 1]) / bas_n * 100, 2) if bas_n else None,
                     "brut_gelir_kaybi": round((k + dar) / bas_mrr * 100, 2) if bas_mrr else None,
                     "brut_gelir_tutma": round((bas_mrr - k - dar) / bas_mrr * 100, 2) if bas_mrr else None,
                     "net_gelir_tutma": round((bas_mrr - k - dar + gen) / bas_mrr * 100, 2) if bas_mrr else None})

    seri = [{"ay": str(aylar[i]), "mrr": round(float(mrr[i]), 1),
             "arr": round(float(mrr[i]) * 12, 1), "aktif": int(aktif[i]),
             "odeyen": int(odeyen[i]),
             "arpu": round(float(mrr[i]) / int(odeyen[i]), 2) if odeyen[i] else None}
            for i in range(N)]
    print(f"\n=== {ad} ===")
    print(pd.DataFrame(kopru).tail(4).to_string(index=False))
    print("mutabakat farki (mutlak toplam):", round(sum(abs(x['fark']) for x in kopru), 2))
    print(pd.DataFrame(oran).tail(4).to_string(index=False))
    return {"seri": seri, "kopru": kopru, "oran": oran}

S["siki"] = hesapla(ham, "SIKI")
tol = bosluk_doldur(ham)
print(f"\ndolgu satiri: {int(tol.dolgu.sum()):,}")
S["toleransli"] = hesapla(tol, "TOLERANSLI (30 gun)")
S["dolgu_satiri"] = int(tol.dolgu.sum())

tol[["mk", "ay", "tutar", "plan", "oto", "deneme", "dolgu"]].to_pickle(OUT / "aylik_tol.pkl")
json.dump(S, open(OUT / "mrr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\ncikti/mrr.json yazildi")
