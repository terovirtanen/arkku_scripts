# Targeting System - Automatic Target Zoom

## 🎯 Yleiskatsaus

Targeting-järjestelmä on erillinen prosessi, joka tunnistaa ammunta-taulun Shelly Cameran RTSP-streamista ja zoomaa näkymän automaattisesti tauluun. Osumia ei etsitä eikä pisteytetä.

**Pääominaisuudet:**
- 🔴 Mustan keskiön (target) tunnistaminen
- 🔎 Automaattinen zoomaus tauluun, enintään 3×
- 🎥 MJPEG-streaming HTTP:n kautta
- 📷 Kameran yhteyden valvonta ja automaattinen uudelleenyhdistäminen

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
SHELLY_RTSP_URL=rtsp://192.168.100.30/stream/0

# Targeting-palvelimen portti (oletusarvo: 8100)
TARGETING_PORT=8100

# MJPEG-virran laatu (0-100, oletusarvo: 85)
STREAM_QUALITY=85
```

## 🎥 Web-käyttöliittymä

Targeting-palvelin tarjoaa web-liittymän portissa 8100:

- **Live Stream**: MJPEG-muodossa oleva video ammunta-taulusta
- **Target Status**: Näyttää, onko taulu tunnistettu
- **Zoomaus**: Näkymä rajataan automaattisesti taulun ympärille; kuvaan ei piirretä merkintöjä
- Jos kameraa ei ole saatavilla, palvelu pysyy idle-tilassa ja kokeilee
  yhteyttä 30 sekunnin välein. Yhteyden katkettua uudelleenyhteyttä yritetään
  minuutin ajan ennen idle-tilaan palaamista.

## 🔍 Kuinka se toimii

### 1. Target Detection (Taulu-tunnistus)

```
Syöte: RTSP-stream kamerasta
  ↓
1. Muunna harmaaväriseksi (grayscale)
2. Kynnystäminen (thresholding) → mustat pikselit
3. Morfologiset operaatiot → tarvittaessa vaihtoehtoinen avaus ennen sulkemista
4. Kontuuri-tunnistus (contour detection)
5. Riittävän suurista ja pyöreistä kontuureista suurimman valinta
6. Ympyrä-sovitus (circle fitting)
  ↓
Tulos: Target center (x, y) ja radius
```

Kuvan rajaus keskitetään tunnistettuun keskiöön. Zoomaus sovitetaan
mustan keskiön koosta arvioituihin uloimpiin pisterenkaisiin ja rajataan
enintään 3-kertaiseksi. Jos taulua ei tunnisteta, kuva näytetään ilman
zoomausta. Tunnistus ja zoomaus käyttävät alkuperäisen kuvan koordinaatteja.
Zoomaus vaikuttaa vain näytettävään rajaukseen; alkuperäiseen kuvaan ei piirretä
osuma- tai muita merkintöjä.
Tunnistin valitsee suurimman riittävän pyöreän tumman alueen. Jos ensimmäinen
morfologinen käsittely ei löydä sopivaa aluetta, tunnistin kokeilee avausta
ennen sulkemista. Tämä auttaa erottamaan taulun myös silloin, kun sen tumma
alue liittyy kuvassa ohuella yhteydellä suurempaan tummaan kohteeseen. Hyvin
pieni taulu voi silti jäädä tunnistamatta.

### 2. MJPEG-renderöinti

```
Joka kuvassa:
  1. Rajaa kuva tunnistetun taulun ympäriltä ja zoomaa enintään 3×
  2. Jos taulua ei tunnisteta, näytä alkuperäinen kuva ilman zoomia
  3. Koodaa kuva JPEG:ksi MJPEG-virtaa varten ilman kuvaan piirrettyjä merkintöjä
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
  "state": "streaming",
  "target_detected": true
}
```

### GET `/api/health`
Palvelimen tila

```json
{
  "running": true,
  "camera_connected": true,
  "state": "streaming",
  "rtsp_url": "rtsp://192.168.100.30/stream/0",
  "port": 8100
}
```

`running` kertoo kameran seurantasilmukan olevan käynnissä; `camera_connected`
kertoo, että kamerasta käsitellään parhaillaan kuvia.

## 🔧 Vianmääritys

### Targeting-palvelin ei käynnisty

```bash
# Tarkista Python-riippuvuudet
pip install -r requirements.txt

# Tarkista, että RTSP-URL on oikea
ping 192.168.100.30
ffprobe rtsp://192.168.100.30/stream/0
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

### Live-kuva pysähtyy

Jos RTSP-kehyksen luku epäonnistuu, targeting-prosessori vapauttaa yhteyden ja
yrittää avata streamin uudelleen. Uudelleenyritysten välissä on sekunnin tauko,
jotta virhetilanne ei kuluta jatkuvasti prosessorin aikaa.

## 📁 Tiedostorakenne

```
src/targeting/
├── __init__.py              # Module exports
├── target_detector.py       # Target detection logic
└── stream_processor.py      # Automatic zoom & MJPEG encoding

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
# - http://localhost:8100  (automaattinen tauluun zoomaus)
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
- [x] Automaattinen zoom ammunta-tauluun

---

**Versio:** 1.0.0  
**Status:** Aktiivinen kehitys
