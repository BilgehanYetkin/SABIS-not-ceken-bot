# 📚 SABİS Not Kontrol Botu

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Selenium](https://img.shields.io/badge/selenium-4.0+-orange.svg)
![Telegram](https://img.shields.io/badge/telegram-bot-blue.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

Sakarya Üniversitesi Bilgi Sistemi (SABİS) üzerindeki ders notlarınızı otomatik olarak takip eden ve değişiklik olduğunda **Telegram** üzerinden bildirim gönderen bir bot.

## ✨ Özellikler

- 🔐 SABİS'e otomatik giriş (Selenium ile)
- 📊 `/Ders` sayfasından tüm ders ve sınav notlarını çeker
- 🔔 Yeni not girildiğinde anında **Telegram bildirimi** gönderir
- 🎨 Konsolda renkli ve estetik tablo çıktısı (`rich` kütüphanesi)
- ⏱️ Belirli aralıklarla otomatik kontrol (varsayılan: 30 dakika)
- 💾 Önceki notları kaydederek karşılaştırma yapar

## 📋 Gereksinimler

- Python 3.8+
- Microsoft Edge tarayıcı (Windows'ta varsayılan olarak yüklü)
- Telegram hesabı ve bot token

## 🚀 Kurulum

### 1. Repoyu klonlayın
```bash
git clone https://github.com/KULLANICI_ADINIZ/sabisbot.git
cd sabisbot
```

### 2. Bağımlılıkları yükleyin
```bash
pip install -r requirements.txt
```

### 3. `.env` dosyasını oluşturun
```bash
cp .env.example .env
```

`.env` dosyasını düzenleyip kendi bilgilerinizi girin:
```env
SABIS_USERNAME=ogrenci_numaraniz
SABIS_PASSWORD=sifreniz
TELEGRAM_BOT_TOKEN=bot_tokeniniz
TELEGRAM_CHAT_ID=chat_id_niz
```

### 4. Telegram Bot Oluşturma

1. Telegram'da **@BotFather**'a mesaj gönderin
2. `/newbot` komutunu yazın
3. Bot adı ve kullanıcı adı belirleyin
4. Size verilen **token**'ı `.env` dosyasına yapıştırın

**Chat ID** bulmak için:
1. Telegram'da **@userinfobot**'a mesaj gönderin
2. Size gösterilen ID'yi `.env` dosyasına yapıştırın

## 🎯 Kullanım

```bash
python sabisbot.py
```

Bot başlatıldığında:
1. `.env`'den kimlik bilgilerinizi okur (yoksa konsoldan sorar)
2. SABİS'e giriş yapar
3. `/Ders` sayfasından not bilgilerini çeker
4. Konsolda güzel formatlanmış tablo gösterir
5. Telegram'a not özeti gönderir
6. Belirli aralıklarla tekrar kontrol eder

## 📱 Telegram Bildirimi Örneği

```
📊 SABİS Not Özeti
🕐 02.05.2026 20:30

📘 FIZ112 FİZİK II
    %30 Ara Sınav: 42
    %5 Kısa Sınav: –
    %50 Final: –

📘 ING150 İNGİLİZCE II
    %35 Ara Sınav: 84
    %7,5 Kısa Sınav: 90
    %50 Final: –

📚 Toplam: 7 ders
```

## ⚙️ Yapılandırma

| Değişken | Açıklama | Varsayılan |
|---|---|---|
| `SABIS_USERNAME` | SABİS öğrenci numarası | – |
| `SABIS_PASSWORD` | SABİS şifresi | – |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token | – |
| `TELEGRAM_CHAT_ID` | Telegram chat ID | – |
| `CHECK_INTERVAL` | Kontrol aralığı (saniye) | `1800` (30 dk) |

## 🛡️ Güvenlik

- Gizli bilgiler `.env` dosyasında saklanır
- `.env` dosyası `.gitignore` ile GitHub'a yüklenmez
- Şifreler hiçbir zaman log'a veya konsola yazdırılmaz

## 🤝 Katkıda Bulunma

Pull request'ler memnuniyetle karşılanır! Büyük değişiklikler için lütfen önce bir issue açarak neyi değiştirmek istediğinizi tartışın.

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Değişikliklerinizi commit edin (`git commit -m 'Add some amazing feature'`)
4. Branch'inizi push edin (`git push origin feature/amazing-feature`)
5. Pull Request açın

## 📧 İletişim

Sorularınız veya önerileriniz için:

- 🐛 **Bug Report:** [Issues](https://github.com/KULLANICI_ADINIZ/sabisbot/issues)
- 💡 **Feature Request:** [Issues](https://github.com/KULLANICI_ADINIZ/sabisbot/issues)

## ⭐ Destek

Projeyi beğendiyseniz yıldız vermeyi unutmayın! ⭐

## 📄 Lisans

MIT License

---

**Not:** Bu proje Sakarya Üniversitesi ile resmi olarak ilişkili değildir. Eğitim amaçlı geliştirilmiş açık kaynak bir projedir.
