#!/bin/bash
set -euo pipefail

DEST="/var/www/html/camera/"

# Ensure destination exists
sudo mkdir -p "$DEST"

# Install Composer dependencies if composer.json is present
if [ -f "composer.json" ]; then
	if command -v composer >/dev/null 2>&1; then
		echo "Running composer install..."
		composer install --no-dev --prefer-dist --optimize-autoloader --no-interaction --no-progress
	else
		echo "Warning: composer not found. Skipping dependency install." >&2
	fi
fi

# Copy everything except this script and setup scripts
sudo rsync -av --exclude 'apache_setup.sh' --exclude 'apache_setup_advanced.sh' ./ "$DEST"

# Copy .env.example to .env if it doesn't exist
if [ -f ".env.example" ] && [ ! -f "$DEST/.env" ]; then
	echo "Creating .env file from .env.example..."
	sudo cp "$DEST/.env.example" "$DEST/.env"
	echo "✓ .env file created at $DEST/.env"
fi
