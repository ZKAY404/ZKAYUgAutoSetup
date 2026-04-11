#!/data/data/com.termux/files/usr/bin/python
import subprocess
import sqlite3
import os
import sys

TEMP_DIR = "/data/data/com.termux/files/home"

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip(), result.stderr.strip()

def get_cookie_db_path(package):
    return f"/data/data/{package}/app_webview/Default/Cookies"

def create_empty_cookie_db(package):
    db_path = get_cookie_db_path(package)
    dir_path = os.path.dirname(db_path)

    # Create directories if not exist
    run_cmd(f"mkdir -p '{dir_path}'")
    run_cmd(f"chmod 777 '{dir_path}'")

    temp_path = os.path.join(TEMP_DIR, f"roblox_cookies_{package}.db")

    # Create a fresh Cookies sqlite db with correct schema
    conn = sqlite3.connect(temp_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cookies (
            creation_utc INTEGER NOT NULL UNIQUE PRIMARY KEY,
            host_key TEXT NOT NULL,
            top_frame_site_key TEXT NOT NULL,
            name TEXT NOT NULL,
            value TEXT NOT NULL,
            encrypted_value BLOB NOT NULL,
            path TEXT NOT NULL,
            expires_utc INTEGER NOT NULL,
            is_secure INTEGER NOT NULL,
            is_httponly INTEGER NOT NULL,
            last_access_utc INTEGER NOT NULL,
            has_expires INTEGER NOT NULL,
            is_persistent INTEGER NOT NULL,
            priority INTEGER NOT NULL,
            samesite INTEGER NOT NULL,
            source_scheme INTEGER NOT NULL,
            source_port INTEGER NOT NULL,
            is_same_party INTEGER NOT NULL,
            last_update_utc INTEGER NOT NULL DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT NOT NULL UNIQUE PRIMARY KEY,
            value LONGVARCHAR
        )
    """)
    cursor.execute("INSERT OR IGNORE INTO meta (key, value) VALUES ('version', '24')")
    conn.commit()
    conn.close()

    run_cmd(f"chmod 777 '{temp_path}'")
    print(f"[*] Created new Cookies database")
    return temp_path

def copy_db_to_temp(package):
    db_path = get_cookie_db_path(package)
    temp_path = os.path.join(TEMP_DIR, f"roblox_cookies_{package}.db")

    # Check if db exists
    out, _ = run_cmd(f"ls '{db_path}' 2>/dev/null")
    if not out:
        print(f"[!] Cookies file not found, creating new one...")
        return create_empty_cookie_db(package)

    run_cmd(f"cp '{db_path}' '{temp_path}'")
    run_cmd(f"chmod 777 '{temp_path}'")
    return temp_path if os.path.exists(temp_path) else None

def copy_db_back(temp_path, package):
    db_path = get_cookie_db_path(package)
    run_cmd(f"cp '{temp_path}' '{db_path}'")
    run_cmd(f"chmod 600 '{db_path}'")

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

def main():
    if len(sys.argv) != 3:
        print("Usage: python roblox_cookie.py <package> <cookie>")
        print("Example: python roblox_cookie.py com.roblox.client _|WARNING:-DO-NOT-SHARE...")
        sys.exit(1)

    package = sys.argv[1]
    new_cookie = sys.argv[2]

    print(f"[*] Package: {package}")

    temp_path = copy_db_to_temp(package)
    if not temp_path:
        print(f"[!] Failed to copy or create database")
        print("[!] Make sure root is working")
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
