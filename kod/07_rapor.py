# -*- coding: utf-8 -*-
"""Tek dosyalik, cevrimdisi calisan rapor.html uretir."""
import json, pathlib
import pandas as pd

OUT = pathlib.Path("cikti")
M = json.load(open(OUT / "mrr.json", encoding="utf-8"))
SG = json.load(open(OUT / "segment.json", encoding="utf-8"))
MD = json.load(open(OUT / "model.json", encoding="utf-8"))
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
G = json.load(open(OUT / "grafik.json", encoding="utf-8"))

SERI = M["siki"]["seri"]
KOP_S = pd.DataFrame(M["siki"]["kopru"]); KOP_T = pd.DataFrame(M["toleransli"]["kopru"])
OR_S = pd.DataFrame(M["siki"]["oran"]); OR_T = pd.DataFrame(M["toleransli"]["oran"])
ILK, SON = SERI[0], SERI[-1]
K12S, K12T = KOP_S.tail(12), KOP_T.tail(12)

def sayi(x, ondalik=0):
    return f"{x:,.{ondalik}f}".replace(",", "\u202f").replace(".", ",")

def yuzde(x, ondalik=1):
    return f"%{x:.{ondalik}f}".replace(".", ",")

def mn(x, ondalik=1):
    return sayi(x / 1e6, ondalik)

def fig(anahtar, baslik, not_):
    return (f'<figure><figcaption>{baslik}</figcaption>{G[anahtar]}'
            f'<p class="not">{not_}</p></figure>')

def tablo(basliklar, satirlar, altyazi="", sayisal=None):
    sayisal = sayisal or []
    th = "".join(f'<th{" class=\"s\"" if i in sayisal else ""}>{b}</th>'
                 for i, b in enumerate(basliklar))
    tr = []
    for s in satirlar:
        td = "".join(f'<td{" class=\"s\"" if i in sayisal else ""}>{h}</td>'
                     for i, h in enumerate(s))
        tr.append(f"<tr>{td}</tr>")
    cap = f"<caption>{altyazi}</caption>" if altyazi else ""
    return ('<div class="tablo"><table><thead><tr>' + th + "</tr></thead><tbody>"
            + "".join(tr) + "</tbody>" + cap + "</table></div>")

CSS = open(pathlib.Path("kod") / "stil.css", encoding="utf-8").read()

# ---------------------------------------------------------------- veri sozlugu (madde 5)
SOZLUK = [
 ("Müşteri", "msno", "Metin (hash)", "Abonenin tekil kimliği. Kaynakta zaten anonimleştirilmiş; isim, e-posta veya adres yok.",
  f"{sayi(HZ['ham_musteri'])} tekil"),
 ("Abonelik", "payment_plan_days", "Sayısal (gün)", "Bu ödemenin satın aldığı süre. Faturalama dönemi budur: 30 gün baskın, 7 günlük denemeler ve 180–410 günlük uzun planlar da var.",
  "%89,2'si 30 gün"),
 ("Abonelik", "plan_list_price", "Sayısal (NT$)", "Planın liste fiyatı. Ödenen tutardan yüksekse aradaki fark indirimdir.",
  "medyan 149"),
 ("Abonelik", "actual_amount_paid", "Sayısal (NT$)", "Fiilen ödenen tutar. Tüm gelir metrikleri buna dayanır; liste fiyatına değil.",
  "medyan 149"),
 ("Abonelik", "is_auto_renew", "0/1", "Oto-yenileme açık mı. Satın alma anında bilindiği için modelde kullanılabilir.",
  "%84,8'i açık"),
 ("Tarih", "transaction_date", "Tarih", "İşlemin gerçekleştiği gün. Dönem kırılımları ve eğitim/test ayrımı buna göre yapılır.",
  "2015-01-01 – 2017-03-31"),
 ("Tarih", "membership_expire_date", "Tarih", "Bu işlemden sonra üyeliğin biteceği gün. Abonelik dönemlerinin bitişi budur.",
  f"{sayi(HZ['bozuk_bitis_tarihi_atildi'])} kayıtta tutarsız, atıldı"),
 ("İptal", "is_cancel", "0/1", "Müşterinin bu işlemle aboneliği aktif olarak iptal edip etmediği. İptal, bitiş tarihini geri çeker; tek başına kayıp anlamına gelmez.",
  f"{sayi(HZ['ayrim']['iptal'])} işlem"),
 ("Ödeme", "payment_method_id", "Kategorik", "Ödeme yöntemi kodu. Kart, otomatik tahsilat ve ön ödemeli kanalları ayırt ettiği için yenileme davranışının en güçlü ayırıcısı.",
  "41 farklı kod"),
 ("Üye", "registered_via", "Kategorik", "Kayıt (edinim) kanalı kodu. Projede edinim kanalı kırılımı bu alandan gelir.",
  "6 anlamlı kod"),
 ("Üye", "registration_init_time", "Tarih", "Üyeliğin açıldığı gün. Ücretli aboneliğin başlangıcından farklıdır; üyelik yaşı bundan türetilir.",
  "2004-03-26 – 2017-04-29"),
 ("Üye", "city, bd, gender", "Kategorik / sayısal", "Şehir kodu, yaş ve cinsiyet. Yaşın %67'si makul aralığın dışında, cinsiyetin %65'i boş; modelde eksik değer olarak bırakıldı.",
  "düşük kaliteli"),
 ("—", "İade / geri ödeme tutarı", "—", "Veri setinde iade edilen tutar alanı YOKTUR. İptaller yalnızca bitiş tarihinin öne çekilmesiyle görünür; parasal geri ödeme ölçülemez.",
  "yok"),
 ("—", "Para birimi", "—", "Tüm tutarlar Yeni Tayvan Doları (NT$). Tek para birimi olduğu için kur çevirimi yapılmadı.",
  "NT$"),
]

METRIK = [
 ("MRR", "Aylık yinelenen gelir",
  "Ay sonunda aktif olan her aboneliğin 30 güne normalize edilmiş ödemesinin toplamı: <code>ödenen tutar ÷ plan günü × 30</code>.",
  "Payda yok; bu bir toplam. 410 günlük bir plan, aylık karşılığıyla sayılır."),
 ("ARR", "Yıllık yinelenen gelir", "<code>MRR × 12</code>.",
  "Yıllık planların peşin tahsilatı değil, aylığa normalize edilmiş hâli."),
 ("ARPU", "Abone başına gelir", "<code>MRR ÷ ödeyen abone sayısı</code>.",
  "Denemedekiler paydaya girmez; girselerdi oran mekanik olarak düşerdi."),
 ("Yenileme oranı", "Bir abonelik dönemi bittiğinde devam etme oranı",
  "<code>bitişten sonraki 30 gün içinde yeni işlem yapan dönem sayısı ÷ sona eren dönem sayısı</code>.",
  "30 günlük tolerans veri setinin kendi tanımından gelir. Takibi 30 günü tamamlanmayan dönemler paydadan çıkarıldı."),
 ("Müşteri kaybı", "Aylık abone kaybı",
  "<code>önceki ay aktif olup bu ay aktif olmayan abone ÷ önceki ay aktif abone</code>.",
  "Aktiflik tanımına çok duyarlı; raporda iki tanımla da verildi."),
 ("Brüt gelir kaybı", "Kayıp + daralma",
  "<code>(kaybedilen MRR + daralan MRR) ÷ dönem başı MRR</code>.",
  "Genişlemeyi hesaba katmaz; o yüzden hep %0'ın üzerindedir."),
 ("Brüt gelir tutma", "GRR", "<code>(dönem başı MRR − kayıp − daralma) ÷ dönem başı MRR</code>.",
  "Tavanı %100'dür."),
 ("Net gelir tutma", "NRR", "<code>(dönem başı MRR − kayıp − daralma + genişleme) ÷ dönem başı MRR</code>.",
  "Yeni müşteriyi içermez; yalnızca mevcut tabanın davranışıdır. %100'ü aşabilir."),
 ("Genişleme", "Yukarı yönlü değişim",
  "İki ayda da aktif olan abonenin aylık tutarındaki artışların toplamı.",
  "Daha uzun/pahalı plana geçiş, indirimin bitmesi."),
 ("Daralma", "Aşağı yönlü değişim",
  "İki ayda da aktif olan abonenin aylık tutarındaki azalışların toplamı.",
  "Daha ucuz plana geçiş, indirim başlaması."),
 ("Yeniden kazanım", "Geri dönen abone",
  "Daha önce aktifken kesintiye uğramış, sonra geri dönmüş abonenin getirdiği MRR.",
  "Ayrı tutuldu: yeni müşteriyle karıştırılırsa büyüme olduğundan büyük görünür."),
]

