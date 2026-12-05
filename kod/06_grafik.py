# -*- coding: utf-8 -*-
"""Cevrimdisi calisan gomulu SVG grafikler. Renkler CSS degiskeninden, yedegi koyu tema."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
M = json.load(open(OUT / "mrr.json", encoding="utf-8"))
G_ = json.load(open(OUT / "segment.json", encoding="utf-8"))
MD = json.load(open(OUT / "model.json", encoding="utf-8"))

AC = "var(--ch-a,#8b5cf6)"; AC2 = "var(--ch-b,#22d3ee)"; AC3 = "var(--ch-c,#f472b6)"
WARN = "var(--ch-w,#fbbf24)"; YES = "var(--ch-g,#34d399)"; GRID = "var(--ch-grid,#2a2738)"
TXT = "var(--ch-tx,#b2bed6)"; TXT2 = "var(--ch-tx2,#8793ad)"; NOTR = "#4b5878"

def svg(w, h, ic, aria):
    return (f'<svg class="grafik" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{aria}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{ic}</svg>')

def yazi(x, y, t, boy=10, renk=None, hiza="start", kalin=False, dondur=None):
    r = renk or TXT2
    d = f' transform="rotate({dondur},{x:.1f},{y:.1f})"' if dondur else ""
    a = ' font-weight="600"' if kalin else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{r}" text-anchor="{hiza}"{a}{d}>{t}</text>'

def izgara(x0, x1, y0, y1, n, enb, enk=0, bicim="{:.0f}", birim="", onek=""):
    p = []
    for i in range(n + 1):
        v = enk + (enb - enk) * i / n
        y = y1 - (y1 - y0) * i / n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, onek + bicim.format(v) + birim, 9, TXT2, "end"))
    return "".join(p)

def tr(x, ond=0):
    s = f"{x:,.{ond}f}"
    return s.replace(",", "\u00a0").replace(".", ",")

def kutu(x, y, w, h, renk, rx=3):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.1):.1f}" height="{max(h,0.1):.1f}" rx="{rx}" fill="{renk}"/>'

def lejant(ogeler, x, y, bosluk=170):
    p = []
    for i, (ad, renk) in enumerate(ogeler):
        cx = x + i * bosluk
        p.append(kutu(cx, y - 9, 11, 11, renk, 2.5))
        p.append(yazi(cx + 16, y, ad, 10, TXT))
    return "".join(p)

AY_KISA = {"01":"Oca","02":"Şub","03":"Mar","04":"Nis","05":"May","06":"Haz",
           "07":"Tem","08":"Ağu","09":"Eyl","10":"Eki","11":"Kas","12":"Ara"}
def ay_etiket(s, yil_goster=True):
    y, a = s.split("-")
    return (AY_KISA[a] + " " + y[2:]) if yil_goster else AY_KISA[a]

G = {}
SERI = M["siki"]["seri"]; KOPRU = M["siki"]["kopru"]; ORAN_S = M["siki"]["oran"]
ORAN_T = M["toleransli"]["oran"]; KOPRU_T = M["toleransli"]["kopru"]

# ---------------------------------------------------------------- 1) MRR ve abone trendi
def g_mrr():
    x0, x1, y0, y1 = 62, 736, 26, 232
    n = len(SERI)
    mrr = [s["mrr"] / 1e6 for s in SERI]
    ab = [s["odeyen"] / 1e6 for s in SERI]
    enb = 160
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}")]
    p.append(yazi(x0 - 44, (y0 + y1) / 2, "MRR (milyon NT$)", 9.5, TXT2, "middle", dondur=-90))
    for i in range(0, 5):
        v = i * 0.4
        y = y1 - (y1 - y0) * v / 1.6
        p.append(yazi(x1 + 7, y + 3.2, tr(v, 1), 9, AC2))
    p.append(yazi(776, (y0 + y1) / 2, "ödeyen abone (milyon)", 9.5, AC2, "middle", dondur=90))
    def nokta(vals, enbv):
        return [(x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * v / enbv) for i, v in enumerate(vals)]
    for vals, enbv, renk in [(mrr, enb, AC), (ab, 1.6, AC2)]:
        pts = nokta(vals, enbv)
        d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        p.append(f'<path d="{d}" fill="none" stroke="{renk}" stroke-width="2.4" stroke-linejoin="round"/>')
        p.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3.5" fill="{renk}"/>')
    for i, s in enumerate(SERI):
        if i % 3 == 0 or i == n - 1:
            p.append(yazi(x0 + (x1 - x0) * i / (n - 1), y1 + 16, ay_etiket(s["ay"]), 9, TXT2, "middle"))
    p.append(yazi(x0, y0 - 8, f"MRR {tr(mrr[0],1)} → {tr(mrr[-1],1)} mn NT$  ·  "
                             f"abone {tr(ab[0],2)} → {tr(ab[-1],2)} mn", 10, TXT, kalin=True))
    p.append(lejant([("MRR", AC), ("Ödeyen abone", AC2)], x0, y1 + 36))
    return svg(790, 280, "".join(p), "Aylik MRR ve odeyen abone sayisi")
G["mrr"] = g_mrr()

# ---------------------------------------------------------------- 2) gelir koprusu (son 12 ay)
def g_kopru():
    son12 = KOPRU[-12:]
    bas = son12[0]["baslangic"] / 1e6
    bit = son12[-1]["bitis"] / 1e6
    topla = lambda k: sum(s[k] for s in son12) / 1e6
    adimlar = [("Başlangıç\nMar 2016", bas, NOTR, True),
               ("Yeni", topla("yeni"), YES, False),
               ("Yeniden\nkazanım", topla("yeniden"), AC2, False),
               ("Genişleme", topla("genisleme"), AC, False),
               ("Daralma", topla("daralma"), WARN, False),
               ("Kayıp", topla("kayip"), AC3, False),
               ("Bitiş\nMar 2017", bit, NOTR, True)]
    x0, x1, y0, y1 = 70, 760, 34, 230
    enb = 300
    p = [izgara(x0, x1, y0, y1, 5, enb, 0, "{:.0f}")]
    p.append(yazi(x0 - 48, (y0 + y1) / 2, "milyon NT$", 9.5, TXT2, "middle", dondur=-90))
    gw = (x1 - x0) / len(adimlar); bw = gw * 0.56
    kos = bas
    for i, (ad, v, renk, mutlak) in enumerate(adimlar):
        cx = x0 + gw * i + gw / 2
        if mutlak:
            alt, ust = 0, v
        else:
            alt, ust = (kos, kos + v) if v >= 0 else (kos + v, kos)
            kos += v
        ya = y1 - (y1 - y0) * alt / enb; yu = y1 - (y1 - y0) * ust / enb
        p.append(kutu(cx - bw / 2, yu, bw, ya - yu, renk))
        etk = ("+" if (v > 0 and not mutlak) else "") + tr(v, 1)
        p.append(yazi(cx, yu - 7, etk, 10.5, TXT, "middle", True))
        for j, satir in enumerate(ad.split("\n")):
            p.append(yazi(cx, y1 + 17 + j * 12, satir, 9.5, TXT, "middle"))
        if i and i < len(adimlar) - 1:
            p.append(f'<line x1="{cx+bw/2:.1f}" y1="{(ya if v<0 else yu):.1f}" '
                     f'x2="{cx+gw-bw/2:.1f}" y2="{(ya if v<0 else yu):.1f}" '
                     f'stroke="{GRID}" stroke-width="1" stroke-dasharray="3 3"/>')
    p.append(yazi(x0, y0 - 12, "Mart 2016 → Mart 2017: 12 ayın toplam hareketi", 10.5, TXT, kalin=True))
    return svg(790, 276, "".join(p), "Gelir koprusu: 12 aylik MRR hareketi")
G["kopru"] = g_kopru()

# ---------------------------------------------------------------- 3) aylik hareket bilesenleri
def g_hareket():
    k = KOPRU[-18:]
    x0, x1, y0, ym, y1 = 66, 756, 24, 150, 250
    ust, alt = 14, 11   # milyon
    p = []
    for i in range(0, 4):
        v = ust * i / 3; y = ym - (ym - y0) * v / ust
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}"/>')
        p.append(yazi(x0 - 6, y + 3, tr(v, 0), 9, TXT2, "end"))
    for i in range(1, 3):
        v = alt * i / 2; y = ym + (y1 - ym) * v / alt
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}"/>')
        p.append(yazi(x0 - 6, y + 3, "−" + tr(v, 0), 9, TXT2, "end"))
    p.append(f'<line x1="{x0}" y1="{ym}" x2="{x1}" y2="{ym}" stroke="{TXT2}" stroke-width="1.2"/>')
    gw = (x1 - x0) / len(k); bw = gw * 0.62
    for i, s in enumerate(k):
        cx = x0 + gw * i + gw / 2
        h = 0.0
        for anah, renk in [("yeni", YES), ("yeniden", AC2), ("genisleme", AC)]:
            v = s[anah] / 1e6
            yy = ym - (ym - y0) * (h + v) / ust
            p.append(kutu(cx - bw / 2, yy, bw, (ym - y0) * v / ust, renk, 1.5))
            h += v
        h = 0.0
        for anah, renk in [("daralma", WARN), ("kayip", AC3)]:
            v = -s[anah] / 1e6
            yy = ym + (y1 - ym) * h / alt
            p.append(kutu(cx - bw / 2, yy, bw, (y1 - ym) * v / alt, renk, 1.5))
            h += v
        if i % 2 == 0:
            p.append(yazi(cx, y1 + 16, ay_etiket(s["ay"]), 8.8, TXT2, "middle"))
    p.append(yazi(x0 - 50, (y0 + y1) / 2, "milyon NT$ / ay", 9.5, TXT2, "middle", dondur=-90))
    p.append(lejant([("Yeni", YES), ("Yeniden kazanım", AC2), ("Genişleme", AC),
                     ("Daralma", WARN), ("Kayıp", AC3)], x0, y1 + 38, 140))
    return svg(790, 298, "".join(p), "Aylik MRR hareket bilesenleri")
G["hareket"] = g_hareket()

# ---------------------------------------------------------------- 4) tutma oranlari: iki tanim
def g_tutma():
    n = len(ORAN_S)
    x0, x1, y0, y1 = 66, 756, 26, 212
    enk, enb = 82, 100
    p = [izgara(x0, x1, y0, y1, 6, enb, enk, "{:.0f}", "%")]
    seri = [("Net gelir tutma — sıkı", ORAN_S, "net_gelir_tutma", AC, "none"),
            ("Net gelir tutma — 30 gün toleranslı", ORAN_T, "net_gelir_tutma", AC2, "none"),
            ("Brüt gelir tutma — sıkı", ORAN_S, "brut_gelir_tutma", AC, "4 3"),
            ("Brüt gelir tutma — toleranslı", ORAN_T, "brut_gelir_tutma", AC2, "4 3")]
    for ad, kay, anah, renk, cizgi in seri:
        pts = [(x0 + (x1 - x0) * i / (n - 1),
                y1 - (y1 - y0) * (max(min(r[anah], enb), enk) - enk) / (enb - enk))
               for i, r in enumerate(kay)]
        d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        p.append(f'<path d="{d}" fill="none" stroke="{renk}" stroke-width="2.2" '
                 f'stroke-dasharray="{cizgi}" stroke-linejoin="round"/>')
    for i, r in enumerate(ORAN_S):
        if i % 3 == 0:
            p.append(yazi(x0 + (x1 - x0) * i / (n - 1), y1 + 16, ay_etiket(r["ay"]), 9, TXT2, "middle"))
    p.append(lejant([("Sıkı tanım", AC), ("30 gün toleranslı", AC2)], x0, y1 + 38, 160))
    p.append(yazi(x0 + 340, y1 + 38, "düz: net · kesikli: brüt", 9.5, TXT2))
    return svg(790, 272, "".join(p), "Gelir tutma oranlari, iki aktiflik tanimiyla")
G["tutma"] = g_tutma()

# ---------------------------------------------------------------- 5) yenileme: sure / fiyat / plan
def yatay_bar(veri, baslik, enb=100, w=790, etiket_g=150):
    y0 = 26; sh = 26
    h = y0 + sh * len(veri) + 30
    x0, x1 = etiket_g, w - 70
    p = []
    for i in range(0, 5):
        v = enb * i / 4; x = x0 + (x1 - x0) * i / 4
        p.append(f'<line x1="{x:.1f}" y1="{y0-8}" x2="{x:.1f}" y2="{y0+sh*len(veri)-6}" stroke="{GRID}"/>')
        p.append(yazi(x, y0 - 14, f"%{v:.0f}", 9, TXT2, "middle"))
    for i, (ad, oran, n, renk) in enumerate(veri):
        yy = y0 + sh * i
        p.append(yazi(x0 - 10, yy + 9, ad, 10, TXT, "end"))
        bw = (x1 - x0) * oran / enb
        p.append(kutu(x0, yy, bw, 15, renk, 2.5))
        p.append(yazi(x0 + bw + 7, yy + 11.5, f"%{tr(oran,1)}", 10, TXT, kalin=True))
        p.append(yazi(w - 10, yy + 11.5, f"n={tr(n)}", 8.5, TXT2, "end"))
    return svg(w, h, "".join(p), baslik)

def g_sure():
    v = [(r["deger"], r["yenileme"], r["olay"], AC) for r in G_["yenileme_sure"]]
    return yatay_bar(v, "MÜŞTERİ SÜRESİNE GÖRE YENİLEME (ücretli abonelikler)", 100, 790, 130)
G["sure"] = g_sure()

def g_fiyat():
    v = [(r["deger"] + " NT$ / ay", r["yenileme"], r["olay"], AC2) for r in G_["yenileme_fiyat"]]
    PLAN_AD = {"<=7 gun": "≤7 günlük plan", "8-31 gun": "8–31 günlük plan",
               "32-100 gun": "32–100 günlük plan", "101-200 gun": "101–200 günlük plan",
               "200+ gun": "200+ günlük plan"}
    v += [(PLAN_AD.get(r["deger"], r["deger"]), r["yenileme"], r["olay"], AC)
          for r in G_["yenileme_plan"]]
    return yatay_bar([x for x in v if x[2] >= 2000],
                     "Aylik tutar ve plan uzunluguna gore yenileme", 100, 790, 160)
G["fiyat"] = g_fiyat()

KANAL_AD = {"3": "Kanal 3", "4": "Kanal 4", "7": "Kanal 7", "9": "Kanal 9",
            "13": "Kanal 13", "-1": "Üye kaydı yok"}
def g_kanal():
    v = [(KANAL_AD.get(r["deger"], "Kanal " + r["deger"]), r["yenileme"], r["olay"], AC3)
         for r in sorted(G_["yenileme_kanal"], key=lambda x: -x["yenileme"])]
    return yatay_bar(v, "EDİNİM KANALINA GÖRE YENİLEME (ücretli abonelikler)", 100, 790, 150)
G["kanal"] = g_kanal()

def g_odeme():
    r = sorted([x for x in G_["yenileme_odeme_yontemi"] if x["olay"] >= 40000],
               key=lambda x: -x["yenileme"])
    v = [(f"Yöntem {x['deger']}", x["yenileme"], x["olay"], AC2) for x in r]
    return yatay_bar(v, "ÖDEME YÖNTEMİNE GÖRE YENİLEME (en az 40 bin olay)", 100, 790, 130)
G["odeme"] = g_odeme()

# ---------------------------------------------------------------- 6) cohort isi haritasi
def g_cohort():
    c = pd.DataFrame(G_["cohort"])
    pv = c.pivot_table(index="cohort", columns="yas", values="musteri_tutma")
    pv = pv.iloc[:24, :13]
    boy = c.groupby("cohort").boy.first()
    x0, y0 = 112, 30
    hw, hh = 48, 19
    p = []
    for j, yas in enumerate(pv.columns):
        p.append(yazi(x0 + hw * j + hw / 2, y0 - 8, str(yas), 9, TXT2, "middle"))
    p.append(yazi(x0 - 8, y0 - 8, "ay →", 9, TXT2, "end"))
    for i, (coh, satir) in enumerate(pv.iterrows()):
        yy = y0 + hh * i
        p.append(yazi(x0 - 10, yy + 13, ay_etiket(coh), 9.5, TXT, "end"))
        p.append(yazi(x0 + hw * len(pv.columns) + 10, yy + 13, tr(boy[coh]), 8.5, TXT2))
        for j, v in enumerate(satir):
            if pd.isna(v):
                continue
            op = 0.10 + 0.80 * (v / 100) ** 1.4
            p.append(f'<rect x="{x0+hw*j:.1f}" y="{yy:.1f}" width="{hw-2}" height="{hh-2}" rx="2" '
                     f'fill="{AC}" fill-opacity="{op:.2f}"/>')
            p.append(yazi(x0 + hw * j + hw / 2 - 1, yy + 13, f"{v:.0f}", 9,
                          "#ffffff" if v > 55 else TXT, "middle"))
    p.append(yazi(min(x0 + hw * len(pv.columns) + 10, 786), y0 - 8, "kohort boyu", 8.5, TXT2, "end"))
    return svg(790, y0 + hh * len(pv) + 16, "".join(p), "Cohort musteri tutma isi haritasi")
G["cohort"] = g_cohort()

# ---------------------------------------------------------------- 7) deneme hacmi ve yenileme
def g_deneme():
    k = [r for r in G_["yenileme_ay"] if r["ay"] >= "2015-06" and r["ay"] <= "2017-02"]
    n = len(k)
    x0, x1, y0, y1 = 66, 722, 30, 214
    enb = 100
    p = [izgara(x0, x1, y0, y1, 5, enb, 0, "{:.0f}", "%")]
    enb_n = 180000
    gw = (x1 - x0) / n; bw = gw * 0.5
    for i, r in enumerate(k):
        cx = x0 + gw * i + gw / 2
        h = (y1 - y0) * min(r["olay_deneme"], enb_n) / enb_n
        p.append(kutu(cx - bw / 2, y1 - h, bw, h, WARN, 1.5))
    for anah, renk, kal in [("ucretli", AC, 2.6), ("karisik", AC3, 2.0)]:
        pts = [(x0 + gw * i + gw / 2, y1 - (y1 - y0) * r[anah] / enb) for i, r in enumerate(k)]
        d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        p.append(f'<path d="{d}" fill="none" stroke="{renk}" stroke-width="{kal}"/>')
    for i, r in enumerate(k):
        if i % 3 == 0 or i == n - 1:
            p.append(yazi(x0 + gw * i + gw / 2, y1 + 16, ay_etiket(r["ay"]), 9, TXT2, "middle"))
    for i in range(0, 4):
        v = enb_n * i / 3
        p.append(yazi(x1 + 8, y1 - (y1 - y0) * v / enb_n + 3.2, tr(v / 1000) + "b", 9, WARN))
    p.append(yazi(776, (y0 + y1) / 2, "biten deneme sayısı", 9.5, WARN, "middle", dondur=90))
    p.append(lejant([("Ücretli aboneliklerde yenileme", AC), ("Deneme dahil karışık oran", AC3),
                     ("Biten deneme sayısı", WARN)], x0, y1 + 38, 230))
    return svg(790, 274, "".join(p), "Deneme hacmi ve yenileme orani")
G["deneme"] = g_deneme()

# ---------------------------------------------------------------- 8) model dilimleri
def g_model():
    x0, x1, y0, y1 = 66, 756, 40, 220
    A, B = MD["A"], MD["B"]
    enb = max(max(d["oran"] for d in A["dilim"]), max(d["oran"] for d in B["dilim"])) * 1.12
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}", "%")]
    gw = (x1 - x0) / 10; bw = gw * 0.34
    for j, (mdl, renk, ad) in enumerate([(A, AC, "A"), (B, AC2, "B")]):
        for i, d in enumerate(mdl["dilim"]):
            cx = x0 + gw * i + gw / 2 + (j - 0.5) * (bw + 4)
            h = (y1 - y0) * d["oran"] / enb
            p.append(kutu(cx - bw / 2, y1 - h, bw, h, renk, 2))
            if i == 0:
                p.append(yazi(cx, y1 - h - 6, f"%{tr(d['oran'],0)}", 9.5, renk, "middle", True))
        tb = (y1 - y0) * mdl["taban"] / enb
        p.append(f'<line x1="{x0}" y1="{y1-tb:.1f}" x2="{x1}" y2="{y1-tb:.1f}" stroke="{renk}" '
                 f'stroke-width="1.4" stroke-dasharray="5 4"/>')
        p.append(yazi(x1 - 2, y1 - tb - 5, f"{ad} genel ortalama %{tr(mdl['taban'],1)}", 9, renk, "end"))
    for i in range(10):
        p.append(yazi(x0 + gw * i + gw / 2, y1 + 16, f"{i+1}", 9.5, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y1 + 34, "risk dilimi (1 = en riskli %10)", 9.5, TXT2, "middle"))
    p.append(yazi(x0, y0 - 16, "Test penceresinde gerçekleşen yenilememe oranı", 10.5, TXT, kalin=True))
    p.append(lejant([("A) satın alma anında", AC), ("B) dönem bitişine yakın", AC2)],
                    x0, y1 + 58, 200))
    return svg(790, 296, "".join(p), "Model risk dilimleri")
G["model"] = g_model()

def g_kalib():
    x0, x1, y0, y1 = 58, 352, 30, 300
    A = MD["A"]
    enb = max(max(d["tahmin"] for d in A["kalibrasyon"]),
              max(d["gerceklesen"] for d in A["kalibrasyon"])) * 1.1
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}", "%")]
    p.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y0}" stroke="{TXT2}" '
             f'stroke-width="1.2" stroke-dasharray="5 4"/>')
    pts = [(x0 + (x1 - x0) * d["tahmin"] / enb, y1 - (y1 - y0) * d["gerceklesen"] / enb)
           for d in A["kalibrasyon"]]
    d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    p.append(f'<path d="{d}" fill="none" stroke="{AC}" stroke-width="2.4"/>')
    for x, y in pts:
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{AC}"/>')
    p.append(yazi((x0 + x1) / 2, y1 + 30, "Tahmin edilen risk (%)", 9.5, TXT2, "middle"))
    p.append(yazi(16, (y0 + y1) / 2, "Gerçekleşen oran (%)", 9.5, TXT2, "middle", dondur=-90))
    p.append(yazi(x0 + 12, y0 + 6, "kesikli çizgi = kusursuz kalibrasyon", 9, TXT2))
    return svg(380, 340, "".join(p), "A modelinin kalibrasyonu")
G["kalib"] = g_kalib()

json.dump(G, open(OUT / "grafik.json", "w", encoding="utf-8"), ensure_ascii=False)
print("grafik:", len(G), "adet,", sum(len(v) for v in G.values()), "karakter")
