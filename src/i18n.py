import streamlit as st
from src.core import FIELDS

def tr(turkish,english):
    return english if st.session_state.get('lang')=='EN' else turkish

def num(x,d=0):
    s = f'{x:,.{d}f}'
    return tr(s.translate(str.maketrans(',.','.,')),s)

def pct(x,d=2):
    s = num(x*100,d)
    return tr('%'+s,s+'%')

def money(x):
    return num(x)+' TRY'

def names():
    turkish = 'Gelir Yüzdelik Dilimi|Ad-Soyad ve E-posta Benzerlik Skoru|Önceki Adreste İkamet Süresi (Ay)|Mevcut Adreste İkamet Süresi (Ay)|Müşterinin Yaş Aralığı|Başvurudan İtibaren Geçen Gün Sayısı|Planlanan Bakiye Transfer Tutarı|Ödeme Yöntemi|Aynı Posta Kodundan Başvuru Sayısı (4 Hafta)|Saatlik Ortalama Başvuru Sayısı (Son 6 Saat)|Saatlik Ortalama Başvuru Sayısı (Son 24 Saat)|Saatlik Ortalama Başvuru Sayısı (Son 4 Hafta)|İlgili Şubedeki Başvuru Sayısı (8 Hafta)|Aynı Doğum Tarihine Ait Farklı E-posta Sayısı (4 Hafta)|İstihdam Durumu|Kredi Risk Puanı|Ücretsiz E-posta Sağlayıcısı Kullanıyor mu?|Konut Durumu|Sabit Telefon Numarası Geçerli mi?|Cep Telefonu Numarası Geçerli mi?|Banka Müşterisi Olma Süresi (Ay)|Aynı Bankada Başka Kartı Var mı?|Önerilen Kredi Limiti|Başvuru Yurt Dışından mı Yapıldı?|Başvuru Kanalı|Oturum Süresi (Dakika)|Cihazın İşletim Sistemi|Oturumu Açık Tut Seçeneği Aktif mi?|Aynı Cihazda Kullanılan Farklı E-posta Sayısı (8 Hafta)'
    english = 'Income decile|Name and email similarity|Previous address (months)|Current address (months)|Age band|Days since request|Intended balance transfer|Payment type|ZIP code count (4 weeks)|Application velocity (6 hours)|Application velocity (24 hours)|Application velocity (4 weeks)|Bank branch count (8 weeks)|Emails per birth date (4 weeks)|Employment status|Credit risk score|Free email provider|Housing status|Valid home phone|Valid mobile phone|Bank relationship (months)|Other cards held|Proposed credit limit|Foreign application|Application channel|Session duration (min)|Operating system|Keep session active|Distinct device emails (8 weeks)'
    return dict(zip(FIELDS,tr(turkish,english).split('|'),strict=True))

def pages():
    return tr('Genel Bakış|Tekil Başvuru Analizi|Toplu Analiz|Model Performansı|Finansal Analiz|Model Açıklanabilirliği|Proje Hakkında',
              'Overview|Individual Application Analysis|Batch Analysis|Model Performance|Financial Analysis|Model Explainability|About the Project').split('|')

