# src/main.py
import sys
import os
import json
import requests
import logging

# Add the project root directory to the system path
sys.path.append(os.path.abspath(path=os.path.join(os.path.dirname(p=__file__), '..')))
from config import load_config
from signing import create_message, sign_message

TIMEOUT_SECONDS = 30

logger = logging.getLogger(name=__name__)

def setup_logging(log_file: str) -> None:
    """Log to the configured file and to the console."""
    os.makedirs(os.path.dirname(os.path.abspath(log_file)), exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(filename=log_file),
            logging.StreamHandler()  # Optional: also log to the console
        ]
    )

def prepare_payload(transaction_details: dict, signature: str) -> str:
    """Prepare the payload with the signature added."""
    return json.dumps(obj={**transaction_details, "token": signature})

def send_request(method: str, url: str, headers: dict, payload: str, auth: tuple[str, str]) -> requests.Response:
    """Send an HTTP request and return the response."""
    if not url.lower().startswith("https://"):
        logger.warning(msg="The URL is not https: the username and password travel unencrypted.")
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            data=payload,
            auth=auth,
            timeout=TIMEOUT_SECONDS
        )
        response.raise_for_status()
        return response
    except requests.RequestException as e:
        logger.error(msg=f"Request failed: {e}")
        raise

def main() -> int:
    """Sign and send the configured transaction. Returns the exit code."""
    try:
        config = load_config()
        setup_logging(log_file=config.log_file)

        # Create the message and sign it
        message: bytes = create_message(transaction_details=config.transaction_details)
        signature: str = sign_message(
            message=message,
            pfx_password=config.pfx_password,
            pfx_path=config.pfx_path
        )

        # Prepare the payload with the signature added
        payload = prepare_payload(transaction_details=config.transaction_details,
                                  signature=signature)

        # Send the POST request. The signed payload is not logged: anyone holding it could send it again.
        logger.info(msg=f"Sending transaction to {config.url}")
        response = send_request(
            method='POST',
            url=config.url,
            headers=config.headers,
            payload=payload,
            auth=config.auth
        )
        logger.info(msg=f"Response status code: {response.status_code}")
        logger.info(msg=f"Response text: {response.text}")
        print(json.dumps(obj=response.json(), indent=4))
        return 0

    except Exception as e:
        logger.error(msg=f"An error occurred: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
