#!/bin/bash
set -euo pipefail

DEST="/var/www/html/car_charger/"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

cd "$SCRIPT_DIR"

sudo mkdir -p "$DEST"

if [ -f "composer.json" ]; then
	if command -v composer >/dev/null 2>&1; then
		echo "Running composer install..."
		composer install --no-dev --prefer-dist --optimize-autoloader --no-interaction --no-progress
	else
		echo "Warning: composer not found. Skipping dependency install." >&2
	fi
fi

RSYNC_ARGS=(-av --exclude 'apache_setup.sh' --exclude '.env.example')
if sudo test -e "${DEST}.env"; then
	RSYNC_ARGS+=(--exclude '/.env')
fi

sudo rsync "${RSYNC_ARGS[@]}" ./ "$DEST"

if ! sudo test -f "${DEST}.env"; then
	echo "Error: ${DEST}.env not found. Create it from .env.example and configure the database." >&2
	exit 1
fi

if sudo grep -Eq '^[[:space:]]*(export[[:space:]]+)?CAR_CHARGER_MANAGER_DIR[[:space:]]*=' "${DEST}.env"; then
	echo "CAR_CHARGER_MANAGER_DIR is already configured."
else
	grep_status=$?
	if [ "$grep_status" -ne 1 ]; then
		echo "Error: Could not read ${DEST}.env." >&2
		exit "$grep_status"
	fi

	MANAGER_DIR="$(cd "$SCRIPT_DIR/../porssisahko" && pwd -P)"
	if [ ! -f "$MANAGER_DIR/car_charger_manager.py" ]; then
		echo "Error: car_charger_manager.py not found in $MANAGER_DIR." >&2
		exit 1
	fi

	case "$MANAGER_DIR" in
		*"'"*|*\\*|*$'\n'*|*$'\r'*)
			echo "Error: Cannot write manager path with quotes, backslashes or line breaks to .env." >&2
			exit 1
			;;
	esac

	printf "\nCAR_CHARGER_MANAGER_DIR='%s'\n" "$MANAGER_DIR" | sudo tee -a "${DEST}.env" >/dev/null
	echo "Added CAR_CHARGER_MANAGER_DIR to ${DEST}.env."
fi
