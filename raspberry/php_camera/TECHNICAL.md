# PHP Camera Stream Proxy - Tekninen Dokumentaatio

## Arkkitehtuuri

```
┌─────────────────────────────────────────────────────────┐
│                   Web Selain / Client                    │
│                                                           │
│  GET http://raspberry.local/camera                      │
│  GET http://raspberry.local/camera/airtarget            │
└──────────────────────────┬────────────────────────────────┘
                           │ HTTP
                           ▼
┌─────────────────────────────────────────────────────────┐
│              Apache2 (Port 80 / 443)                     │
│                                                           │
│  Rewrite: /camera → index.php                           │
│  Proxy: /camera → 127.0.0.1:8000                        │
│  Proxy: /camera/airtarget → 127.0.0.1:8100            │
└──────────────────┬──────────────────────┬────────────────┘
                   │ HTTP                 │ HTTP
         (PHP)     ▼                       ▼
    ┌────────────────────┐         ┌──────────────┐
    │ camera.php (Proxy) │         │ Direct Proxy │
    │                    │         │ (Recommended)│
    └────────┬───────────┘         └──────┬───────┘
             │                            │
             └────────────────┬───────────┘
                              │ HTTP
                              ▼
          ┌───────────────────────────────────┐
          │  Python Flask Apps (Port 8000/8100)
          │                                   │
          │  ✓ Main Stream (8000)             │
          │  ✓ Targeting System (8100)        │
          └───────────────────────────────────┘
                              │ RTSP
                              ▼
                    ┌──────────────────┐
                    │ Shelly Camera    │
                    │ 192.168.100.30   │
                    └──────────────────┘
```

## Reititus ja URL-päätepisteistä

### Pääkamera Stream

**Pyynnön polku:**
```
GET /camera HTTP/1.1
Host: raspberry.local
```

**Reititus:**
1. Apache vastaanottaa pyynnön portissa 80
2. `.htaccess` RewriteRule ohjaa `index.php`:lle
3. `index.php` kutsuu `public/camera.php`:ää
4. `camera.php` yhdistää `http://127.0.0.1:8000/`
5. Python-sovellus palauttaa MJPEG-streamia

**Vastauksen sisältö:**
```
Content-Type: image/jpeg (MJPEG)
Transfer-Encoding: chunked

--boundary
Content-Length: 12345
...JPEG data...
--boundary
...
```

### Targeting System

**Pyynnön polka:**
```
GET /camera/airtarget HTTP/1.1
Host: raspberry.local
```

**Reititus:**
1. Apache vastaanottaa pyynnön portissa 80
2. `.htaccess` ohjaa `index.php`:lle
3. `index.php` kutsuu `public/camera.php`:ää
4. `camera.php` tunnistaa `/airtarget`-päätepisteen
5. Yhdistää `http://127.0.0.1:8100/`
6. Python-sovellus palauttaa MJPEG-streamia kohteiden merkinnöillä

## Proxy-strategiat

### Strategi 1: PHP Proxy (`camera.php`)

**Edut:**
- Yksinkertainen PHP-koodi
- Helppo lisätä logiikkaa/autentikaatiota
- Älykäs parametrien välitys

**Haitat:**
- Hieman hitaampi (PHP-overhead)
- Muistinkäyttö suuremmilla streameilla

**Käyttö:**
```bash
# Default (käyttää PHP-proksya)
http://raspberry.local/camera
```

### Strategi 2: Apache Reverse Proxy (`apache_setup_advanced.sh`)

**Edut:**
- Nopein (suora binääri-streaming)
- Tehokkain muistinkäytössä
- Native MJPEG-tuki

**Haitat:**
- Vähemmän joustavuus
- Apache-spesifinen

**Käyttö:**
```bash
# Asenna advanced-versionsa
sudo ./apache_setup_advanced.sh
```

## Streaming-formaatit

### MJPEG (Motion JPEG)
```
Content-Type: image/jpeg
Transfer-Encoding: chunked

Jakamaton kuvasarja, missä jokainen kuva on erilleen JPEG-kuva.
```

**Edut:**
- Kaikki selaimet tukevat
- Ei transpilointia tarvita
- Yksinkertainen

**Haitat:**
- Suurempi kaistanleveys
- Ei ääntä

### HLS (HTTP Live Streaming)
```
Content-Type: application/vnd.apple.mpegurl

#EXTM3U
#EXT-X-VERSION:3
#EXT-X-TARGETDURATION:10
#EXT-X-MEDIA-SEQUENCE:0
#EXTINF:9.0,
segment0.ts
#EXTINF:9.0,
segment1.ts
...
```

