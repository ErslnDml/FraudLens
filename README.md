# FraudLens

Banka hesabı başvurularını CatBoost, XGBoost ve LightGBM modellerinin sıralama ortalamasıyla değerlendirir. Toplu inceleme kapasitesi %15’tir. Risk skoru bir dolandırıcılık olasılığı değildir.

## Streamlit Community Cloud

GitHub deposunun köküne bu klasörün içeriğini yükleyin. Gizli dosyalar dahil olmalı. Özellikle .streamlit/config.toml dosyasının yolunu doğrulayın. Başlangıç dosyası app.py, dal main, Python sürümü 3.12. Model dosyaları için özel depo tercih edin. Uygulama erişimini ayrıca ayarlayın.

## Yerel çalıştırma

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

## Demo kontrolü

Toplu Başvuru ekranında data/samples/demo_batch_100.csv ile 15, demo_batch_1000_labeled.csv ile 150 kaydın seçildiğini kontrol edin. Etiketli dosya performans ölçümünü ve tahmini tasarrufu da gösterir. Gerçek müşteri verilerini yüklemeyin.

Bu paket yalnızca canlı demo içindir. Eğitim not defterleri, yedekler ve yerel sanal ortam dahil edilmemiştir.
