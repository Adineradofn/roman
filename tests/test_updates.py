import ast
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import fetch, gui_web, updates

ROOT = Path(__file__).resolve().parent.parent
FILE = b"installer" * 1000


def release(version="9.1.0", digest=None, url=None):
    name = f"Roman-Setup-{version}.exe"
    asset = {"name": name, "size": len(FILE), "browser_download_url": url or f"{updates.DOWNLOADS}v{version}/{name}"}
    asset["digest"] = "sha256:" + hashlib.sha256(FILE).hexdigest() if digest is None else digest
    return {"tag_name": f"v{version}", "assets": [{"name": f"Roman-{version}.zip"}, asset]}


class Response:
    def __init__(self, data=None, body=FILE):
        self.data, self.body = data, body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def json(self):
        return self.data

    def iter_content(self, size):
        for start in range(0, len(self.body), 1000):
            yield self.body[start:start + 1000]


class RomanUpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for module, name, value in ((fetch, "BASE_DIR", self.dir), (updates, "UPDATE_DIR", self.dir / "data" / "update")):
            patch = mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def latest(self, data):
        with mock.patch.object(updates.requests, "get", return_value=Response(data)):
            return updates.latest()

    def test_versions_are_compared_as_numbers(self):
        for version, current, newer in (("1.10.0", "1.9.9", True), ("1.2.0", "1.2.0", False), ("1.2", "1.2.0", False), ("1.1.9", "1.2.0", False), ("2.0", "1.9.9", True)):
            self.assertEqual(updates.is_newer(version, current), newer, (version, current))
        self.assertIn(f'version = "{updates.VERSION}"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    def test_only_a_checkable_installer_from_the_roman_page_is_used(self):
        self.assertEqual(self.latest(release())["installer"]["name"], "Roman-Setup-9.1.0.exe")
        for bad in (release(digest=""), release(url="https://example.com/Roman-Setup-9.1.0.exe"), {"tag_name": "v9.1.0", "assets": []}):
            self.assertIsNone(self.latest(bad)["installer"])
        with self.assertRaises(updates.UpdateError):
            self.latest({"tag_name": "latest"})

    def test_a_changed_file_is_refused_and_deleted(self):
        installer = self.latest(release())["installer"]
        with mock.patch.object(updates.requests, "get", return_value=Response(body=FILE + b"x")):
            with self.assertRaises(updates.UpdateError):
                updates.download(installer)
        self.assertFalse(updates.UPDATE_DIR.exists())
        shown = []
        with mock.patch.object(updates.requests, "get", return_value=Response()) as get:
            updates.download(installer, shown.append)
            updates.download(installer)
        self.assertEqual(get.call_count, 1)
        self.assertEqual(shown, sorted(set(shown)))
        path = updates.downloaded(installer)
        self.assertEqual([file.name for file in updates.UPDATE_DIR.iterdir()], [path.name])
        path.write_bytes(b"changed later")
        self.assertIsNone(updates.downloaded(installer))

    def test_source_code_and_zip_copies_never_replace_themselves(self):
        self.assertFalse(updates.can_install())
        (self.dir / "unins000.exe").write_bytes(b"")
        self.assertTrue(updates.can_install())
        (self.dir / ".git").mkdir()
        self.assertFalse(updates.can_install())

        api = gui_web.Api()
        with mock.patch.object(updates.requests, "get", return_value=Response(release())):
            found = api.check_update()
        self.assertEqual((found["newer"], found["can_install"]), (True, False))
        with mock.patch.object(api, "_start_job") as start, mock.patch.object(updates, "install") as install:
            self.assertFalse(api.update_roman()["ok"])
            self.assertFalse(api.install_update()["ok"])
            start.assert_not_called()
            install.assert_not_called()

    def test_no_internet_is_explained(self):
        with mock.patch.object(updates.requests, "get", side_effect=OSError("offline")):
            self.assertIn("internet", gui_web.Api().check_update()["error"])


class DownloaderTests(unittest.TestCase):
    def update(self, versions, pip, newest="2026.12.6"):
        with mock.patch.object(updates, "_newest_downloader", side_effect=[newest]), mock.patch.object(updates, "downloader_version", side_effect=versions), mock.patch.object(updates, "_pip", side_effect=pip) as calls:
            return updates.update_downloader(), [call.args for call in calls.call_args_list]

    def test_results(self):
        self.assertEqual(self.update(["1", "2"], [True]), (("updated", "2"), [("--upgrade", "yt-dlp")]))
        self.assertEqual(self.update(["2026.12.06"], []), (("current", "2026.12.06"), []))
        self.assertEqual(self.update(["1"], [], OSError("offline")), (("failed", "1"), []))
        self.assertEqual(self.update(["1", "1"], [False])[0], ("failed", "1"))
        self.assertEqual(self.update([None, "2"], [True]), (("updated", "2"), [("--upgrade", "--force-reinstall", "yt-dlp")]))

    def test_the_old_version_comes_back_when_the_new_one_does_not_start(self):
        result, calls = self.update(["1", None, "1"], [True, True])
        self.assertEqual(result, ("restored", "1"))
        self.assertEqual(calls[-1], ("--force-reinstall", "--no-deps", "yt-dlp==1"))

    def test_it_cannot_be_stopped_halfway(self):
        api = gui_web.Api()
        api.busy, api.proc, api.job_name = True, mock.Mock(), gui_web.UPDATE_DOWNLOADER
        with mock.patch.object(gui_web, "stop_process") as stop:
            self.assertFalse(api.stop_job()["ok"])
            self.assertFalse(api._snapshot_job()["can_stop"])
            stop.assert_not_called()


class MessageTests(unittest.TestCase):
    def test_every_error_is_a_sentence_with_an_indonesian_text(self):
        messages = set()
        for name in ("gui_web", "render_look", "posting", "add_video"):
            tree = ast.parse((ROOT / "scripts" / f"{name}.py").read_text(encoding="utf-8"))
            constants = {node.targets[0].id: node.value.value for node in tree.body if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Constant)}
            for node in ast.walk(tree):
                values = []
                if isinstance(node, ast.Dict):
                    values = [value for key, value in zip(node.keys, node.values) if isinstance(key, ast.Constant) and key.value == "error"]
                    if not any(isinstance(key, ast.Constant) and key.value == "ok" for key in node.keys):
                        values = []
                elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and getattr(node.exc.func, "id", "") == "ValueError":
                    values = node.exc.args[:1]
                for value in values:
                    if isinstance(value, ast.Name) and value.id in constants:
                        messages.add(constants[value.id])
                    elif isinstance(value, ast.Constant) and value.value:
                        messages.add(value.value)
                    elif isinstance(value, ast.JoinedStr) and name != "posting":
                        self.fail(f"{name}.py:{value.lineno} has a message with variables")
        text = (ROOT / "gui" / "app.js").read_text(encoding="utf-8")
        table = re.search(r"const errorsId = \{\n(.*?)\n  \};", text, re.S).group(1)
        translated = {json.loads(line.strip().rstrip(",").partition('": "')[0] + '"') for line in table.splitlines()}
        self.assertGreater(len(messages), 20)
        self.assertEqual(messages - translated, set())


if __name__ == "__main__":
    unittest.main()
