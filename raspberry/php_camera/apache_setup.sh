#!/bin/bash
# Apache setup script for Camera Stream Proxy

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_NAME="camera-stream"

echo "Setting up Apache for Camera Stream Proxy..."

# Check if running as root or with sudo
if [[ $EUID -ne 0 ]]; then
   echo "This script must be run as root (use: sudo ./apache_setup.sh)"
   exit 1
fi

# Enable mod_rewrite if not already enabled
echo "Enabling Apache modules..."
a2enmod rewrite || true
a2enmod headers || true

# Create Apache site configuration
SITE_CONFIG="/etc/apache2/sites-available/${PROJECT_NAME}.conf"
echo "Creating Apache configuration at ${SITE_CONFIG}..."

cat > "${SITE_CONFIG}" << 'EOF'
<VirtualHost *:80>
    ServerName camera-stream.local
    ServerAlias *.local
    
    DocumentRoot /path/to/php_camera
    
    <Directory /path/to/php_camera>
        Options Indexes FollowSymLinks
        AllowOverride All
        Require all granted
        
        # Enable PHP
        <IfModule mod_php.c>
            SetHandler application/x-httpd-php
        </IfModule>
    </Directory>
    
    <Directory /path/to/php_camera/public>
        Options Indexes FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>

    # Proxy settings for backend services
    ProxyPreserveHost On
    
    # Main camera stream (port 8000)
    <Location /camera>
        ProxyPass "http://127.0.0.1:8000/" connectiontimeout=30 timeout=300
        ProxyPassReverse "http://127.0.0.1:8000/"
    </Location>
    
    # Targeting system (port 8100)
    <Location /camera/airtarget>
        ProxyPass "http://127.0.0.1:8100/" connectiontimeout=30 timeout=300
        ProxyPassReverse "http://127.0.0.1:8100/"
    </Location>

    # Logging
    ErrorLog ${APACHE_LOG_DIR}/camera-stream-error.log
    CustomLog ${APACHE_LOG_DIR}/camera-stream-access.log combined
</VirtualHost>
EOF

# Update the DocumentRoot path in the config
sed -i "s|/path/to/php_camera|${SCRIPT_DIR}|g" "${SITE_CONFIG}"

# Enable the site
echo "Enabling site..."
a2ensite "${PROJECT_NAME}" || true

# Test Apache configuration
echo "Testing Apache configuration..."
apache2ctl configtest

# Restart Apache
echo "Restarting Apache..."
systemctl restart apache2

echo ""
echo "✓ Apache setup complete!"
echo ""
echo "Access the application at:"
echo "  http://camera-stream.local/camera"
echo "  http://camera-stream.local/camera/airtarget"
echo ""
echo "To use a local name, add this to your /etc/hosts:"
echo "  127.0.0.1 camera-stream.local"
echo ""
