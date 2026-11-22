#!/bin/bash
# Test script for camera stream proxy

LOCALHOST="${LOCALHOST:-127.0.0.1}"
STREAM_PORT="${STREAM_PORT:-8000}"
TARGETING_PORT="${TARGETING_PORT:-8100}"

echo "Testing Camera Stream Proxy"
echo "============================"
echo ""

# Test backend services directly
echo "1. Testing backend services..."
echo ""

echo "   Checking main camera stream (port $STREAM_PORT)..."
if curl -s -m 2 "http://$LOCALHOST:$STREAM_PORT/" > /dev/null 2>&1; then
    echo "   ✓ Main camera stream: OK"
else
    echo "   ✗ Main camera stream: FAILED"
fi

echo "   Checking targeting system (port $TARGETING_PORT)..."
if curl -s -m 2 "http://$LOCALHOST:$TARGETING_PORT/" > /dev/null 2>&1; then
    echo "   ✓ Targeting system: OK"
else
    echo "   ✗ Targeting system: FAILED"
fi

echo ""
echo "2. Testing PHP proxy endpoints..."
echo ""

# Test PHP proxy
echo "   Checking /camera endpoint..."
if curl -s -m 2 "http://localhost/camera" > /dev/null 2>&1; then
    echo "   ✓ /camera endpoint: OK"
else
    echo "   ✗ /camera endpoint: FAILED (PHP might not be configured)"
fi

echo "   Checking /camera/airtarget endpoint..."
if curl -s -m 2 "http://localhost/camera/airtarget" > /dev/null 2>&1; then
    echo "   ✓ /camera/airtarget endpoint: OK"
else
    echo "   ✗ /camera/airtarget endpoint: FAILED (PHP might not be configured)"
fi

echo ""
echo "3. Network ports summary..."
echo ""

netstat -tlnp 2>/dev/null | grep -E "8000|8100" || echo "   (netstat not available, check with: lsof -i:8000)"

echo ""
echo "Done!"
