# Targeting System - Air Pistol Score Detection

## 🎯 Yleiskatsaus

Targeting-järjestelmä on erillinen prosessi, joka prosessoi Shelly Camerasta saapuvaa RTSP-streamia tunnistamaan ilmapistooli-ammunta-taulun ja havaitsemaan luodin reiät (osumia).

**Pääominaisuudet:**
- 🔴 Mustan keskiön (target) tunnistaminen
- 💥 Luodin reikien (hits) tunnistaminen
- 🌈 Uusien osumien korostaminen punaisella 7 sekunnin ajaksi
- 📊 Pisteytysjärjestelmä (1-10 rengasta)
- 🎥 MJPEG-streaming HTTP:n kautta
- 📈 Tilastot ja seuranta

## 🚀 Käynnistys

### Ensin: Varmista pääpalvelin käynnissä

```bash
# Pääpalvelin portissa 8000
python3 -m src.app_main
```

### Sitten: Käynnistä targeting-palvelin

Toisessa terminalissa:

```bash
# Activate venv
source venv/bin/activate

# Käynnistä targeting-palvelin portissa 8100
python3 -m src.targeting_app
```

Avaa selaimen osoitteessa: **http://localhost:8100**

## ⚙️ Konfiguraatio

### Ympäristömuuttujat

Voit asettaa nämä muuttujat `.env` tai `.targeting.env` tiedostoissa:

```bash
# Pääkamera RTSP-URL
SHELLY_RTSP_URL=rtsp://192.168.100.30:554/live/ch0/aac

# Targeting-palvelimen portti (oletusarvo: 8100)
TARGETING_PORT=8100

# Kuinka kauan uusien osumien korostus näkyy (sekuntia, oletusarvo: 7)
# - Ensimmäinen puolet ajasta: täysi väri (alpha=1.0)
# - Toinen puolikas: fade-out (alpha 1.0 -> 0.0)
HIT_HIGHLIGHT_DURATION=7

# Osumien korostuksen väri (oletusarvo: red)
# Nimetyt värit: red, green, blue, yellow, cyan, magenta, white, black
# Tai BGR-tupla: 0,0,255 (punainen), 0,255,0 (vihreä), 255,0,0 (sininen)
HIT_HIGHLIGHT_COLOR=red

# Bullet hole -tunnistuksen alueen minimi (pikselit²)
TARGET_MIN_HOLE_AREA=5

# Bullet hole -tunnistuksen alueen maksimi (pikselit²)
TARGET_MAX_HOLE_AREA=500

# MJPEG-virran laatu (0-100, oletusarvo: 85)
STREAM_QUALITY=85
```

## 🎥 Web-käyttöliittymä

Targeting-palvelin tarjoaa web-liittymän portissa 8100:

- **Live Stream**: MJPEG-muodossa oleva video ammunta-taulusta
- **Target Status**: Näyttää, onko taulu tunnistettu
- **Statistics**: Tunnistettujen reikien ja osumien määrä
- **Hit Highlighting**: Uudet osumit näkyvät korostetulla värillä
  - Ensimmäinen puolikas: täysväri (kiinteä väri)
  - Toinen puolikas: fade-out (väri haalenemaan pois)

## 🔍 Kuinka se toimii

### 1. Target Detection (Taulu-tunnistus)

```
Syöte: RTSP-stream kamerasta
  ↓
1. Muunna harmaaväriseksi (grayscale)
2. Kynnystäminen (thresholding) → mustat pikselit
3. Morfologiset operaatiot (morphology) → puhdistaminen
4. Kontuuri-tunnistus (contour detection)
5. Suurimman kontuurin valinta → ammunta-taulu
6. Ympyrä-sovitus (circle fitting)
  ↓
Tulos: Target center (x, y) ja radius
```

### 2. Bullet Hole Detection (Luodin reikä -tunnistus)

```
Syöte: Yksittäinen kuva + detected target
  ↓
1. Luo maski taulu-alueelle (target mask)
2. Tunnista erittäin tummaa pisteitä (very dark spots)
3. Kontuuri-tunnistus poiminnon sisällä
4. Suodata koko ja ympyrämäisyys
5. Laske etäisyys taulu-keskiöstä
6. Määritä pisteytysjärjestelmä (10 = bullseye)
  ↓
Tulos: Lista bullet hole -objekteja (x, y, radius, score_ring)
```

### 3. Hit Tracking (Osuma-seuranta)

```
Joka kuvassa:
  1. Vertaa nykyisiä reikiä edellisten reikien kanssa
  2. Tunnista uudet reiät (ei olleet aiemmin näkyvillä)
  3. Merkitse uudet osumit highlights-listaan
  4. Poista vanhentuneet korostukset (highlight-aika mennyt)
  
Fade-out efekti:
  - Ensimmäinen puolikas: alpha = 1.0 (täysi väri)
  - Toinen puolikas: alpha = aika_jäljellä / (duration/2)
  - Lopuksi: alpha = 0.0 (väri kadonnut)
```

