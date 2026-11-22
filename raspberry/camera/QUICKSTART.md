# QUICK START - Raspberry Pi Shelly Camera Viewer

## 5-minuutin asennus

### 1️⃣ Kloonaa repositorio (jos et ole vielä tehnyt)

```bash
cd ~
git clone https://github.com/terovirtanen/arkku_scripts.git
cd arkku_scripts/raspberry/camera
```

### 2️⃣ Aja asennusskripti

```bash
chmod +x setup.sh
./setup.sh
```

Tämä asentaa:
- Python-riippuvuudet
- FFmpeg (virran muuntamiseen)

### 3️⃣ Käynnistä ohjelma

```bash
source venv/bin/activate
python3 -m src.app_main
```

Näet:
```
Starting web server on 0.0.0.0:8000
```

### 4️⃣ Avaa selaimessa

**Samalta koneelta:**
```
http://localhost:8000
```

**Muista koneista verkossa:**
1. Etsi Raspberry Pin IP-osoite:
   ```bash
   hostname -I
   ```
   Tulos esim: `192.168.1.100`

2. Avaa selaimessa:
   ```
   http://192.168.1.100:8000
   ```

### 5️⃣ Yhdistä Shelly Cameraan

1. Web-käyttöliittymässä syötä Cameran IP-osoite (esim. `192.168.100.30`)
2. Klikkaa "Connect to Camera"
3. Kuva alkaa näkyä!

---

## 🎮 Zoomaus

- **Liukusäätimen** vetäminen: Zoomaa 1.0x - 10.0x:n välillä
- **+ ja -nappulat**: Nopea zoom
- Automaattinen zoomaus tulee myöhemmin

---

## ⚙️ Konfiguraatio

### .env-tiedosto (suositeltu)

```bash
# Luo .env-tiedosto
cp .env.example .env

# Muokkaa arvoja
nano .env
```

Esimerkki `.env` sisällöstä:
```
SHELLY_IP=192.168.100.30
SHELLY_RTSP_PATH=/live/ch0/aac
WEB_PORT=8000
WEB_HOST=0.0.0.0
STREAM_FORMAT=hls
DEBUG=false
```

Ohjelma lataa .env-tiedostosta automaattisesti käynnistyksen yhteydessä.

### JSON-konfiguraatiotiedosto (vaihtoehto)

```bash
# Luo camera_config.json
cat > camera_config.json << EOF
{
  "shelly_ip": "192.168.100.30",
  "shelly_rtsp_path": "/live/ch0/aac",
  "web_port": 8000,
  "web_host": "0.0.0.0"
}
EOF
```

---

## 🚀 Automaattinen käynnistys

### Taustalla (tmux/screen)

```bash
tmux new-session -d -s camera 'cd ~/arkku_scripts/raspberry/camera && source venv/bin/activate && python3 -m src.app_main'
```

### Systemd-palvelu (koko Piin uudelleenkäynnistyksen jälkeen)

```bash
chmod +x install_service.sh
sudo ./install_service.sh
sudo systemctl enable shelly-camera
sudo systemctl start shelly-camera
```

Tarkista status:
```bash
sudo systemctl status shelly-camera
```

Lokit:
```bash
journalctl -u shelly-camera -f
```

---

## 🔧 Vianmääritys

### Web-palvelin ei käynnisty

```bash
# Tarkista, että portti on vapaa
lsof -i :8000

# Käytä eri porttia
export WEB_PORT=8080
python3 -m src.app_main
```

### Ei yhteyttä kameraan

```bash
# Testaa yhteys
ping 192.168.100.30

# Testaa RTSP
ffprobe rtsp://192.168.100.30:554/live/ch0/aac
```

### FFmpeg puuttuu

```bash
sudo apt-get install ffmpeg
```

---

## 📝 Tiedostot

```
camera/
├── src/
│   ├── app_main.py              # Pääohjelma
│   ├── app.py                   # Legacy-versio
│   ├── config.py                # Konfiguraation hallinta
│   ├── templates/index.html     # Web-käyttöliittymä
│   └── stream/
│       └── stream_converter.py  # RTSP → HLS/MJPEG
├── camera_config.json.example   # Esimerkki-konfiguraatio
├── camera_config.json           # Konfiguraatio (luodaan)
├── setup.sh                     # Asentaja
├── install_service.sh           # Systemd-asennus
├── shelly-camera.service        # Systemd-tiedosto
├── requirements.txt             # Python-riippuvuudet
├── README.md                    # Yksityiskohtainen dokumentaatio
├── QUICKSTART.md                # Tämä tiedosto
├── INSTALLATION.md              # Asennusopas
└── API.md                       # API-dokumentaatio
```

---

## 📚 Lisää tietoa

- Katso `README.md` yksityiskohtaisista ohjeista
- API-dokumentaatio web-käyttöliittymässä
- Konfigurointivaihtoehdot: `camera_config.json.example`

---

**Kysymyksiä?** Tarkista README.md tai lokit (journalctl -u shelly-camera -f)