**Edut:**
- Pienin kaistanleveys
- Adaptiivinen bitrate
- Ääni tuettu

**Haitat:**
- Monimutkaisempi
- Viive

## Konfiguraatio

### .env-muuttujat

```env
# Backend-palvelun portit (Python-sovellukset)
STREAM_PORT=8000
TARGETING_PORT=8100

# Yhteysosoite backend-palveluihin
LOCALHOST=127.0.0.1

# Stream-formaatti (informatiivinen)
STREAM_FORMAT=mjpeg

# Debug-tila
DEBUG=false
```

### Apache-konfiguraatio (.htaccess / VirtualHost)

```apache
# URL-rewrite päälle
RewriteEngine On
RewriteRule ^(.*)$ index.php [QSA,L]

# Proxy-asetukset (advanced-versionissa)
ProxyPass /camera http://127.0.0.1:8000/
ProxyPassReverse /camera http://127.0.0.1:8000/
```

## Virheidenhallinta

### Palvelu ei ole saatavilla (503)

```json
{
  "error": "Service unavailable",
  "details": "Failed to connect to backend service at http://127.0.0.1:8000"
}
```

**Syyt:**
- Python-sovellus ei ole käynnissä
- Väärä portti konfiguraatiossa
- Verkko-ongelma

**Ratkaisut:**
```bash
# Tarkista palvelun status
sudo systemctl status shelly-camera

# Tarkista portit
netstat -tlnp | grep -E "8000|8100"

# Käynnistä uudelleen
sudo systemctl restart shelly-camera
```

### Päätepisteä ei löydy (404)

```json
{
  "error": "Not found"
}
```

**Syyt:**
- Väärä URL-polka
- RewriteRule ei ole päällä

**Ratkaisut:**
```bash
# Tarkista RewriteRules
sudo apache2ctl configtest

# Ota mod_rewrite käyttöön
sudo a2enmod rewrite
sudo systemctl restart apache2
```

## Performance-optimointi

### 1. Keep-Alive

```apache
# Pidä yhteys auki pidemmäksi aikaa
SetEnv proxy-nokeepalive 1
```

### 2. Chunked Transfer Encoding

```php
// Lue ja lähetä pieninä palasina (8KB)
while (!feof($handle)) {
    $chunk = fread($handle, 8192);
    echo $chunk;
    ob_flush();
    flush();
}
```

### 3. Timeout-asetukset

```apache
ProxyTimeout 300        # 5 minuuttia MJPEG-streamille
ProxyConnectTimeout 30  # 30 sekuntia yhteydenmuodostukselle
```

### 4. Output Buffering

```php
// Kytkä pois buffering streameille
ob_implicit_flush();
```

## Turvallisuus

### Headers

```php
// Perus-turvallisuusheaderit
X-Content-Type-Options: nosniff
X-Frame-Options: SAMEORIGIN
```

### HTTPS/TLS

Raspberry-ympäristössä käytä Let's Encrypt + Certbot:

```bash
sudo apt-get install certbot python3-certbot-apache
sudo certbot --apache -d camera.raspberry.local
```

### Autentikaatio

Lisää Basic Auth:

```apache
<Location /camera>
    Require all denied
    # Tai käytä password-tiedostoa
    AuthType Basic
    AuthName "Camera Stream"
    AuthUserFile /path/to/.htpasswd
    Require valid-user
</Location>
```

## Testaus ja debug

### Suora backend-testi

```bash
# Testaa port 8000
curl -v http://127.0.0.1:8000/

# Tallenna MJPEG-kehykset
timeout 5 curl http://127.0.0.1:8000/ > stream.mjpeg
```

### PHP-proxy testi

```bash
# PHP:n sisäänrakennetulla palvelimella
cd /path/to/php_camera
php -S localhost:8080

# Avaa selaimessa
# http://localhost:8080/camera
# http://localhost:8080/camera/airtarget
```

### Apache-lokit

```bash
# Real-time error log
sudo tail -f /var/log/apache2/camera-stream-error.log

# Access log
sudo tail -f /var/log/apache2/camera-stream-access.log

# Tarkka HTTP-pyynnöt
curl -v http://localhost/camera 2>&1 | head -20
```

## Liittyvät tiedostot

- `camera.php` - Pääproxy-implementaatio
- `config/config.php` - Konfiguraatiojen hallinta
- `.htaccess` - Apache RewriteRules
- `apache_setup.sh` - Perus-asennus
- `apache_setup_advanced.sh` - Advanced proxy-asennus
- `test_proxy.sh` - Testoskripti
