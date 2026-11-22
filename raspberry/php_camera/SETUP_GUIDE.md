# Raspberry Pi Camera Setup - Yhdistämisopas

## 🎯 Kokonaisuus

```
┌─────────────────────────────────────────────────────────┐
│          Shelly Camera IP: 192.168.100.30               │
│          RTSP: rtsp://192.168.100.30:554/live/ch0/aac   │
└──────────────────────────┬────────────────────────────────┘
                           │ RTSP
                           ▼
┌─────────────────────────────────────────────────────────┐
│         Python Camera Application (camera/)             │
│                                                           │
│  ✓ Pääohjelman: src/app_main.py                        │
│  ✓ Pääkamera-stream: http://localhost:8000              │
│  ✓ Targeting-system: http://localhost:8100             │
│  ✓ RTSP → MJPEG/HLS konversio (FFmpeg)                 │
└──────────────────────────┬────────────────────────────────┘
                           │ HTTP
                           ▼
┌─────────────────────────────────────────────────────────┐
│      PHP Camera Stream Proxy (php_camera/)              │
│                                                           │
│  ✓ /camera → HTTP proxy 127.0.0.1:8000                 │
│  ✓ /camera/airtarget → HTTP proxy 127.0.0.1:8100       │
│  ✓ Apache + mod_rewrite + mod_proxy                     │
└──────────────────────────┬────────────────────────────────┘
                           │ HTTP
                           ▼
┌─────────────────────────────────────────────────────────┐
│          Verkon kautta saavutettavissa:                 │
│                                                           │
│  ✓ http://raspberry.local/camera (selain)              │
│  ✓ http://192.168.1.100/camera (mobiili)               │
│  ✓ curl http://localhost/camera/airtarget (skripti)   │
└─────────────────────────────────────────────────────────┘
```

## 📋 Mitä mikin komponentti tekee?

### 1. Camera-sovellus (Python Flask)
- **Sijainti:** `~/arkku_scripts/raspberry/camera/`
- **Tehtävä:** Lukee RTSP-streamia Shelly-kamerasta, konvertoi MJPEG/HLS:ksi
- **Port 8000:** Pääkamera stream (MJPEG)
- **Port 8100:** Targeting-järjestelmä (ilmatavoituksen tunnistus)
- **Status:** Palvelu `shelly-camera` (systemd)

### 2. PHP Camera Stream Proxy (PHP + Apache)
- **Sijainti:** `~/arkku_scripts/raspberry/php_camera/`
- **Tehtävä:** Jakaa Python-sovelluksesta tulevat streamit HTTP-päätepisteistä
- **URL /camera:** Ohjaa port 8000:een
- **URL /camera/airtarget:** Ohjaa port 8100:een
- **Teknologia:** Apache2 + PHP + mod_rewrite + mod_proxy

## 🔧 Asennusjärjestys

### Vaihe 1: Camera-sovellus (ennakkovaatimus)

```bash
cd ~/arkku_scripts/raspberry/camera

# Asennus
chmod +x setup.sh
./setup.sh

# Testaus
source venv/bin/activate
python3 -m src.app_main

# Automaattinen käynnistys (optional)
sudo chmod +x install_service.sh
sudo ./install_service.sh
sudo systemctl enable shelly-camera
sudo systemctl start shelly-camera
```

