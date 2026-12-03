# Targeting System - Air Pistol Score Detection

## 🎯 Yleiskatsaus

Targeting-järjestelmä on erillinen prosessi, joka prosessoi Shelly Camerasta saapuvaa RTSP-streamia tunnistamaan ilmapistooli-ammunta-taulun ja havaitsemaan luodin reiät (osumia).

**Pääominaisuudet:**
- 🔴 Mustan keskiön (target) tunnistaminen
- 🔎 Automaattinen zoomaus tauluun, enintään 3×
- 💥 Uusien osumien tunnistaminen kuvien muutoksista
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
SHELLY_RTSP_URL=rtsp://192.168.100.30/stream/0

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

# MJPEG-virran laatu (0-100, oletusarvo: 85)
STREAM_QUALITY=85
```

## 🎥 Web-käyttöliittymä

Targeting-palvelin tarjoaa web-liittymän portissa 8100:

- **Live Stream**: MJPEG-muodossa oleva video ammunta-taulusta
- **Target Status**: Näyttää, onko taulu tunnistettu
- **Statistics**: Käynnistyksen jälkeen havaittujen osumien määrä
- **Hit Highlighting**: Uudet osumit näkyvät korostetulla värillä
  - Ensimmäinen puolikas: täysväri (kiinteä väri)
  - Toinen puolikas: fade-out (väri haalenemaan pois)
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
zoomausta. Tunnistus ja osumaseuranta käyttävät alkuperäisen kuvan
koordinaatteja; zoomaus vaikuttaa näytettävään kuvaan.
Tunnistin valitsee suurimman riittävän pyöreän tumman alueen. Jos ensimmäinen
morfologinen käsittely ei löydä sopivaa aluetta, tunnistin kokeilee avausta
ennen sulkemista. Tämä auttaa erottamaan taulun myös silloin, kun sen tumma
alue liittyy kuvassa ohuella yhteydellä suurempaan tummaan kohteeseen. Hyvin
pieni taulu voi silti jäädä tunnistamatta.

### 2. Bullet Hole Detection (Luodin reikä -tunnistus)

```
Syöte: Kameran kuvat + tunnistettu musta keskiö
  ↓
1. Tallenna ensimmäinen tunnistettu taulukuva vertailupohjaksi
2. Kohdista uudet kuvat keskiön sijainnin ja koon mukaan
3. Etsi vertailupohjaan nähden muuttuneet kohdat
4. Hyväksy vähintään viidenneksen 4,5 mm osuman pinta-alasta kattava muutos,
   jos se pysyy pyöreän taulualueen sisällä ja näkyy kolmessa kuvassa
5. Päivitä havaitun kohdan vertailupohja ja arvioi pisterengas
  ↓
Tulos: Uudet osumat (muutoskohdan x, y ja arvioitu pisterengas)
```

Ensimmäisessä kuvassa jo näkyvät reiät eivät ole uusia osumia. Myös vanhan
reiän näkyvä laajeneminen voidaan tunnistaa. Jos osuma ei muuta kuvaa
riittävästi, esimerkiksi mustan reiän sisällä, sitä ei voida havaita.
Palvelun uudelleenkäynnistys ottaa uuden vertailupohjan; tee se myös taulun
vaihdon jälkeen.

Arvio perustuu 170 mm taulun, 4,5 mm luodin ja mukana tulevan referenssitaulun
mittasuhteisiin. Kuvanmuutokset eivät aina ole osumia: esimerkiksi taulun
liike, varjot tai valaistus voivat aiheuttaa virheellisiä havaintoja.
Epätarkkuus ja kameran kuvakulma voivat peittää osumia. Digitaalinen zoom ei
paranna alkuperäisen kuvan tarkkuutta. Tunnistusta ei ole kalibroitu
kamerakuvalla.

### 3. Hit Tracking (Osuma-seuranta)

```
Joka kuvassa:
  1. Lisää vahvistetut muutokset uusiin osumiin
  2. Korosta osumat myös, jos ne ovat vanhan osuman kohdalla
  3. Poista vanhentuneet korostukset (highlight-aika mennyt)
  
Fade-out efekti:
  - Ensimmäinen puolikas: alpha = 1.0 (täysi väri)
  - Toinen puolikas: alpha = aika_jäljellä / (duration/2)
  - Lopuksi: alpha = 0.0 (väri kadonnut)
```

### 4. Annotation & Rendering

```
Joka kuvassa:
  1. Piirrä tunnistetut osumat
  2. Korosta uudet osumat punaisella
  3. Säilytä korostus määritetyn ajan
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
  "holes_detected": 5,
  "new_hits": 5,
  "state": "streaming",
  "target_detected": true
}
```

`new_hits` on käynnistyksen jälkeen havaittujen osumien määrä.
Yhteensopivuuden vuoksi `holes_detected` sisältää saman määrän, ei taulun
kaikkien vanhojen reikien määrää.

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

## 🎯 Pisteytysjärjestelmä

Pisteet arvioidaan muuttuneen alueen keskipisteen etäisyydestä taulun keskiöön
referenssitaulun renkaiden mittasuhteilla. Mustan alueen ulkoreuna on
7-renkaan raja, ja ulomman pisterenkaan ulkopuolella arvoksi tulee 0.
Kyseessä ei ole virallinen reunakosketuksen huomioiva pisteytys.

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

### Luodin reiät ei tunnistu

**Mahdolliset syyt:**
- Reiät ovat liian pieniä/suuria (pikselit)
- Kuvan resoluutio liian matala

**Ratkaisut:**
1. Tarkista, että reikä erottuu taustastaan ja kamera on tarkennettu
2. Tarkista kameran resoluutio ja valaistus
3. Siirrä kameraa lähemmäs taulua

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
- [x] Automaattinen zoom ammunta-tauluun
- [ ] Mobile-sovellus tuloksille
- [ ] Vertailu edellisiin poikkeamiin

---

**Versio:** 1.0.0  
**Status:** Aktiivinen kehitys
