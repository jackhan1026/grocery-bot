#!/bin/bash
set -e

INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Grocery Bot Setup ==="
echo "Install directory: $INSTALL_DIR"

# Install Python dependencies
pip3 install -r "$INSTALL_DIR/requirements.txt" --break-system-packages

# Create .env from example if not exists
if [ ! -f "$INSTALL_DIR/.env" ]; then
    cp "$INSTALL_DIR/.env.example" "$INSTALL_DIR/.env"
    # Set paths relative to install dir
    sed -i "s|DB_PATH=.*|DB_PATH=$INSTALL_DIR/grocery.db|" "$INSTALL_DIR/.env"
    sed -i "s|RECEIPTS_DIR=.*|RECEIPTS_DIR=$INSTALL_DIR/receipts|" "$INSTALL_DIR/.env"
    echo ""
    echo ">>> Created .env — fill in your Telegram token:"
    echo "    nano $INSTALL_DIR/.env"
    echo ""
fi

# Patch and install systemd service
sed "s|/opt/grocery-bot|$INSTALL_DIR|g" "$INSTALL_DIR/grocery-bot.service" \
    > /etc/systemd/system/grocery-bot.service
systemctl daemon-reload

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "1. Edit your config:    nano $INSTALL_DIR/.env"
echo "2. Enable the service:  systemctl enable grocery-bot"
echo "3. Start the bot:       systemctl start grocery-bot"
echo "4. Watch logs:          journalctl -u grocery-bot -f"
