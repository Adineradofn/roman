import hashlib
import tempfile
import unittest
from collections import namedtuple
from pathlib import Path
from unittest import mock

from scripts import speech_model

BODY = bytes(range(256)) * 20000
SMALL = b"{}"
FILES = [
    {"name": "config.json", "size": len(SMALL), "sha256": None, "url": "config"},
    {"name": "model.bin", "size": len(BODY), "sha256": hashlib.sha256(BODY).hexdigest(), "url": "model"},
]


class Server:
    """Answers like the real one: whole files, or the rest after a Range header."""

    def __init__(self, cut_after=None, body=BODY):
        self.cut_after, self.body, self.asked = cut_after, body, []

    def get(self, url, headers, **_):
        body = SMALL if url == "config" else self.body
        start = int(headers["Range"][6:-1]) if headers else 0
        self.asked.append((url, start))
        response = mock.MagicMock(status_code=206 if start else 200)
        response.__enter__.return_value = response

        def chunks(size):
            for at in range(start, len(body), size):
                if self.cut_after is not None and url == "model" and at >= self.cut_after:
                    raise speech_model.requests.ConnectionError("gone")
                yield body[at:at + size]

        response.iter_content.side_effect = chunks
        return response


class SpeechModelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        patch = mock.patch.object(speech_model, "_published_files", return_value=FILES)
        patch.start()
        self.addCleanup(patch.stop)

    def download(self, server):
        shown = []
        with mock.patch.object(speech_model.requests, "get", side_effect=server.get):
            return speech_model.download("small", self.home, shown.append), shown

    def test_a_broken_download_continues_and_is_checked(self):
        with self.assertRaisesRegex(speech_model.SpeechModelError, "internet"):
            self.download(Server(cut_after=2 << 20))
        self.assertFalse(speech_model.installed(self.home))
        self.assertIsNone(speech_model.find("small", self.home))
        server = Server()
        folder, shown = self.download(server)
        self.assertEqual(server.asked, [("model", 2 << 20), ("config", 0)])
        self.assertGreater(shown[0], 30)
        self.assertEqual(shown, sorted(set(shown)))
        self.assertEqual((Path(folder) / "model.bin").read_bytes(), BODY)
        self.assertEqual(speech_model.find("small", self.home), folder)
        self.assertTrue(speech_model.installed(self.home))
        self.assertEqual([path.name for path in self.home.iterdir()], [Path(folder).name])

    def test_a_wrong_file_is_never_used(self):
        with self.assertRaises(speech_model.SpeechModelError):
            self.download(Server(body=bytes(len(BODY))))
        self.assertIsNone(speech_model.find("small", self.home))

    def test_too_little_space_is_said_before_downloading(self):
        server = Server()
        usage = namedtuple("usage", "free")(1000)
        with mock.patch.object(speech_model.shutil, "disk_usage", return_value=usage), self.assertRaisesRegex(speech_model.SpeechModelError, "space"):
            self.download(server)
        self.assertEqual(server.asked, [])


if __name__ == "__main__":
    unittest.main()
