# Raspberry Pi - Projekti-Kokoelma

Erilaisia Raspberry Pi -sovelluksia ja palveluita: kamera-streaming, ilmatavoituksenjäljitys, MQTT, solarenergiainvestoinnit ja muut.

## 📡 Kamera-Striimaus (Camera Streaming)

### Python Flask -sovellus + PHP Proxy

Shelly-kameran RTSP-streamia konvertoidaan MJPEG/HLS:ksi ja jaetaan HTTP-päätepisteistä.

```
Shelly Camera (RTSP)
  └─ Python App (8000/8100)
       └─ PHP Proxy + Apache
            └─ http://raspberry.local/camera
```

**Osat:**

1. **camera/** - Python Flask-sovellus
   - RTSP-streamin lukeminen ja konversio (MJPEG/HLS)
   - Targeting-järjestelmä (ilmatavoitusten tunnistus)
   - Palvelu: `shelly-camera`
   - Portit: 8000 (stream), 8100 (targeting)

2. **php_camera/** - PHP HTTP-proxy
   - Apache RewriteRules + mod_proxy
   - Päätepisteistä `/camera` ja `/camera/airtarget`
   - Kaksi asennusvaihtoehto: PHP Proxy tai Apache Reverse Proxy

**Pika-asennus:**

```bash
# 1. Camera-sovellus
cd camera
./setup.sh
sudo ./install_service.sh
sudo systemctl start shelly-camera

# 2. PHP Proxy
cd ../php_camera
./composer install
sudo ./apache_setup.sh
# tai
sudo ./apache_setup_advanced.sh
```

**Käyttö:**

```
http://localhost/camera            (pääkamera)
http://localhost/camera/airtarget  (targeting)
http://raspberry.local/camera      (verkon kautta)
```

**Dokumentaatio:**

- `camera/README.md` - Pääkamera-sovellus
- `camera/QUICKSTART.md` - Nopea aloitus
- `camera/TECHNICAL.md` - Arkkitehtuuri
- `camera/API.md` - API-dokumentaatio
- `php_camera/QUICKSTART.md` - PHP Proxy pika-asennus
- `php_camera/SETUP_GUIDE.md` - Integraation opas
- `php_camera/TECHNICAL.md` - Tekniset yksityiskohdat

---

## 📊 Muut Projektit

### infoscreen/
E-paper näytöille tarkoitettu tietopaneli (sää, hinnat, lämpötila yms.)
- MicroPython
- Raspberry Pi Pico
- 7.5" E-paper näyttö

### pellettivaaka/
Pelletti-vaaka mittauksiin
- Raspberry Pi Pico W
- HX711 painoanturi

### porssisahko/
Sähkön pörssihinnalla optimoidut latauspalvelut
- MQTT-integraatio
- Automaattinen latausoptimointigo
- Datan tallennus MySQL-tietokantaan

### php_infoscreen/
Web-käyttöliittymä infoscreen-tiedoille
- PHP + Apache
- Tietokanta-integraatio

### php_pelletti_vaaka/
Web-käyttöliittymä pelletti-vaa'an mittauksille
- PHP + Apache

### php_solarpower_forecast/
Aurinkoenergian ennustepalvelu
- PHP + Apache
- Scheduler (cron)

---

## 🛠️ Yleiset Asennusohjeet

### Vaatimukset

- Raspberry Pi 4 tai uudempi (AI tai 5-malli suositeltu)
- Raspbian OS / Debian Bullseye+
- Python 3.9+
- PHP 7.4+
- Apache 2.4+

### Perusasennus

```bash
# Päivitykset
sudo apt-get update && sudo apt-get upgrade -y

# Paketit
sudo apt-get install -y python3 python3-pip python3-venv
sudo apt-get install -y apache2 php php-cli php-json
sudo apt-get install -y ffmpeg curl git

# Composer (PHP package manager)
curl -sS https://getcomposer.org/installer | php -- --install-dir=/usr/local/bin --filename=composer
```

### SSH-yhteys

```bash
# Etäyhteys Raspberry Pi:hin
ssh pi@raspberry.local
# tai
ssh pi@192.168.1.100
```

### Manuaalinen vs. Automaattinen Käynnistys

```bash
# Automaattinen käynnistys (systemd)
sudo systemctl enable shelly-camera
sudo systemctl enable apache2

# Manuaalinen käynnistys (testi)
cd ~/arkku_scripts/raspberry/camera
source venv/bin/activate
python3 -m src.app_main &

sudo systemctl restart apache2
```

---

## 📡 Verkko-Konfiguraatio

### mDNS-nimet (Avahi)

```bash
# Asenna Avahi
sudo apt-get install avahi-daemon

# Nyt saavutettavissa nimillä:
# camera.raspberry.local
# raspberry.local
# (SSH: ssh pi@raspberry.local)
```

### Verkon yli (IP-osoite)

```bash
# Etsi Raspberry Pi:n IP
hostname -I

# Avaa selaimessa
# http://192.168.1.100/camera
# http://192.168.1.100/camera/airtarget
```

### HTTPS/SSL

```bash
# Let's Encrypt + Certbot
sudo apt-get install certbot python3-certbot-apache
sudo certbot --apache -d camera.raspberry.local
```

---

## 🔍 Vianmääritys

### Lokit

```bash
# Camera-sovellus
sudo journalctl -u shelly-camera -f

# Apache
sudo tail -f /var/log/apache2/camera-stream-error.log

# Yleiset lokit
dmesg | tail -20
```

### Portit

```bash
# Tarkista käytössä olevat portit
sudo netstat -tlnp | grep LISTEN
# tai
sudo lsof -i -P -n | grep LISTEN
```

### Ping & Yhteydet

```bash
# Tarkista verkko
ping raspberry.local
ping 192.168.100.30  # Shelly Camera

# Curl-testit
curl -v http://localhost:8000/
curl -v http://localhost:8100/
curl -v http://localhost/camera
```

---

## 📚 Dokumentaation Polut

```
arkku_scripts/raspberry/
├── camera/                      # Pääkamera-sovellus
│   ├── README.md                # Yksityiskohtainen opas
│   ├── QUICKSTART.md            # Nopea aloitus
│   ├── TECHNICAL.md             # Tekniikka
│   ├── API.md                   # API
│   ├── INSTALLATION.md          # Asennus
│   └── src/
│       ├── app_main.py          # Pääohjelma
│       ├── config.py            # Konfiguraatio
│       └── stream/              # Stream-konversio
│
├── php_camera/                  # PHP HTTP-proxy
│   ├── QUICKSTART.md            # Nopea aloitus
│   ├── README.md                # Opas
│   ├── TECHNICAL.md             # Tekniikka
│   ├── SETUP_GUIDE.md           # Integraation opas
│   ├── apache_setup.sh          # Perus-asennus
│   └── apache_setup_advanced.sh # Advanced-asennus
│
├── infoscreen/                  # E-paper näyttö
├── pellettivaaka/               # Pelletti-vaaka
├── porssisahko/                 # Pörssi-sähkö
└── php_* /                      # Eri PHP-sovellukset
```

---

## 🚀 Nopea Alku

### Vaihe 1: SSH

```bash
ssh pi@raspberry.local
cd ~/arkku_scripts/raspberry
```

### Vaihe 2: Camera + Proxy

```bash
# Camera
cd camera && ./setup.sh && sudo ./install_service.sh
sudo systemctl start shelly-camera

# Proxy
cd ../php_camera && ./composer install
sudo ./apache_setup.sh
sudo systemctl restart apache2
```

### Vaihe 3: Testaa

```bash
curl http://localhost/camera | head -c 1000
http://localhost/camera  # selaimessa
```

**Valmis!** 🎉

---

## 📞 Tuki & Kysymyksiä

- Katso kunkin projektin dokumentaatio
- Tarkista lokit: `journalctl -u shelly-camera -f`
- Verifioi portit: `netstat -tlnp`
- SSH yhteys: `ssh pi@raspberry.local`

---

**Versio:** 1.0.0  
**Päivitetty:** 2024-11  
**Projekti:** arkku_scripts
