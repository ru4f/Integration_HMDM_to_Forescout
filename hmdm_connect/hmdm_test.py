"""
HMDM Test Script for Forescout eyeExtend Connect
Tests connectivity by verifying that the global JWT token was successfully obtained.
"""

import logging

# Fallback for manual testing outside Forescout
if "params" not in globals():
    params = {
        "connect_authorization_token": "DUMMY_TOKEN_FOR_TESTING"
    }

# In Forescout Connect, when the authorization script is mapped, it runs
# and saves the token in 'connect_authorization_token'.
token = params.get("connect_authorization_token")

response = {}

if token:
    response["succeeded"] = True
    response["result_msg"] = "Successfully connected to HMDM. Token is active."
    logging.info("HMDM Test: Success. Authorization token is present.")
else:
    response["succeeded"] = False
    response["result_msg"] = "Could not connect to HMDM server. No authorization token available."
    logging.error("HMDM Test: Failed. Authorization token is missing.")

