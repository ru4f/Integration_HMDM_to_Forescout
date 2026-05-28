#!/usr/bin/env python3
"""
HMDM Messaging Debug Script
Kiểm tra từng bước: Login → Search Devices → Match IP → Send Message
Hiển thị đầy đủ request/response để debug.

Usage:
  python3 debug_messaging.py \
    --url https://srv.h-mdm.com \
    --username admin \
    --password YourPassword \
    --target-ip 192.168.1.100 \
    --message "Test message"
"""

import argparse
import hashlib
import json
import os
import ssl
import sys
import urllib.request
import urllib.error


def ssl_ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def do_request(label, url, method, headers, body=None, ctx=None):
    """Gửi HTTP request và in chi tiết request/response."""
    print("\n" + "=" * 80)
    print("[REQUEST] {}".format(label))
    print("=" * 80)
    print("  Method:  {}".format(method))
    print("  URL:     {}".format(url))
    print("  Headers:")
    for k, v in headers.items():
        if k == "Authorization":
            print("    {}: Bearer {}...".format(k, v.replace("Bearer ", "")[:30]))
        else:
            print("    {}: {}".format(k, v))
    if body:
        print("  Body:")
        try:
            print("    {}".format(json.dumps(json.loads(body), indent=4, ensure_ascii=False)))
        except Exception:
            print("    {}".format(body))

    req = urllib.request.Request(url, data=body, headers=headers, method=method)

    try:
        resp = urllib.request.urlopen(req, context=ctx)
        code = resp.getcode()
        resp_body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        code = e.code
        resp_body = e.read().decode("utf-8")

    print("\n" + "-" * 80)
    print("[RESPONSE]")
    print("-" * 80)
    print("  HTTP Status: {}".format(code))
    print("  Body:")
    try:
        resp_json = json.loads(resp_body)
        print("    {}".format(json.dumps(resp_json, indent=4, ensure_ascii=False)))
    except Exception:
        print("    {}".format(resp_body[:2000]))
        resp_json = None

    return code, resp_json, resp_body


