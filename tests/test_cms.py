import http.cookiejar
import importlib.util
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("ers_cms", ROOT / "cms" / "cms.py")
cms_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cms_mod)

PNG_1X1 = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)


def csrf_from(html_text):
    match = re.search(r'name="csrf" value="([^"]+)"', html_text)
    if not match:
        raise AssertionError("CSRF token not found")
    return match.group(1)


class CMSFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.config = cms_mod.Config(
            root=ROOT,
            data_dir=base / "data",
            public_link=base / "public" / "subaru-staging",
            base="/subaru-staging",
            host="127.0.0.1",
            port=0,
            cookie_path="/",
            secure_cookie=False,
            setup_token_hash=cms_mod.sha256_hex("setup-token"),
        )
        self.server = cms_mod.make_server(self.config)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}/{path.lstrip('/')}"

    def get(self, path):
        with self.opener.open(self.url(path), timeout=10) as response:
            return response.read().decode()

    def post(self, path, fields):
        data = urllib.parse.urlencode(fields).encode()
        request = urllib.request.Request(self.url(path), data=data, method="POST")
        with self.opener.open(request, timeout=20) as response:
            return response.read().decode()

    def post_multipart(self, path, fields, filename, data):
        boundary = "----erscmsboundary"
        chunks = []
        for name, value in fields.items():
            chunks.append(f"--{boundary}\r\n".encode())
            chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
            chunks.append(str(value).encode() + b"\r\n")
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
        )
        chunks.append(data + b"\r\n")
        chunks.append(f"--{boundary}--\r\n".encode())
        request = urllib.request.Request(
            self.url(path),
            data=b"".join(chunks),
            method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with self.opener.open(request, timeout=20) as response:
            return response.read().decode()

    def test_setup_login_publish_upload_and_rollback(self):
        self.assertIn("Buat Admin", self.get("setup"))
        self.assertIn(
            "Login CMS",
            self.post(
                "setup",
                {
                    "token": "setup-token",
                    "username": "erik",
                    "password": "password12345",
                    "password2": "password12345",
                },
            ),
        )
        self.assertIn("Dashboard CMS", self.post("login", {"username": "erik", "password": "password12345"}))

        popup = self.get("popup")
        self.post(
            "popup",
            {
                "csrf": csrf_from(popup),
                "enabled": "1",
                "title": "Popup Tes",
                "text": "Fallback",
                "image": "https://example.com/popup.png",
                "ctaLabel": "Tanya Info",
                "ctaMessage": "Halo Mas Erik, saya ingin info terbaru.",
            },
        )
        publish_page = self.get("publish")
        self.post("publish", {"csrf": csrf_from(publish_page)})
        index = (self.config.public_link / "index.html").read_text(encoding="utf-8")
        self.assertIn("Popup Tes", index)
        self.assertTrue(self.config.public_link.is_symlink())
        self.assertFalse((self.config.public_link / "admin").exists())

        media_page = self.get("media")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post_multipart(
                "media/upload",
                {"csrf": csrf_from(media_page), "alt": "evil"},
                "evil.svg",
                b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            )
        self.assertIn("Jenis file tidak diizinkan", ctx.exception.read().decode())

        media_page = self.get("media")
        self.post_multipart(
            "media/upload",
            {"csrf": csrf_from(media_page), "alt": "Popup upload"},
            "popup.png",
            PNG_1X1,
        )
        media = self.server.cms.list_media()
        self.assertEqual(len(media), 1)
        media_page = self.get("media")
        self.post("media/use-popup", {"csrf": csrf_from(media_page), "path": media[0]["file_path"]})
        publish_page = self.get("publish")
        self.post("publish", {"csrf": csrf_from(publish_page)})
        index = (self.config.public_link / "index.html").read_text(encoding="utf-8")
        self.assertIn("/subaru-staging/assets/uploads/media-", index)
        self.assertTrue(list((self.config.public_link / "assets" / "uploads").glob("media-*.png")))

        publish_page = self.get("publish")
        self.post("rollback", {"csrf": csrf_from(publish_page)})
        self.assertTrue((self.config.public_link / "index.html").exists())


if __name__ == "__main__":
    unittest.main()
