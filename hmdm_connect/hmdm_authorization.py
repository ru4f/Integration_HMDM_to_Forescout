"""
HMDM Authorization Script for Forescout eyeExtend Connect
Handles JWT token acquisition and refresh for HMDM API.

This script is called automatically by the Forescout Connect framework
at a configurable interval (default: every 4 minutes) to keep the token fresh.
The token is then available to all other scripts via:
    params.get("connect_authorization_token")

API Endpoint: POST /rest/public/jwt/login
"""

import hashlib
import json
import urllib.request
import logging

# Fallback for manual testing outside Forescout
if "params" not in globals():
    params = {
        "connect_hmdm_url": "http://10.10.10.200:8080",
        "connect_hmdm_username": "admin",
        "connect_hmdm_password": "YOUR_PASSWORD_HERE"
    }

# CONFIGURATION
url = params.get("connect_hmdm_url")             # HMDM Server URL
username = params.get("connect_hmdm_username")    # HMDM Username
password = params.get("connect_hmdm_password")    # HMDM Password

response = {}

try:
    if not url or not username or not password:
        response["succeeded"] = False
        response["result_msg"] = "Missing required fields: URL, Username, or Password."
    else:
        # Hash password with MD5 and convert to uppercase (HMDM convention)
        md5_hash = hashlib.md5(password.encode("utf-8")).hexdigest()
        md5_upper = md5_hash.upper()

        logging.info("HMDM Auth: Requesting JWT token from {} for user {}".format(url, username))

        login_url = url.rstrip("/") + "/rest/public/jwt/login"

        body = json.dumps({
            "login": username,
            "password": md5_upper
        }).encode("utf-8")

        req = urllib.request.Request(
            login_url,
            data=body,
            headers={
                "Content-Type": "application/json; charset=utf-8"
            },
            method="POST"
        )

        # Use ssl_context if available (for certificate validation in Forescout)
        ssl_ctx = globals().get("ssl_context")
        if ssl_ctx is not None:
            resp = urllib.request.urlopen(req, context=ssl_ctx)
        else:
            resp = urllib.request.urlopen(req)

        resp_code = resp.getcode()
        resp_body = resp.read().decode("utf-8")

        if resp_code == 200:
            resp_json = json.loads(resp_body)
            token = resp_json.get("id_token", "")

            if token:
                response["succeeded"] = True
                response["result_msg"] = "JWT token obtained successfully."
                response["token"] = token
                logging.info("HMDM Auth: Token refreshed successfully.")
            else:
                response["succeeded"] = False
                response["result_msg"] = "Login succeeded but no token in response."
        else:
            response["succeeded"] = False
            response["result_msg"] = "Login failed. HTTP status: {}".format(resp_code)

except Exception as e:
    response["succeeded"] = False
    response["result_msg"] = "Authorization error: {}".format(str(e))
    logging.error("HMDM Auth: Exception - {}".format(str(e)))