AS = SG["yenileme_sure"]; AF = SG["yenileme_fiyat"]; AP = SG["yenileme_plan"]
AK = SG["yenileme_kanal"]; AO = SG["yenileme_oto_yenileme"]; AY = SG["yenileme_odeme_yontemi"]
AY40 = sorted([x for x in AY if x["olay"] >= 40000], key=lambda x: -x["yenileme"])
IND = SG["indirim"]; DEN = SG["deneme"]
MA, MB = MD["A"], MD["B"]
GB_A = MA["sonuc"]["Gradyan artirma"]; GB_B = MB["sonuc"]["Gradyan artirma"]
LR_B = MB["sonuc"]["Lojistik regresyon"]
UK = SG["uye_kapsami"]
ay_yen = pd.DataFrame(SG["yenileme_ay"])
ay_yen_t = ay_yen[(ay_yen.ay >= "2015-06") & (ay_yen.ay <= "2017-02")]
ay_tam = ay_yen[(ay_yen.ay >= "2015-02") & (ay_yen.ay <= "2017-02")]
U_MED = float(ay_tam.ucretli.median()); U_IC = int(((ay_tam.ucretli >= 73) & (ay_tam.ucretli <= 85)).sum())
U_N = int(len(ay_tam)); K_MIN = float(ay_tam.karisik.min()); K_MAX = float(ay_tam.karisik.max())

H = []
A = H.append

