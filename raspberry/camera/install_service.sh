#!/bin/bash
# Install Shelly Camera Stream Viewer as systemd service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_FILE="$SCRIPT_DIR/shelly-camera.service"
INSTALL_PATH="/etc/systemd/system/shelly-camera.service"

echo "======================================"
echo "Systemd Service Installation"
echo "======================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ This script must be run as root"
    echo "   Run with: sudo ./install_service.sh"
    exit 1
fi

# Update paths in service file based on actual installation
USERNAME=$(stat -f '%Su' "$SCRIPT_DIR" 2>/dev/null || stat -c '%U' "$SCRIPT_DIR" 2>/dev/null || echo "pi")
HOME_DIR=$(eval echo "~$USERNAME")
SERVICE_PATH="$HOME_DIR/arkku_scripts/raspberry/camera"

echo "Service will run as: $USERNAME"
echo "Installation path: $SERVICE_PATH"
echo ""

# Create temporary service file with correct paths
temp_service=$(mktemp)
sed "s|/home/pi|$HOME_DIR|g" "$SERVICE_FILE" > "$temp_service"

# Copy service file
echo "Installing systemd service..."
cp "$temp_service" "$INSTALL_PATH"
chmod 644 "$INSTALL_PATH"
rm "$temp_service"

# Reload systemd
systemctl daemon-reload

echo "✓ Service installed"
echo ""
echo "Available commands:"
echo "  sudo systemctl start shelly-camera        # Start service"
echo "  sudo systemctl stop shelly-camera         # Stop service"
echo "  sudo systemctl restart shelly-camera      # Restart service"
echo "  sudo systemctl status shelly-camera       # Show status"
echo "  sudo systemctl enable shelly-camera       # Enable auto-start on boot"
echo "  sudo systemctl disable shelly-camera      # Disable auto-start"
echo "  journalctl -u shelly-camera -f            # View logs"
echo ""
echo "To start the service:"
echo "  sudo systemctl start shelly-camera"
echo ""
echo "To enable auto-start on boot:"
echo "  sudo systemctl enable shelly-camera"
echo ""
