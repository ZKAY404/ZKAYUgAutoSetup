#!/bin/bash

# Script to install Roblox, inject cookie, execute Lua script, and adjust DPI

# --- Setup & Installation ---
# Fetch JSON
json=$(curl -s https://delta.filenetwork.vip/get_files.php)

# Extract first filename starting with Delta
file=$(echo "$json" | grep -o '"name":"Delta[^"]*' | head -n1 | cut -d'"' -f4)

if [ -z "$file" ]; then
    echo "No Delta file found."
    exit 1
fi

echo "Found file: $file"
echo "Downloading..."

curl -L "https://delta.filenetwork.vip/file/$file" -o Delta.apk

echo "Saved as Delta.apk"

echo "Installing Roblox..."
termux-installer --install-apk Delta.apk

# Wait 3 seconds (simulated)
sleep 3

# Force close Roblox (this might need adjustment based on Termux setup)
pkill -f roblox

# --- Cookie Injection ---
echo ""
echo "--- Cookie Injection ---"
echo "Downloading roblox_cookie.py ..."
curl -s -L "https://raw.githubusercontent.com/ZKAY404/ZKAYUgAutoSetup/refs/heads/main/roblox_cookie.py" -o roblox_cookie.py && echo "Done"
echo "Installing Requirements..."
(
  export DEBIAN_FRONTEND=noninteractive
  export APT_LISTCHANGES_FRONTEND=none

  pkg update -y >/dev/null &&
  pkg upgrade -y >/dev/null &&
  pkg install -y python termux-tools sqlite >/dev/null
) && echo "Done!"

# Get cookie
read -p "Enter your .ROBLOSECURITY cookie: " roblox_cookie

# Run injector
python ~/storage/downloads/roblox_cookie.py com.roblox.client "$roblox_cookie"

# --- Lua Script Execution & DPI Adjustment ---
echo ""
echo "--- Executing Lua Script and Adjusting DPI ---"

# Create the lua file
lua_content='loadstring(game:HttpGet("https://raw.githubusercontent.com/kaisenlmao/loader/refs/heads/main/chiyo.lua"))()'
echo "$lua_content" > storage/Delta/Autoexecute/a.lua

# Adjust DPI (This might require root permissions and could be unreliable)
echo "Setting device minimum DPI to 800..."
wm density 800

#Change Android ID
NEWKEY="2704110A0C0788B4617F7AC74664DF0DCFC9177CE964194495D00211F80A827E"
IDFILE="/data/system/users/0/settings_ssaid.xml"

su -c "
sed -i 's/\(name=\"userkey\"[^>]*value=\"\)[^\"]*/\1$NEWKEY/' $IDFILE
sed -i 's/\(name=\"userkey\"[^>]*defaultValue=\"\)[^\"]*/\1$NEWKEY/' $IDFILE
chmod 600 $FILE
"

echo "Done"

# --- Final Message ---
echo ""
echo "Setup successfully, please reboot the device for the android id to change!"