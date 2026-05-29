"""
HMDM Messaging Group Send Action for Forescout eyeExtend Connect
Sends a message to all devices in a group via HMDM Messaging Plugin API.

Flow:
  1. Retrieve Group Name from params.
  2. Call GET /rest/private/groups/search to fetch all groups.
  3. Match Group Name to find the corresponding groupId.
  4. Send message to the group via POST /rest/plugins/messaging/private/send.

Auth: Bearer Token (JWT) — managed by hmdm_authorization.py
"""

import json
import urllib.request
import logging

# Fallback for manual testing outside Forescout
if "params" not in globals():
    params = {
        "connect_hmdm_url": "http://10.10.10.200:8080",
        "connect_authorization_token": "YOUR_TOKEN_HERE",
        "connect_hmdm_group_name": "Group A",
        "connect_hmdm_message": "Test group message from terminal"
    }

# CONFIGURATION
url = params.get("connect_hmdm_url")                          # HMDM Server URL
token = params.get("connect_authorization_token")              # JWT token (auto-managed by authorization script)

# ACTION PARAMETERS
group_name = params.get("connect_hmdm_group_name", "")        # HMDM Group Name
message_text = params.get("connect_hmdm_message", "")         # Message content (user input)

response = {}

try:
    # --- Validate required fields ---
    if not url:
        response["succeeded"] = False
        response["result_msg"] = "Missing required server configuration: URL."
    elif not token:
        response["succeeded"] = False
        response["result_msg"] = "No authorization token available. Check server connection and credentials."
    elif not group_name:
        response["succeeded"] = False
        response["result_msg"] = "Missing required action parameter: Group Name."
    elif not message_text:
        response["succeeded"] = False
        response["result_msg"] = "Missing required action parameter: Message."
    else:
        # --- Step 1: Fetch all groups from HMDM ---
        groups_url = url.rstrip("/") + "/rest/private/groups/search"
        logging.info("HMDM Group Messaging: Fetching group list from {}".format(groups_url))

        groups_req = urllib.request.Request(
            groups_url,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": "Bearer {}".format(token)
            },
            method="GET"
        )

        ssl_ctx = globals().get("ssl_context")
        if ssl_ctx is not None:
            groups_resp = urllib.request.urlopen(groups_req, context=ssl_ctx)
        else:
            groups_resp = urllib.request.urlopen(groups_req)

        groups_code = groups_resp.getcode()
        groups_body_resp = groups_resp.read().decode("utf-8")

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
                logging.info("HMDM Group Messaging: Found {} group(s). Matching name '{}'".format(
                    len(groups_list), group_name
                ))

                # --- Step 2: Match group_name with HMDM group ID ---
                matched_group = None
                for grp in groups_list:
                    name = grp.get("name", "")
                    if name and name.strip().lower() == group_name.strip().lower():
                        matched_group = grp
                        break

                if not matched_group:
                    response["succeeded"] = False
                    response["result_msg"] = (
                        "No HMDM group found with name matching '{}'. "
                        "Available groups: {}"
                    ).format(group_name, ", ".join([g.get("name", "") for g in groups_list if g.get("name")]))
                    logging.warning("HMDM Group Messaging: No group matched name '{}'".format(group_name))
                else:
                    group_id = matched_group.get("id")
                    if group_id is None:
                        response["succeeded"] = False
                        response["result_msg"] = "Matched group '{}' has no 'id' field.".format(group_name)
                    else:
                        # --- Step 3: Send message to group ---
                        logging.info("HMDM Group Messaging: Matched group '{}' -> ID '{}'".format(
                            group_name, group_id
                        ))

                        send_url = url.rstrip("/") + "/rest/plugins/messaging/private/send"

                        msg_body = {
                            "scope": "group",
                            "groupId": group_id,
                            "message": message_text
                        }

                        send_data = json.dumps(msg_body).encode("utf-8")

                        logging.info("HMDM Group Messaging: Sending to groupId={}, message='{}'".format(
                            group_id, message_text[:50]
                        ))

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
                                    "Message sent successfully to all devices in group '{}' (ID: {}). "
                                    "Status: {}"
                                ).format(group_name, group_id, status)
                                logging.info("HMDM Group Messaging: Success. group={}, ID={}".format(
                                    group_name, group_id
                                ))
                            else:
                                response["succeeded"] = False
                                response["result_msg"] = (
                                    "Message send failed for group '{}'. Status: {}, Message: {}"
                                ).format(group_name, status, message if message else "N/A")
                                logging.warning("HMDM Group Messaging: status={}, message={}".format(status, message))
                        else:
                            response["succeeded"] = False
                            response["result_msg"] = "Message send request failed. HTTP status: {}".format(send_code)
                            logging.error("HMDM Group Messaging: HTTP error {}".format(send_code))

except Exception as e:
    response["succeeded"] = False
    response["result_msg"] = "Could not send group message. Error: {}".format(str(e))
    logging.error("HMDM Group Messaging: Exception - {}".format(str(e)))