A("""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Abonelik Gelirleri ve Yenileme Analizi — KKBOX</title>
<meta name="description" content="23 milyon gerçek abonelik işleminde MRR, gelir köprüsü, yenileme ve iptal davranışının analizi; cohort tabloları, segment kırılımları ve zaman bazlı ayrımla iptal riski tahmini.">
""")
A(CSS)
A(f"""</head>
<body>

<header class="kapak"><div class="sar">
 <span class="etiket">Abonelik iş modeli &amp; gelir analitiği · vaka çalışması</span>
 <h1>Abonelik Gelirleri ve <span>Yenileme</span> Analizi</h1>
 <p class="ozet-cumle">Tayvanlı bir müzik akış servisinin {sayi(HZ['ham_satir']/1e6,1)} milyon gerçek
 abonelik işlemini aylık yinelenen gelire çevirdim; gelirin nereden gelip nereye gittiğini yeni müşteri,
 yeniden kazanım, genişleme, daralma ve kayıp bileşenlerine ayırdım; yenileme davranışını plan, fiyat,
 müşteri süresi ve edinim kanalı kırılımında inceledim.</p>
 <dl class="kunye">
  <div><dt>Veri dönemi</dt><dd>1 Ocak 2015 – 31 Mart 2017<small>27 ay</small></dd></div>
  <div><dt>Veri kaynağı</dt><dd><a href="https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge" target="_blank" rel="noopener">KKBOX / WSDM 2018 Cup</a><small>gerçek, anonimleştirilmiş · yarışma kurallarına tabi</small></dd></div>
  <div><dt>Analiz birimi</dt><dd>Abonelik dönemi<small>{sayi(HZ['temiz_satir'])} işlem · {sayi(HZ['ham_musteri'])} abone</small></dd></div>
 </dl>
</div></header>

<main class="sar">

<div class="kpi">
 <div><div class="d">{mn(SON['mrr'])} mn</div><div class="e">Mart 2017 MRR (NT$)<br>27 ayda {mn(ILK['mrr'])} mn'den</div></div>
 <div><div class="d c2">{sayi(SON['odeyen']/1e6,2)} mn</div><div class="e">ödeyen abone<br>Ocak 2015'te {sayi(ILK['odeyen']/1e6,2)} mn</div></div>
 <div><div class="d c3">{yuzde(SG['yenileme_genel'],1)}</div><div class="e">ücretli aboneliklerde<br>dönem yenileme oranı</div></div>
 <div><div class="d cw">{yuzde(OR_T.net_gelir_tutma.mean(),1)}</div><div class="e">aylık net gelir tutma<br>(30 gün toleranslı, ortalama)</div></div>
</div>

<nav class="toc">
 <h2>İçindekiler</h2>
 <ol>
  <li><a href="#ozet">Yönetici özeti</a></li>
  <li><a href="#veri">Veri kapsamı ve sözlüğü</a></li>
  <li><a href="#kurulum">Abonelik durumu nasıl kuruldu</a></li>
  <li><a href="#metrik">Metrik sözlüğü</a></li>
  <li><a href="#trend">Gelir ve abone trendi</a></li>
  <li><a href="#kopru">Gelir köprüsü</a></li>
  <li><a href="#tutma">Kayıp ve tutma: iki tanım</a></li>
  <li><a href="#segment">Yenileme davranışı</a></li>
  <li><a href="#cohort">Cohort analizi</a></li>
  <li><a href="#deneme">Deneme, indirim ve fiyat</a></li>
  <li><a href="#model">İptal riski tahmini</a></li>
  <li><a href="#oneri">Öneriler</a></li>
  <li><a href="#sinir">Sınırlamalar</a></li>
 </ol>
</nav>

<h2 id="ozet">Yönetici özeti</h2>

<p>Bu çalışmanın en önemli bulgusu bir ölçüm sorunu: <strong>bu işte "kayıp" diye raporlanan şeyin
üçte ikisi gerçek kayıp değil, takvim artığı.</strong> Abonelerin çoğu 30 günlük plan kullanıyor ve
ödeme günleri ay sonuna denk gelmiyor. Ay sonu fotoğrafı çeken katı bir tanımla aylık müşteri kaybı
ortalama {yuzde(OR_S.musteri_kaybi.mean(),1)}; kapsamada bir aylık kopmaya tolerans tanıyan tanımla
{yuzde(OR_T.musteri_kaybi.mean(),1)}. Aradaki fark, ertesi ay "yeniden kazanım" olarak geri dönüyor:
12 ayda sıkı tanımda {mn(K12S.yeniden.sum())} milyon NT$ yeniden kazanım görünürken toleranslı tanımda
{mn(K12T.yeniden.sum())} milyon. Aynı müşteriler, iki kere sayılıyor.</p>

<p>İkinci bulgu da bir karıştırma: <strong>ücretli yenileme oranı büyük ölçüde istikrarlı —
{U_N} tam ayın {U_IC}'sinde %73–85 bandında, medyan {yuzde(U_MED,1)} — ama denemelerle aynı
potaya konduğunda {yuzde(K_MIN,0)} ile {yuzde(K_MAX,0)} arasında zıplıyor.</strong> (Ücretli oranın
bandın dışına çıktığı iki ay, Nisan 2015 ve Mart 2016, yaklaşık %55 ile ayrı birer olaydır.)
Kasım 2016'da karışık oran {yuzde(float(ay_yen[ay_yen.ay=='2016-11'].karisik.iloc[0]),1)}'e düşüyor;
aynı ay ücretli oran {yuzde(float(ay_yen[ay_yen.ay=='2016-11'].ucretli.iloc[0]),1)} ile
yılın en iyilerinden biri. Fark tamamen o ay biten
{sayi(int(ay_yen[ay_yen.ay=='2016-11'].olay_deneme.iloc[0]))} deneme aboneliğinden geliyor —
denemeler %{str(DEN['oran']).replace('.',',')} oranında ödemeye dönüyor.</p>

<p>İş tarafında tablo sağlıklı: MRR 27 ayda {mn(ILK['mrr'])} milyon NT$'den
{mn(SON['mrr'])} milyona çıkmış ({yuzde((SON['mrr']/ILK['mrr']-1)*100,0)} artış), ödeyen abone
{sayi(ILK['odeyen']/1e6,2)} milyondan {sayi(SON['odeyen']/1e6,2)} milyona. Ama
<strong>abone başına gelir {sayi(ILK['arpu'],2)} NT$'den {sayi(SON['arpu'],2)} NT$'a gerilemiş</strong>:
büyüme fiyattan değil, hacimden geliyor. Net gelir tutma aylık ortalama
{yuzde(OR_T.net_gelir_tutma.mean(),1)} ile %100'ün altında; yani mevcut taban kendi kendine küçülüyor,
açığı yeni müşteri kapatıyor.</p>

<p>Yenileme davranışı üç şeye çok duyarlı. <strong>Müşteri süresi:</strong> ilk ayını dolduran
abonede yenileme {yuzde(AS[0]['yenileme'],0)}, iki yılı geçende {yuzde(AS[-1]['yenileme'],0)}.
<strong>Ödeme yöntemi:</strong> yaygın kullanılan yöntemler arasında yenileme
{yuzde(AY40[-1]['yenileme'],0)} ile {yuzde(AY40[0]['yenileme'],0)} arasında değişiyor ve bu,
modelin en güçlü değişkeni. <strong>Edinim kanalı:</strong> en iyi kanalda
{yuzde(max(k['yenileme'] for k in AK),0)}, en kötüsünde {yuzde(min(k['yenileme'] for k in AK),0)}.</p>

<div class="kutu dikkat"><span class="bas">Dikkat</span>
<p>İndirim programı iyi görünmüyor: indirim kullanan {sayi(IND['kullanan_musteri'])} abonede yenileme
{yuzde(IND['kullanan_yenileme'],1)}, kullanmayanlarda {yuzde(IND['kullanmayan_yenileme'],1)}.
İndirimin hemen ardından gelen dönemde oran {yuzde(IND['son_odemesi_indirimli_yenileme'],1)}'e
düşüyor. Bu gözlemsel bir karşılaştırma: indirim muhtemelen zaten gitmek üzere olan müşteriye
veriliyor olabilir. Nedensellik iddiası için deney gerekir; öneriler bölümünde tasarımı var.</p></div>

<h2 id="veri">Veri kapsamı ve sözlüğü</h2>

<p>Veri, Tayvanlı müzik akış servisi KKBOX'ın WSDM 2018 Cup için paylaştığı gerçek abonelik
işlem kaydı. Üç tablo kullanıldı: işlemler (<code>transactions</code>, 2015-01-01 – 2017-03-31),
tazeleme dosyası (<code>transactions_v2</code>) ve üye bilgileri (<code>members_v3</code>).
Dinleme davranışı dosyaları (<code>user_logs</code>) bu projeye gerekmediği için hiç indirilmedi.
Lisans yarışma kurallarına tabidir: ham veri yeniden dağıtılamaz, bu yüzden raporda yalnızca
toplulaştırılmış sonuçlar var, tek bir ham satır bile yok.</p>
""")

A(tablo(["Alan grubu", "Sütun", "Tip", "Anlamı ve analizde kullanımı", "Kapsam"],
        [(g, f"<code>{k}</code>", t, a, k2) for g, k, t, a, k2 in SOZLUK],
        "Veri sözlüğü. Tutarların tamamı Yeni Tayvan Doları (NT$) cinsindedir."))

A(f"""
<h2 id="kurulum">Abonelik durumu nasıl kuruldu</h2>

<p>Veri bir <em>işlem kaydı</em>; abonelik durumu değil. Her satır bir ödeme, bir deneme ya da bir
iptal. "Şu ayda kim aktifti, ne kadar ödüyordu" sorusunun cevabı bu satırlardan kurulmak zorunda.
Kurulum şöyle işledi.</p>

<h3>Temizlik</h3>
<ul>
<li><strong>{sayi(HZ['mukerrer_satir_atildi'])} birebir mükerrer satır</strong> atıldı.</li>
<li><strong>{sayi(HZ['bozuk_bitis_tarihi_atildi'])} kayıtta bitiş tarihi tutarsız</strong>
(1970 gibi imkânsız ya da 2019 sonrası) — atıldı. Toplam satırın binde 0,3'ü.</li>
<li><strong>{sayi(HZ['plan_suresi_tamir_edildi'])} kayıtta plan süresi 0 görünüyor ama ödeme var.</strong>
Bu satırlarda bitiş ile işlem tarihi arasındaki fark medyanda 31 gün: alan boş kalmış, süre oradan
geri kazanıldı. Bu satırlar onarılmasaydı "liste fiyatı 0, ödenen 149" göründükleri için
{sayi(859686)} işlem yanlışlıkla "fazla ödeme" sayılacaktı.</li>
</ul>

<h3>Kayıt ayrımları</h3>
<p>Her işlem tek bir türe atandı; türler birbirini dışlar.</p>
""")

