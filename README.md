# NohuFest QR Oyunlari MVP

Bu proje, QR kod ile acilan mobil uyumlu mini oyunlar icin temel bir MVP iskeleti sunar.

## Ozellikler

- Hizli kayit ve giris
- QR bazli oyun sayfalari
- Ayni oyuncunun ayni oyunu tek kez oynayabilmesi
- Skor kaydi ve leaderboard
- Basit admin endpoint ile tum oyunlari kapatma

## Kurulum

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Ana Sayfalar

- `/` ana sayfa
- `/login` giris sayfasi
- `/play/QR1` ornek oyun
- `/leaderboard` genel siralama

## Not

Bu ilk surumde gercek mini oyun yerine demo skor gonderen bir buton bulunur. Oyun mekanikleri daha sonra `app/static/js/` altina genisletilebilir.