### 4. Annotation & Rendering

```
Joka kuvassa:
  1. Piirrä taulu-ympyrä (vihreä)
  2. Piirrä kaikki reiät (oranssi)
  3. Piirrä uudet osumit punaisella
  4. Lisää pisteytysnumerot
  5. Piirrä tilastot overlay
  6. Koodaa JPEG:ksi MJPEG-virran varten
```

## 📊 API-Endpointit

### GET `/` 
Pääsivu ja live stream

### GET `/api/stream`
MJPEG-muotoinen video stream

```
Content-Type: multipart/x-mixed-replace; boundary=frame
```

### GET `/api/stats`
Nykyiset tilastot JSON-muodossa

```json
{
  "frames_processed": 1234,
  "targets_detected": 1234,
  "holes_detected": 42,
  "new_hits": 5
}
```

### GET `/api/health`
Palvelimen tila

```json
{
  "running": true,
  "rtsp_url": "rtsp://192.168.100.30:554/live/ch0/aac",
  "port": 8100
}
```

## 🎯 Pisteytysjärjestelmä

Bullet holes pistetään niiden etäisyyden perusteella taulu-keskiöstä:

| Etäisyys | Pisteet | Kuvaus |
|----------|---------|--------|
| 0-20% | 10 | Bullseye (täysosuma) |
| 20-40% | 8 | Ydin |
| 40-60% | 6 | Keskirenkaat |
| 60-80% | 4 | Ulkorenkat |
| 80-100% | 2 | Reuna |

## 🔧 Vianmääritys

### Targeting-palvelin ei käynnisty

```bash
# Tarkista Python-riippuvuudet
pip install -r requirements.txt

# Tarkista, että RTSP-URL on oikea
ping 192.168.100.30
ffprobe rtsp://192.168.100.30:554/live/ch0/aac
```

### Taulu ei tunnistu

**Mahdolliset syyt:**
- Kuva on liian tumma tai kirkas
- Taulu ei näy täydessä
- Kuva on kallellaan
- Valaistus on huono

**Ratkaisut:**
1. Tarkista valaistus
2. Varmista, että taulu on näkyvissä
3. Säädä kamera-asento
4. Tarkista kynnysarvot logeista

### Luodin reiät ei tunnistu

**Mahdolliset syyt:**
- Reiät ovat liian pieniä/suuria (pikselit)
- Kuvan resoluutio liian matala

**Ratkaisut:**
1. Muuta `TARGET_MIN_HOLE_AREA` / `TARGET_MAX_HOLE_AREA`
2. Tarkista kameran resoluutio
3. Lähennä kameraa

### Osumien korostus ei ilmesty

**Mahdolliset syyt:**
- Bullet holes ei tunnistettu
- Korostus-aika liian lyhyt

**Ratkaisut:**
```bash
# Pidentä korostus-aikaa
HIT_HIGHLIGHT_DURATION=15 python3 -m src.targeting_app
```

## 📁 Tiedostorakenne

```
src/targeting/
├── __init__.py              # Module exports
├── target_detector.py       # Target & hole detection logic
└── stream_processor.py      # Stream processing & MJPEG encoding

src/
├── targeting_app.py         # Main Flask app for port 8100
└── app_main.py             # Main camera app (port 8000)

.targeting.env.example      # Targeting configuration template
```

## 🎬 Esimerkki käytöstä

### Paikallisesti (Raspberry Pi:ssä)

```bash
# Terminal 1: Pääpalvelin
source venv/bin/activate
python3 -m src.app_main

# Terminal 2: Targeting-palvelin
source venv/bin/activate
python3 -m src.targeting_app

# Avaa selaimessa:
# - http://localhost:8000  (pääkamera)
# - http://localhost:8100  (targeting + ammunta-taulu)
```

### Verkosta

```bash
# Raspberry Pi:ssä käynnistä palvelimet
# Muualla verkossa avaa:
# - http://192.168.1.100:8000  (pääkamera)
# - http://192.168.1.100:8100  (targeting)
```

## 🚀 Tulevat ominaisuudet

- [ ] WebSocket-pohjainen real-time stats
- [ ] Tallenna osumien historja CSV/JSON
- [ ] Liikkeentunnistus (motion detection)
- [ ] Automaattinen zoom ammunta-tauluun
- [ ] Mobile-sovellus tuloksille
- [ ] Vertailu edellisiin poikkeamiin

---

**Versio:** 1.0.0  
**Status:** Aktiivinen kehitys