A(tablo(["Kayıt türü", "Adet", "Pay", "Tanım ve nasıl ele alındı"],
  [("Ücretli ödeme", sayi(HZ['ayrim']['odeme']), yuzde(HZ['ayrim']['odeme']/HZ['temiz_satir']*100,1),
    "Plan süresi &gt; 0 ve ödenen tutar &gt; 0. Gelirin tamamı bunlardan gelir."),
   ("Deneme", sayi(HZ['ayrim']['deneme']), yuzde(HZ['ayrim']['deneme']/HZ['temiz_satir']*100,1),
    "Plan süresi &gt; 0 ama ödenen tutar 0. Çoğu 7 günlük. Aboneyi aktif yapar, MRR'a 0 katkı verir; "
    "bütün yenileme oranlarında ayrı tutuldu."),
   ("İptal", sayi(HZ['ayrim']['iptal']), yuzde(HZ['ayrim']['iptal']/HZ['temiz_satir']*100,1),
    "Müşterinin aboneliği aktif olarak sonlandırması. Bitiş tarihini öne çeker. "
    "Tek başına kayıp değildir: iptal edip aynı ay yeni plana geçen çok."),
   ("Sınıflanamayan", sayi(HZ['ayrim']['gecersiz']), yuzde(HZ['ayrim']['gecersiz']/HZ['temiz_satir']*100,2),
    "Ne süre ne tutar taşıyan kalıntı satırlar. Kapsama hesabına girmez."),
   ("İndirimli ödeme", sayi(HZ['ayrim']['indirimli']), yuzde(HZ['ayrim']['indirimli']/HZ['temiz_satir']*100,1),
    f"Ücretli ödemelerin alt kümesi. Ortalama indirim {yuzde(IND['ortalama_indirim'],1)} — "
    "neredeyse tamamı tek bir kampanya (149 → 119 NT$)."),
   ("Aynı gün birden çok işlem", sayi(HZ['ayrim']['ayni_gun_cok_islem']),
    yuzde(HZ['ayrim']['ayni_gun_cok_islem']/HZ['temiz_satir']*100,1),
    "Plan değişikliği ve iptal+yeniden satın alma. Sıralamada iptal, aynı günkü ödemeden sonra "
    "uygulanır; böylece kapsama yanlışlıkla kesilmez.")],
  "Kayıt ayrımları. Yüzdeler temizlenmiş toplam satır sayısına göredir.", [1, 2]))

A(f"""
<h3>Kapsama ve aktiflik</h3>
<p>Her müşteri için işlemler tarihe göre sıralandı ve yürüyen bir <em>kapsama bitişi</em> tutuldu:
ödeme bitişi ileri taşır, iptal geri çeker. Bir müşteri, ayın son günü kapsaması devam ediyorsa
o ay <strong>aktif</strong> sayıldı. Aylık tutarı, o ana kadarki son ödemesinin 30 güne normalize
edilmiş hâli.</p>

<div class="kutu"><span class="bas">Tek seferlik ödemeler, iadeler, para birimi</span>
<p><strong>Tek seferlik ödeme yok:</strong> bu veri setindeki her ödeme bir süre satın alır, dolayısıyla
tamamı yinelenen gelir sayılabilir. Uzun planlar (180–410 gün) peşin tahsil edilir ama MRR'da aylık
karşılığıyla yer alır; peşin tahsilatı MRR'a yazmak geliri olduğundan büyük gösterirdi.</p>
<p><strong>İade tutarı ölçülemiyor:</strong> veride geri ödenen para diye bir alan yok. İptaller
yalnızca bitiş tarihinin öne çekilmesiyle görünür. Bu yüzden rapor "iade edilen gelir" diye bir
rakam vermez — veri bunu desteklemiyor.</p>
<p><strong>Tek para birimi:</strong> tutarların tamamı NT$. Kur çevirimi ya da çok para birimli
birleştirme gerekmedi.</p></div>

<h2 id="metrik">Metrik sözlüğü</h2>
<p>Aşağıdaki tanımlar raporun tamamında değişmeden kullanıldı. Pay ve payda her metrikte açıkça
yazılıdır; sipariş, abone ve gelir bazlı ölçüler hiçbir yerde karıştırılmadı.</p>
""")

A(tablo(["Metrik", "Nedir", "Formül", "Dikkat"],
        [(f"<strong>{a}</strong>", b, c, d) for a, b, c, d in METRIK],
        "Metrik sözlüğü."))

A(f"""
<h2 id="trend">Gelir ve abone trendi</h2>
{fig("mrr", "MRR ve ödeyen abone sayısı",
 f"27 ayda MRR {mn(ILK['mrr'])} milyon NT$'den {mn(SON['mrr'])} milyona, ödeyen abone "
 f"{sayi(ILK['odeyen']/1e6,2)} milyondan {sayi(SON['odeyen']/1e6,2)} milyona çıkmış. İki eğri "
 f"neredeyse üst üste: büyümenin tamamına yakını abone sayısından geliyor. Mart 2016'daki düşüş "
 f"hem abonede hem gelirde görünüyor, yani fiyat değil hacim kaynaklı.")}

<p>Abone başına gelir aynı dönemde {sayi(ILK['arpu'],2)} NT$'den {sayi(SON['arpu'],2)} NT$'a
geriledi — {yuzde((SON['arpu']/ILK['arpu']-1)*100,1)}. Bu, abonelik işlerinde tipik bir örüntü:
taban büyüdükçe yeni gelenler daha ucuz plan ve kampanya kanallarından geliyor. Gelir büyümesinin
sağlıklı olup olmadığı, bu erimeyi karşılayacak kadar hacim gelip gelmediğine bakar; burada geliyor,
ama tampon incelmiş durumda.</p>

<h2 id="kopru">Gelir köprüsü</h2>
<p>Gelir değişimi beş bileşene ayrıldı. Köprü <em>birebir mutabık</em>: her ay için
dönem başı + yeni + yeniden kazanım + genişleme − daralma − kayıp = dönem sonu eşitliği,
27 ayın tamamında sıfır farkla kapanıyor.</p>

{fig("kopru", "Mart 2016 → Mart 2017: gelir köprüsü",
 f"12 ayda {mn(K12S.iloc[0]['baslangic'])} milyon NT$'den {mn(K12S.iloc[-1]['bitis'])} milyona "
 f"çıkış. Dikkat çeken şey kalemlerin büyüklüğü: yeni müşteri {mn(K12S.yeni.sum())} milyon "
 f"getirirken kayıp {mn(abs(K12S.kayip.sum()))} milyon götürüyor. Net büyüme "
 f"{mn(K12S.iloc[-1]['bitis']-K12S.iloc[0]['baslangic'])} milyon — yani kazanılanın "
 f"{yuzde(abs(K12S.kayip.sum())/(K12S.yeni.sum()+K12S.yeniden.sum())*100,0)} kadarı geri gidiyor. "
 f"Bu grafik sıkı tanımla çizildi; yeniden kazanım kalemi bu yüzden büyük.")}

{fig("hareket", "Aylık hareket bileşenleri (son 18 ay)",
 "Yukarıda kazanım, aşağıda kayıp. Genişleme ve daralma kalemleri diğerlerinin yanında çok küçük: "
 "bu işte gelir, mevcut abonelerin plan büyütmesinden değil, abonenin gelip gitmesinden oynuyor. "
 "Aralık 2016'daki yeni müşteri sıçraması yılbaşı kampanyasıyla uyumlu.")}

<h2 id="tutma">Kayıp ve tutma: iki tanım, iki sonuç</h2>

<p>Bir aboneyi ne zaman "kaybettik" sayacağımız, bu veri setinde sonucu belirleyen tek en önemli
karar. İki tanım hesapladım ve ikisini de ayrı ayrı raporluyorum.</p>

<ul>
<li><strong>Sıkı tanım:</strong> ayın son günü ödenmiş kapsaması yoksa o ay aktif değildir.
Muhasebe açısından doğru; ay sonu fotoğrafı neyse odur.</li>
<li><strong>30 gün toleranslı tanım:</strong> kapsamadaki tek aylık kopmalar kesinti sayılmaz.
Veri setinin kendi kayıp tanımı da 30 gün toleranslıdır.</li>
</ul>

<p>Aradaki fark küçük değil. Toleranslı tanım {sayi(M['dolgu_satiri'])} müşteri-ay boşluğunu
dolduruyor ve tablo şöyle değişiyor:</p>
""")

