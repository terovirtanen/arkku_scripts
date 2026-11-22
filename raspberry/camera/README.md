# Shelly Camera Stream Viewer - README

Raspberry Pi -pohjainen ohjelma Shelly Cameran RTSP-virran katsomiseen kotiverkossa zoomaus-tuella ja pistooliammunta-taulun tunnistuksella.

## Ominaisuudet

- 🎥 **RTSP-virran katsominen**: Suora yhteys Shelly Cameraan paikallisessa verkossa
- 🔍 **Zoom-ohjaimet**: Manuaalinen zoom liukusäätimellä tai napeilla
- 🎯 **Target Detection**: Automaattinen ilmapistooli-taulun tunnistus (8100-portti)
- 💥 **Hit Detection**: Luodin reikien tunnistaminen ja korostaminen
- 🌐 **Web-pohjainen**: Avaa selaimessa - ei asennustarpeita asiakkaalle
- ⚙️ **Helposti konfiguroitava**: IP-osoitteet ja portit muutettavissa web-käyttöliittymässä
- 📱 **Responsiiviinen**: Toimii tietokoneet, tabletit ja puhelimet

## Vaatimukset

- Raspberry Pi (Pi 3B+ tai uudempi suositeltu)
- Python 3.7+
- FFmpeg (RTSP-virran muuntamiseen)
- OpenCV (image processing)
- Shelly Camera samassa paikallisessa verkossa

## Asennus

### 1. Automaattinen asennus

```bash
cd raspberry/camera
chmod +x setup.sh
./setup.sh
```

Skripti:
- Asentaa Python-riippuvuudet virtuaaliympäristöön
- Asentaa FFmpeg:in (jos ei ole)
- **Luo .env-tiedoston** (kopioi .env.example:sta)
- **Luo .targeting.env-tiedoston** (kopioi .targeting.env.example:sta)
- Neuvoo muokkaamaan konfiguraatio-tiedostoja

### 2. Konfigurointi

Muokkaa `.env`-tiedostoa:

```bash
nano .env
```

Aseta **Shelly Cameran IP-osoite**:
```
SHELLY_IP=192.168.100.30
WEB_PORT=8000
```

Muokkaa `.targeting.env` (valinnainen):

```bash
nano .targeting.env
```

Oletusasetukset riittävät, mutta voit muuttaa:
- `TARGETING_PORT=8100` (portti)
- `HIT_HIGHLIGHT_DURATION=7` (osumien korostusaika)

### 3. Manuaalinen asennus

Jos automaattinen asennus ei toimi:

```bash
# Päivitä paketit
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv ffmpeg

# Luo virtuaaliympäristö
python3 -m venv venv
source venv/bin/activate

# Asenna Python-paketit
pip install -r requirements.txt

# Luo konfiguraatio
cp .env.example .env
nano .env  # Muokkaa Cameran IP-osoite
```
## Käyttö

### 🎥 Pääpalvelin - Kamera-stream (portti 8000)

```bash
cd raspberry/camera
source venv/bin/activate
python3 -m src.app_main
```

Avaa sitten selaimessa: **http://localhost:8000**

### 🎯 Targeting-palvelin - Ammunta-taulu-tunnistus (portti 8100)

Toisessa terminalissa:

```bash
cd raspberry/camera
source venv/bin/activate
python3 -m src.targeting_app
```

Avaa sitten selaimessa: **http://localhost:8100**

**Targeting-järjestelmän ominaisuudet:**
- Automaattinen ammunta-taulun tunnistus
- Luodin reikien tunnistaminen
- Uusien osumien korostaminen punaisella (7 sekuntia)
- Pisteytysjärjestelmä (1-10)
- Tilastot ja seuranta

Lisätietoja: [TARGETING.md](TARGETING.md)

### Konfiguraatiomuuttujat

Voit asettaa nämä ympäristömuuttujat:

```bash
# Pääpalvelin (portti 8000)
export SHELLY_IP=192.168.100.30        # Shelly Cameran IP-osoite
export SHELLY_RTSP_PATH=/live/ch0/aac  # RTSP-polku (oletus)
export WEB_PORT=8000                   # Web-palvelimen portti
export WEB_HOST=0.0.0.0                # Web-palvelimen osoite
export STREAM_FORMAT=hls               # hls tai mjpeg
export DEBUG=false                     # Debug-tila

# Targeting-palvelin (portti 8100)
export TARGETING_PORT=8100             # Targeting-portti
export HIT_HIGHLIGHT_DURATION=7        # Osumien korostusaika (s)
export SHELLY_RTSP_URL=rtsp://...      # Sama kuin SHELLY_IP:n RTSP-URL
```

Esimerkki:
```bash
SHELLY_IP=192.168.100.30 WEB_PORT=8000 python3 -m src.app_main
TARGETING_PORT=8100 HIT_HIGHLIGHT_DURATION=7 python3 -m src.targeting_app
```

