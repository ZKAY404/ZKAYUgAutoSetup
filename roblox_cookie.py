#!/data/data/com.termux/files/usr/bin/python
import subprocess
import sqlite3
import os

TEMP_DIR = "/data/data/com.termux/files/home"

def run_cmd(cmd):
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True
    )
    return result.stdout.strip(), result.stderr.strip()

def get_roblox_packages():
    out, err = run_cmd("/system/bin/pm list packages | grep com.roblox")
    packages = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("package:"):
            packages.append(line.replace("package:", "").strip())
    return packages

def get_cookie_db_path(package):
    return f"/data/data/{package}/app_webview/Default/Cookies"

def copy_db_to_temp(package):
    db_path = get_cookie_db_path(package)
    temp_path = os.path.join(TEMP_DIR, f"roblox_cookies_{package}.db")

    run_cmd(f"cp '{db_path}' '{temp_path}'")
    run_cmd(f"chmod 777 '{temp_path}'")

    return temp_path if os.path.exists(temp_path) else None

def copy_db_back(temp_path, package):
    db_path = get_cookie_db_path(package)
    run_cmd(f"cp '{temp_path}' '{db_path}'")
    run_cmd(f"chmod 600 '{db_path}'")
    return True

def get_current_cookie(temp_path):
    try:
        conn = sqlite3.connect(temp_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT value FROM cookies WHERE name='.ROBLOSECURITY'"
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            val = row[0]
            return val[:30] + "..." if len(val) > 30 else val
        return None
    except Exception:
        return None

def inject_cookie(temp_path, new_cookie):
    try:
        conn = sqlite3.connect(temp_path)
        cursor = conn.cursor()

        # get existing columns automatically
        cursor.execute("PRAGMA table_info(cookies)")
        columns_info = cursor.fetchall()
        existing_cols = [row[1] for row in columns_info]

        # check if cookie already exists
        cursor.execute(
            "SELECT COUNT(*) FROM cookies WHERE name='.ROBLOSECURITY'"
        )
        count = cursor.fetchone()[0]

        now = 13379330488164366
        expire = 13448645252000000

        if count > 0:
            updates = []
            values = []

            if "value" in existing_cols:
                updates.append("value=?")
                values.append(new_cookie)

            if "encrypted_value" in existing_cols:
                updates.append("encrypted_value=?")
                values.append(b"")

            if "last_access_utc" in existing_cols:
                updates.append("last_access_utc=?")
                values.append(now)

            values.append(".ROBLOSECURITY")

            sql = f"""
                UPDATE cookies
                SET {', '.join(updates)}
                WHERE name=?
            """

            cursor.execute(sql, values)
            action = "updated"

        else:
            # default values for possible columns
            default_data = {
                "creation_utc": now,
                "top_frame_site_key": "",
                "host_key": ".roblox.com",
                "name": ".ROBLOSECURITY",
                "value": new_cookie,
                "encrypted_value": b"",
                "path": "/",
                "expires_utc": expire,
                "is_secure": 1,
                "is_httponly": 1,
                "last_access_utc": now,
                "has_expires": 1,
                "is_persistent": 1,
                "priority": 1,
                "samesite": -1,
                "source_scheme": 2,
                "source_port": 443,
                "is_same_party": 0
            }

            cols = []
            vals = []

            for col in existing_cols:
                if col in default_data:
                    cols.append(col)
                    vals.append(default_data[col])

            placeholders = ", ".join(["?"] * len(cols))

            sql = f"""
                INSERT INTO cookies ({', '.join(cols)})
                VALUES ({placeholders})
            """

            cursor.execute(sql, vals)
            action = "added"

        conn.commit()
        conn.close()

        return True, action

    except Exception as e:
        return False, str(e)

def show_main_menu(packages):
    print("\n" + "=" * 50)
    print("   Roblox Cookie Injector for Termux (Root)")
    print("=" * 50)
    print("  Press 0 to exit")
    print("-" * 50)

    for i, pkg in enumerate(packages, 1):
        print(f"  {i}. {pkg}")
    print()

def inject_flow(selected):
    print(f"\n[*] Selected: {selected}")
    print("[*] Copying cookie database...")

    temp_path = copy_db_to_temp(selected)

    if not temp_path:
        print("[!] Failed to copy database.")
        input("Press Enter...")
        return

    print("[+] Database copied successfully!")

    current = get_current_cookie(temp_path)
    if current:
        print(f"[*] Current cookie: {current}")
    else:
        print("[*] No existing cookie found")

    print("\nEnter your .ROBLOSECURITY cookie:")
    new_cookie = input("> ").strip()

    if not new_cookie:
        print("[!] No cookie entered")
        return

    print("[*] Injecting cookie...")
    success, action = inject_cookie(temp_path, new_cookie)

    if not success:
        print(f"[!] Failed: {action}")
        return

    print(f"[+] Cookie {action}")
    copy_db_back(temp_path, selected)

    print("[+] Successfully written back!")
    print("Force close Roblox and reopen it.")

def main():
    print("[*] Searching Roblox packages...")
    packages = get_roblox_packages()

    if not packages:
        print("[!] No Roblox packages found")
        return

    while True:
        show_main_menu(packages)

        try:
            choice = int(input("Select package (0 exit): "))
        except ValueError:
            print("[!] Invalid number")
            continue

        if choice == 0:
            print("[+] Goodbye")
            break

        if 1 <= choice <= len(packages):
            inject_flow(packages[choice - 1])

if __name__ == "__main__":
    main()