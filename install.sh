#!/bin/bash

# 1. Get current directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 2. Create the Desktop Entry content dynamically
echo "[Desktop Entry]
Type=Application
Name=Clipboard Manager
Comment=Clipboard History Tool
Exec=$DIR/venv/bin/python3 $DIR/clipboard.py
Icon=edit-paste
Terminal=false
Categories=Utility;
X-GNOME-Autostart-enabled=true" > clipboard-manager.desktop

# 3. Make it executable
chmod +x clipboard-manager.desktop

# 4. Copy to Autostart folder (Runs on startup)
mkdir -p ~/.config/autostart
cp clipboard-manager.desktop ~/.config/autostart/

# 5. Copy to Applications folder (Shows in App Menu)
mkdir -p ~/.local/share/applications
cp clipboard-manager.desktop ~/.local/share/applications/

echo "Installation Complete! You can now find 'Clipboard Manager' in your apps."
