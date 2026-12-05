# Veri indirme (KKBox / WSDM 2018)

Veri, yarışma kurallarını kabul etmiş bir Kaggle hesabının arkasında; bu yüzden
indirmeyi hesap sahibinin yapması gerekiyor.

1. https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/rules
   sayfasında kuralları kabul et (sayfanın altındaki "I Understand and Accept").
2. https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data
   sayfasından şu üç dosyayı indir:
   - `transactions.csv`      (en büyük dosya, ~1,7 GB)
   - `transactions_v2.csv`   (2017-03-31'e kadar olan ek işlemler)
   - `members_v3.csv`        (kayıt tarihi, edinim kanalı, şehir)
   `user_logs*.csv` ve `train*/sample_submission*` dosyalarına GEREK YOK.
3. Üçünü (varsa .7z/.zip'ten çıkararak) bu klasöre koy:
   `C:\Users\USER\Desktop\Web Sitesi\abonelik-projesi\veri\`

Komut satırı yolu. `kaggle` paketi kurulu ama komut PATH'te değil; bu yüzden
`python -m kaggle` diye çağrılıyor. Önce 1. adımdaki kuralları kabul et, sonra:

    python -m kaggle auth login
    cd "C:\Users\USER\Desktop\Web Sitesi\abonelik-projesi"
    python -m kaggle competitions download -c kkbox-churn-prediction-challenge -f transactions.csv    -p veri --unzip
    python -m kaggle competitions download -c kkbox-churn-prediction-challenge -f transactions_v2.csv -p veri --unzip
    python -m kaggle competitions download -c kkbox-churn-prediction-challenge -f members_v3.csv      -p veri --unzip

`auth login` tarayıcıda Kaggle oturumunu açar ve kimliği yerelde saklar; token
dosyasıyla uğraşmaya gerek kalmaz.

## Lisans

"Subject to Competition Rules". Kurallar veriyi yeniden dağıtmayı yasaklıyor:
`veri/` klasörü yalnızca yerelde kalır, hiçbir ham satır rapora veya siteye girmez.
Raporda yalnızca toplulaştırılmış sonuçlar yer alır.
