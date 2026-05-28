"""
HMDM Test Script for Forescout eyeExtend Connect
Test connectivity to Headwind MDM server by logging in with username and password.
The password is hashed with MD5 and uppercased before sending to the API.
"""

import hashlib
import json
import urllib.request
import logging

# CONFIGURATION
# All server configuration fields will be available in the 'params' dictionary.
url = params.get("connect_hmdm_url")        # HMDM Server URL
username = params.get("connect_hmdm_username")  # HMDM Username
password = params.get("connect_hmdm_password")  # HMDM Password (plain text from UI)

response = {}

try:
    if not url or not username or not password:
        response["succeeded"] = False
        response["result_msg"] = "Missing required fields: URL, Username, or Password."
    else:
        # Hash password with MD5 and convert to uppercase
        md5_hash = hashlib.md5(password.encode("utf-8")).hexdigest()
        md5_upper = md5_hash.upper()

        logging.info("HMDM Test: Connecting to {} with user {}".format(url, username))
        logging.debug("HMDM Test: MD5 password hash (uppercase): {}".format(md5_upper))

        # Build the login API URL
        # HMDM JWT login endpoint: POST /rest/public/jwt/login
        login_url = url.rstrip("/") + "/rest/public/jwt/login"

        # Build request body
        body = json.dumps({
            "login": username,
            "password": md5_upper
        }).encode("utf-8")

        # Create and send request
        req = urllib.request.Request(
            login_url,
            data=body,
            headers={
                "Content-Type": "application/json; charset=utf-8"
            },
            method="POST"
        )

        # Use ssl_context if available (for certificate validation)
        if "ssl_context" in dir():
            resp = urllib.request.urlopen(req, context=ssl_context)
        else:
            resp = urllib.request.urlopen(req)

        resp_code = resp.getcode()
        resp_body = resp.read().decode("utf-8")

        if resp_code == 200:
            resp_json = json.loads(resp_body)
            token = resp_json.get("id_token", "")
            if token:
                response["succeeded"] = True
                response["result_msg"] = "Successfully connected to HMDM. Token received: {}...".format(token[:50])
                logging.info("HMDM Test: Successfully obtained JWT token.")
            else:
                response["succeeded"] = False
                response["result_msg"] = "Connected but no token received in response."
        else:
            response["succeeded"] = False
            response["result_msg"] = "Login failed. HTTP status code: {}".format(resp_code)

except Exception as e:
    response["succeeded"] = False
    response["result_msg"] = "Could not connect to HMDM server. Error: {}".format(str(e))
    logging.error("HMDM Test: Error - {}".format(str(e)))