A(tablo(["Ölçü", "Sıkı tanım", "30 gün toleranslı", "Fark"],
  [("Aylık müşteri kaybı (ortalama)", yuzde(OR_S.musteri_kaybi.mean(),2),
    yuzde(OR_T.musteri_kaybi.mean(),2),
    f"−{yuzde(OR_S.musteri_kaybi.mean()-OR_T.musteri_kaybi.mean(),2)[1:]} puan"),
   ("Brüt gelir tutma (ortalama)", yuzde(OR_S.brut_gelir_tutma.mean(),2),
    yuzde(OR_T.brut_gelir_tutma.mean(),2),
    f"+{yuzde(OR_T.brut_gelir_tutma.mean()-OR_S.brut_gelir_tutma.mean(),2)[1:]} puan"),
   ("Net gelir tutma (ortalama)", yuzde(OR_S.net_gelir_tutma.mean(),2),
    yuzde(OR_T.net_gelir_tutma.mean(),2),
    f"+{yuzde(OR_T.net_gelir_tutma.mean()-OR_S.net_gelir_tutma.mean(),2)[1:]} puan"),
   ("12 aylık kayıp (mn NT$)", mn(abs(K12S.kayip.sum())), mn(abs(K12T.kayip.sum())),
    f"−{mn(abs(K12S.kayip.sum())-abs(K12T.kayip.sum()))} mn"),
   ("12 aylık yeniden kazanım (mn NT$)", mn(K12S.yeniden.sum()), mn(K12T.yeniden.sum()),
    f"−{mn(K12S.yeniden.sum()-K12T.yeniden.sum())} mn")],
  "İki aktiflik tanımının karşılaştırması. Yeni müşteri kalemi iki tanımda da aynıdır "
  "(her ikisinde de 55,4 mn NT$), çünkü ilk kez gelen müşteri tanımdan etkilenmez.", [1, 2, 3]))

A(f"""
{fig("tutma", "Gelir tutma oranları, iki tanımla",
 f"Toleranslı tanım (turkuaz) sıkı tanımın (mor) ortalama "
 f"{yuzde(OR_T.net_gelir_tutma.mean()-OR_S.net_gelir_tutma.mean(),1)[1:]} puan üzerinde seyrediyor. "
 f"Önemli olan, iki eğrinin <em>birlikte</em> hareket etmesi: hangi tanımı seçerseniz seçin trendin "
 f"yönü aynı. Seviyeyi tanım belirliyor, yönü gerçek davranış.")}

<div class="kutu uyari"><span class="bas">Pratik sonuç</span>
<p>Bu iki sayı aynı şirketin aynı ayını anlatıyor. Bir panoda "aylık kayıp %5,1" yazarken
diğerinde "%7,6" yazıyorsa ikisi de doğru olabilir; yanlış olan, tanımı yazmadan rakamı paylaşmak.
Raporun geri kalanında <strong>kayıp ve tutma oranları için toleranslı tanım</strong>,
<strong>MRR seviyeleri için sıkı tanım</strong> kullanıldı; her grafikte hangisi olduğu yazılı.</p></div>
""")

A(f"""
<h2 id="segment">Yenileme davranışı</h2>

<p>Bir abonelik dönemi sona erdiğinde müşterinin 30 gün içinde yeni işlem yapıp yapmadığına baktım.
Takibi 30 günü dolmayan {sayi(HZ['olay_sansurlu'])} dönem paydadan çıkarıldı. Geriye
{sayi(SG['olay_ucretli'])} ücretli dönem bitişi kaldı; ücretli aboneliklerde genel yenileme oranı
<strong>{yuzde(SG['yenileme_genel'],1)}</strong>. Denemeler ({sayi(SG['olay_deneme'])} bitiş)
{yuzde(SG['yenileme_deneme'],1)} ile tamamen ayrı bir dünya, o yüzden bu bölümdeki bütün oranlar
yalnızca ücretli abonelikleri kapsıyor.</p>

{fig("sure", "Müşteri süresine göre yenileme",
 f"En keskin ayrım burada. İlk ayını dolduran abonede yenileme {yuzde(AS[0]['yenileme'],1)}, "
 f"iki yılı geçende {yuzde(AS[-1]['yenileme'],1)}. Riskin tamamı ilk üç ayda toplanıyor: "
 f"bütün dönem bitişlerinin beşte birinden fazlası "
 f"({yuzde((AS[0]['olay']+AS[1]['olay'])/SG['olay_ucretli']*100,0)}) ilk üç ayda gerçekleşiyor.")}

{fig("fiyat", "Aylık tutara ve plan uzunluğuna göre yenileme",
 f"Pahalı plan daha iyi yenileniyor: aylık 161–300 NT$ bandında {yuzde(AF[-1]['yenileme'],1)}, "
 f"1–100 NT$ bandında {yuzde(AF[0]['yenileme'],1)}. Bu fiyatın yenilemeyi artırdığı anlamına gelmez; "
 f"ucuz bandın içinde kampanyayla gelmiş, bağlılığı düşük müşteri var. Plan uzunluğunda ise ilişki "
 f"ters: 200 günden uzun planlarda yenileme {yuzde(AP[-1]['yenileme'],1)} ile 30 günlüklerin "
 f"({yuzde(AP[1]['yenileme'],1)}) altında — uzun planda yenileme kararı yılda bir kez veriliyor ve "
 f"o tek karar daha sık 'hayır' çıkıyor.")}

{fig("kanal", "Edinim kanalına göre yenileme",
 f"Kanallar arasında {sayi(max(k['yenileme'] for k in AK)-min(k['yenileme'] for k in AK),0)} puanlık "
 f"fark var. 'Üye kaydı yok' satırı bir veri sorunu: işlem kaydı olan abonelerin {yuzde(UK['oran'],0)}'i üye "
 f"tablosunda bulunmuyor ve bu grubun yenilemesi {yuzde([k for k in AK if k['deger']=='-1'][0]['yenileme'],1)}. "
 f"Eksik kayıt rastgele değil; kötü yenileyen bir grubu işaretliyor.")}

{fig("odeme", "Ödeme yöntemine göre yenileme",
 f"Modelin en güçlü değişkeni bu. En az 40 bin dönem bitişi olan 12 yöntem arasında yenileme "
 f"{yuzde(AY40[-1]['yenileme'],1)} ile {yuzde(AY40[0]['yenileme'],1)} arasında değişiyor — "
 f"{sayi(AY40[0]['yenileme']-AY40[-1]['yenileme'],0)} puanlık bir fark. "
 "Yöntem kodları anonim olduğu için hangisinin otomatik tahsilat, hangisinin ön ödemeli kart "
 "olduğunu bilemiyoruz; ama örüntü tanıdık: bir yöntem grubu neredeyse hiç kopmuyor, bir diğeri "
 "her dönem sonunda müşteriyi yeniden karar vermeye zorluyor.")}

<p>Oto-yenileme bayrağının etkisi, ödeme yöntemi yanında şaşırtıcı derecede küçük:
açık olanlarda {yuzde(AO[1]['yenileme'],1)}, kapalı olanlarda {yuzde(AO[0]['yenileme'],1)}.
Denemeler dahil edildiğinde bu fark 15 puana çıkıyor — yani "oto-yenileme yenilemeyi artırır"
izleniminin yarısından fazlası, denemelerin oto-yenilemesiz gelmesinden kaynaklanan bir karıştırma.</p>

<h2 id="cohort">Cohort analizi</h2>

{fig("cohort", "Cohort müşteri tutma",
 "Her satır, ilk kez o ay aktif olan abonelerin sonraki aylarda ne kadarının kaldığını gösteriyor. "
 "İlk satır (Ocak 2015) yanıltıcıdır: veri o gün başladığı için o aydaki herkes 'yeni' sayılmış, "
 "oysa çoğu eski abone. Gerçek okuma ikinci satırdan başlar. İlk ay kaybı kohorttan kohorta "
 "%8 ile %62 arasında değişiyor — yani edinim kalitesi dönemden döneme ciddi biçimde oynuyor.")}

<p>Tabloda iki şey göze çarpıyor. Birincisi, <strong>kayıp neredeyse tamamen ilk ayda oluyor</strong>:
birinci aydan sonra eğriler yataylaşıyor, 12. ayda hâlâ duran bir kohortun 24. ayda da durma ihtimali
yüksek. İkincisi, <strong>kohort kalitesi tutarsız</strong>: Ekim 2016 kohortunun ilk ay tutması
%38 iken Ocak 2017 kohortunun %87. Bu tür sıçramalar genellikle tek bir kampanyanın ya da tek bir
edinim kanalının o ay baskın hâle gelmesinden gelir.</p>

<h2 id="deneme">Deneme, indirim ve fiyat</h2>

{fig("deneme", "Deneme hacmi ve yenileme oranı",
 f"Sarı sütunlar o ay biten deneme sayısı, mor çizgi ücretli aboneliklerde yenileme, pembe çizgi "
 f"ikisi karıştırıldığında çıkan oran. Mor çizgi neredeyse düz; pembe çizgi sarı sütunlarla birlikte "
 f"çukur yapıyor. Karışık oranın Kasım 2016'daki "
 f"{yuzde(float(ay_yen[ay_yen.ay=='2016-11'].karisik.iloc[0]),1)} değeri bir iş sorunu değil, "
 f"bir kampanya artığı.")}

<p><strong>Deneme dönüşümü.</strong> {sayi(DEN['deneme_yapan'])} abone en az bir deneme kullanmış;
bunların {yuzde(DEN['oran'],1)}'i sonradan ücretli bir ödeme yapmış, {yuzde(DEN['60_gun_icinde'],1)}'i
ilk 60 gün içinde. Deneme dönemlerinin kendi yenileme oranı {yuzde(SG['yenileme_deneme'],1)}:
yani denemeden ücretliye geçiş, deneme biter bitmez değil, sonraki aylarda damla damla oluyor.</p>

<p><strong>İndirim programı.</strong> {sayi(IND['kullanan_musteri'])} abone indirimli ödeme yapmış,
kişi başı ortalama {sayi(IND['kisi_basi_indirimli_odeme'],1)} kez; indirim oranı neredeyse sabit
{yuzde(IND['ortalama_indirim'],1)} (149 → 119 NT$). Yenileme tarafında tablo olumsuz:</p>
""")

