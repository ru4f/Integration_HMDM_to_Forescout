#!/usr/bin/env python3
"""
Test script: Send HMDM message to a device matched by IP address.

Flow:
  1. Login to HMDM -> get JWT token
  2. POST /rest/private/devices/search -> get all devices
  3. Match .devices.items[].publicIp with target Forescout IP
  4. Use matched .devices.items[].number as deviceNumber
  5. POST /rest/plugins/messaging/private/send -> send message

Usage:
  python3 test_messaging_by_ip.py \
    --url https://srv.h-mdm.com \
    --username admin \
    --password YourPassword \
    --target-ip 192.168.1.100 \
    --message "Hello from Forescout!"

Or set environment variables:
  HMDM_URL, HMDM_USERNAME, HMDM_PASSWORD
"""

import argparse
import hashlib
import json
import os
import ssl
import sys
import urllib.request


def create_ssl_context():
    """Create a permissive SSL context (for self-signed certs in test environments)."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def hmdm_login(base_url, username, password, ssl_ctx=None):
    """Login to HMDM and return JWT token."""
    login_url = base_url.rstrip("/") + "/rest/public/jwt/login"

    # HMDM expects MD5-hashed password in uppercase
    md5_hash = hashlib.md5(password.encode("utf-8")).hexdigest().upper()

    body = json.dumps({
        "login": username,
        "password": md5_hash
    }).encode("utf-8")

    req = urllib.request.Request(
        login_url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST"
    )

    resp = urllib.request.urlopen(req, context=ssl_ctx)
    resp_json = json.loads(resp.read().decode("utf-8"))
    token = resp_json.get("id_token", "")

    if not token:
        raise RuntimeError("Login succeeded but no token returned. Response: {}".format(resp_json))

    print("[+] Login successful. Token: {}...".format(token[:40]))
    return token


def search_devices(base_url, token, ssl_ctx=None):
    """Search all devices via POST /rest/private/devices/search."""
    search_url = base_url.rstrip("/") + "/rest/private/devices/search"

    # Request body: get all devices (pageSize large enough)
    body = json.dumps({
        "pageSize": 1000,
        "pageNum": 1
    }).encode("utf-8")

    req = urllib.request.Request(
        search_url,
        data=body,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": "Bearer {}".format(token)
        },
        method="POST"
    )

    resp = urllib.request.urlopen(req, context=ssl_ctx)
    resp_json = json.loads(resp.read().decode("utf-8"))

    # Response structure: { "status": "OK", "data": { "items": [...], "totalItemsCount": N } }
    if resp_json.get("status") != "OK":
        raise RuntimeError("Device search failed. Response: {}".format(json.dumps(resp_json, indent=2)))

    items = resp_json.get("data", {}).get("devices", {}).get("items", [])
    print("[+] Found {} device(s) in HMDM.".format(len(items)))
    return items


def find_device_by_ip(devices, target_ip):
    """Find a device whose publicIp matches the target IP."""
    print("\n[*] Searching for device with publicIp = '{}'...".format(target_ip))
    print("-" * 80)
    print("{:<5} {:<25} {:<20} {:<30}".format("#", "Device Number", "Public IP", "Description"))
    print("-" * 80)

    matched_device = None
    for i, dev in enumerate(devices):
        number = dev.get("number", "N/A")
        public_ip = dev.get("publicIp", "N/A")
        description = dev.get("description", "")[:30] if dev.get("description") else ""

        marker = ""
        if public_ip and public_ip.strip() == target_ip.strip():
            matched_device = dev
            marker = " <-- MATCH"

        print("{:<5} {:<25} {:<20} {:<30}{}".format(
            i + 1, number, public_ip or "(none)", description, marker
        ))

    print("-" * 80)

    if not matched_device:
        print("\n[!] No device found with publicIp matching '{}'.".format(target_ip))
        return None

    print("\n[+] Matched device: number='{}', publicIp='{}'".format(
        matched_device.get("number"), matched_device.get("publicIp")
    ))
    return matched_device


def send_message(base_url, token, device_number, message, ssl_ctx=None):
    """Send a message to a device via HMDM Messaging Plugin."""
    send_url = base_url.rstrip("/") + "/rest/plugins/messaging/private/send"

    msg_body = {
        "scope": "device",
        "deviceNumber": device_number,
        "groupId": 0,
        "configurationId": 0,
        "message": message
    }

    body = json.dumps(msg_body).encode("utf-8")

    print("\n[*] Sending message to device '{}'...".format(device_number))
    print("    Scope: device")
    print("    Message: {}".format(message[:100]))
    print("    Request body: {}".format(json.dumps(msg_body, indent=2)))

    req = urllib.request.Request(
        send_url,
        data=body,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": "Bearer {}".format(token)
        },
        method="POST"
    )

    resp = urllib.request.urlopen(req, context=ssl_ctx)
    resp_code = resp.getcode()
    resp_body = resp.read().decode("utf-8")
    resp_json = json.loads(resp_body)

    print("\n[*] Response (HTTP {}):".format(resp_code))
    print(json.dumps(resp_json, indent=2))

    status = resp_json.get("status", "UNKNOWN")
    if status == "OK":
        print("\n[+] SUCCESS: Message sent to device '{}'.".format(device_number))
    else:
        print("\n[!] FAILED: Status='{}', Message='{}'".format(
            status, resp_json.get("message", "N/A")
        ))

    return resp_json


def main():
    parser = argparse.ArgumentParser(
        description="Send HMDM message to a device matched by IP address (Forescout integration test)"
    )
    parser.add_argument("--url", default=os.environ.get("HMDM_URL", ""),
                        help="HMDM Server URL (e.g. https://srv.h-mdm.com)")
    parser.add_argument("--username", default=os.environ.get("HMDM_USERNAME", ""),
                        help="HMDM admin username")
    parser.add_argument("--password", default=os.environ.get("HMDM_PASSWORD", ""),
                        help="HMDM admin password (plain text)")
    parser.add_argument("--target-ip", required=True,
                        help="Forescout device IP to match against HMDM publicIp")
    parser.add_argument("--message", required=True,
                        help="Message content to send")
    parser.add_argument("--insecure", action="store_true",
                        help="Disable SSL certificate verification")
    parser.add_argument("--list-only", action="store_true",
                        help="Only list devices, do not send a message")

    args = parser.parse_args()

    if not args.url or not args.username or not args.password:
        print("[!] Error: --url, --username, --password are required.")
        print("    Or set HMDM_URL, HMDM_USERNAME, HMDM_PASSWORD environment variables.")
        sys.exit(1)

    ssl_ctx = create_ssl_context() if args.insecure else None

    print("=" * 80)
    print("HMDM Messaging Test - Match Device by IP")
    print("=" * 80)
    print("Server:    {}".format(args.url))
    print("Username:  {}".format(args.username))
    print("Target IP: {}".format(args.target_ip))
    print("Message:   {}".format(args.message[:50]))
    print("SSL:       {}".format("insecure (no verify)" if args.insecure else "default"))
    print("=" * 80)

    # Step 1: Login
    print("\n--- Step 1: Login ---")
    token = hmdm_login(args.url, args.username, args.password, ssl_ctx)

    # Step 2: Search devices
    print("\n--- Step 2: Search devices ---")
    devices = search_devices(args.url, token, ssl_ctx)

    # Step 3: Find device by IP
    print("\n--- Step 3: Match device by IP ---")
    matched = find_device_by_ip(devices, args.target_ip)

    if args.list_only:
        print("\n[*] --list-only mode. Skipping message send.")
        sys.exit(0)

    if not matched:
        print("\n[!] Cannot send message: no device matched the target IP.")
        sys.exit(1)

    device_number = matched.get("number", "")
    if not device_number:
        print("[!] Matched device has no 'number' field!")
        sys.exit(1)

    # Step 4: Send message
    print("\n--- Step 4: Send message ---")
    send_message(args.url, token, device_number, args.message, ssl_ctx)

    print("\n" + "=" * 80)
    print("Done!")
    print("=" * 80)


if __name__ == "__main__":
    main()
