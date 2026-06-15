#!/data/data/com.termux/files/usr/bin/python
import subprocess
import sqlite3
import os
import sys

TEMP_DIR = "/data/data/com.termux/files/home"

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip(), result.stderr.strip()

def run_root(cmd):
    result = subprocess.run(["su", "-mm", "-c", cmd], capture_output=True, text=True)
    return result.stdout.strip(), result.stderr.strip()

def get_cookie_db_path(package):
    return f"/data/data/{package}/app_webview/Default/Cookies"

def list_roblox_packages():
    """List all installed packages starting with com.roblox."""
    out, err = run_root("pm list packages com.roblox.")
    packages = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("package:"):
            pkg = line.replace("package:", "").strip()
            if pkg.startswith("com.roblox."):
                packages.append(pkg)
    return sorted(packages)

def copy_db_to_temp(package):
    db_path = get_cookie_db_path(package)
    temp_path = os.path.join(TEMP_DIR, f"roblox_cookies_{package}.db")

    out, _ = run_root(f"ls '{db_path}' 2>/dev/null")
    if not out:
        print(f"[!] Cookies file not found at {db_path}")
        return None

    run_root(f"cp '{db_path}' '{temp_path}'")
    run_root(f"chmod 777 '{temp_path}'")
    return temp_path if os.path.exists(temp_path) else None

def copy_db_back(temp_path, package):
    db_path = get_cookie_db_path(package)
    run_root(f"cp '{temp_path}' '{db_path}'")
    run_root(f"chmod 600 '{db_path}'")

def inject_cookie(temp_path, new_cookie):
    try:
        conn = sqlite3.connect(temp_path)
        cursor = conn.cursor()

        cursor.execute("PRAGMA table_info(cookies)")
        existing_cols = [row[1] for row in cursor.fetchall()]

        cursor.execute("SELECT COUNT(*) FROM cookies WHERE name='.ROBLOSECURITY'")
        count = cursor.fetchone()[0]

        now = 13379330488164366
        expire = 13448645252000000

        if count > 0:
            updates, values = [], []
            if "value" in existing_cols:
                updates.append("value=?"); values.append(new_cookie)
            if "encrypted_value" in existing_cols:
                updates.append("encrypted_value=?"); values.append(b"")
            if "last_access_utc" in existing_cols:
                updates.append("last_access_utc=?"); values.append(now)
            values.append(".ROBLOSECURITY")
            cursor.execute(f"UPDATE cookies SET {', '.join(updates)} WHERE name=?", values)
            action = "updated"
        else:
            default_data = {
                "creation_utc": now, "top_frame_site_key": "",
                "host_key": ".roblox.com", "name": ".ROBLOSECURITY",
                "value": new_cookie, "encrypted_value": b"", "path": "/",
                "expires_utc": expire, "is_secure": 1, "is_httponly": 1,
                "last_access_utc": now, "has_expires": 1, "is_persistent": 1,
                "priority": 1, "samesite": -1, "source_scheme": 2,
                "source_port": 443, "is_same_party": 0,
                "last_update_utc": now
            }
            cols = [c for c in existing_cols if c in default_data]
            vals = [default_data[c] for c in cols]
            cursor.execute(
                f"INSERT INTO cookies ({', '.join(cols)}) VALUES ({', '.join(['?']*len(cols))})",
                vals
            )
            action = "added"

        conn.commit()
        conn.close()
        return True, action
    except Exception as e:
        return False, str(e)

def select_package(packages):
    print("\nFound Roblox packages:")
    for i, pkg in enumerate(packages, start=1):
        print(f"[{i}] {pkg}")
    sys.stdout.flush()

    while True:
        sys.stdout.write("\nSelect a package number: ")
        sys.stdout.flush()
        choice = sys.stdin.readline().strip()
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(packages):
                return packages[idx - 1]
        print("[!] Invalid selection, try again.")
        sys.stdout.flush()

def main():
    print("[*] Searching for installed Roblox packages...")
    packages = list_roblox_packages()

    if not packages:
        print("[!] No packages found starting with 'com.roblox.'")
        print("[!] Make sure root is working and Roblox is installed")
        sys.exit(1)

    package = select_package(packages)
    print(f"[*] Selected: {package}")

    sys.stdout.write("\nEnter .ROBLOSECURITY cookie value: ")
    sys.stdout.flush()
    new_cookie = sys.stdin.readline().strip()
    if not new_cookie:
        print("[!] Cookie value cannot be empty")
        sys.exit(1)

    temp_path = copy_db_to_temp(package)
    if not temp_path:
        print(f"[!] Failed to copy database from {get_cookie_db_path(package)}")
        print("[!] Make sure root is working and Roblox has been opened at least once")
        sys.exit(1)

    success, action = inject_cookie(temp_path, new_cookie)

    if not success:
        print(f"[!] Injection failed: {action}")
        try: os.remove(temp_path)
        except: pass
        sys.exit(1)

    copy_db_back(temp_path, package)
    try: os.remove(temp_path)
    except: pass

    print(f"[+] Cookie {action} successfully!")
    print("[+] Force close Roblox and reopen it.")

if __name__ == "__main__":
    main()
