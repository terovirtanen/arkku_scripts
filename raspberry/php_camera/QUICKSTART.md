# QUICKSTART - PHP Camera Stream Proxy

## 🚀 5-minuutin Asennus

### 1️⃣ Tarkista, että Python-kamera-sovellus on käynnissä

```bash
# Tarkista palvelun status
sudo systemctl status shelly-camera

# Tai käynnistä käsin
cd ~/arkku_scripts/raspberry/camera
source venv/bin/activate
python3 -m src.app_main &
```

Palvelun tulisi olla kuuntelemassa:
- **Port 8000**: Pääkamera stream (MJPEG)
- **Port 8100**: Targeting system

```bash
# Testaa portit
curl http://127.0.0.1:8000/ > /tmp/test.mjpeg &
sleep 1
file /tmp/test.mjpeg  # Pitäisi näyttää JPEG-data
```

### 2️⃣ Asennus valitsemalla: Perus vai Advanced

#### **Vaihtoehto A: Perus (PHP Proxy) - HELPOIN**

```bash
cd ~/arkku_scripts/raspberry/php_camera

# Kopioi konfiguraatio
cp .env.example .env

# Asenna Composer-riippuvuudet
composer install

# Asenna Apache
sudo chmod +x apache_setup.sh
sudo ./apache_setup.sh
```

**Päätepisteistä:**
```
http://localhost/camera
http://localhost/camera/airtarget
```

#### **Vaihtoehto B: Advanced (Reverse Proxy) - NOPEIN**

```bash
cd ~/arkku_scripts/raspberry/php_camera

# Vain Apache-asennus (ei PHP:tä tarvita)
sudo chmod +x apache_setup_advanced.sh
sudo ./apache_setup_advanced.sh
```

**Päätepisteistä:**
```
http://camera.local/camera
http://camera.local/camera/airtarget
```

### 3️⃣ Testaa

```bash
# Testoskripti
chmod +x test_proxy.sh
./test_proxy.sh
```

Tai manuaalisesti:

```bash
# Pääkamera
curl -v http://localhost/camera | head -c 1000 > /tmp/frame.jpg
file /tmp/frame.jpg  # Pitäisi näyttää JPEG

# Targeting
curl -v http://localhost/camera/airtarget | head -c 1000 > /tmp/target.jpg
```

### 4️⃣ Avaa selaimessa

```
http://localhost/camera
http://localhost/camera/airtarget
```

Tai verkon kautta:
```
http://raspberry.local/camera
http://raspberry.local/camera/airtarget
```

---

## 🔧 Vianmääritys

### "Connection refused" / "Service unavailable"

```bash
# Tarkista, että backend-palvelut ovat käynnissä
ps aux | grep python3 | grep -v grep

# Tai
netstat -tlnp | grep -E "8000|8100"

# Käynnistä kamera-sovellus
cd ~/arkku_scripts/raspberry/camera
python3 -m src.app_main
```

### Apache ei käynnisty

```bash
# Testaa konfiguraatio
sudo apache2ctl configtest

# Tarkista, että portit ovat vapaita
sudo lsof -i :80

# Käynnistä uudelleen
sudo systemctl restart apache2
sudo systemctl status apache2
```

### "403 Forbidden"

```bash
# Tarkista oikeudet
ls -la ~/arkku_scripts/raspberry/php_camera/

# Apache:n käyttäjällä pitäisi olla lukuoikeus
sudo chown -R www-data:www-data ~/arkku_scripts/raspberry/php_camera
sudo chmod -R 755 ~/arkku_scripts/raspberry/php_camera
```

---

## 📋 Mitä juuri asensin?

```
php_camera/
├── index.php                 # Pääkontrolleri (rewrite → camera.php)
├── public/camera.php         # HTTP-proxy implementaatio
├── config/config.php         # Konfiguraation hallinta
├── .env.example              # Esimerkki-konfiguraatio
├── .htaccess                 # Apache RewriteRules
├── apache_setup.sh           # Perus-asennusskripti
├── apache_setup_advanced.sh  # Advanced proxy-asennusskripti
├── test_proxy.sh             # Testoskripti
├── README.md                 # Yksityiskohtainen opas
├── TECHNICAL.md              # Tekninen dokumentaatio
├── LICENSE                   # MIT-lisenssi
└── VERSION                   # Versionumero
```

---

## 🎯 Seuraavat vaiheet

1. **Verkon yli pääsy:** Tarvitset Raspberry Pi:n IP-osoitteen
   ```bash
   hostname -I  # Esim. 192.168.1.100
   # Avaa: http://192.168.1.100/camera
   ```

2. **Automaattinen käynnistys:** Varmista, että kamera-sovellus käynnistyy rebootissa
   ```bash
   sudo systemctl enable shelly-camera
   ```

3. **HTTPS:** Lisää SSL/TLS Let's Encrypt:lla
   ```bash
   sudo apt-get install certbot python3-certbot-apache
   sudo certbot --apache -d camera.raspberry.local
   ```

4. **Autentikaatio:** Suojaa HTTP Basic Auth:lla
   ```bash
   sudo htpasswd -c /etc/apache2/.htpasswd username
   # Lisää .htaccess:iin tai apache_setup_advanced.sh:iin
   ```

---

## 📚 Lisätiedot

- Katso `README.md` - Yksityiskohtaisempi dokumentaatio
- Katso `TECHNICAL.md` - Arkkitehtuuri ja optimointi
- Katso `../camera/README.md` - Pääkamera-sovellus

---

**Kysymyksiä?** Tarkista lokit:
```bash
# PHP-virheet
sudo tail -f /var/log/apache2/camera-stream-error.log

# Python-sovelluksen virheet
journalctl -u shelly-camera -f

# Backend-portit
lsof -i :8000
lsof -i :8100
```
