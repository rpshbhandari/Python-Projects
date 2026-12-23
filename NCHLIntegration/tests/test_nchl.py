"""Uses a throwaway certificate made on the spot and a mocked HTTP call. Nothing reaches NCHL."""
import base64
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
import main
from config import load_config
from signing import create_message, sign_message

DETAILS = {"merchantId": "1", "appId": "APP", "referenceId": "R1", "txnAmt": "500"}


class NCHLTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test only")])
        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(cls.key.public_key()).serial_number(1)
            .not_valid_before(now).not_valid_after(now + timedelta(days=1))
            .sign(cls.key, hashes.SHA256())
        )
        cls.pfx = os.path.join(cls.folder.name, "test.pfx")
        with open(cls.pfx, "wb") as f:
            f.write(pkcs12.serialize_key_and_certificates(
                b"test", cls.key, cert, None, serialization.BestAvailableEncryption(b"pw")))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def verify(self, signature, message):
        self.key.public_key().verify(base64.b64decode(signature), message, padding.PKCS1v15(), hashes.SHA256())

    def write_config(self, **changes):
        data = {
            "pfx_path": self.pfx, "pfx_password": "pw", "url": "https://nchl.invalid/validate",
            "transaction_details": DETAILS, "headers": {"Content-Type": "application/json"},
            "auth": {"username": "user", "password": "hidden"},
            "log_file": os.path.join(self.folder.name, "logs", "test.log"), **changes,
        }
        path = os.path.join(self.folder.name, "config.json")
        with open(path, "w") as f:
            json.dump(data, f)
        return path

    def test_message(self):
        self.assertEqual(create_message(DETAILS), b"MERCHANTID=1,APPID=APP,REFERENCEID=R1,TXNAMT=500")

    def test_signature_is_valid(self):
        for password in ("pw", b"pw"):
            self.verify(sign_message(b"hello", self.pfx, password), b"hello")

    def test_wrong_password_and_missing_file(self):
        with self.assertLogs("signing", "ERROR"), self.assertRaises(ValueError):
            sign_message(b"hello", self.pfx, "wrong")
        with self.assertLogs("signing", "ERROR"), self.assertRaises(FileNotFoundError):
            sign_message(b"hello", self.pfx + ".none", "pw")

    def test_config(self):
        config = load_config(self.write_config())
        self.assertEqual(config.auth, ("user", "hidden"))
        self.assertNotIn("hidden", repr(config))
        with self.assertRaisesRegex(FileNotFoundError, "config.example.json"):
            load_config(os.path.join(self.folder.name, "none.json"))

    def test_main_sends_a_signed_request(self):
        config = load_config(self.write_config())
        response = Mock(status_code=200, text="{}", json=lambda: {"status": "SUCCESS"})
        with patch.object(main, "load_config", return_value=config), \
                patch.object(main, "setup_logging"), patch("builtins.print"), \
                patch.object(main.requests, "request", return_value=response) as send, \
                self.assertLogs("main", "INFO") as logs:
            self.assertEqual(main.main(), 0)
        sent = json.loads(send.call_args.kwargs["data"])
        self.verify(sent.pop("token"), create_message(DETAILS))
        self.assertEqual(sent, DETAILS)
        self.assertNotIn("token", config.transaction_details)
        self.assertEqual(send.call_args.kwargs["auth"], ("user", "hidden"))
        self.assertIsNotNone(send.call_args.kwargs["timeout"])
        self.assertNotIn("hidden", "".join(logs.output))

    def test_main_reports_failure(self):
        with patch.object(main, "load_config", side_effect=FileNotFoundError("x")), \
                self.assertLogs("main", "ERROR"):
            self.assertEqual(main.main(), 1)


if __name__ == "__main__":
    unittest.main()
