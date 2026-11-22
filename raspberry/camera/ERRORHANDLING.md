# Virheilmoituslogiikka - Muutokset 2024

## 📝 Yhteenveto

Lisätty kattava virheilmoituslogiikka JavaScript-puolelle ja Python-puolelle, joka tarkistaa kameran saavutettavuuden ennen virran muuntamisen aloittamista.

## 🔄 Muutokset Backend (Python)

### src/app.py
- **Importit**: Lisätty `check_camera_connectivity` ja `check_rtsp_url` health_check-moduulista
- **Uusi endpoint**: `/api/health` - Tarkistaa kameran yhteyden tilan
  - Palauttaa `{"connected": true/false, "status": "...", "ip": "..."}`
  - HTTP 200, ei virheisiin perustuvia error-koodeja
  
- **Parannettu endpoint**: `/api/stream/start` 
  - Tarkistaa kameran yhteyden ennen virran muuntamisen aloittamista
  - Palauttaa `{"status": "camera_offline", "details": "...", ...}` jos kamera offline (HTTP 503)
  - Palauttaa `{"status": "error", "error": "..."}` muista virheistä (HTTP 500)
  - Käyttää uutta `stream.manager` moduulia

### src/stream/manager.py (uusi)
- **StreamManager-luokka**: Hallinnoi globaalia stream converter -instanssia
- Metodi `start_stream(rtsp_url, format='hls')`:
  - Palauttaa `{"status": "started/already_running", "stream_url": "...", "format": "hls/mjpeg"}`
- Metodi `stop_stream()`: Pysäyttää kaikki aktiiviset virrat
- Metodi `is_streaming()`: Tarkistaa, onko virta käynnissä
- Globaali instanssi `stream_manager` käytettäväksi

### src/stream/__init__.py
- Lisätty `stream_manager` -export

## 🎨 Muutokset Frontend (JavaScript + HTML)

### src/templates/index.html

#### JavaScript
- **connectToCamera()** -funktio parannettu:
  1. Tarkistaa kameran yhteyden `/api/health` -endpointin kautta
  2. Näyttää "Checking camera connectivity..." viesti
  3. Jos kamera offline: Näyttää virheviesti HTML-muodossa
  4. Jos kamera online: Jatkaa konfiguraation päivitykseen ja virran muuntamiseen
  5. Jos virran muuntaminen epäonnistuu: Näyttää tarkemman virheviesti

#### CSS
- Lisätty tuki `.info-box div` ja `.error-box div` -elementeille
- Marginaali näiden välille (margin-top: 4px)

#### HTML
- Ei muutoksia, `showMessage()` -funktio jo tukee HTML-sisältöä

## 📊 API-muutokset

### GET `/api/health` (uusi)
```json
// Kamera online
{
  "connected": true,
  "status": "Camera 192.168.100.30 is online and RTSP stream is accessible",
  "ip": "192.168.100.30"
}

// Kamera offline
{
  "connected": false,
  "status": "Camera 192.168.100.30 is not responding to ping. Possible causes: ...",
  "ip": "192.168.100.30"
}
```

### POST `/api/stream/start` (parannettu)
Nyt palauttaa HTTP 503 kun kamera offline:
```json
{
  "status": "camera_offline",
  "details": "Camera 192.168.100.30 is not responding to ping...",
  "rtsp_url": "rtsp://192.168.100.30:554/live/ch0/aac"
}
```

## 📚 Dokumentaation päivitykset

### README.md
- Lisätty "❌ Kamera offline tai ei saavutettavissa" -osio
- Lisätty "❌ Virran muuntaminen epäonnistui" -osio
- Yksityiskohtaiset diagnostiikka-ohjeet

### API.md
- Dokumentoitu uusi `/api/health` -endpoint
- Päivitetty `/api/stream/start` dokumentaatio
- Lisätty esimerkit error-vastauksista

## 🧪 Testaus

### test_connectivity.py (uusi)
Testiskripti, jossa voidaan testata:
- `ping_host()` -funktio
- `check_rtsp_url()` -funktio
- `check_camera_connectivity()` -funktio

Käyttö:
```bash
python3 test_connectivity.py
```

## ✅ Validointi

```bash
# Tarkista Python-syntaksi
python3 -m py_compile src/app.py src/stream/manager.py src/stream/__init__.py

# Testaa connectivity-logiikka
python3 test_connectivity.py
```

## 🚀 Käyttäjäkokemuksen paraneminen

1. **Selkeät virheviestit**: Käyttäjä näkee tarkalleen, miksi kamera ei ole saavutettavissa
2. **Ennakoiva tarkistus**: Yhteyden tarkistus ennen virran muuntamisen aloittamista
3. **HTTP-statuskoodit**: API käyttää oikeita statuskoodeja (503 kamera offline, 500 muut virheet)
4. **Kaunis UI**: Virheviestit näkyvät värillisessä laatikossa (vrt. success/info/error-värit)

## 🔗 Liittyvät tiedostot

- `/src/app.py` - Pääohjelma
- `/src/health_check.py` - Yhteyden tarkistus
- `/src/stream/manager.py` - Stream-hallinta
- `/src/stream/__init__.py` - Stream-moduulin exports
- `/src/templates/index.html` - Web-käyttöliittymä
- `/API.md` - API-dokumentaatio
- `/README.md` - Pääohjeet
- `/test_connectivity.py` - Testiskripti

---

**Status**: ✅ Valmis
**Testatu**: ✅ Kyllä
**Dokumentoitu**: ✅ Kyllä
