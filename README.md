# Abonelik Gelirleri ve Yenileme Analizi

Tayvanlı müzik akış servisi KKBOX'ın 23,0 milyon gerçek abonelik işlemi üzerinden yinelenen
gelirin nasıl değiştiğini inceleyen bir vaka çalışması. Ana teslimat tek dosyalık
**`rapor.html`** — çevrimdışı açılır, tüm grafikler HTML içine gömülü SVG'dir, harici
bir kaynağa bağlanmaz.

| | |
|---|---|
| Veri dönemi | 1 Ocak 2015 – 31 Mart 2017 (27 ay) |
| Kaynak | [KKBOX Churn Prediction Challenge (WSDM 2018 Cup)](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge) |
| Lisans | Kaggle yarışma kuralları — akademik/eğitim kullanımı serbest, **yeniden dağıtım yasak** |
| Hacim | 22 978 755 ham işlem · 2 426 143 abone |
| Para birimi | Yeni Tayvan doları (NT$), tek para birimi |
| Rapor | `rapor.html` (~156 KB, Türkçe, mobil uyumlu) |

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | Abonelik işinde en çok konuşulan sayı müşteri kaybı. Ama raporlanan kayıp gerçekten kayıp mı, yenilemeyi ne belirliyor? |
| **Yaklaşım** | Müzik akış servisi KKBOX'ın 23,0 milyon abonelik işleminde iki farklı aktiflik tanımıyla yinelenen geliri ve kaybı hesapladım, yenilemeyi ödeme yöntemi ve abonelik yaşına göre ayırdım ve iptali önceden görmeye çalıştım. |
| **Bulgu** | Aylık kayıp tanıma göre %7,6 ya da %5,1; aradaki fark 12 ayda 33 milyon NT$ hayalî “yeniden kazanım” üretiyor. Ücretli yenileme medyanı %81,5; yenileme ödeme yöntemine göre %6 ile %95 arasında değişiyor ve ilk ayda %55'e düşüyor. |
| **Önerilen aksiyon** | Kayıp tanımını panoda sabitlemek; düşük yenilemeli ödeme yöntemi kullananlara dönem bitmeden kart kaydetme teklifini deneyle sınamak; yeni abonelerin ilk 30 gününe odaklanmak; indirim programına kontrol grubu eklemek. |

