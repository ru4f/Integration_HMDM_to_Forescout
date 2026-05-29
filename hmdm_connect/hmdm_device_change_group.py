"""
HMDM Device Change Group Action for Forescout eyeExtend Connect
Updates device groups via HMDM Group Bulk API.

Flow:
  1. Get host IP from Forescout (params["ip"])
  2. Call POST /rest/private/devices/search to find the device and its current groups.
  3. Call GET /rest/private/groups/search to find the target group ID from the group name.
  4. Perform the requested group action: 'replace' (default), 'add', or 'remove'.
     Uses POST /rest/private/devices/groupBulk.

Parameters:
  - connect_hmdm_group_name: string (The target group name in HMDM)
  - connect_hmdm_group_action: string (Action type: 'replace', 'add', or 'remove'. Defaults to 'replace')
"""

import json
import urllib.request
import urllib.error
import logging

# Fallback for manual testing outside Forescout
if "params" not in globals():
    params = {
        "connect_hmdm_url": "http://10.10.10.200:8080",
        "connect_authorization_token": "YOUR_TOKEN_HERE",
        "ip": "10.10.10.15",
        "connect_hmdm_group_name": "Group B",
        "connect_hmdm_group_action": "replace"
    }

# CONFIGURATION
url = params.get("connect_hmdm_url")                          # HMDM Server URL
token = params.get("connect_authorization_token")              # JWT token (auto-managed by authorization script)

# ACTION PARAMETERS
group_name_param = params.get("connect_hmdm_group_name", "")  # Target HMDM Group Name
group_action = params.get("connect_hmdm_group_action", "").strip().lower()

