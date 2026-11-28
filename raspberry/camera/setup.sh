#!/bin/bash
# Shelly Camera Stream Viewer - Installation and Setup Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "======================================"
echo "Shelly Camera Stream Viewer Setup"
echo "======================================"
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    echo "   Install with: sudo apt-get install python3 python3-pip python3-venv"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if FFmpeg is installed
if ! command -v ffmpeg &> /dev/null; then
    echo "⚠️  FFmpeg is not installed (required for stream conversion)"
    echo "   Install with: sudo apt-get install ffmpeg"
    echo ""
    read -p "   Install FFmpeg now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        sudo apt-get update
        sudo apt-get install -y ffmpeg
        echo "✓ FFmpeg installed"
    fi
fi

# Create virtual environment
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating Python virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install requirements
echo ""
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo ""
    echo "Creating .env configuration file..."
    cp .env.example .env
    echo "✓ Created .env file from .env.example"
    echo ""
    echo "⚠️  Please edit .env and set your Shelly Camera IP address:"
    echo "   nano .env"
    echo ""
fi

# Create .targeting.env file if it doesn't exist
if [ ! -f ".targeting.env" ]; then
    echo ""
    echo "Creating targeting configuration file..."
    cp .targeting.env.example .targeting.env
    echo "✓ Created .targeting.env file from .targeting.env.example"
    echo ""
    echo "⚠️  Optional: Edit .targeting.env to customize targeting server:"
    echo "   nano .targeting.env"
    echo ""
fi

echo ""
echo "======================================"
echo "✓ Setup complete!"
echo "======================================"
echo ""
echo "Configuration:"
echo "  Main camera: Edit .env to set your camera IP and other settings"
echo "  Targeting system: Edit .targeting.env (optional)"
echo ""
echo "To start the application:"
echo "  cd $SCRIPT_DIR"
echo "  source venv/bin/activate"
echo ""
echo "  Main camera server (port 8000):"
echo "    python3 -m src.app_main"
echo ""
echo "  Targeting server (port 8100, optional):"
echo "    python3 -m src.targeting_app"
echo ""
echo "Then open:"
echo "  Camera: http://localhost:8000"
echo "  Targeting: http://localhost:8100"
echo ""
