# 🎯 Targeting System - Ammunta-taulun tunnistus

## 📋 Yhteenveto

**Targeting System** prosessoi kameran RTSP-streamia, tunnistaa ammunta-taulun ja zoomaa näkymän siihen automaattisesti. Osumien tunnistaminen ja pisteytys eivät kuulu aktiiviseen stream-käsittelyyn.

Järjestelmä toimii **erillisessä prosessissa portissa 8100**, joten pääkamera (portti 8000) toimii normaalisti samanaikaisesti.

## 🎥 Arkkitehtuuri

```
RTSP Stream (Camerasta)
  ↓
  ├─→ Main App (Port 8000)        [Existing]
  │   ├─ Stream conversion (HLS/MJPEG)
  │   └─ Zoomaus
  │
  └─→ Targeting App (Port 8100)   [NEW]
      ├─ TargetDetector
      │  └─ Black center detection
      ├─ Automatic zoom
      │  └─ Center and crop around detected target
      └─ MJPEG Stream
         ├─ Zoomed video without annotations
         └─ Web UI + camera/target status
```

## 📁 Uudet tiedostot

### Python-moduulit

```
src/targeting/
├── __init__.py                      # Module exports
├── target_detector.py               # Target detection
│   ├─ TargetDetector (main class)
│   └─ TargetCenter (dataclass)
└── stream_processor.py              # Stream processing
    ├─ TargetingStreamProcessor
    ├─ encode_frame_for_mjpeg
    └─ mjpeg_generator

src/
└── targeting_app.py                 # Flask app (Port 8100)
    ├─ Main app instance
    ├─ MJPEG stream endpoint
    ├─ Stats endpoint
    └─ Health check endpoint
```

### Konfiguraatio

```
.targeting.env.example              # Targeting config template
  - TARGETING_PORT (default: 8100)
  - SHELLY_RTSP_URL
  - STREAM_QUALITY
```

### Dokumentaatio

```
TARGETING.md                        # Yksityiskohtainen opas
  - Setup-ohjeet
  - API-dokumentaatio
  - Automaattinen zoomaus
  - Vianmääritys
```

### Testit

```
test_auto_zoom.py                   # Automatic zoom and stream lifecycle tests
```

## 🎯 Ominaisuudet

### 1. Target Detection (Taulu-tunnistus)

**Algoritmi:**
1. Muunna harmaaväriseksi (grayscale)
2. Kynnystäminen (threshold) → mustat pikselit
3. Morfologiset operaatiot (clean up)
4. Kontuuri-tunnistus (find outline)
5. Suurimman kontuurin valinta
6. Ympyrä-sovitus (fit circle)

**Tulos:** 
- Taulu-keskiö (x, y)
- Taulu-säde (radius)
- Luottavaisuus (0-1)

### 2. Automatic Zoom (Automaattinen zoomaus)

Kun taulu tunnistetaan, rajaus keskitetään taulun keskiöön ja zoomataan
enintään 3-kertaiseksi. Tavoitteena on pitää uloimmat pisterenkaat näkyvissä.
Jos taulua ei löydy, alkuperäinen kuva näytetään ilman zoomausta.

MJPEG-streamissa ei piirretä osuma-, pisteytys- tai tilastomerkintöjä.

## 🚀 Käynnistys

### Terminal 1: Pääpalvelin
```bash
source venv/bin/activate
python3 -m src.app_main
# Avaa: http://localhost:8000
```

### Terminal 2: Targeting-palvelin
```bash
source venv/bin/activate
python3 -m src.targeting_app
# Avaa: http://localhost:8100
```

## 🔗 API-Endpointit (Portti 8100)

| Endpoint | Metodi | Kuvaus |
|----------|--------|--------|
| `/` | GET | Web UI + live stream |
| `/api/stream` | GET | MJPEG stream |
| `/api/stats` | GET | Tilastot JSON |
| `/api/health` | GET | Palvelimen tila |

## ⚙️ Konfiguraatio

### .env-tiedosto
```bash
# Perusmääritykset
SHELLY_IP=192.168.100.30
SHELLY_RTSP_URL=rtsp://192.168.100.30/stream/0
WEB_PORT=8000
```

### .targeting.env-tiedosto
```bash
# Targeting-asetukset
TARGETING_PORT=8100
STREAM_QUALITY=85
```

## 🧪 Testaus

```bash
# Automaattisen zoomauksen ja streamin testit
python3 -m unittest test_auto_zoom

# Testaa connectivity
python3 test_connectivity.py
```

## 📦 Riippuvuudet

**Lisätty requirements.txt:iin:**
- opencv-python==4.8.1.78
- numpy==1.24.3

**Olemassa olevat:**
- Flask==3.0.0
- Flask-CORS==4.0.0
- python-dotenv==1.0.0

## ✅ Validointi

Kaikki tiedostot validoitu:
- ✅ Python-syntaksi
- ✅ Import-lausekkeet
- ✅ Dataclass definitions
- ✅ Function signatures

## 📝 Muutetut tiedostot

| Tiedosto | Muutos |
|----------|--------|
| `requirements.txt` | Lisätty OpenCV ja NumPy |
| `.env.example` | Lisätty SHELLY_RTSP_URL ja targeting-asetukset |
| `setup.sh` | Lisätty .targeting.env-tiedoston luominen |
| `README.md` | Lisätty targeting-järjestelmän ohjeet |

## 🎓 Teknologiat

- **OpenCV**: Image processing & computer vision
- **NumPy**: Numerical computing
- **Flask**: Web framework
- **Threading**: Async stream processing

## 🔮 Tulevat ominaisuudet

- [ ] WebSocket real-time stats
- [ ] Motion detection
- [x] Auto-zoom to target
- [ ] Mobile app
- [ ] Comparison with previous shots

---

**Status:** ✅ Valmis tuotantoon  
**Testatud:** ✅ Kyllä  
**Dokumentoitu:** ✅ Kyllä
