# API Documentation

## Endpoints

### GET `/`
Pääsivu - web-käyttöliittymä

**Response:** HTML-sivu

---

### GET `/api/config`
Hae nykyinen konfiguraatio

**Response:**
```json
{
  "shelly_ip": "192.168.100.30",
  "rtsp_url": "rtsp://192.168.100.30:554/live/ch0/aac",
  "web_port": 8000,
  "web_host": "0.0.0.0",
  "stream_format": "hls",
  "stream_url": "/hls_stream/stream.m3u8"
}
```

---

### POST `/api/config`
Päivitä konfiguraatiota

**Request:**
```json
{
  "shelly_ip": "192.168.100.30",
  "shelly_rtsp_path": "/live/ch0/aac"
}
```

**Response:**
```json
{
  "status": "success",
  "config": {
    "shelly_ip": "192.168.100.30",
    "rtsp_url": "rtsp://192.168.100.30:554/live/ch0/aac",
    "rtsp_path": "/live/ch0/aac"
  }
}
```

---

### POST `/api/stream/start`
Käynnistä RTSP-virran muuntaminen (nyt tarkistaa kameran yhteyden ensin)

**Response (Onnistui):**
```json
{
  "status": "started",
  "stream_url": "/hls_stream/stream.m3u8",
  "format": "hls"
}
```

**Response (Virta jo käynnissä):**
```json
{
  "status": "already_running",
  "stream_url": "/hls_stream/stream.m3u8",
  "format": "hls"
}
```

**Response (Kamera offline - HTTP 503):**
```json
{
  "status": "camera_offline",
  "details": "Camera 192.168.100.30 is not responding to ping...",
  "rtsp_url": "rtsp://192.168.100.30:554/live/ch0/aac"
}
```

**Response (Virhe - HTTP 500):**
```json
{
  "status": "error",
  "error": "FFmpeg not found. Install FFmpeg: sudo apt-get install ffmpeg"
}
```

---

### GET `/api/health`
Tarkista kameran yhteyden tila

**Response (kamera Online):**
```json
{
  "connected": true,
  "status": "Camera 192.168.100.30 is online and RTSP stream is accessible",
  "ip": "192.168.100.30"
}
```

**Response (kamera Offline):**
```json
{
  "connected": false,
  "status": "Camera 192.168.100.30 is not responding to ping. Possible causes:\n  - Camera is offline or powered down\n  - IP address is incorrect\n  - Camera is on different network\n  - Firewall blocking ping",
  "ip": "192.168.100.30"
}
```

---

### POST `/api/stream/stop`
Pysäytä RTSP-virran muuntaminen

**Response:**
```json
{
  "status": "stopped"
}
```

---

### GET `/api/stream/status`
Hae virran tila

**Response:**
```json
{
  "running": true,
  "stream_url": "/hls_stream/stream.m3u8",
  "format": "hls"
}
```

---

### GET `/hls_stream/<filename>`
Palvele HLS-soittolistaa ja segmenttejä

**Example:** `/hls_stream/stream.m3u8`

**Response:** HLS-soittolista (M3U8)

---

### POST `/api/zoom`
Aseta zoomaus taso (placeholder tulevalle toteutukselle)

**Request:**
```json
{
  "level": 2.0
}
```

**Response:**
```json
{
  "status": "success",
  "zoom_level": 2.0
}
```

---

## Virhekoodit

| Koodi | Selitys |
|-------|---------|
| 200   | OK - Pyyntö onnistui |
| 404   | Not Found - Resurssia ei löydy |
| 500   | Internal Server Error - Palvelinvirhe |

---

## Esimerkit

### Curl-esimerkkejä

Hae konfiguraatio:
```bash
curl http://localhost:8000/api/config
```

Päivitä IP-osoite:
```bash
curl -X POST http://localhost:8000/api/config \
  -H "Content-Type: application/json" \
  -d '{"shelly_ip":"192.168.100.30"}'
```

Käynnistä virta:
```bash
curl -X POST http://localhost:8000/api/stream/start
```

Pysäytä virta:
```bash
curl -X POST http://localhost:8000/api/stream/stop
```

Tarkista virran tila:
```bash
curl http://localhost:8000/api/stream/status
```

---

## Ympäristömuuttujat

| Muuttuja | Oletus | Selitys |
|----------|--------|---------|
| `SHELLY_IP` | 192.168.100.30 | Shelly Cameran IP-osoite |
| `SHELLY_RTSP_PATH` | /live/ch0/aac | RTSP-polku |
| `WEB_PORT` | 8000 | Web-palvelimen portti |
| `WEB_HOST` | 0.0.0.0 | Web-palvelimen isäntä |
| `STREAM_FORMAT` | hls | Virran muoto (hls tai mjpeg) |
| `DEBUG` | false | Debug-tila |
| `MJPEG_PORT` | 8001 | MJPEG-palvelimen portti |
| `HLS_OUTPUT_DIR` | ./hls_stream | HLS-virran hakemisto |

---

## Vianmääritys

### Status: failed

FFmpeg ei ehkä ole asennettu:
```bash
sudo apt-get install ffmpeg
```

### Status: already_running

Virta on jo käynnissä. Voit jatkaa käyttää sitä tai pysäyttää ja uudelleenkäynnistää:
```bash
curl -X POST http://localhost:8000/api/stream/stop
curl -X POST http://localhost:8000/api/stream/start
```

### Ei yhteyttä kameraan

Tarkista Cameran IP-osoite ja testa yhteys:
```bash
ping 192.168.100.30
ffprobe rtsp://192.168.100.30:554/live/ch0/aac
```

---

**Versio:** 1.0.0
