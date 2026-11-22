# Shelly Camera Stream Viewer - Installation Guide

Yksityiskohtainen asennusopas Raspberry Pille.

## Vaiheet

### 1. Valmistelut

Varmista, että Raspberry Pi on käynnissä ja verkossa.

```bash
# Päivitä paketit
sudo apt-get update
sudo apt-get upgrade -y

# Asenna perustiedot
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    git \
    ffmpeg
```

### 2. Kloonaa repositorio

```bash
cd /home/pi
git clone https://github.com/terovirtanen/arkku_scripts.git
cd arkku_scripts/raspberry/camera
```

### 3. Luo virtuaaliympäristö

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Asenna Python-paketit

```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### 5. Konfiguroi

Muokkaa `camera_config.json`:

```bash
cp camera_config.json.example camera_config.json
nano camera_config.json
```

Päivitä arvot:
```json
{
  "shelly_ip": "192.168.100.30",        # Cameran IP-osoite
  "shelly_rtsp_path": "/live/ch0/aac",  # RTSP-polku
  "web_port": 8000,                     # Web-portti
  "web_host": "0.0.0.0",                # Kuuntele kaikille
  "stream_format": "hls",               # hls tai mjpeg
  "debug": false                        # Debug-tila
}
```

### 6. Testaa

```bash
python3 app_main.py
```

Avaa selaimessa: `http://localhost:8000`

### 7. Automaattinen käynnistys (optional)

#### Vaihtoehto A: Systemd-palvelu

```bash
# Asenna palvelu
sudo chmod +x install_service.sh
sudo ./install_service.sh

# Ota käyttöön
sudo systemctl enable shelly-camera
sudo systemctl start shelly-camera

# Tarkista
sudo systemctl status shelly-camera
```

Lokit:
```bash
sudo journalctl -u shelly-camera -f
```

#### Vaihtoehto B: tmux-sessio

```bash
tmux new-session -d -s camera \
  'cd /home/pi/arkku_scripts/raspberry/camera && \
   source venv/bin/activate && \
   python3 app_main.py'

# Liity istuntoon
tmux attach -t camera

# Poistu (Ctrl-b d)
```

Lisää `.bashrc`:iin käynnistämiseksi:

```bash
# ~/.bashrc
alias camera-start='tmux new-session -d -s camera "cd ~/arkku_scripts/raspberry/camera && source venv/bin/activate && python3 app_main.py"'
alias camera-attach='tmux attach -t camera'
alias camera-stop='tmux kill-session -t camera'
```

#### Vaihtoehto C: Docker

```bash
# Rakenna image
docker build -t shelly-camera .

# Käynnistä
docker run -p 8000:8000 \
  -e SHELLY_IP=192.168.100.30 \
  -e WEB_PORT=8000 \
  shelly-camera

# Tai docker-compose:
docker-compose up -d
```

---

## Verkkoyhteys

### Paikallinen verkko

1. Etsi Raspberry Pin IP:
   ```bash
   hostname -I
   ```

2. Muista koneesta:
   ```
   http://[IP]:8000
   ```
   esim. `http://192.168.1.100:8000`

### Etäkäyttö (VPN)

Jos haluat käyttää etäältä:

1. Aseta reitittimesi port forwarding (8000 → 8000)
2. Käytä verkkotunnelia tai VPN:ää turvallisuuden takia
3. Avaa palomuurissa:
   ```bash
   sudo ufw allow 8000
   ```

---

## Vianmääritys

### FFmpeg ei löydy

```bash
sudo apt-get install ffmpeg
ffmpeg -version
```

### Ei yhteyttä Shelly Cameraan

```bash
# Testaa ping
ping 192.168.100.30

# Testaa RTSP
ffprobe rtsp://192.168.100.30:554/live/ch0/aac -v quiet
```

Ratkaisut:
1. Tarkista Cameran IP-osoite reitittimestä
2. Varmista, että Raspberry ja Camera ovat samassa verkossa
3. Tarkista palomuurisäännöt

### Palvelin ei käynnisty

```bash
# Tarkista portti
sudo lsof -i :8000

# Muuta portiksi
export WEB_PORT=8080
python3 app_main.py
```

### Virta ei aloitu

Tarkista lokit:
```bash
# Jos käytät systemd:
sudo journalctl -u shelly-camera -n 50

# Jos käytät suoraa käynnistystä:
python3 app_main.py  # Näet virheen konsolissa
```

Yleiset ongelmat:
- FFmpeg ei ole asennettu
- RTSP-osoite on väärä
- Kamera on offline

---

## Poistaminen

```bash
# Pysäytä palvelu
sudo systemctl stop shelly-camera

# Poista palvelu
sudo systemctl disable shelly-camera
sudo rm /etc/systemd/system/shelly-camera.service
sudo systemctl daemon-reload

# Poista repositorio
rm -rf ~/arkku_scripts
```

---

## Päivitys

```bash
cd ~/arkku_scripts/raspberry/camera

# Hae muutokset
git pull origin main

# Päivitä Python-paketit
source venv/bin/activate
pip install -r requirements.txt --upgrade

# Käynnistä uudelleen
sudo systemctl restart shelly-camera
```

---

**Versio:** 1.0.0
