# URLs and Access Points
# PHP Camera Stream Proxy

## 📍 Access Points

### Local Machine (Raspberry Pi)
```
http://localhost/camera
http://127.0.0.1/camera
http://127.0.0.1/camera/airtarget
```

### Local Network (by IP)
```
http://192.168.1.100/camera                    # Main camera stream
http://192.168.1.100/camera/airtarget          # Targeting system
# Replace 192.168.1.100 with your Raspberry Pi's actual IP
```

### Local Network (by hostname)
```
http://raspberry.local/camera
http://camera.local/camera
http://raspberry.local/camera/airtarget
```

### SSH Tunnel (remote access)
```bash
# Forward port 80 from Raspberry to localhost:8080
ssh -L 8080:localhost:80 pi@raspberry.local

# Then access:
# http://localhost:8080/camera
```

### HTTPS (after Let's Encrypt setup)
```
https://raspberry.local/camera
https://camera.local/camera
https://raspberry.local/camera/airtarget
```

---

## 🎯 Endpoints

### GET /camera
Main camera stream (MJPEG)

**Response:**
```
Content-Type: image/jpeg
Transfer-Encoding: chunked
```

**Example:**
```bash
curl http://localhost/camera > stream.mjpeg
# or in browser
http://localhost/camera
```

**HTML Usage:**
```html
<img src="http://localhost/camera" alt="Camera Stream" />
```

### GET /camera/airtarget
Targeting system stream (MJPEG with overlays)

**Response:**
```
Content-Type: image/jpeg
Transfer-Encoding: chunked
```

**Example:**
```bash
curl http://localhost/camera/airtarget > targets.mjpeg
# or in browser
http://localhost/camera/airtarget
```

**HTML Usage:**
```html
<img src="http://localhost/camera/airtarget" alt="Targeting Stream" />
```

---

## 🔧 Query Parameters

Query parameters are forwarded to the backend services.

### Example: Format specification
```
http://localhost/camera?format=mjpeg
http://localhost/camera?format=hls
```

### Example: Resolution (if supported by backend)
```
http://localhost/camera?resolution=1920x1080
http://localhost/camera?resolution=640x480
```

### Example: Quality (if supported by backend)
```
http://localhost/camera?quality=90
```

**Note:** Available parameters depend on what the Python camera application supports. See `camera/API.md` for details.

---

## 🌐 Browser Embedding

### Direct Image Tag (simplest)
```html
<img src="http://localhost/camera" alt="Camera Stream" />
```

### Video Tag (HTML5)
```html
<video width="640" height="480" autoplay>
  <source src="http://localhost/camera" type="video/x-motion-jpeg" />
  Your browser does not support the video tag.
</video>
```

### Picture-in-Picture
```html
<div id="camera-feed">
  <img src="http://localhost/camera" alt="Camera" width="100%" />
</div>

<style>
  #camera-feed {
    aspect-ratio: 16 / 9;
    border: 2px solid #333;
    border-radius: 8px;
    overflow: hidden;
  }
  
  #camera-feed img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
</style>
```

---

## 📱 Mobile/Remote Access

### From Same Network
```
http://192.168.1.100/camera  # on mobile device in same Wi-Fi
```

### From Different Network (requires VPN or port forwarding)
```
http://your-public-ip/camera  # if port forwarded
http://vpn.example.com/camera # through VPN
```

**Important:** Do NOT expose Raspberry Pi directly to the internet without HTTPS + authentication.

---

## 🧪 Testing

### Curl Tests
```bash
# Test main stream
curl -v http://localhost/camera | head -c 1000 > /tmp/frame.jpg
file /tmp/frame.jpg  # Should show JPEG

# Test targeting stream
curl -v http://localhost/camera/airtarget | head -c 1000 > /tmp/target.jpg

# Save 5 seconds of stream
timeout 5 curl http://localhost/camera > stream.mjpeg

# Check response headers
curl -I http://localhost/camera
# Should show: Content-Type: image/jpeg
```

### Python Test
```python
import requests

# Stream frame
response = requests.get('http://localhost/camera', stream=True)
print(response.headers)
print(f"Status: {response.status_code}")

# Save first frame
with open('frame.jpg', 'wb') as f:
    f.write(next(response.iter_content(chunk_size=10000)))
```

### JavaScript Test
```javascript
// Display stream in <img> tag
const img = document.createElement('img');
img.src = 'http://localhost/camera';
img.style.width = '100%';
document.body.appendChild(img);

// Or fetch headers
fetch('http://localhost/camera')
  .then(r => console.log(r.headers.get('Content-Type')))
  .catch(e => console.log('Error:', e));
```

---

## 🔐 Security

### Basic Auth (optional)
If configured with `.htpasswd`:
```bash
http://user:password@localhost/camera
curl -u user:password http://localhost/camera
```

### HTTPS Only (recommended for production)
```
https://localhost/camera  (after Let's Encrypt setup)
```

### Firewall Rules
```bash
# Allow only from local network
sudo ufw allow from 192.168.1.0/24 to any port 80

# Or limit to specific machine
sudo ufw allow from 192.168.1.50 to any port 80
```

---

## 🚨 Common Issues

### "Connection Refused"
```
Backend services not running
Solution: sudo systemctl start shelly-camera
```

### "404 Not Found"
```
Endpoint not recognized
Check: http://localhost/camera  (not /camera/)
```

### "503 Service Unavailable"
```
Backend service not responding
Solution: Check ports 8000/8100 are listening
  netstat -tlnp | grep -E "8000|8100"
```

### Image Frozen
```
Stream stalled
Solution: Restart camera app
  sudo systemctl restart shelly-camera
```

### "Connection Timed Out"
```
Firewall blocking or service down
Check: ping raspberry.local
Check: curl -v http://127.0.0.1:8000
```

---

## 📊 Performance Tips

1. **Use mDNS for local access**
   - `http://raspberry.local/camera` resolves automatically
   - No IP address needed

2. **For high-bandwidth scenarios**
   - Use direct connection: `http://localhost/camera`
   - Avoid unnecessary proxies

3. **For mobile/remote**
   - Consider HLS streaming (lower bandwidth)
   - Implement CDN or edge caching
   - Add SSL/TLS compression

4. **Monitor performance**
   ```bash
   top -p $(pidof python3)      # CPU usage
   vcgencmd measure_temp        # Temperature
   free -h                       # Memory
   ```

---

## 🔗 Related Endpoints

### Python Camera App (backend)
```
http://localhost:8000/          # Main stream endpoint
http://localhost:8100/          # Targeting endpoint
http://localhost:8000/api/health
http://localhost:8000/api/config
```

**Note:** These are internal and should not be accessed directly in production. Use the PHP proxy endpoints instead.

---

## 📋 Configuration

### Environment (.env)
```env
STREAM_PORT=8000           # Backend camera stream port
TARGETING_PORT=8100        # Backend targeting system port
LOCALHOST=127.0.0.1        # Backend address
STREAM_FORMAT=mjpeg        # Format info (mjpeg or hls)
DEBUG=false                # Debug mode
```

---

## ✅ Checklist

Before going live:

- [ ] Camera streams accessible at `http://localhost/camera`
- [ ] Targeting system accessible at `http://localhost/camera/airtarget`
- [ ] Can access from phone on same network
- [ ] HTTPS configured (if exposing to internet)
- [ ] Basic Auth enabled (if exposing to internet)
- [ ] Firewall rules configured
- [ ] Auto-start systemd services enabled
- [ ] Log rotation configured
- [ ] Monitoring/alerting set up

---

**Last Updated:** 2024-11-22  
**Version:** 1.0.0