# Default action is 'replace' if not specified or invalid
if group_action not in ("replace", "add", "remove"):
    group_action = "replace"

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
    elif not group_name_param:
        response["succeeded"] = False
        response["result_msg"] = "Missing required action parameter: Group Name."
    else:
        ssl_ctx = globals().get("ssl_context")

        # --- Step 1: Search devices in HMDM to find the ID and current groups ---
        search_url = url.rstrip("/") + "/rest/private/devices/search"
        search_body = json.dumps({
            "pageSize": 1000,
            "pageNum": 1
        }).encode("utf-8")

        logging.info("HMDM Change Group: Searching devices to match Forescout IP '{}'".format(forescout_ip))

        search_req = urllib.request.Request(
            search_url,
            data=search_body,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": "Bearer {}".format(token)
            },
            method="POST"
        )

        try:
            if ssl_ctx is not None:
                search_resp = urllib.request.urlopen(search_req, context=ssl_ctx)
            else:
                search_resp = urllib.request.urlopen(search_req)
            search_code = search_resp.getcode()
            search_body_resp = search_resp.read().decode("utf-8")
        except urllib.error.HTTPError as he:
            search_code = he.code
            search_body_resp = he.read().decode("utf-8")
            logging.error("HMDM Change Group: Search HTTP Error {}. Response: {}".format(search_code, search_body_resp))

        if search_code != 200:
            response["succeeded"] = False
            response["result_msg"] = "Device search failed. HTTP status: {}. Server message: {}".format(search_code, search_body_resp[:200])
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

                # Match publicIp with Forescout IP
                matched_device = None
                for dev in devices:
                    public_ip = dev.get("publicIp", "")
                    if public_ip and public_ip.strip() == forescout_ip.strip():
                        matched_device = dev
                        break

                if not matched_device:
                    response["succeeded"] = False
                    response["result_msg"] = "No HMDM device found with publicIp matching Forescout host IP '{}'.".format(forescout_ip)
                    logging.warning("HMDM Change Group: No device matched IP '{}'".format(forescout_ip))
                else:
                    device_id = matched_device.get("id")
                    device_number = matched_device.get("number", "N/A")
                    current_groups = matched_device.get("groups", [])

                    if device_id is None:
                        response["succeeded"] = False
                        response["result_msg"] = "Matched device '{}' has no 'id' field.".format(device_number)
                    else:
                        # --- Step 2: Fetch all groups from HMDM to find the target group ---
                        groups_url = url.rstrip("/") + "/rest/private/groups/search"
                        groups_req = urllib.request.Request(
                            groups_url,
                            headers={
                                "Content-Type": "application/json; charset=utf-8",
                                "Authorization": "Bearer {}".format(token)
                            },
                            method="GET"
                        )

                        try:
                            if ssl_ctx is not None:
                                groups_resp = urllib.request.urlopen(groups_req, context=ssl_ctx)
                            else:
                                groups_resp = urllib.request.urlopen(groups_req)
                            groups_code = groups_resp.getcode()
                            groups_body_resp = groups_resp.read().decode("utf-8")
                        except urllib.error.HTTPError as he:
                            groups_code = he.code
                            groups_body_resp = he.read().decode("utf-8")
                            logging.error("HMDM Change Group: Fetch Groups HTTP Error {}. Response: {}".format(groups_code, groups_body_resp))

                        if groups_code != 200:
                            response["succeeded"] = False
                            response["result_msg"] = "Failed to fetch groups list. HTTP status: {}".format(groups_code)
                        else:
                            groups_json = json.loads(groups_body_resp)

                            if groups_json.get("status") != "OK":
                                response["succeeded"] = False
                                response["result_msg"] = "Groups search API error. Status: {}, Message: {}".format(
                                    groups_json.get("status", "UNKNOWN"),
                                    groups_json.get("message", "N/A")
                                )
                            else:
                                groups_list = groups_json.get("data", [])
                                matched_group = None
                                for grp in groups_list:
                                    name = grp.get("name", "")
                                    if name and name.strip().lower() == group_name_param.strip().lower():
                                        matched_group = grp
                                        break

                                if not matched_group:
                                    available_groups = ", ".join([g.get("name", "") for g in groups_list if g.get("name")])
                                    response["succeeded"] = False
                                    response["result_msg"] = "No HMDM group found with name matching '{}'. Available groups: {}".format(
                                        group_name_param, available_groups
                                    )
                                    logging.warning("HMDM Change Group: No group matched name '{}'".format(group_name_param))
                                else:
                                    target_group_id = matched_group.get("id")
                                    target_group_name = matched_group.get("name", group_name_param)

                                    current_group_ids = [g.get("id") for g in current_groups if g.get("id") is not None]

                                    # Define target group lookup item
                                    target_group_item = {
                                        "id": target_group_id,
                                        "name": target_group_name
                                    }

                                    bulk_url = url.rstrip("/") + "/rest/private/devices/groupBulk"

                                    # Helper to perform bulk group update
                                    def update_group_bulk(action, ids, groups):
                                        bulk_body = {
                                            "ids": ids,
                                            "action": action,
                                            "groups": groups
                                        }
                                        bulk_data = json.dumps(bulk_body).encode("utf-8")
                                        bulk_req = urllib.request.Request(
                                            bulk_url,
                                            data=bulk_data,
                                            headers={
                                                "Content-Type": "application/json; charset=utf-8",
                                                "Authorization": "Bearer {}".format(token)
                                            },
                                            method="POST"
                                        )
                                        if ssl_ctx is not None:
                                            resp = urllib.request.urlopen(bulk_req, context=ssl_ctx)
                                        else:
                                            resp = urllib.request.urlopen(bulk_req)
                                        return resp.getcode(), resp.read().decode("utf-8")

                                    # --- Step 3: Execute Action ---
                                    if group_action == "add":
                                        if target_group_id in current_group_ids:
                                            response["succeeded"] = True
                                            response["result_msg"] = "Device '{}' is already in group '{}'.".format(device_number, target_group_name)
                                        else:
                                            code, body = update_group_bulk("set", [device_id], [target_group_item])
                                            if code == 200:
                                                response["succeeded"] = True
                                                response["result_msg"] = "Added device '{}' to group '{}'.".format(device_number, target_group_name)
                                            else:
                                                response["succeeded"] = False
                                                response["result_msg"] = "Failed to add group. HTTP status: {}".format(code)

                                    elif group_action == "remove":
                                        if target_group_id not in current_group_ids:
                                            response["succeeded"] = True
                                            response["result_msg"] = "Device '{}' is not in group '{}'.".format(device_number, target_group_name)
                                        else:
                                            code, body = update_group_bulk("remove", [device_id], [target_group_item])
                                            if code == 200:
                                                response["succeeded"] = True
                                                response["result_msg"] = "Removed device '{}' from group '{}'.".format(device_number, target_group_name)
                                            else:
                                                response["succeeded"] = False
                                                response["result_msg"] = "Failed to remove group. HTTP status: {}".format(code)

                                    else: # replace
                                        if len(current_group_ids) == 1 and current_group_ids[0] == target_group_id:
                                            response["succeeded"] = True
                                            response["result_msg"] = "Device '{}' group is already set exclusively to '{}'.".format(device_number, target_group_name)
                                        else:
                                            # 1. Remove all current groups (if any)
                                            if current_groups:
                                                # Need to format current_groups properly for API request
                                                formatted_current = [{"id": g.get("id"), "name": g.get("name")} for g in current_groups if g.get("id") is not None]
                                                if formatted_current:
                                                    code, body = update_group_bulk("remove", [device_id], formatted_current)
                                                    if code != 200:
                                                        logging.warning("HMDM Change Group: Failed to clear old groups, status code: {}".format(code))

                                            # 2. Add the target group
                                            code, body = update_group_bulk("set", [device_id], [target_group_item])
                                            if code == 200:
                                                response["succeeded"] = True
                                                response["result_msg"] = "Successfully changed group of device '{}' exclusively to '{}'.".format(device_number, target_group_name)
                                            else:
                                                response["succeeded"] = False
                                                response["result_msg"] = "Failed to assign target group. HTTP status: {}".format(code)

except Exception as e:
    response["succeeded"] = False
    response["result_msg"] = "Could not update device group. Error: {}".format(str(e))
    logging.error("HMDM Change Group: Exception - {}".format(str(e)))
