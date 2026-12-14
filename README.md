# Piyasa Radar

**Piyasa Radar** — Multi-Market SMA, RSI & MACD Scanner  
**Piyasa Radar** — Çoklu Piyasa SMA, RSI ve MACD Tarayıcısı

Desktop application that tracks SMA crossovers, RSI and MACD across **Cryptocurrencies**, **Borsa İstanbul (BIST)** and **US Equities**. All market data is fetched through the **PulseMarket** gateway.

Kripto, Borsa İstanbul (BIST) ve ABD hisseleri için SMA kesişim, RSI ve MACD takibi yapan masaüstü uygulaması. Tüm piyasa verileri **PulseMarket** ağ geçidi üzerinden çekilir.

- PulseMarket: [github.com/mehmet-topaktas/PulseMarket](https://github.com/mehmet-topaktas/PulseMarket)

---

## Features / Özellikler

### English

- Multi-market support: Crypto, BIST, US Equities
- Dual timeframe analysis (primary + secondary)
- SMA crossover signals + RSI + MACD
- Mini price chart
- Portfolio summary (Binance balance)
- Persistent settings
- Windows and macOS packaging ready

### Türkçe

- Çoklu piyasa desteği: Kripto, BIST, ABD Hisseleri
- Çift zaman dilimi analizi (birincil + ikincil)
- SMA kesişim sinyalleri + RSI + MACD
- Mini fiyat grafiği
- Portföy özeti (Binance bakiyesi)
- Ayarları kalıcı olarak kaydetme
- Windows ve macOS paketlemeye hazır

---

## Installation / Kurulum

```bash
git clone https://github.com/mehmet-topaktas/piyasa-radar.git
cd piyasa-radar
pip install -r requirements.txt
```

## Running / Çalıştırma

```bash
python main.py
```

## Packaging / Paketleme

### macOS

```bash
chmod +x build_mac.sh
./build_mac.sh
```

### Windows

```bash
build_win.bat
```

## PulseMarket Requirement / PulseMarket Gereksinimi

- The application requires a running PulseMarket instance.
- Uygulama, çalışan bir PulseMarket örneği gerektirir.

* Default / Varsayılan URL: http://localhost:8000

```bash
cd PulseMarket
docker compose up -d --build
```

- For US equities, set TWELVE_DATA_API_KEY in PulseMarket’s .env file.
- ABD hisse senetleri için, PulseMarket’in .env dosyasında TWELVE_DATA_API_KEY değerini ayarlayın.


## Configuration / Yapılandırma

- Settings are saved automatically:
- Ayarlar otomatik olarak kaydedilir:

    * PulseMarket URL
    * Twelve Data API Key (for US stocks)
    * Symbol list
    * SMA periods
    * Timeframes


## Screenshot / Ekran Görüntüsü

<img width="1176" height="712" alt="Ekran Resmi 2026-12-14 22 59 00" src="https://github.com/user-attachments/assets/f415ced1-5927-45c4-84d9-377dd0c68072" />

<img width="1177" height="718" alt="Ekran Resmi 2026-12-14 23 01 07" src="https://github.com/user-attachments/assets/0a3d5ea4-979f-47bd-8491-bbe4bb9f147d" />

<img width="1172" height="710" alt="Ekran Resmi 2026-12-14 23 01 26" src="https://github.com/user-attachments/assets/a46be343-3107-4c48-a77e-804513bfb76b" />


## Important Notes / Önemli Notlar

### English

- **Data Source:** All market data comes from PulseMarket. The desktop app does not call Binance, BIST, or Twelve Data directly.
- **US Equities:** Requires a valid `TWELVE_DATA_API_KEY` set in PulseMarket’s `.env` file.
- **Live Trading:** Optional Binance spot order module with daily limits and confirmation dialog. Use with caution.
- **Rate Limits:** Increase scan interval for BIST and US stocks to avoid `429` errors.
- **Licensing:** Intended for personal and educational use.

### Türkçe

- **Veri Kaynağı:** Tüm piyasa verileri PulseMarket üzerinden gelir. Uygulama doğrudan Binance, BIST veya Twelve Data’ya istek atmaz.
- **ABD Hisseleri:** PulseMarket `.env` dosyasında geçerli bir `TWELVE_DATA_API_KEY` tanımlanmalıdır.
- **Canlı İşlem:** İsteğe bağlı Binance spot emir modülü günlük limit ve onay penceresi içerir. Dikkatli kullanın.
- **Rate Limit:** BIST ve ABD hisselerinde `429` hatalarını önlemek için tarama aralığını artırın.
- **Lisanslama:** Kişisel ve eğitim amaçlı kullanım için geliştirilmiştir.


## Project Structure / Proje Yapısı

```text
.
├── main.py                 # Application entry point
├── config.py               # Constants and file paths
├── models.py               # ScanResult data model
├── utils.py                # Helper functions (RSI, MACD, symbol, etc.)
├── worker.py               # Background scanning thread
├── broker.py               # Binance live orders and balance
├── ui/
│   ├── main_window.py      # Main window and entire interface
│   └── widgets.py          # MiniChart, StatCard, etc.
├── requirements.txt
├── build_mac.sh
├── build_win.bat
└── README.md
```

## License / Lisans

This project is provided as-is for educational and personal use.

Bu proje eğitim ve kişisel kullanım amacıyla olduğu gibi sunulmaktadır.


---

**Made with PyQt5 + PulseMarket**

- Desktop client: PyQt5
- Data gateway: PulseMarket (FastAPI + Redis + PostgreSQL)
- Indicators: SMA, RSI, MACD
- Markets: Crypto (Binance), BIST, US Equities (Twelve Data)

---

## Developer / Geliştirici

**Mehmet Topaktaş**

- GitHub: [@mehmet-topaktas](https://github.com/mehmet-topaktas)
- PulseMarket: [github.com/mehmet-topaktas/PulseMarket](https://github.com/mehmet-topaktas/PulseMarket)
