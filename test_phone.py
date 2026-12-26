import json, os, shutil, tempfile, time, unittest, urllib.error, urllib.request
import phone, qr

phone.HOST, phone.PORT = "127.0.0.1", 47323  # this PC only: no firewall question
HERE = os.path.dirname(os.path.abspath(__file__))
NOW = time.time()


def session(title, state, **more):
    return dict(dict(id="secret-id", title=title, project="P", folder="", state=state, since=NOW - 600, waiting_for=None,
                     task="task of " + title, steps=[["A", "completed"]], now=None, jobs=[]), **more)


SNAP = {"now": NOW, "usage": {"at": NOW - 180, "five_hour": 38, "weekly": None},
        "sessions": [session("Wait", "waiting", waiting_for="you"), session("Run", "running"), session("Old", "finished"), session("Quiet", "idle")]}


class Phone(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        shutil.copy(os.path.join(HERE, "phone.html"), self.folder)
        shutil.copytree(os.path.join(HERE, "icons"), os.path.join(self.folder, "icons"))
        self.phone = phone.Phone(self.folder)
        self.addCleanup(self.phone.turn_off)

    def get(self, path):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{phone.PORT}/{path}", timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read()

    def test_off_until_turned_on(self):
        self.assertFalse(self.phone.on)
        with self.assertRaises(OSError):
            self.get(self.phone.key + "/state")

    def test_only_the_key_opens_it(self):
        self.phone.snap = SNAP
        self.phone.turn_on()
        key = self.phone.key
        self.assertEqual(self.get(key + "/state")[0], 200)
        self.assertIn(b"<title>Work Glance", self.get(key + "/")[1])
        for path in ("", "state", "wrong/state", key[:-1] + "/state", key + "/phone.json", key + "/../phone.json", key + "/icons/app.ico"):
            self.assertEqual(self.get(path)[0], 404, path)
        self.phone.renew()
        self.assertEqual(self.get(key + "/state")[0], 404)
        self.assertEqual(self.get(self.phone.key + "/state")[0], 200)

    def test_sends_what_the_popup_shows(self):
        sent = phone.view(SNAP, NOW)
        text = json.dumps(sent)
        for hidden in ("secret-id", "Quiet", "task of Old"):
            self.assertNotIn(hidden, text)
        self.assertEqual((sent["waiting"], sent["running"], sent["idle"]), (1, 1, 1))
        self.assertEqual([s["note"] for s in sent["projects"][0]["sessions"]], ["Waiting for you", "10 min", "Finished 10 min ago"])
        self.assertEqual(sent["usage"], {"five_hour": 38, "weekly": None, "read": "3 min"})

    def test_reading_and_kept_settings(self):
        self.phone.turn_on()
        self.assertEqual(self.get(self.phone.key + "/state")[0], 503)
        self.phone.server.shutdown(), self.phone.server.server_close()
        again = phone.Phone(self.folder)
        self.addCleanup(again.turn_off)
        self.assertTrue(again.on)
        self.assertEqual(again.key, self.phone.key)
        self.phone.server = None


class Code(unittest.TestCase):
    def test_error_correction(self):
        """All the check sums of a correct codeword are zero."""
        words = qr.codewords("http://192.168.0.13:47321/" + "k" * 22 + "/")
        self.assertEqual(len(words), qr.DATA + qr.CHECK)
        for i in range(qr.CHECK):
            total = 0
            for word in words:
                total = qr.times(total, qr.EXP[i]) ^ word
            self.assertEqual(total, 0)

    def test_longest_link_fits(self):
        self.assertEqual(len(qr.matrix(f"http://255.255.255.255:{phone.PORT}/{phone.new_key()}/")), qr.SIZE)
        with self.assertRaises(ValueError):
            qr.matrix("x" * 79)


if __name__ == "__main__":
    unittest.main()