### Tallennettu konfiguraatio

Ohjelma voi tallentaa konfiguraation JSON-tiedostoon:

```bash
# Muokkaa camera_config.json
cat > camera_config.json << EOF
{
  "shelly_ip": "192.168.100.30",
  "shelly_rtsp_path": "/live/ch0/aac",
  "web_port": 8000,
  "web_host": "0.0.0.0",
  "stream_format": "hls",
  "debug": false
}
EOF
```

## Verkkoyhteys

Kotiverkossa käyttäminen:

```bash
# Etsi Raspberry Pin IP-osoite
hostname -I

# Avaa selaimen osoitteesta (korvaa IP-osoitteella):
# http://192.168.1.100:8000
```

## Zoomaus

Zoomausta voi säätää:
- **Liukusäätimellä**: Vedä zoomaus 1.0x - 10.0x:n välillä
- **Napeilla**: Klikkaa 🔍+ tai 🔍− nappeja
- **Näppäimillä** (tulossa): Nuolinäppäinten tuki

## RTSP-virta

Ohjelma muuntaa RTSP-virran seuraavasti:

- **HLS** (oletusarvo): Parempi selaimen yhteensopivuus
- **MJPEG**: Yksinkertaisempi, mataladempi, mutta vähemmän yhteensopivuutta

Vaihdoksi:
```bash
STREAM_FORMAT=mjpeg python3 -m src.app_main
```

## Vianmääritys

### ❌ Kamera offline tai ei saavutettavissa

Ohjelma tarkistaa kameran yhteyden automaattisesti ja näyttää virheviesti:

```
❌ Camera is not reachable
Camera 192.168.100.30 is not responding to ping. Possible causes:
  - Camera is offline or powered down
  - IP address is incorrect
  - Camera is on different network
  - Firewall blocking ping
```

**Ratkaisu:**
1. Varmista kameran IP-osoite reitittimessä tai Shelly-sovelluksessa
2. Tarkista, että kamera on samassa verkossa kuin Raspberry Pi:
   ```bash
   ping 192.168.100.30
   ```
3. Jos ping ei toimi, tarkista verkkoasetukset
4. Testaa RTSP-yhteys:
   ```bash
   ffprobe rtsp://192.168.100.30:554/live/ch0/aac
   ```

### ❌ Virran muuntaminen epäonnistui

Kun virran muuntaminen epäonnistuu, näet virheviestin:

```
Stream conversion failed
FFmpeg error or timeout
```

**Ratkaisut:**
- Tarkista, että FFmpeg on asennettu
- Testaa RTSP-URL suoraan:
  ```bash
  ffmpeg -rtsp_transport tcp -i rtsp://192.168.100.30:554/live/ch0/aac -c:v copy -c:a aac -t 10 test.mp4
  ```

### FFmpeg ei löydy

```bash
# Asenna FFmpeg
sudo apt-get install ffmpeg
```

### Ei yhteyteen Shelly Cameraan (vanha viesti)

### Web-palvelin ei käynnisty

1. Tarkista, että portti 8000 on vapaa
2. Käytä eri porttia:
   ```bash
   export WEB_PORT=8080
   python3 -m src.app_main
   ```

## Automaattinen zoomaus

Automaattisen zoomauksen ominaisuudet tulevat myöhemmin. Valmistelut:
- Liikkeentunnistus (motion detection)
- Kasvojentunnistus (face detection)
- Automaattinen seuranta
- API Cameran PTZ-ohjaimille (jos tuettu)

## Kehittäminen

```bash
# Aktivoi debug-tila
export DEBUG=true
python3 app_main.py

# Testaa
python3 -m pytest

# Koodin formatointi
black *.py
```

## Rakennus

```
camera/
├── app_main.py           # Pääsovellus
├── app.py                # Legacy versio
├── config.py             # Konfiguraation hallinta
├── stream_converter.py   # RTSP-virran muunnos
├── templates/
│   └── index.html        # Web-käyttöliittymä
├── requirements.txt      # Python-riippuvuudet
├── setup.sh              # Asennusskripti
├── camera_config.json    # Konfiguraatiotiedosto (luodaan automaattisesti)
└── hls_stream/          # HLS-virran segmentit (luodaan automaattisesti)
```

## Lisenssi

Katso repositorion pääkansion LICENSE-tiedosto.

## Muistiinpanot

- RTSP-virta vaatii FFmpeg:in muuntamiseen HLS- tai MJPEG-muotoon
- Zoom toimii nykyään CSS-muunnoksella (client-side)
- Tulevassa versiossa zoomaus voidaan toteuttaa Cameran PTZ-API:n kautta, jos tuettu
- Paikallinen verkko on edellytys - ulkoverkko-käyttö vaatii VPN:ää tai tunnelointi

---

**Versio**: 1.0.0  
**Päivitetty**: 2024
