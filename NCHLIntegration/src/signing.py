import base64
import logging

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import pkcs12

logger = logging.getLogger(__name__)

def create_message(transaction_details: dict[str, str]) -> bytes:
    """
    Create a message string by concatenating transaction details in 'KEY=VALUE' format.

    The order of the keys matters: the signature is only valid for the exact same text.

    Args:
    transaction_details (dict): A dictionary containing transaction details.

    Returns:
    bytes: The encoded message string in bytes.
    """
    message = ",".join(f"{key.upper()}={value}" for key, value in transaction_details.items())
    return message.encode('utf-8')

def sign_message(message: bytes, pfx_path: str, pfx_password: str | bytes) -> str:
    """
    Sign a message with SHA-256 and RSA (PKCS#1 v1.5), using the private key from a PKCS#12 (.pfx) file.

    Args:
    message (bytes): The message to be signed.
    pfx_path (str): The path to the PKCS#12 (.pfx) file.
    pfx_password (str): The password for the PKCS#12 file.

    Returns:
    str: The signature of the message, encoded in Base64.
    """
    if isinstance(pfx_password, str):
        pfx_password = pfx_password.encode('utf-8')

    try:
        with open(pfx_path, "rb") as key_file:
            pfx_data = key_file.read()
        private_key, _, _ = pkcs12.load_key_and_certificates(pfx_data, pfx_password)
    except FileNotFoundError:
        logger.error(f"File not found: {pfx_path}")
        raise
    except ValueError as e:
        logger.error(f"Could not open the PKCS#12 file, check the password: {e}")
        raise

    if not isinstance(private_key, rsa.RSAPrivateKey):
        raise ValueError(f"No RSA private key in {pfx_path}")

    signature = private_key.sign(message, padding.PKCS1v15(), hashes.SHA256())
    return base64.b64encode(signature).decode('utf-8')