Ayrıntılı anlatım: [ozgurnurettinozturk.com/projeler/abonelik-gelirleri-ve-yenileme-analizi](https://ozgurnurettinozturk.com/projeler/abonelik-gelirleri-ve-yenileme-analizi)
<!-- /ozet -->

## Veri nasıl alınır

Ham veri bu depoda **yok** ve olamaz: yarışma kuralları yeniden dağıtımı yasaklıyor.
`VERI.md` indirme adımlarını anlatır. Özetle:

1. Kaggle hesabıyla yarışma kurallarını kabul et.
2. `pip install kaggle py7zr` · `python -m kaggle auth login`
3. `python -m kaggle competitions download -c kkbox-churn-prediction-challenge -f transactions.csv.7z -p veri`
   (aynısını `transactions_v2.csv.7z` ve `members_v3.csv.7z` için tekrarla)
4. `python kod/00_ac.py veri`

İndirilen dosyalar yalnızca `veri/` altında kalır; raporda tek bir ham satır yer almaz,
sadece toplulaştırılmış sonuçlar vardır.

## Boru hattı

Sırayla çalıştır. Toplam ~25 dakika, ~16 GB RAM ister (`cikti/` ara dosyaları ~9 GB tutar).

```
python kod/00_ac.py veri        # .7z arşivlerini aç
python kod/01_incele.py         # veri kalitesi, tarih aralığı, anahtar bütünlüğü
python kod/02_hazirla.py        # işlem günlüğü -> abonelik durumu + aylık panel + olaylar
python kod/03_mrr.py            # MRR/ARR, gelir köprüsü, GRR/NRR (iki tanım)
python kod/04_segment.py        # plan, fiyat, süre, kanal, ödeme yöntemi, cohort, deneme
python kod/05_model.py          # iptal riski: iki model, zaman bazlı ayrım
python kod/06_grafik.py         # 12 SVG grafik
python kod/07_rapor.py          # rapor.html
```

## Yöntem notları

**İşlem günlüğünden abonelik durumuna.** Veri setinde "abonelik" diye bir tablo yok;
elde yalnızca ödeme/iptal satırları var. Her müşteri için iptal satırlarıyla bölünmüş
parçalar içinde `membership_expire_date` kümülatif maksimumu alınarak **kapsama bitişi**
türetildi; yürürlükteki aylık tutar ileri doğru taşındı. Aynı gün birden fazla işlem
(610 543 vaka) bu sırayla çözüldü.

**İki aktiflik tanımı.** "Ay sonunda kapsaması var mı?" (sıkı) ile "30 gün ödemesiz
geçtiyse kayıp" (toleranslı) ayrı ayrı uçtan uca hesaplandı. Fark büyük: görünen aylık
müşteri kaybı %7,62 → %5,11. Kaybın üçte ikisi gerçek bir ayrılış değil, 30 günlük plan
ile takvim ayının çakışmamasından doğan bir **anlık görüntü yapaylığı**. Rapor iki tanımı
da gösterir, birini seçip diğerini saklamaz.

**Gelir köprüsü tam kapanır.** başlangıç + yeni + yeniden kazanım + genişleme − daralma
− kayıp = bitiş, artık 0,0. Bileşenler müşteri bazında tanımlıdır, oransal dağıtım yok.

**Ücretli ve deneme ayrı raporlanır.** Deneme dönemleri (961 629 satır, 0 NT$) yenileme
oranlarını aşağı çeker; tüm kırılımlarda ücretli oran, deneme oranı ve karışık oran
ayrı ayrı verilir. Karışık oran aylar içinde %43–84 salınırken ücretli oran 25 tam ayın
22'sinde %73–85 bandında kalıyor (medyan %81,5) — raporun ana bulgularından biri bu.

**Sağdan sansür.** Gözlem penceresinin sonunda hâlâ açık olan 1 391 970 dönem yenileme
oranı paydasından çıkarıldı.

**Tahmin ve sızıntı.** İki model kuruldu: A (satın alma anında karar verilebilir
özellikler) ve B (dönem bitişine yakın). Ayrım takvim bazlı (2016-12-01), rastgele değil.
Dört sızıntı kuralı `kod/05_model.py` başında yazılıdır. Değerlendirme AUC ile
sınırlı tutulmadı: tek bir ikili bayrak (oto-yenileme kapalı mı) AUC'de tam modeli
geçiyor ama PR-AUC, Brier ve dilim kazancında belirgin biçimde kaybediyor. Rapor bunu
gizlemeden anlatır.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `rapor.html` | **Ana teslimat.** 13 bölüm, 12 gömülü SVG grafik, metrik sözlüğü, veri sözlüğü |
| `VERI.md` | Ham veriyi indirme adımları ve lisans notu |
| `kod/00_ac.py` … `07_rapor.py` | Boru hattı |
| `kod/stil.css` | Raporun stili (üretici içine gömülür) |
| `cikti/*.json` | Rapora giren tüm sayılar (`mrr`, `segment`, `model`, `grafik`, `hazirlik`) |
| `cikti/*.pkl` | Ara veri — büyük, yerel, paylaşılmaz (depoya alınmaz) |
| `requirements.txt` | Gereken paketler |
| `veri/` | Ham CSV'ler — **paylaşılmaz** |

## Sınırlamalar

- **Tek şirket, tek pazar, tek para birimi.** Sonuçlar KKBOX'a özgüdür; sektör ölçütü değildir.
- **Plan adı yok.** Veri setinde plan isimleri bulunmuyor; "plan" yerine plan süresi
  (gün) ve fiyat bandı kullanıldı. Bu yüzden yükseltme/düşürme, fiyat değişimi olarak
  ölçülür — ürün paketi değişimi olarak değil.
- **İade alanı yok.** Negatif tutar veya iade kaydı bulunmadığından iadeler modellenemedi;
  iptal satırları iade değil, aboneliğin sonlandırılmasıdır.
- **Edinim kanalı dolaylı.** `registered_via` bir kayıt yöntemi kodudur; pazarlama kanalı
  değildir. Kod karşılıkları açıklanmamıştır, bu yüzden numarayla anılır.
- **Kısa pencere.** 27 ay, yıllık planlarda yalnızca iki yenileme döngüsü demektir;
  200+ günlük planların yenileme oranı bu yüzden en az güvenilir olanıdır.
- **Son ay eksik.** Mart 2017 kısmi veridir; trend grafiklerinde son nokta bu nedenle
  aşağı kırılır ve yorumlanmamıştır.
- **Tahmin belirsizliği.** Modeller geçmiş bir pencerede eğitildi; fiyatlandırma veya
  ürün değişimi sonrası sıralama bozulur. Olasılıklar karar eşiği değil, önceliklendirme
  sırası olarak kullanılmalıdır.