**Varmista, että:**
- Port 8000 kuuntelee (curl http://127.0.0.1:8000/)
- Port 8100 kuuntelee (curl http://127.0.0.1:8100/)

### Vaihe 2: PHP Proxy (HTTP-jakelua varten)

```bash
cd ~/arkku_scripts/raspberry/php_camera

# Valitse yksi:

# VAIHTOEHTO A: PHP Proxy (helpoin)
cp .env.example .env
composer install
sudo chmod +x apache_setup.sh
sudo ./apache_setup.sh

# VAIHTOEHTO B: Apache Reverse Proxy (nopein)
sudo chmod +x apache_setup_advanced.sh
sudo ./apache_setup_advanced.sh
```

## 🚀 Käynnistysohje

### Automaattinen käynnistys

```bash
# 1. Camera-palvelu (systemd)
sudo systemctl enable shelly-camera
sudo systemctl start shelly-camera

# 2. Apache (systemd)
sudo systemctl enable apache2
sudo systemctl restart apache2

# Verifioi
sudo systemctl status shelly-camera
sudo systemctl status apache2
```

### Manuaalinen käynnistys (testaus)

```bash
# Terminal 1: Camera-sovellus
cd ~/arkku_scripts/raspberry/camera
source venv/bin/activate
python3 -m src.app_main

# Terminal 2: Apache (tavallisesti jo käynnissä)
sudo systemctl restart apache2

# Terminal 3: Testaus
curl http://localhost/camera
```

## 🧪 Testaus

### Yksittäiset komponentit

```bash
# 1. Testaa RTSP-yhteys kameraan
ffprobe rtsp://192.168.100.30:554/live/ch0/aac

# 2. Testaa Python-sovellus (port 8000)
curl -v http://127.0.0.1:8000/ | head -c 500 > /tmp/test.mjpeg
file /tmp/test.mjpeg  # Pitäisi näyttää JPEG

# 3. Testaa targeting-järjestelmä (port 8100)
curl -v http://127.0.0.1:8100/

# 4. Testaa PHP-proxy
curl -v http://localhost/camera | head -c 500
curl -v http://localhost/camera/airtarget
```

### Koko ketju

```bash
# Suorita test-skripti
cd ~/arkku_scripts/raspberry/php_camera
chmod +x test_proxy.sh
./test_proxy.sh
```

## 🔗 Verkon kautta

### Paikallisen verkon kautta

1. Etsi Raspberry Pi:n IP-osoite:
   ```bash
   hostname -I
   # Tulos: 192.168.1.100
   ```

2. Avaa selaimessa:
   ```
   http://192.168.1.100/camera
   http://192.168.1.100/camera/airtarget
   ```

3. Tai käytä mDNS-nimeä:
   ```
   http://raspberry.local/camera
   http://raspberry.local/camera/airtarget
   ```

### HTTPS-turvaus

```bash
# Asenna Certbot
sudo apt-get install certbot python3-certbot-apache

# Hanki sertifikaatti
sudo certbot --apache -d camera.raspberry.local

# Uusinta sertifikaatit automaattisesti
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

## 📊 Tiedot ja lokit

### Camera-sovellus

```bash
# Status
sudo systemctl status shelly-camera

# Lokit
journalctl -u shelly-camera -f
journalctl -u shelly-camera -n 100

# Manuaalinen käynnistys (debug)
cd ~/arkku_scripts/raspberry/camera
DEBUG=true python3 -m src.app_main
```

### Apache

```bash
# Status
sudo systemctl status apache2

# Error-lokit
sudo tail -f /var/log/apache2/camera-stream-error.log

# Access-lokit
sudo tail -f /var/log/apache2/camera-stream-access.log

# Konfiguraation testaus
sudo apache2ctl configtest

# Käynnistä uudelleen
sudo systemctl restart apache2
```

## 🐛 Yleisiä ongelmia

### "Connection refused" portista 8000 tai 8100

**Syy:** Camera-sovellus ei ole käynnissä

```bash
# Ratkaisut
ps aux | grep python3
sudo systemctl start shelly-camera
netstat -tlnp | grep -E "8000|8100"
```

### "/camera" palauttaa 404

**Syy:** Apache ei ole ladannut .htaccess-rewrite-sääntöjä

```bash
# Ratkaisut
sudo a2enmod rewrite
sudo apache2ctl configtest
sudo systemctl restart apache2
```

### "/camera" palauttaa 403 Forbidden

**Syy:** Apache:lla ei ole lukuoikeuksia php_camera-hakemistoon

```bash
# Ratkaisu
sudo chown -R www-data:www-data ~/arkku_scripts/raspberry/php_camera
sudo chmod -R 755 ~/arkku_scripts/raspberry/php_camera
sudo systemctl restart apache2
```

### Kuva on "jähmettynyt" tai lataa hitaasti

**Syy:** Yhteyden timeout tai buffering-ongelma

```bash
# Ratkaisu (apache_setup_advanced.sh:ssa jo sisältyy)
# Lisää .htaccess:iin tai VirtualHost:iin
SetEnv proxy-nokeepalive 1
Header unset Content-Length
Header unset Transfer-Encoding
```

## 📚 Referenssit

### Dokumentaatio

- **Camera-sovellus:** `../camera/README.md`, `../camera/TECHNICAL.md`
- **PHP Proxy:** `README.md`, `TECHNICAL.md`, `QUICKSTART.md`

### Tärkeät tiedostot

```
camera/
├── src/app_main.py          # Pääohjelma
├── camera_config.json.example
├── .env.example
├── requirements.txt
└── install_service.sh       # Systemd-asennus

php_camera/
├── index.php                # Rewrite-kontrolleri
├── public/camera.php        # HTTP-proxy
├── config/config.php        # Konfiguraatio
├── apache_setup.sh          # Perus-asennus
└── apache_setup_advanced.sh # Advanced-asennus
```

### CLI-komennot

```bash
# Camera-palvelu
sudo systemctl {start|stop|restart|status} shelly-camera
sudo systemctl enable shelly-camera
journalctl -u shelly-camera -f

# Apache
sudo systemctl {start|stop|restart|status} apache2
sudo systemctl enable apache2
sudo apache2ctl configtest

# Portit
netstat -tlnp | grep -E "8000|8100|80"
lsof -i :8000
lsof -i :8100
lsof -i :80

# Testaus
curl http://localhost/camera -v
curl http://127.0.0.1:8000 -v
ffprobe rtsp://192.168.100.30:554/live/ch0/aac
```

## ✅ Tarkistuslista

- [ ] Shelly-kamera IP-osoite konfiguroitu (esim. 192.168.100.30)
- [ ] Camera-sovellus asennettu ja käynnissä (port 8000, 8100)
- [ ] PHP Proxy asennettu (valitse Vaihtoehto A tai B)
- [ ] Apache uudelleenkäynnistetty
- [ ] Portit testattu (curl localhost/camera)
- [ ] Kuvaa näkyy selaimessa
- [ ] Targeting-järjestelmä toimii (localhost/camera/airtarget)
- [ ] Verkon yli pääsy testattu (IP-osoite tai mDNS-nimi)

---

**Valmis!** 🎉 Kamera on nyt jaettu verkon kautta HTTP-poikien kautta.