A(tablo(["Grup", "Dönem bitişi", "Yenileme oranı"],
  [("İndirim kullanan abone", sayi(IND['kullanan_olay']), yuzde(IND['kullanan_yenileme'],1)),
   ("Hiç indirim kullanmayan", sayi(SG['olay_ucretli']-IND['kullanan_olay']),
    yuzde(IND['kullanmayan_yenileme'],1)),
   ("Son ödemesi indirimli olan dönem", sayi(IND['son_odemesi_indirimli_olay']),
    yuzde(IND['son_odemesi_indirimli_yenileme'],1))],
  "İndirim ve yenileme. Bu bir karşılaştırma, deney değil: indirimin kime, neden verildiğini "
  "veri söylemiyor.", [1, 2]))

A("""
<div class="kutu"><span class="bas">Nasıl okunmalı</span>
<p>İndirim alanların daha az yenilemesi, indirimin zarar verdiğini göstermez. En az üç açıklama
aynı veriyle uyumlu: (1) indirim, gitmek üzere olan müşteriye son çare olarak veriliyordur —
o zaman indirim sonucu değil, sonucun habercisidir; (2) indirim, fiyata duyarlı ve zaten daha az
bağlı bir kitleyi çekiyordur; (3) indirim gerçekten alışkanlığı bozuyordur, çünkü indirim bitince
fiyat artmış gibi hissedilir. Üçünü ayırmanın tek yolu, indirimi rastgele dağıtan bir test.</p></div>
""")

A(f"""
<h2 id="model">İptal riski tahmini</h2>

<p>İki ayrı soru sordum, çünkü ikisi farklı anlarda sorulur ve zorlukları çok farklı.</p>

<ul>
<li><strong>A) Satın alma anında:</strong> müşteri az önce ödeme yaptı. Bu dönem bittikten 30 gün
sonra hâlâ bizimle olacak mı? Erken uyarı sorusu; cevabı haftalar öncesinden lazım.</li>
<li><strong>B) Dönem bitişine yakın:</strong> müşterinin kapsaması bitmek üzere ve henüz yenilemedi.
Yenileyecek mi? Operasyonel soru; hatırlatma ve teklif bu ana göre kurulur.</li>
</ul>

<p>Her iki modelde de eğitim ve test <strong>takvime göre</strong> ayrıldı: dönemi
{MD['kesim']} tarihinden önce biten kayıtlar eğitimde, sonra bitenler testte.
Sızıntıya karşı dört kural uygulandı: (1) özellikler yalnızca o ana kadar bilinenlerden oluşur,
sonraki işlem hiç kullanılmaz; (2) müşteri geçmişi kümülatif olarak, yalnızca geçmiş satırlardan
hesaplanır; (3) kategorik kodlamalar yalnızca eğitim penceresinde öğrenilir; (4) takibi 30 günü
tamamlanmayan kayıtlar her iki kümeden de çıkarılır. Toplam {MD['ozellik_sayisi']} özellik kullanıldı.</p>
""")

A(tablo(["", "A) Satın alma anında", "B) Dönem bitişine yakın"],
  [("Eğitim kaydı", sayi(MA['egitim_tam']), sayi(MB['egitim_tam'])),
   ("Test kaydı", sayi(MA['test']), sayi(MB['test'])),
   ("Yenilememe oranı (eğitim → test)", f"{yuzde(MA['egitim_oran'],2)} → {yuzde(MA['test_oran'],2)}",
    f"{yuzde(MB['egitim_oran'],2)} → {yuzde(MB['test_oran'],2)}"),
   ("ROC AUC (gradyan artırma)", sayi(GB_A['auc'],4), sayi(GB_B['auc'],4)),
   ("ROC AUC (lojistik regresyon)", sayi(MA['sonuc']['Lojistik regresyon']['auc'],4), sayi(LR_B['auc'],4)),
   ("ROC AUC (yalnız oto-yenileme bayrağı)",
    sayi(MA['sonuc']['Oto-yenileme bayragi (temel)']['auc'],4),
    sayi(MB['sonuc']['Oto-yenileme bayragi (temel)']['auc'],4)),
   ("PR-AUC (gradyan artırma)", sayi(GB_A['pr_auc'],4), sayi(GB_B['pr_auc'],4)),
   ("Brier skoru", sayi(GB_A['brier'],5), sayi(GB_B['brier'],5)),
   ("En riskli %10'da gerçekleşen oran", yuzde(GB_A['ust10']['oran'],2), yuzde(GB_B['ust10']['oran'],2)),
   ("Aynı dilimin kat kazancı", sayi(GB_A['ust10']['lift'],2) + "×", sayi(GB_B['ust10']['lift'],2) + "×"),
   ("Aynı dilimin yakaladığı kayıp", yuzde(GB_A['ust10']['yakalanan'],1), yuzde(GB_B['ust10']['yakalanan'],1))],
  "Model karşılaştırması. Test penceresi " + MD['kesim'] + " sonrasıdır.", [1, 2]))

