"""Every request is mocked. These tests never contact the Inland Revenue Department."""
import json
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import requests

from IRD import IRD

TOKEN = "a" * 40
SEARCH_PAGE = f'<input name="_token" value="{TOKEN}"> What is 3+4'


def reply(text="", status=200, data=None):
    response = requests.Response()
    response.status_code = status
    response._content = (json.dumps(data) if data is not None else text).encode()
    return response


class PanTest(unittest.TestCase):
    def look_up(self, answer):
        with patch("IRD.requests.get", return_value=reply(SEARCH_PAGE)) as get, \
                patch("IRD.requests.post", return_value=answer) as post:
            result = IRD(pan_no=111111111).get_pan_details()
        self.assertIsNotNone(get.call_args.kwargs["timeout"])
        self.assertIsNotNone(post.call_args.kwargs["timeout"])
        self.assertEqual(post.call_args.kwargs["json"], {"_token": TOKEN, "pan": 111111111, "captcha": 7})
        return result

    def test_found(self):
        self.assertEqual(self.look_up(reply(data={"panDetails": [1]})), {"panDetails": [1]})

    def test_not_found_or_unusable(self):
        for answer in (reply(data=0), reply("<html>busy</html>"), reply(status=500)):
            with self.assertLogs("IRD", "WARNING"):
                self.assertIsNone(self.look_up(answer))

    def test_page_without_token(self):
        with patch("IRD.requests.get", return_value=reply("maintenance")), \
                self.assertLogs("IRD", "ERROR"), self.assertRaises(ValueError):
            IRD(1).get_pan_details()


class PortalTest(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.session.post.return_value = reply("User Login Succcessful")
        patcher = patch("IRD.requests.Session", return_value=self.session)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_failed_login(self):
        self.session.post.return_value = reply("no")
        with self.assertLogs("IRD", "WARNING"):
            self.assertIsNone(IRD(1, "pw").get_vat_details())

    def test_vat_returns_are_merged(self):
        self.session.get.side_effect = [
            reply('x[{"SubmissionNo": "9", "Year": "2080"}]y'),
            reply('{"data":{"SubmissionNumber": "9", "Total": 5},"ok":true}'),
        ]
        result = json.loads(IRD(1, "pw").get_vat_details())
        self.assertEqual(result, {"9": {"SubmissionNo": "9", "Year": "2080", "SubmissionNumber": "9", "Total": 5}})

    @patch("IRD.requests.get", return_value=reply('"NepaliDate":"2083.09.08"'))
    def test_etds(self, get):
        self.session.get.return_value = reply('[{"TranNo": 1}, {"TranNo": 2}]')
        with patch("IRD.requests.post", side_effect=[reply('[{"RowNumber": 1, "Amount": 10}]'), reply("oops")]), \
                self.assertLogs("IRD", "ERROR"):
            rows = IRD(222222222, "pw").get_etds_details()
        self.assertEqual(rows, [{"Level 1": 1, "RowNumber": 1, "Amount": 10}])
        query = parse_qs(urlsplit(self.session.get.call_args.args[0]).query)
        self.assertEqual(query["objWith"], ['{"WhPan":"222222222","FromDate":"2060.01.01","ToDate":"2083.09.08"}'])

    @patch("IRD.requests.get", return_value=reply('"NepaliDate":"2083.09.08"'))
    def test_etds_list_unavailable(self, get):
        self.session.get.return_value = reply(status=500)
        with self.assertLogs("IRD", "ERROR"):
            self.assertIsNone(IRD(1, "pw").get_etds_details())


if __name__ == "__main__":
    unittest.main()
