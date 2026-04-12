#!/system/bin/sh

# Script to install Roblox, inject cookie, execute Lua script, and adjust DPI

# --- Setup & Installation ---
# Fetch JSON
# Extract first filename starting with Delta
file=$(curl -s https://delta.filenetwork.vip/get_files.php | grep -o '"name":"Delta[^"]*' | cut -d'"' -f4 | head -n1)

if [ -z "$file" ]; then
    echo "No Delta file found."
    exit 1
fi

# Open browser to download Delta manually
echo "Opening Delta download page in browser..."
su -c "am start -a android.intent.action.VIEW -d 'https://delta.filenetwork.vip/android.html'"

echo ""
echo "========================================"
echo "  Download Delta manually from browser"
echo "  File to download: $file"
echo "========================================"
echo ""
echo "Press Enter when download is complete..."
read dummy

OUT="/sdcard/Download/$file"

# Wait for file to appear
echo "Waiting for $file in Downloads..."
while true; do
  if [ -f "$OUT" ]; then
    echo "File found: $OUT"
    break
  fi
  sleep 2
done

echo "Checking existing Roblox install..."

if pm list packages | grep -q "com.roblox.client"; then
    echo "Roblox found, uninstalling..."
    su -c "pm uninstall com.roblox.client"
fi

echo "Installing APK..."
su -c "pm install -r $OUT"

echo "Waiting for install to settle..."
sleep 3

echo "Launching Roblox..."
su -c "monkey -p com.roblox.client -c android.intent.category.LAUNCHER 1"

echo "Waiting for Roblox to create cookie file..."
COOKIE_PATH="/data/data/com.roblox.client/app_webview/Default/Cookies"
while true; do
  size=$(su -c "wc -c < '$COOKIE_PATH' 2>/dev/null")
  if [ -n "$size" ] && [ "$size" -gt 1024 ]; then
    echo "Cookie file found and ready!"
    break
  fi
  sleep 0.5
done

echo "Force closing Roblox..."
su -c "am force-stop com.roblox.client"

echo "Returned to Termux"

sleep 1

# --- Cookie Injection ---
echo ""
echo "--- Cookie Injection ---"
echo "Downloading roblox_cookie.py ..."
su -c "chmod 777 /data/local/tmp/"
curl -L "https://raw.githubusercontent.com/ZKAY404/ZKAYUgAutoSetup/refs/heads/main/roblox_cookie.py" -o /data/local/tmp/roblox_cookie.py && echo "Done"
echo "Installing Requirements..."
(
  export PATH=/data/data/com.termux/files/usr/bin:$PATH
  export DEBIAN_FRONTEND=noninteractive
  export APT_LISTCHANGES_FRONTEND=none

  ln -sf /data/data/com.termux/files/usr/lib/liblz4.so /data/data/com.termux/files/usr/lib/liblz4.so.1 &&
  rm -f /data/data/com.termux/files/usr/var/lib/dpkg/lock &&
  rm -f /data/data/com.termux/files/usr/var/lib/dpkg/lock-frontend &&
  rm -f /data/data/com.termux/files/usr/var/cache/apt/archives/lock &&
  yes N | dpkg --configure -a; true &&
  apt-get update -y >>"$HOME/pkg.log" 2>&1 &&
  apt-get upgrade -y -o Dpkg::Options::="--force-confdef" -o Dpkg::Options::="--force-confold" >>"$HOME/pkg.log" 2>&1 &&
  apt-get install -y -o Dpkg::Options::="--force-confdef" -o Dpkg::Options::="--force-confold" python termux-tools sqlite >>"$HOME/pkg.log" 2>&1
) && echo "Done!" || echo "Failed! check $HOME/pkg.log"

# Get cookie
echo "Enter your .ROBLOSECURITY cookie:"
read roblox_cookie

# Run injector
/data/data/com.termux/files/usr/bin/python /data/local/tmp/roblox_cookie.py com.roblox.client "$roblox_cookie"

# --- Lua Script Execution & DPI Adjustment ---
echo ""
echo "--- Executing Lua Script and Adjusting DPI ---"

# Create the lua file
mkdir -p /data/data/com.termux/files/home/storage/Delta/Autoexecute
echo 'loadstring(game:HttpGet("https://raw.githubusercontent.com/kaisenlmao/loader/refs/heads/main/chiyo.lua"))()' \
> /data/data/com.termux/files/home/storage/Delta/Autoexecute/a.lua

# Adjust DPI (This might require root permissions and could be unreliable)
echo "Setting device minimum DPI to 800..."
su -c "wm density 800"

#Change Android ID
NEWKEY="2704110A0C0788B4617F7AC74664DF0DCFC9177CE964194495D00211F80A827E"
IDFILE="/data/system/users/0/settings_ssaid.xml"

su -c "
sed -i 's/\(name=\"userkey\"[^>]*value=\"\)[^\"]*/\1$NEWKEY/' \"$IDFILE\"
sed -i 's/\(name=\"userkey\"[^>]*defaultValue=\"\)[^\"]*/\1$NEWKEY/' \"$IDFILE\"
chmod +x \"$IDFILE\"
"

echo "Done"

# --- Final Message ---
echo ""
echo "Setup successfully, please reboot the device for the android id to change!"