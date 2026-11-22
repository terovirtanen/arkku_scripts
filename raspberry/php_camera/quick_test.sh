#!/bin/bash
# Quick test to verify camera stream proxy is working

set -e

echo "🧪 Camera Stream Proxy - Quick Test"
echo "===================================="
echo ""

LOCALHOST="${LOCALHOST:-127.0.0.1}"
STREAM_PORT="${STREAM_PORT:-8000}"
TARGETING_PORT="${TARGETING_PORT:-8100}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

test_port() {
    local port=$1
    local name=$2
    
    if timeout 2 bash -c "echo > /dev/tcp/$LOCALHOST/$port" 2>/dev/null; then
        echo -e "${GREEN}✓${NC} $name (port $port): OK"
        return 0
    else
        echo -e "${RED}✗${NC} $name (port $port): NOT RESPONDING"
        return 1
    fi
}

# Test backend services
echo "Backend Services:"
test_port $STREAM_PORT "Main camera stream" || echo -e "  ${YELLOW}→${NC} Start camera: cd camera && python3 -m src.app_main"
test_port $TARGETING_PORT "Targeting system" || echo -e "  ${YELLOW}→${NC} Check if camera app is running"

echo ""
echo "PHP Proxy:"
if curl -s -m 2 "http://localhost/camera" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} /camera endpoint: OK"
else
    echo -e "${RED}✗${NC} /camera endpoint: NOT ACCESSIBLE"
    echo -e "  ${YELLOW}→${NC} Run: sudo systemctl restart apache2"
fi

if curl -s -m 2 "http://localhost/camera/airtarget" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} /camera/airtarget endpoint: OK"
else
    echo -e "${RED}✗${NC} /camera/airtarget endpoint: NOT ACCESSIBLE"
    echo -e "  ${YELLOW}→${NC} Run: sudo systemctl restart apache2"
fi

echo ""
echo "✅ Test complete!"
