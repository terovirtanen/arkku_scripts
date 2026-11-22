#!/bin/bash
# Advanced Apache setup with reverse proxy for binary streaming
# Optimal for MJPEG and HLS streams

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_NAME="camera-stream"

echo "Setting up Apache for Camera Stream with Reverse Proxy..."

# Check if running as root or with sudo
if [[ $EUID -ne 0 ]]; then
   echo "This script must be run as root (use: sudo ./apache_setup_advanced.sh)"
   exit 1
fi

# Enable required Apache modules
echo "Enabling Apache modules..."
a2enmod rewrite || true
a2enmod headers || true
a2enmod proxy || true
a2enmod proxy_http || true
a2enmod http2 || true

# Create Apache site configuration with reverse proxy
SITE_CONFIG="/etc/apache2/sites-available/${PROJECT_NAME}.conf"
echo "Creating Apache configuration at ${SITE_CONFIG}..."

cat > "${SITE_CONFIG}" << 'EOF'
<VirtualHost *:80>
    ServerName camera.local
    ServerAlias camera-stream.local
    
    DocumentRoot /path/to/php_camera
    
    <Directory /path/to/php_camera>
        Options Indexes FollowSymLinks
        AllowOverride All
        Require all granted
        
        <IfModule mod_php.c>
            SetHandler application/x-httpd-php
        </IfModule>
    </Directory>

    # Enable HTTP/2 for better performance
    Protocols h2 http/1.1
    
    # Proxy settings for backend services
    ProxyPreserveHost On
    ProxyRequests Off
    
    # Keep-alive for streaming
    SetEnv proxy-nokeepalive 1
    SetEnv proxy-initial-not-pooled 1
    
    # Main camera stream (port 8000) - MJPEG
    # Streams to any path under /camera that isn't /camera/airtarget
    <Location /camera>
        ProxyPass "http://127.0.0.1:8000/" connectiontimeout=30 timeout=300 keepalive=On
        ProxyPassReverse "http://127.0.0.1:8000/"
        
        # Allow streaming headers
        Header unset Content-Length
        Header unset Transfer-Encoding
    </Location>
    
    # Targeting system (port 8100) - Stream with target overlays
    <Location /camera/airtarget>
        ProxyPass "http://127.0.0.1:8100/" connectiontimeout=30 timeout=300 keepalive=On
        ProxyPassReverse "http://127.0.0.1:8100/"
        
        # Allow streaming headers
        Header unset Content-Length
        Header unset Transfer-Encoding
    </Location>

    # Logging
    ErrorLog ${APACHE_LOG_DIR}/camera-stream-error.log
    CustomLog ${APACHE_LOG_DIR}/camera-stream-access.log combined
    
    # Performance tuning
    <IfModule mod_timeout.c>
        ProxyTimeout 300
    </IfModule>
</VirtualHost>
EOF

# Update the DocumentRoot path in the config
sed -i "s|/path/to/php_camera|${SCRIPT_DIR}|g" "${SITE_CONFIG}"

# Disable default site if it exists
a2dissite 000-default 2>/dev/null || true

# Enable the site
echo "Enabling site..."
a2ensite "${PROJECT_NAME}" || true

# Test Apache configuration
echo "Testing Apache configuration..."
if apache2ctl configtest 2>&1 | grep -q "Syntax OK"; then
    echo "✓ Configuration syntax OK"
else
    echo "✗ Configuration syntax error:"
    apache2ctl configtest
    exit 1
fi

# Restart Apache
echo "Restarting Apache..."
systemctl restart apache2

echo ""
echo "✓ Advanced Apache setup complete!"
echo ""
echo "Access the application at:"
echo "  http://camera.local/camera"
echo "  http://camera.local/camera/airtarget"
echo ""
echo "To use local names, add this to your /etc/hosts:"
echo "  127.0.0.1 camera.local camera-stream.local"
echo ""
echo "Backend services must be running:"
echo "  Port 8000: Main camera stream (Python Flask app)"
echo "  Port 8100: Targeting system (Python Flask app)"
echo ""
