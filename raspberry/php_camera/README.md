# PHP Camera Stream Proxy

PHP-pohjainen proxy-palvelu Shelly-kameran striimien jakamiseen HTTP-yhteyden kautta.

## Ominaisuudet

- 📷 **Pääkamera stream** (portti 8000) → `/camera`
- 🎯 **Targeting system** (portti 8100) → `/camera/airtarget`
- 🔄 Automaattinen liikennöintipalvelu (proxy)
- 🔧 Yksinkertainen konfiguraatio

## Asennus

### 1. Valmistelu

```bash
cd ~/arkku_scripts/raspberry/php_camera

# Kopioi konfiguraatiotiedosto
cp .env.example .env

# Muokkaa tarvittaessa (yleensä oletusarvot kelpaa)
nano .env
```

### 2. Composer-riippuvuudet

```bash
# Asenna Composer, jos et ole vielä tehnyt
curl -sS https://getcomposer.org/installer | php -- --install-dir=/usr/local/bin --filename=composer

# Asenna riippuvuudet
composer install
```

### 3. Apache-konfiguraatio

```bash
sudo chmod +x apache_setup.sh
sudo ./apache_setup.sh
```

Tämä:
- Ottaa käyttöön tarvittavat Apache-moduulit (mod_rewrite, mod_headers)
- Luo virtuaalihost-konfiguraation
- Käynnistää Apache uudelleen

## Käyttö

### URL-päätepisteistä

**Pääkamera stream:**
```
http://localhost/camera
http://raspberry.local/camera
```

**Targeting system (ilmatavoitus):**
```
http://localhost/camera/airtarget
http://raspberry.local/camera/airtarget
```

### Kyselyparametrit

Parametrit välitetään suoraan backend-palveluille. Esimerkki:

```bash
# Hae camera-tiedot
curl http://localhost/camera

# Hae targeting-data
curl http://localhost/camera/airtarget?format=json
```

### HTML-upotus

```html
<!-- Pääkamera (MJPEG) -->
<img src="http://raspberry.local/camera" alt="Camera Stream">

<!-- Targeting system -->
<img src="http://raspberry.local/camera/airtarget" alt="Targeting Stream">
```

## Konfiguraatio

### .env-tiedosto

```env
# localhost stream ports (Pythonin sovellusten portit)
STREAM_PORT=8000           # Pääkamera-stream
TARGETING_PORT=8100        # Targeting-järjestelmä

# localhost hostname
LOCALHOST=127.0.0.1        # Tai mihin tahansa IP-osoite

# Stream format
STREAM_FORMAT=mjpeg         # mjpeg tai hls

# Debug mode
DEBUG=false                 # true jos haluat virheviestit
```

## Rakennus

```
php_camera/
├── .htaccess              # Apache rewrite-säännöt
├── index.php              # Pääkontrolleri
├── composer.json          # Composer-konfiguraatio
├── .env.example           # Esimerkki-konfiguraatio
├── apache_setup.sh        # Apache-asennusskripti
├── README.md              # Tämä tiedosto
├── config/
│   └── config.php         # Konfiguraatioluokka
└── public/
    └── camera.php         # API-pääte
```

## Vianmääritys

### Apache ei löydä palvelua

```bash
# Tarkista, että backend-palvelut ovat käynnissä
ps aux | grep python3

# Tarkista porttien käyttö
netstat -tlnp | grep -E "8000|8100"

# Apache-lokit
tail -f /var/log/apache2/camera-stream-error.log
```

### Palvelun yhteys epäonnistuu

```bash
# Testaa yhteys suoraan
curl http://127.0.0.1:8000/
curl http://127.0.0.1:8100/

# Tarkista, että Python-sovellus on käynnissä
systemctl status shelly-camera
```

### Apache-konfiguraation testaus

```bash
# Tarkista konfiguraation syntaksi
sudo apache2ctl configtest

# Käynnistä Apache uudelleen
sudo systemctl restart apache2

# Tarkista lokit
sudo journalctl -u apache2 -f
```

## Kehitys

### Paikallinen testaus (ilman Apachea)

```bash
# PHP built-in-palvelin (testaaminen)
php -S localhost:8080

# Avaa selaimessa:
# http://localhost:8080/camera
```

### Debug-mode

Aseta `.env`-tiedostoon:
```env
DEBUG=true
```

Nyt virheviestit näkyvät vastausten JSON-objektissa.

## Liittyvät komponentit

- **Pääkamera-sovellus**: `../camera/` - Python Flask-sovellus portissa 8000
- **Targeting-järjestelmä**: Portti 8100 (osa camera-sovelluksesta)
- **Raspberry Pi**: Palvelimen isäntä

## Lisätiedot

Katso pääkamera-sovelluksesta:
- `../camera/README.md` - Yksityiskohtainen dokumentaatio
- `../camera/API.md` - Palvelun API
