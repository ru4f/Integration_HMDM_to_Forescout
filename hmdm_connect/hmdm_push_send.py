"""
HMDM Messaging Send Action for Forescout eyeExtend Connect
Sends a message to a device via HMDM Messaging Plugin API.

Flow:
  1. Get the host IP from Forescout (params["ip"])
  2. Call POST /rest/private/devices/search to get all devices
  3. Match device.publicIp == Forescout host IP
  4. Use matched device.number as deviceNumber
  5. Send message via POST /rest/plugins/messaging/private/send

Auth: Bearer Token (JWT) — managed by hmdm_authorization.py
Scope: device (hardcoded)
groupId: 0 (default)
configurationId: 0 (default)
"""

import json
import urllib.request
import logging

# CONFIGURATION
url = params.get("connect_hmdm_url")                          # HMDM Server URL
token = params.get("connect_authorization_token")              # JWT token (auto-managed by authorization script)

# ACTION PARAMETERS
message_text = params.get("connect_hmdm_message", "")         # Message content (user input)

# HOST IP from Forescout (auto-provided by framework when action is triggered on a host)
forescout_ip = params.get("ip", "")

response = {}

try:
    # --- Validate required fields ---
    if not url:
        response["succeeded"] = False
        response["result_msg"] = "Missing required server configuration: URL."
    elif not token:
        response["succeeded"] = False
        response["result_msg"] = "No authorization token available. Check server connection and credentials."
    elif not forescout_ip:
        response["succeeded"] = False
        response["result_msg"] = "No host IP available. This action must be run on a host with an IP address."
    elif not message_text:
        response["succeeded"] = False
        response["result_msg"] = "Missing required action parameter: Message."
    else:
        # --- Step 1: Search all devices in HMDM ---
        search_url = url.rstrip("/") + "/rest/private/devices/search"

        search_body = json.dumps({
            "pageSize": 1000,
            "pageNum": 1
        }).encode("utf-8")

        logging.info("HMDM Messaging: Searching devices to match Forescout IP '{}'".format(forescout_ip))

        search_req = urllib.request.Request(
            search_url,
            data=search_body,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": "Bearer {}".format(token)
            },
            method="POST"
        )

        ssl_ctx = globals().get("ssl_context")
        if ssl_ctx is not None:
            search_resp = urllib.request.urlopen(search_req, context=ssl_ctx)
        else:
            search_resp = urllib.request.urlopen(search_req)

        search_code = search_resp.getcode()
        search_body_resp = search_resp.read().decode("utf-8")

        if search_code != 200:
            response["succeeded"] = False
            response["result_msg"] = "Device search failed. HTTP status: {}".format(search_code)
        else:
            search_json = json.loads(search_body_resp)

            if search_json.get("status") != "OK":
                response["succeeded"] = False
                response["result_msg"] = "Device search API error. Status: {}, Message: {}".format(
                    search_json.get("status", "UNKNOWN"),
                    search_json.get("message", "N/A")
                )
            else:
                devices = search_json.get("data", {}).get("devices", {}).get("items", [])
                logging.info("HMDM Messaging: Found {} device(s), matching against IP '{}'".format(
                    len(devices), forescout_ip
                ))

                # --- Step 2: Match publicIp with Forescout IP ---
                matched_device = None
                for dev in devices:
                    public_ip = dev.get("publicIp", "")
                    if public_ip and public_ip.strip() == forescout_ip.strip():
                        matched_device = dev
                        break

                if not matched_device:
                    response["succeeded"] = False
                    response["result_msg"] = (
                        "No HMDM device found with publicIp matching Forescout host IP '{}'. "
                        "Searched {} device(s)."
                    ).format(forescout_ip, len(devices))
                    logging.warning("HMDM Messaging: No device matched IP '{}'".format(forescout_ip))
                else:
                    device_number = matched_device.get("number", "")
                    if not device_number:
                        response["succeeded"] = False
                        response["result_msg"] = "Matched device has no 'number' field. Device ID: {}".format(
                            matched_device.get("id", "N/A")
                        )
                    else:
                        # --- Step 3: Send message ---
                        logging.info("HMDM Messaging: Matched IP '{}' -> deviceNumber '{}'".format(
                            forescout_ip, device_number
                        ))

                        send_url = url.rstrip("/") + "/rest/plugins/messaging/private/send"

                        msg_body = {
                            "scope": "device",
                            "deviceNumber": device_number,
                            "groupId": 0,
                            "configurationId": 0,
                            "message": message_text
                        }

                        send_data = json.dumps(msg_body).encode("utf-8")

                        logging.info("HMDM Messaging: Sending to deviceNumber='{}', message='{}'".format(
                            device_number, message_text[:50]
                        ))
                        logging.debug("HMDM Messaging: Request body: {}".format(msg_body))

                        send_req = urllib.request.Request(
                            send_url,
                            data=send_data,
                            headers={
                                "Content-Type": "application/json; charset=utf-8",
                                "Authorization": "Bearer {}".format(token)
                            },
                            method="POST"
                        )

                        ssl_ctx = globals().get("ssl_context")
                        if ssl_ctx is not None:
                            send_resp = urllib.request.urlopen(send_req, context=ssl_ctx)
                        else:
                            send_resp = urllib.request.urlopen(send_req)

                        send_code = send_resp.getcode()
                        send_body_resp = send_resp.read().decode("utf-8")

                        if send_code == 200:
                            send_json = json.loads(send_body_resp)
                            status = send_json.get("status", "UNKNOWN")
                            message = send_json.get("message", "")

                            if status == "OK":
                                response["succeeded"] = True
                                response["result_msg"] = (
                                    "Message sent successfully to device '{}' (IP: {}). "
                                    "Status: {}"
                                ).format(device_number, forescout_ip, status)
                                logging.info("HMDM Messaging: Success. deviceNumber={}, IP={}".format(
                                    device_number, forescout_ip
                                ))
                            else:
                                response["succeeded"] = False
                                response["result_msg"] = (
                                    "Message send failed for device '{}'. Status: {}, Message: {}"
                                ).format(device_number, status, message if message else "N/A")
                                logging.warning("HMDM Messaging: status={}, message={}".format(status, message))
                        else:
                            response["succeeded"] = False
                            response["result_msg"] = "Message send request failed. HTTP status: {}".format(send_code)
                            logging.error("HMDM Messaging: HTTP error {}".format(send_code))

except Exception as e:
    response["succeeded"] = False
    response["result_msg"] = "Could not send message. Error: {}".format(str(e))
    logging.error("HMDM Messaging: Exception - {}".format(str(e)))
