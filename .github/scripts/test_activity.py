import io
import socket
import unittest
from http.client import BadStatusLine, IncompleteRead
from unittest.mock import patch
from urllib.error import HTTPError

from activity import avatar


AVATAR_URL = "https://avatars.githubusercontent.com/u/1"


class AvatarTests(unittest.TestCase):
    def test_request_failure_omits_avatar(self):
        errors = (
            HTTPError(AVATAR_URL, 503, "Unavailable", None, None),
            BadStatusLine("Invalid HTTP response"),
        )
        for error in errors:
            with self.subTest(error=error), patch("activity.urlopen", side_effect=error):
                self.assertIsNone(avatar(AVATAR_URL))

    def test_read_failure_omits_avatar(self):
        for error in (socket.timeout("timed out"), IncompleteRead(b"\x89PNG", 10)):
            with self.subTest(error=error), patch("activity.urlopen") as urlopen:
                response = urlopen.return_value.__enter__.return_value
                response.read.side_effect = error
                self.assertIsNone(avatar(AVATAR_URL))

    def test_image_download_returns_data_uri(self):
        cases = (
            (b"\x89PNG\r\n\x1a\n", "data:image/png;base64,iVBORw0KGgo="),
            (b"\xff\xd8\xff\xd9", "data:image/jpeg;base64,/9j/2Q=="),
        )
        for data, expected in cases:
            response = io.BytesIO(data)
            with self.subTest(data=data), patch("activity.urlopen", return_value=response):
                self.assertEqual(avatar(AVATAR_URL), expected)