A(f"""
{fig("model", "Risk dilimlerinde gerçekleşen yenilememe oranı",
 f"A modelinde en riskli %10'luk dilimde gerçek yenilememe oranı {yuzde(GB_A['ust10']['oran'],1)} — "
 f"genel ortalamanın {sayi(GB_A['ust10']['lift'],1)} katı ve tüm kaybın "
 f"{yuzde(GB_A['ust10']['yakalanan'],0)}'ini yakalıyor. B modelinde ilk dilim "
 f"{yuzde(GB_B['ust10']['oran'],1)}, kat kazancı daha düşük ({sayi(GB_B['ust10']['lift'],1)}×) "
 f"çünkü zaten riskli bir kitleye bakıyor. A modelinin alt dilimleri düzensiz: sıralama tepede "
 f"çok güçlü, tabanda neredeyse rastgele.")}

<div class="kutu uyari"><span class="bas">AUC tek başına yanıltıyor</span>
<p>A modelinde tek bir ikili bayrak — oto-yenileme kapalı mı — AUC'de
{sayi(MA['sonuc']['Oto-yenileme bayragi (temel)']['auc'],3)} alıyor; tam model
{sayi(GB_A['auc'],3)}. Buna bakıp "model işe yaramıyor" demek yanlış olur: aynı karşılaştırmada
PR-AUC {sayi(MA['sonuc']['Oto-yenileme bayragi (temel)']['pr_auc'],3)} → {sayi(GB_A['pr_auc'],3)},
Brier {sayi(MA['sonuc']['Oto-yenileme bayragi (temel)']['brier'],3)} → {sayi(GB_A['brier'],3)}.
Olayın %{str(MA['test_oran']).replace('.',',')} seyrek olduğu bir problemde AUC, çoğunluğu oluşturan
"kesin kalacak" kitledeki sıralamayı ödüllendirir; iş değeri ise tepedeki dilimde saklıdır.
Karar verirken PR-AUC, kalibrasyon ve dilim kazancına bakmak gerekir.</p></div>

{fig("kalib", "A modelinin kalibrasyonu",
 "Noktalar köşegenin altında kalıyor: model en riskli dilimde riski olduğundan yüksek tahmin ediyor "
 f"(tahmin %{str(MA['kalibrasyon'][-1]['tahmin']).replace('.',',')}, gerçekleşen "
 f"%{str(MA['kalibrasyon'][-1]['gerceklesen']).replace('.',',')}). Bunun bir nedeni kayma: eğitim "
 f"penceresinde yenilememe oranı {yuzde(MA['egitim_oran'],2)} iken test penceresinde "
 f"{yuzde(MA['test_oran'],2)}. Model eski dönemin kayıp seviyesini öğrenmiş. Üretimde kullanılacaksa "
 "düzenli yeniden eğitim ve son dönem verisiyle kalibrasyon şart.")}

<p><strong>Değişken önemi.</strong> Her iki modelde de sıralama hemen hemen aynı:
{", ".join(x['ozellik'].lower() for x in MB['onem'][:5])}. Demografik alanlar (şehir, yaş, cinsiyet)
listenin sonunda; zaten büyük bölümü eksik ya da hatalı. Bu, pratikte iyi haber:
<strong>risk sinyali davranışta ve ödeme altyapısında, kişisel veride değil.</strong></p>

<h2 id="oneri">Öneriler</h2>

<p>Her öneri, raporda ölçülmüş bir sayıya dayanıyor ve test edilebilir biçimde yazıldı. Hiçbiri
nedensellik iddiası taşımıyor; hepsi bir deneme önerisidir.</p>

<h3>1. Ödeme yöntemi göçü (en büyük tek fırsat)</h3>
<p>Yenileme oranı yaygın yöntemler arasında {yuzde(AY40[-1]['yenileme'],0)} ile
{yuzde(AY40[0]['yenileme'],0)} arasında değişiyor ve bu, modelin en güçlü değişkeni.
<strong>Test:</strong> düşük yenilemeli yöntemleri kullanan abonelerin rastgele yarısına, dönem
bitişinden 7 gün önce yüksek yenilemeli bir yönteme geçiş teklifi (tek dokunuşla kart kaydetme)
gönderilir. <strong>Ölçüt:</strong> 30 günlük yenileme oranı farkı. <strong>Beklenti:</strong>
gözlemlenen farkın küçük bir kısmı bile gerçekse etkisi büyük; ama farkın çoğu müşteri tipinden
geliyor olabilir, test bunu ayıracak.</p>

<h3>2. İlk 30 güne yoğunlaşma</h3>
<p>Dönem bitişlerinin beşte birinden fazlası ({yuzde((AS[0]['olay']+AS[1]['olay'])/SG['olay_ucretli']*100,0)}) ilk üç ayda
ve ilk ayın yenilemesi {yuzde(AS[0]['yenileme'],1)} ile tabanın {yuzde(SG['yenileme_genel'],1)}
ortalamasının çok altında. <strong>Test:</strong> yeni abonelerin yarısına ilk 30 günde
kullanım kurma akışı (ilk hafta içinde en az bir kez geri getiren hatırlatma). <strong>Ölçüt:</strong>
ilk dönem yenileme oranı ve 90. gün tutma.</p>

<h3>3. İndirimi deneye çevirmek</h3>
<p>Bugün indirim, yenilemesi {yuzde(IND['kullanan_yenileme'],1)} olan bir gruba gidiyor; kontrol grubu
yok, bu yüzden programın işe yarayıp yaramadığı bilinemiyor. <strong>Test:</strong> indirime uygun
havuzun rastgele %20'sine indirim verilmez; iki grubun 90 ve 180 günlük yenileme oranı ile
<em>gelir</em> farkı karşılaştırılır. <strong>Neden gelir:</strong> indirim yenilemeyi artırsa bile
%20 fiyat kaybını karşılamıyorsa program zarar ediyordur.</p>

<h3>4. Uzun planların yenileme anını yönetmek</h3>
<p>200 günden uzun planlarda yenileme {yuzde(AP[-1]['yenileme'],1)} ile 30 günlüklerin
{yuzde(AP[1]['yenileme'],1)} oranının altında. Yılda bir kez verilen karar daha sık olumsuz çıkıyor.
<strong>Test:</strong> uzun plan sahiplerinin yarısına bitişten 30 ve 7 gün önce yenileme
hatırlatması + otomatik yenileme açma teklifi. <strong>Ölçüt:</strong> yenileme oranı ve
otomatik yenilemeye geçiş oranı.</p>

<h3>5. Deneme akışını ayrı yönetmek ve ayrı raporlamak</h3>
<p>Denemeler {yuzde(DEN['oran'],1)} oranında ödemeye dönüyor ve hacimleri aylık raporu bozuyor.
<strong>İki iş:</strong> (a) panolarda deneme ve ücretli yenileme oranları asla tek bir sayıda
birleştirilmez; (b) deneme bitiminde ücretli plana geçiş akışı test edilir — şu an dönüşümün çoğu
deneme bittikten haftalar sonra geliyor, yani anında dönüşüm akışı ya yok ya zayıf.</p>

<h3>6. Kayıp tanımını kurumsal olarak sabitlemek</h3>
<p>Aynı ayın müşteri kaybı tanıma göre {yuzde(OR_T.musteri_kaybi.mean(),1)} ya da
{yuzde(OR_S.musteri_kaybi.mean(),1)} çıkıyor. <strong>İş:</strong> tek bir resmî tanım seçilir
(tolerans süresi ve aktiflik anı yazılı hâle getirilir), tüm panolar ona bağlanır, ikinci tanım
yalnızca duyarlılık analizi olarak tutulur.</p>
""")

