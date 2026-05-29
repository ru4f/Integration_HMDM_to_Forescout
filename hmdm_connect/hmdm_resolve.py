"""
HMDM Properties Resolve Script for Forescout eyeExtend Connect
Resolves device properties for an endpoint based on its IP address.

API Endpoints:
  - POST /rest/private/devices/search to match IP and get device number.
  - GET /rest/plugins/deviceinfo/deviceinfo/private/{deviceNumber} to get detailed info.
"""

import json
import urllib.request
import logging

# Fallback for manual testing outside Forescout
if "params" not in globals():
    params = {
        "connect_hmdm_url": "http://10.10.10.200:8080",
        "connect_authorization_token": "YOUR_TOKEN_HERE",
        "ip": "192.168.88.6"
    }

# CONFIGURATION
url = params.get("connect_hmdm_url")
token = params.get("connect_authorization_token")
forescout_ip = params.get("ip", "")

response = {}

try:
    if not url:
        response["error"] = "Missing required server configuration: URL."
    elif not token:
        response["error"] = "No authorization token available."
    elif not forescout_ip:
        response["error"] = "No host IP available for resolving properties."
    else:
        # Step 1: Search all devices in HMDM to match IP and get deviceNumber
        search_url = url.rstrip("/") + "/rest/private/devices/search"
        logging.info("HMDM Resolve: Searching devices to resolve IP '{}'".format(forescout_ip))

        search_body = json.dumps({
            "pageSize": 1000,
            "pageNum": 1
        }).encode("utf-8")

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
            response["error"] = "Device search failed. HTTP status: {}".format(search_code)
        else:
            search_json = json.loads(search_body_resp)

            if search_json.get("status") != "OK":
                response["error"] = "Device search API error: {}".format(search_json.get("message", "N/A"))
            else:
                devices_view = search_json.get("data", {})
                devices_list = []
                if "devices" in devices_view:
                    devices_list = devices_view["devices"].get("items", [])
                else:
                    devices_list = devices_view.get("items", [])

                # Match device by publicIp
                matched_device = None
                for dev in devices_list:
                    public_ip = dev.get("publicIp", "")
                    if public_ip and public_ip.strip() == forescout_ip.strip():
                        matched_device = dev
                        break

                if not matched_device:
                    response["error"] = "No device found in HMDM matching IP '{}'.".format(forescout_ip)
                    logging.warning("HMDM Resolve: No device matched IP '{}'".format(forescout_ip))
                else:
                    device_number = matched_device.get("number", "")
                    configuration_id = matched_device.get("configurationId")

                    if not device_number:
                        response["error"] = "Matched device has no device number."
                    else:
                        # Step 2: Fetch detailed info from the Device Info plugin API
                        detail_url = url.rstrip("/") + "/rest/plugins/deviceinfo/deviceinfo/private/{}".format(device_number)
                        logging.info("HMDM Resolve: Fetching details for device '{}' from {}".format(device_number, detail_url))

                        detail_req = urllib.request.Request(
                            detail_url,
                            headers={
                                "Content-Type": "application/json; charset=utf-8",
                                "Authorization": "Bearer {}".format(token)
                            },
                            method="GET"
                        )

                        ssl_ctx = globals().get("ssl_context")
                        if ssl_ctx is not None:
                            detail_resp = urllib.request.urlopen(detail_req, context=ssl_ctx)
                        else:
                            detail_resp = urllib.request.urlopen(detail_req)

                        detail_code = detail_resp.getcode()
                        detail_body_resp = detail_resp.read().decode("utf-8")

                        if detail_code != 200:
                            response["error"] = "Failed to fetch detailed device info. HTTP status: {}".format(detail_code)
                        else:
                            detail_json = json.loads(detail_body_resp)

                            # Support both wrapped and unwrapped API responses
                            if isinstance(detail_json, dict) and detail_json.get("status") == "OK" and "data" in detail_json:
                                detail_data = detail_json.get("data", {})
                            else:
                                detail_data = detail_json

                            # Extract group names from groups lookup list (supporting fallback to search results)
                            groups = detail_data.get("groups") or matched_device.get("groups", [])
                            group_names = [g.get("name", "") for g in groups if isinstance(g, dict) and g.get("name")]
                            group_string = ", ".join(group_names)

                            # Extract application names from applications list (supporting both API formats)
                            apps_list = detail_data.get("applications", [])
                            app_names = []
                            if isinstance(apps_list, list):
                                for app in apps_list:
                                    if isinstance(app, dict):
                                        name = app.get("applicationName") or app.get("name")
                                        if name:
                                            app_names.append(name)

                            # Step 3: Fetch configuration details to get configuration name
                            config_name = ""
                            if configuration_id is not None:
                                config_url = url.rstrip("/") + "/rest/private/configurations/{}".format(configuration_id)
                                logging.info("HMDM Resolve: Fetching configuration details from {}".format(config_url))

                                config_req = urllib.request.Request(
                                    config_url,
                                    headers={
                                        "Content-Type": "application/json; charset=utf-8",
                                        "Authorization": "Bearer {}".format(token)
                                    },
                                    method="GET"
                                )

                                try:
                                    ssl_ctx = globals().get("ssl_context")
                                    if ssl_ctx is not None:
                                        config_resp = urllib.request.urlopen(config_req, context=ssl_ctx)
                                    else:
                                        config_resp = urllib.request.urlopen(config_req)

                                    if config_resp.getcode() == 200:
                                        config_json = json.loads(config_resp.read().decode("utf-8"))
                                        if isinstance(config_json, dict):
                                            if config_json.get("status") == "OK" and "data" in config_json:
                                                config_data = config_json.get("data", {})
                                            else:
                                                config_data = config_json

                                            config_name = config_data.get("name", "")
                                except Exception as ce:
                                    logging.warning("HMDM Resolve: Failed to fetch configuration name by ID, attempting configurations list fallback: {}".format(str(ce)))
                                    
                                    # Fallback: Fetch configuration list (more permissive/available to restricted API users)
                                    try:
                                        list_url = url.rstrip("/") + "/rest/private/configurations/list"
                                        list_req = urllib.request.Request(
                                            list_url,
                                            headers={
                                                "Content-Type": "application/json; charset=utf-8",
                                                "Authorization": "Bearer {}".format(token)
                                            },
                                            method="GET"
                                        )
                                        ssl_ctx = globals().get("ssl_context")
                                        if ssl_ctx is not None:
                                            list_resp = urllib.request.urlopen(list_req, context=ssl_ctx)
                                        else:
                                            list_resp = urllib.request.urlopen(list_req)

                                        if list_resp.getcode() == 200:
                                            list_json = json.loads(list_resp.read().decode("utf-8"))
                                            if isinstance(list_json, dict) and list_json.get("status") == "OK":
                                                items = list_json.get("data", [])
                                                for item in items:
                                                    if item.get("id") == configuration_id:
                                                        config_name = item.get("name", "")
                                                        logging.info("HMDM Resolve: Resolved configuration name '{}' via configurations list fallback".format(config_name))
                                                        break
                                    except Exception as le:
                                        logging.warning("HMDM Resolve: Configurations list fallback failed: {}".format(str(le)))

                            # Populate properties map
                            properties = {
                                "connect_hmdm_device_number": device_number,
                                "connect_hmdm_model": detail_data.get("model", ""),
                                "connect_hmdm_android_version": detail_data.get("osVersion") or detail_data.get("androidVersion", ""),
                                "connect_hmdm_group": group_string,
                                "connect_hmdm_apps": app_names,
                                "connect_hmdm_serial": detail_data.get("serial", ""),
                                "connect_hmdm_cpu": detail_data.get("cpu", ""),
                                "connect_hmdm_config": config_name
                            }

                            response["properties"] = properties
                            logging.info("HMDM Resolve: Successfully resolved detailed properties for device '{}'".format(device_number))

except Exception as e:
    response["error"] = "Error resolving properties: {}".format(str(e))
    logging.error("HMDM Resolve: Exception - {}".format(str(e)))
