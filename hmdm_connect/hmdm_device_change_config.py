"""
HMDM Device Change Configuration Action for Forescout eyeExtend Connect
Updates device configuration via HMDM Device PUT API (bulk config update mode).

Flow:
  1. Get host IP from Forescout (params["ip"])
  2. Call POST /rest/private/devices/search to get all devices
  3. Match device.publicIp == Forescout host IP to get device id and number
  4. Parse the target configuration ID parameter (connect_hmdm_config_id)
  5. Call PUT /rest/private/devices with JSON body containing ids and configurationId

Parameters:
  - connect_hmdm_config_id: integer/string (The target configuration ID in HMDM)
"""

import json
import urllib.request
import logging

# CONFIGURATION
url = params.get("connect_hmdm_url")                          # HMDM Server URL
token = params.get("connect_authorization_token")              # JWT token (auto-managed by authorization script)

# ACTION PARAMETERS
config_id_param = params.get("connect_hmdm_config_id")

# HOST IP from Forescout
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
    elif config_id_param is None or str(config_id_param).strip() == "":
        response["succeeded"] = False
        response["result_msg"] = "Missing required action parameter: Configuration ID."
    else:
        # Convert configuration ID to integer
        try:
            target_config_id = int(config_id_param)
        except ValueError:
            response["succeeded"] = False
            response["result_msg"] = "Invalid Configuration ID format. Expected an integer, got: {}".format(config_id_param)
            raise

        # --- Step 1: Search devices in HMDM to find the ID ---
        search_url = url.rstrip("/") + "/rest/private/devices/search"

        search_body = json.dumps({
            "pageSize": 1000,
            "pageNum": 1
        }).encode("utf-8")

        logging.info("HMDM Change Config: Searching devices to match Forescout IP '{}'".format(forescout_ip))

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
                devices_data = search_json.get("data", {})
                if "devices" in devices_data:
                    devices = devices_data["devices"].get("items", [])
                else:
                    devices = devices_data.get("items", [])

                logging.info("HMDM Change Config: Found {} device(s), matching against IP '{}'".format(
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
                        "No HMDM device found with publicIp matching Forescout host IP '{}'."
                    ).format(forescout_ip)
                    logging.warning("HMDM Change Config: No device matched IP '{}'".format(forescout_ip))
                else:
                    device_id = matched_device.get("id")
                    device_number = matched_device.get("number", "N/A")
                    old_config_id = matched_device.get("configurationId")

                    if device_id is None:
                        response["succeeded"] = False
                        response["result_msg"] = "Matched device '{}' has no 'id' field.".format(device_number)
                    elif old_config_id == target_config_id:
                        response["succeeded"] = True
                        response["result_msg"] = "Device '{}' is already assigned to Configuration ID {}.".format(
                            device_number, target_config_id
                        )
                        logging.info("HMDM Change Config: Configuration already set to {}".format(target_config_id))
                    else:
                        # --- Step 3: Send Change Config PUT Request ---
                        logging.info("HMDM Change Config: Matched IP '{}' -> ID '{}', Old Config ID={}, New Config ID={}".format(
                            forescout_ip, device_id, old_config_id, target_config_id
                        ))

                        update_url = url.rstrip("/") + "/rest/private/devices"

                        # Bulk update format using ids list to safely change configurationId without overwriting other details
                        update_body = {
                            "ids": [device_id],
                            "configurationId": target_config_id
                        }

                        update_data = json.dumps(update_body).encode("utf-8")

                        update_req = urllib.request.Request(
                            update_url,
                            data=update_data,
                            headers={
                                "Content-Type": "application/json; charset=utf-8",
                                "Authorization": "Bearer {}".format(token)
                            },
                            method="PUT"
                        )

                        if ssl_ctx is not None:
                            update_resp = urllib.request.urlopen(update_req, context=ssl_ctx)
                        else:
                            update_resp = urllib.request.urlopen(update_req)

                        update_code = update_resp.getcode()
                        update_body_resp = update_resp.read().decode("utf-8")

                        if update_code == 200:
                            update_json = json.loads(update_body_resp)
                            status = update_json.get("status", "UNKNOWN")
                            message = update_json.get("message", "")

                            if status == "OK":
                                response["succeeded"] = True
                                response["result_msg"] = (
                                    "Configuration ID updated successfully from {} to {} for device '{}' (ID: {}). Status: {}"
                                ).format(old_config_id, target_config_id, device_number, device_id, status)
                                logging.info("HMDM Change Config: Success. deviceNumber={}, newConfigId={}".format(
                                    device_number, target_config_id
                                ))
                            else:
                                response["succeeded"] = False
                                response["result_msg"] = (
                                    "Configuration update failed. Status: {}, Message: {}"
                                ).format(status, message if message else "N/A")
                                logging.warning("HMDM Change Config: status={}, message={}".format(status, message))
                        else:
                            response["succeeded"] = False
                            response["result_msg"] = "Configuration update request failed. HTTP status: {}".format(update_code)
                            logging.error("HMDM Change Config: HTTP error {}".format(update_code))

except ValueError:
    # Already set response succeeded to False and error message
    pass
except Exception as e:
    response["succeeded"] = False
    response["result_msg"] = "Could not update device configuration. Error: {}".format(str(e))
    logging.error("HMDM Change Config: Exception - {}".format(str(e)))