def main():
    parser = argparse.ArgumentParser(description="HMDM Messaging Debug Script")
    parser.add_argument("--url", required=True, help="HMDM Server URL")
    parser.add_argument("--username", required=True, help="HMDM admin username")
    parser.add_argument("--password", required=True, help="HMDM admin password (plain text)")
    parser.add_argument("--target-ip", default="", help="Forescout device IP to match (empty = list all)")
    parser.add_argument("--message", default="Debug test message", help="Message to send")
    parser.add_argument("--device-number", default="", help="Skip IP matching, send directly to this device number")

    args = parser.parse_args()
    ctx = ssl_ctx()
    base = args.url.rstrip("/")

    print("\n" + "#" * 80)
    print("  HMDM MESSAGING DEBUG")
    print("#" * 80)
    print("  Server:        {}".format(base))
    print("  Username:      {}".format(args.username))
    print("  Target IP:     {}".format(args.target_ip if args.target_ip else "(list all)"))
    print("  Device Number: {}".format(args.device_number if args.device_number else "(auto from IP)"))
    print("  Message:       {}".format(args.message))

    # ==========================================
    # STEP 1: LOGIN
    # ==========================================
    print("\n\n" + "█" * 80)
    print("  STEP 1: LOGIN")
    print("█" * 80)

    md5_pass = hashlib.md5(args.password.encode("utf-8")).hexdigest().upper()
    print("  Password MD5 (uppercase): {}".format(md5_pass))

    code, resp_json, _ = do_request(
        "Login",
        base + "/rest/public/jwt/login",
        "POST",
        {"Content-Type": "application/json; charset=utf-8"},
        json.dumps({"login": args.username, "password": md5_pass}).encode("utf-8"),
        ctx
    )

    if code != 200 or not resp_json:
        print("\n[FAIL] Login failed! Cannot continue.")
        sys.exit(1)

    token = resp_json.get("id_token", "")
    if not token:
        print("\n[FAIL] No id_token in response! Cannot continue.")
        sys.exit(1)

    print("\n[OK] Token: {}...".format(token[:50]))

    auth_header = {"Content-Type": "application/json; charset=utf-8", "Authorization": "Bearer {}".format(token)}

    # ==========================================
    # STEP 2: SEARCH DEVICES
    # ==========================================
    print("\n\n" + "█" * 80)
    print("  STEP 2: SEARCH DEVICES")
    print("█" * 80)

    code, resp_json, _ = do_request(
        "Search Devices",
        base + "/rest/private/devices/search",
        "POST",
        auth_header,
        json.dumps({"pageSize": 1000, "pageNum": 1}).encode("utf-8"),
        ctx
    )

    if code != 200 or not resp_json:
        print("\n[FAIL] Device search failed!")
        sys.exit(1)

    if resp_json.get("status") != "OK":
        print("\n[FAIL] API status not OK!")
        sys.exit(1)

    devices = resp_json.get("data", {}).get("devices", {}).get("items", [])
    total = resp_json.get("data", {}).get("devices", {}).get("totalItemsCount", 0)
    print("\n[OK] Found {} device(s) (total: {})".format(len(devices), total))

    # ==========================================
    # STEP 3: LIST DEVICES & MATCH IP
    # ==========================================
    print("\n\n" + "█" * 80)
    print("  STEP 3: DEVICE LIST & IP MATCHING")
    print("█" * 80)

    print("\n{:<5} {:<25} {:<20} {:<15} {:<20}".format(
        "#", "number", "publicIp", "id", "description"
    ))
    print("-" * 85)

    matched = None
    for i, dev in enumerate(devices):
        num = dev.get("number", "")
        ip = dev.get("publicIp", "") or "(none)"
        did = dev.get("id", "")
        desc = (dev.get("description", "") or "")[:20]
        marker = ""

        if args.target_ip and ip.strip() == args.target_ip.strip():
            matched = dev
            marker = " <== MATCH"

        print("{:<5} {:<25} {:<20} {:<15} {:<20}{}".format(
            i + 1, num, ip, did, desc, marker
        ))

    print("-" * 85)

    # Determine device number to send to
    device_number = args.device_number
    if not device_number:
        if matched:
            device_number = matched.get("number", "")
            print("\n[OK] Matched IP '{}' -> deviceNumber '{}'".format(
                args.target_ip, device_number
            ))
        elif args.target_ip:
            print("\n[FAIL] No device found with publicIp matching '{}'".format(args.target_ip))
            print("\n[TIP] Kiểm tra:")
            print("  1. Điện thoại đã kết nối và sync với HMDM chưa?")
            print("  2. publicIp trên HMDM có đúng là IP nội bộ không? (hay là IP NAT)")
            print("  3. IP trên Forescout có đúng với publicIp không?")
            print("\n[TIP] Thử gửi trực tiếp bằng --device-number:")
            if devices:
                print("  python3 debug_messaging.py --url {} --username {} --password *** --device-number '{}' --message '{}'".format(
                    args.url, args.username, devices[0].get("number", "???"), args.message
                ))
            sys.exit(1)
        else:
            print("\n[INFO] Không có --target-ip, chỉ liệt kê devices.")
            sys.exit(0)

    if not device_number:
        print("\n[FAIL] deviceNumber rỗng!")
        sys.exit(1)

    # ==========================================
    # STEP 4: SEND MESSAGE
    # ==========================================
    print("\n\n" + "█" * 80)
    print("  STEP 4: SEND MESSAGE")
    print("█" * 80)

    send_body = {
        "scope": "device",
        "deviceNumber": device_number,
        "message": args.message
    }

    code, resp_json, _ = do_request(
        "Send Message",
        base + "/rest/plugins/messaging/private/send",
        "POST",
        auth_header,
        json.dumps(send_body).encode("utf-8"),
        ctx
    )

    if code == 200 and resp_json:
        status = resp_json.get("status", "UNKNOWN")
        msg = resp_json.get("message", "")
        if status == "OK":
            print("\n[OK] Message sent successfully!")
        else:
            print("\n[FAIL] status='{}', message='{}'".format(status, msg))
            print("\n[DEBUG] Possible issues:")
            print("  1. User '{}' không có permission 'plugin_messaging_send'".format(args.username))
            print("  2. deviceNumber '{}' không tồn tại hoặc không thuộc customer này".format(device_number))
            print("  3. Messaging plugin chưa được enable trên server")
    else:
        print("\n[FAIL] HTTP {}".format(code))

    # ==========================================
    # STEP 5: VERIFY - CHECK MESSAGES ON SERVER
    # ==========================================
    print("\n\n" + "█" * 80)
    print("  STEP 5: VERIFY - CHECK MESSAGES ON SERVER")
    print("█" * 80)

    search_msg_body = {
        "pageNum": 1,
        "pageSize": 10,
        "deviceFilter": device_number
    }

    code, resp_json, _ = do_request(
        "Search Messages (verify)",
        base + "/rest/plugins/messaging/private/search",
        "POST",
        auth_header,
        json.dumps(search_msg_body).encode("utf-8"),
        ctx
    )

    if code == 200 and resp_json and resp_json.get("status") == "OK":
        messages = resp_json.get("data", {}).get("items", [])
        total_msgs = resp_json.get("data", {}).get("totalItemsCount", 0)
        print("\n[OK] Found {} message(s) for device '{}'".format(total_msgs, device_number))
        if messages:
            print("\nLatest messages:")
            print("{:<8} {:<40} {:<15} {:<10}".format("ID", "Message", "Timestamp", "Status"))
            print("-" * 75)
            for m in messages[:5]:
                print("{:<8} {:<40} {:<15} {:<10}".format(
                    m.get("id", ""),
                    (m.get("message", "") or "")[:38],
                    str(m.get("ts", ""))[:13],
                    m.get("status", "")
                ))
        else:
            print("\n[WARNING] Không có message nào trong database!")
            print("  -> API send trả về OK nhưng message không được lưu?")
            print("  -> Kiểm tra server log để xem lỗi chi tiết")
    else:
        print("\n[WARNING] Không thể verify messages. Có thể messaging plugin chưa cài.")

    print("\n\n" + "#" * 80)
    print("  DEBUG COMPLETE")
    print("#" * 80)


if __name__ == "__main__":
    main()