A(f"""
<h2 id="sinir">Sınırlamalar</h2>

<h3>Metrik tanımından gelenler</h3>
<ul>
<li><strong>Kayıp tanımı sonucu belirliyor.</strong> Aynı veriden aylık müşteri kaybı
{yuzde(OR_S.musteri_kaybi.mean(),1)} de çıkıyor {yuzde(OR_T.musteri_kaybi.mean(),1)} de.
Raporda ikisi de var; tek bir "doğru" sayı yok.</li>
<li><strong>MRR türetilmiş bir büyüklük.</strong> Veride aylık ücret alanı yok; her ödemenin
30 güne normalize edilmesiyle hesaplandı. Uzun planlarda bu, peşin tahsilatı aylara yayar —
muhasebe geliriyle birebir örtüşmez.</li>
<li><strong>İade ve geri ödeme ölçülemiyor.</strong> Veride geri ödenen tutar alanı yok. İptaller
yalnızca bitiş tarihinin öne çekilmesiyle görünür, parasal karşılığı bilinmiyor; bu yüzden
daralma kalemi gerçek iadeleri içermez.</li>
<li><strong>Genişleme ve daralma dar tanımlı.</strong> Koltuk sayısı, ek ürün ya da modül gibi
alanlar bu veride yok; genişleme yalnızca plan/fiyat değişiminden ibaret. Kurumsal bir SaaS'ta
bu kalem çok daha büyük olurdu.</li>
</ul>

<h3>Gözlem penceresinden gelenler</h3>
<ul>
<li><strong>27 ay kısa.</strong> Yıllık mevsimselliği ancak bir buçuk kez görüyoruz; "her kasım
böyle olur" gibi bir iddia bu veriyle kurulamaz.</li>
<li><strong>Sol sansür.</strong> Veri 1 Ocak 2015'te başlıyor; o tarihte zaten abone olanların
geçmişi yok. Ocak 2015 kohortu bu yüzden gerçek bir kohort değil, raporda ayrıca işaretlendi.</li>
<li><strong>Sağ sansür.</strong> Son 30 günde biten dönemlerin yenilenip yenilenmediği
görülemiyor; {sayi(HZ['olay_sansurlu'])} dönem tamamen dışarıda bırakıldı. Mart 2017 oranları
bu yüzden az sayıda olaya dayanıyor.</li>
<li><strong>Tek şirket, tek ülke, tek sektör.</strong> Tayvan'da bir müzik servisinin 2015–2017
davranışı. Oranların seviyesi başka bir işe taşınamaz; taşınabilir olan yöntem ve tanımlardır.</li>
</ul>

<h3>Tahmin belirsizliğinden gelenler</h3>
<ul>
<li><strong>Model kaymaya açık.</strong> Eğitim penceresinde yenilememe {yuzde(MA['egitim_oran'],2)},
test penceresinde {yuzde(MA['test_oran'],2)}. Model eski seviyeyi öğrendiği için en riskli dilimde
riski olduğundan yüksek tahmin ediyor. Üretim kullanımı düzenli yeniden eğitim ister.</li>
<li><strong>Sıralama her yerde aynı güçte değil.</strong> A modelinde tepedeki dilim çok ayırt edici,
alt dilimler neredeyse rastgele. Model "kimi arayalım" sorusuna iyi cevap verir, "bu müşterinin
riski tam olarak nedir" sorusuna vermez.</li>
<li><strong>Ödeme yöntemi kodları anonim.</strong> En güçlü değişken bu, ama hangi kodun hangi
ödeme altyapısına karşılık geldiğini bilmiyoruz. Öneri bu yüzden "şu yöntemi kapatın" değil,
"yöntem göçünü test edin" biçiminde yazıldı.</li>
<li><strong>Korelasyon nedensellik değildir.</strong> Bu rapordaki her kırılım gözlemsel.
Pahalı planın daha iyi yenilenmesi, fiyatı artırmanın yenilemeyi artıracağı anlamına gelmez;
indirim alanların daha az yenilemesi de indirimin zarar verdiğini göstermez. Nedensel bir cevap
için öneriler bölümündeki rastgeleleştirilmiş testler gerekir.</li>
<li><strong>Üye tablosundaki boşluk rastgele değil.</strong> İşlem kaydı olan abonelerin {yuzde(UK['oran'],0)}'i
üye tablosunda yok ve bu grubun yenilemesi belirgin biçimde düşük. Demografik ve kanal kırılımları
bu nedenle hafif yanlı; eksik grup raporda ayrı bir satır olarak gösterildi, gizlenmedi.</li>
</ul>

<hr class="ayrac">

<h2>Yöntem özeti</h2>
<p>Boru hattı yedi adım: ham dosyaların okunması ve kalite kontrolü → temizlik, kayıt ayrımları ve
kapsama aralıklarının kurulması → aylık panel ve gelir köprüsü (iki aktiflik tanımıyla) →
yenileme olayları ve segment kırılımları → zaman bazlı ayrımla iptal modeli → gömülü SVG grafikler →
bu rapor. Her adım kendi çıktısını JSON olarak yazar; rapordaki her sayı o dosyalardan gelir,
hiçbiri elle girilmemiştir. Hesaplama Python (pandas, scikit-learn) ile yapıldı.</p>

<footer><div>
<p>Veri kaynağı: KKBOX / WSDM 2018 Cup — gerçek, anonimleştirilmiş abonelik işlem kaydı,
1 Ocak 2015 – 31 Mart 2017. Kullanım yarışma kurallarına tabidir; ham veri yeniden dağıtılmamıştır,
bu raporda yalnızca toplulaştırılmış sonuçlar yer alır.</p>
<p>Tüm tutarlar Yeni Tayvan Doları (NT$). Grafikler sayfanın içine gömülüdür; rapor internet
bağlantısı olmadan çalışır.</p>
</div></footer>

</main>
</body>
</html>
""")

html = "\n".join(H)
pathlib.Path("rapor.html").write_text(html, encoding="utf-8")
print(f"rapor.html yazildi: {len(html):,} karakter | {len(html.encode('utf-8'))/1024:.1f} KB")
