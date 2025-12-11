#!/usr/bin/env python3
import os
import sys
import subprocess
import requests

def download_ca(ca_url: str, dest_path: str) -> None:
    print(f"Downloading CA certificate from {ca_url} …")
    resp = requests.get(ca_url, timeout=30)
    resp.raise_for_status()
    with open(dest_path, "wb") as f:
        f.write(resp.content)
    print(f"Saved CA certificate to {dest_path}")

def test_connection(url: str, ca_path: str) -> bool:
    print(f"Testing connection to {url} using CA {ca_path} …")
    try:
        resp = requests.get(url, verify=ca_path, timeout=30)
        print("Status code:", resp.status_code)
        return True
    except requests.exceptions.SSLError as e:
        print("SSL verification failed:", e, file=sys.stderr)
        return False
    except Exception as e:
        print("Error during connection:", e, file=sys.stderr)
        return False

def set_env_var_ca(ca_path: str) -> None:
    # Добавим REQUESTS_CA_BUNDLE в окружение и — при желании — в ~/.bashrc
    os.environ['REQUESTS_CA_BUNDLE'] = ca_path
    print(f"Set REQUESTS_CA_BUNDLE to {ca_path} for current process")
    bashrc = os.path.expanduser("~/.bashrc")
    line = f'export REQUESTS_CA_BUNDLE="{ca_path}"\n'
    try:
        with open(bashrc, "a") as f:
            f.write("\n# added by install_ca script\n" + line)
        print(f"Appended REQUESTS_CA_BUNDLE to {bashrc}")
    except Exception as e:
        print(f"Could not write to {bashrc}: {e}", file=sys.stderr)

def main():
    CA_URL = "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt"
    CA_FILENAME = "gigachat_ca.pem"
    ca_path = os.path.join(os.getcwd(), CA_FILENAME)

    print("=== Step 1: download CA certificate ===")
    try:
        download_ca(CA_URL, ca_path)
    except Exception as e:
        print("Failed to download CA certificate:", e, file=sys.stderr)
        sys.exit(1)

    print("\n=== Step 2: test HTTPS connection to GigaChat ===")
    GIGACHAT_URL = "https://gigachat.devices.sberbank.ru/api/v1/oauth"
    ok = test_connection(GIGACHAT_URL, ca_path)
    if not ok:
        print("❗ Connection test failed. Не удалось проверить SSL-соединение. Проверь CA или URL.", file=sys.stderr)
        sys.exit(1)

    print("\n✅ Connection test succeeded. CA сертификат подходит.")

    print("\n=== Step 3: configure environment variable for future requests ===")
    set_env_var_ca(ca_path)
    print("Теперь в этом shell (и при новом открытии терминала) Python requests будет доверять этому CA.")

    print("\nFinished. Можно запускать GigaChat-скрипты без дополнительных параметров verify.")

if __name__ == "__main__":
    main()
