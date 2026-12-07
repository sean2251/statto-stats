"""Tests for the site: a real local copy of it, run by Wrangler
(Cloudflare's local Workers runtime, with a local D1 database), driven through
its API and in headless Chromium.

Needs Node, node_modules (npm install) and Playwright for the
browser parts; skipped without them. CI sets STATTO_REQUIRE_SITE_TESTS=1 so a
missing piece fails instead of silently skipping.
"""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

from helpers import EXAMPLE, ROOT, TEAM, example_bytes, legacy_bundle, without_earliest_game

SITE = ROOT
WRANGLER = os.path.join(SITE, "node_modules", ".bin", "wrangler")
EDITOR_PW = "editor-pass-for-tests"
TAGGER_PW = "tagger-pass-for-tests"
VIEWER_PW = "viewer-pass-for-tests"

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

REQUIRED = os.environ.get("STATTO_REQUIRE_SITE_TESTS") == "1"


def setUpModule():
    missing = []
    if not shutil.which("node"):
        missing.append("Node")
    if not os.path.exists(WRANGLER):
        missing.append("node_modules (npm install)")
    if sync_playwright is None:
        missing.append("Playwright")
    if missing:
        msg = "Team site tests need: " + ", ".join(missing)
        if REQUIRED:
            raise RuntimeError(msg)
        raise unittest.SkipTest(msg)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LocalSite:
    """A fresh copy of the team site, with an empty database."""

    def __init__(self, editor_password=EDITOR_PW, persist_to=None):
        self.tmp = tempfile.TemporaryDirectory()
        self.port = free_port()
        self.base = "http://127.0.0.1:%d" % self.port
        self.log_path = os.path.join(self.tmp.name, "wrangler.log")
        self.log = open(self.log_path, "w")
        extra = ["--var", "EDITOR_PASSWORD:" + editor_password] if editor_password else []
        self.proc = subprocess.Popen(
            [WRANGLER, "dev", "--port", str(self.port), "--ip", "127.0.0.1",
             "--persist-to", persist_to or os.path.join(self.tmp.name, "state"),
             "--show-interactive-dev-session=false"] + extra,
            cwd=SITE, stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.time() + 90
        while time.time() < deadline:
            try:
                urllib.request.urlopen(self.base + "/api/status", timeout=2)
                return
            except Exception:
                time.sleep(0.5)
        self.stop()
        raise RuntimeError("The local team site didn't start; see wrangler's log.")

    def setup_code(self, label="setup code"):
        """The newest code of this kind the site wrote to its logs."""
        import re
        def find():
            with open(self.log_path) as f:
                codes = re.findall(re.escape(label) + r": ([A-Z0-9]{4}-[A-Z0-9]{4})", f.read())
            return codes[-1] if codes else None
        return wait_until(find, message="a %s in the logs" % label)

    def stop(self):
        if self.proc.poll() is None:
            os.killpg(self.proc.pid, 15)
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, 9)
        self.log.close()
        self.tmp.cleanup()


class Api:
    """A signed-in (or not) API client with its own cookies (like a browser:
    the admin's cookie and one per team it's signed in to)."""

    def __init__(self, base, team=None):
        self.base = base
        self.prefix = "/t/" + team if team else ""
        self.cookies = {}

    @property
    def cookie(self):
        return "; ".join("%s=%s" % kv for kv in self.cookies.items()) or None

    def for_team(self, team):
        """The same browser, talking to another team's API."""
        other = Api(self.base, team)
        other.cookies = self.cookies
        return other

    def call(self, method, path, body=None, ctype="application/json", raw=False, site=False):
        """`path` is this team's (/api/... under /t/<team>), or the site's own
        with site=True (or when this client has no team)."""
        data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
        req = urllib.request.Request(self.base + ("" if site else self.prefix) + path, data=data, method=method)
        req.add_header("Origin", self.base)
        if data is not None:
            req.add_header("Content-Type", ctype)
        if self.cookie:
            req.add_header("Cookie", self.cookie)
        try:
            with urllib.request.urlopen(req) as r:
                for set_cookie in r.headers.get_all("Set-Cookie") or []:
                    name, _, value = set_cookie.split(";")[0].partition("=")
                    if value and "Max-Age=0" not in set_cookie:
                        self.cookies[name] = value
                    else:
                        self.cookies.pop(name, None)
                payload = r.read()
                return r.status, (payload if raw else json.loads(payload or b"null"))
        except urllib.error.HTTPError as e:
            payload = e.read()
            try:
                return e.code, json.loads(payload)
            except ValueError:
                return e.code, payload

    def login(self, role, password, name=None):
        status, body = self.call("POST", "/api/login", {"role": role, "password": password, "name": name})
        assert status == 200, body
        return self

    def create_team(self, name, statto=None):
        """As the admin: a new team from a Statto export; returns its slug."""
        status, body = self.call("POST", "/api/teams?name=%s&games=3" % urllib.parse.quote(name),
                                 statto or example_bytes(), "application/octet-stream", site=True)
        assert status == 200, body
        return body["slug"]


def no_redirects():
    """A urllib opener that reports redirects instead of following them."""
    class Keep(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    return urllib.request.build_opener(Keep)


def location_of(url):
    """Where the site sends a plain GET of `url` (or None if it doesn't redirect)."""
    try:
        no_redirects().open(url)
        return None
    except urllib.error.HTTPError as e:
        return e.headers.get("Location") if e.code in (301, 302, 303, 307, 308) else None


def wait_until(check, timeout=20.0, message="condition"):
    deadline = time.time() + timeout
    while True:
        value = check()
        if value:
            return value
        if time.time() > deadline:
            raise AssertionError("Timed out waiting for " + message)
        time.sleep(0.25)


class ApiTests(unittest.TestCase):
    """The server's rules, without a browser."""

    @classmethod
    def setUpClass(cls):
        cls.site = LocalSite()
        cls.team = Api(cls.site.base).login("editor", EDITOR_PW).create_team("RAMP 2026")

    @classmethod
    def tearDownClass(cls):
        cls.site.stop()

    def api(self, team=None):
        return Api(self.site.base, team or self.team)

    def test_permissions_and_sign_in(self):
        self.assertEqual(self.team, "ramp-2026")
        anon = self.api()
        status, body = anon.call("GET", "/api/status")
        self.assertTrue(body["editorReady"])
        self.assertFalse(body["taggerReady"])
        self.assertEqual(body["teamName"], "RAMP 2026")
        self.assertIsNone(body["teams"], "only the admin sees the list of teams")
        self.assertEqual(anon.call("GET", "/api/statto")[0], 401)
        self.assertEqual(anon.call("GET", "/api/report")[0], 401, "viewer password required by default")
        self.assertEqual(anon.call("POST", "/api/login", {"role": "tagger", "name": "A", "password": "x" * 12})[0], 409,
                         "tagger password not set yet")
        self.assertEqual(anon.call("GET", "/api/teams", site=True)[0], 401)
        self.assertEqual(Api(self.site.base).call("POST", "/api/login", {"role": "tagger", "name": "A", "password": "x" * 12})[0], 400,
                         "the site's own sign-in is for the admin only")

        editor = self.api().login("editor", EDITOR_PW)
        self.assertEqual(editor.call("PUT", "/api/statto", example_bytes(), "application/octet-stream")[0], 200)
        self.assertEqual(editor.call("PUT", "/api/statto", b"not a zip", "application/octet-stream")[0], 400)
        self.assertEqual(editor.call("POST", "/api/settings", {"passwords": {"tagger": "short"}})[0], 400)
        editor.call("POST", "/api/settings", {"passwords": {"tagger": TAGGER_PW, "viewer": VIEWER_PW}})

        tagger = self.api().login("tagger", TAGGER_PW, "Alex")
        self.assertEqual(tagger.call("GET", "/api/statto", raw=True)[0], 200)
        self.assertEqual(tagger.call("PUT", "/api/season", {"statto": "custom-data"})[0], 403)
        self.assertEqual(tagger.call("GET", "/api/settings")[0], 403)
        self.assertEqual(tagger.call("GET", "/api/backup")[0], 403)
        self.assertEqual(tagger.call("GET", "/api/teams", site=True)[0], 401, "a tagger isn't the admin")
        self.assertEqual(tagger.call("POST", "/api/tags", {"changes": [{"kind": "passes", "key": "P1", "game": "G", "data": {"hand": "Flick"}}]})[0], 200)

        viewer = self.api().login("viewer", VIEWER_PW)
        self.assertEqual(viewer.call("GET", "/api/statto")[0], 403)
        self.assertEqual(viewer.call("GET", "/api/report")[0], 404, "nothing published yet")

        # A request from another website is refused even with a valid cookie.
        req = urllib.request.Request(self.site.base + "/t/ramp-2026/api/settings", data=b"{}", method="POST")
        req.add_header("Origin", "https://evil.example")
        req.add_header("Cookie", editor.cookie)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 403)

        # Changing a password signs out everyone using it.
        editor.call("POST", "/api/settings", {"passwords": {"tagger": TAGGER_PW + "-new"}})
        self.assertEqual(tagger.call("GET", "/api/hub")[0], 401)

        # The viewer password can be switched off.
        editor.call("POST", "/api/settings", {"viewerOpen": True})
        self.assertEqual(self.api().call("GET", "/api/report")[0], 404)

    def test_season_revisions_and_backup(self):
        editor = self.api().login("editor", EDITOR_PW)
        bundle = {"statto": "custom-data", "setup": {"version": 2, "videoLinks": {}}, "lines": None}
        status, first = editor.call("PUT", "/api/season?rev=0", bundle)
        if status == 409:  # another test saved first; start from the current revision
            status, first = editor.call("PUT", "/api/season?rev=%d" % first["revision"], bundle)
        self.assertEqual(status, 200)
        rev = first["revision"]
        self.assertEqual(editor.call("PUT", "/api/season?rev=%d" % (rev - 1), bundle)[0], 409, "stale revision refused")
        self.assertEqual(editor.call("PUT", "/api/season?rev=%d" % rev, bundle)[0], 200)
        status, backup = editor.call("GET", "/api/backup")
        self.assertEqual(backup["statto"], "team-site-backup")
        self.assertEqual(backup["teamName"], "RAMP 2026")
        self.assertIn("season", backup["blobs"])
        status, restored = editor.call("POST", "/api/restore", backup)
        self.assertEqual(status, 200, restored)

    def test_teams_are_separate(self):
        admin = Api(self.site.base).login("editor", EDITOR_PW)
        other = admin.create_team("RAMP 2025")
        self.assertEqual(other, "ramp-2025")
        self.assertEqual(admin.create_team("RAMP 2025"), "ramp-2025-2", "addresses stay unique")
        a, b = admin.for_team(self.team), admin.for_team(other)
        a.call("POST", "/api/settings", {"passwords": {"tagger": "tagger-for-team-a", "viewer": "viewer-for-team-a"}})
        b.call("POST", "/api/settings", {"passwords": {"tagger": "tagger-for-team-b"}})
        b.call("PUT", "/api/season?force=1", {"statto": "custom-data", "setup": {"version": 2, "note": "team b"}})
        b.call("POST", "/api/tags", {"changes": [{"kind": "passes", "key": "B1", "game": "GB", "data": {"hand": "Hammer"}}]})

        # One team's password doesn't open another's.
        tagger_a = self.api().login("tagger", "tagger-for-team-a", "Alex")
        self.assertEqual(tagger_a.for_team(other).call("POST", "/api/login",
                         {"role": "tagger", "name": "Alex", "password": "tagger-for-team-a"})[0], 401)
        self.assertEqual(tagger_a.for_team(other).call("GET", "/api/statto")[0], 401)
        self.assertEqual(tagger_a.for_team(other).call("POST", "/api/tags", {"changes": [{"kind": "passes", "key": "X", "data": {}}]})[0], 401)
        self.assertNotIn("B1", [c["key"] for c in tagger_a.call("GET", "/api/tags?since=0")[1]["changes"]])
        self.assertIsNone(tagger_a.call("GET", "/api/season")[1]["data"].get("setup", {}).get("note"))

        # The same browser can be signed in to both, and each team only sees its own.
        tagger_a.for_team(other).login("tagger", "tagger-for-team-b", "Alex")
        self.assertEqual(len(tagger_a.cookies), 2)
        self.assertEqual([c["key"] for c in tagger_a.for_team(other).call("GET", "/api/tags?since=0")[1]["changes"]], ["B1"])
        self.assertEqual(tagger_a.call("GET", "/api/hub")[0], 200, "still signed in to the first team")
        status = tagger_a.call("GET", "/api/status")[1]
        self.assertEqual([t["slug"] for t in status["signedIn"]], [other])
        self.assertIsNone(status["teams"])
        # Signing out on one team leaves the other.
        tagger_a.for_team(other).call("POST", "/api/logout", b"")
        self.assertEqual(tagger_a.for_team(other).call("GET", "/api/hub")[0], 401)
        self.assertEqual(tagger_a.call("GET", "/api/hub")[0], 200)

        # The admin sees and manages every team.
        teams = admin.call("GET", "/api/teams", site=True)[1]["teams"]
        self.assertEqual([t["slug"] for t in teams if t["slug"].startswith("ramp")], [self.team, other, "ramp-2025-2"])
        self.assertTrue(teams[0]["main"])
        self.assertIsNotNone(admin.for_team(other).call("GET", "/api/status")[1]["teams"])
        self.assertEqual(tagger_a.call("POST", "/api/teams/" + other, {"action": "main"}, site=True)[0], 401)

        # The plain address and the old one-team addresses open the main team.
        self.assertEqual(location_of(self.site.base + "/"), self.site.base + "/t/%s/" % self.team)
        self.assertEqual(location_of(self.site.base + "/tag?game=G1"), self.site.base + "/t/%s/tag?game=G1" % self.team)
        admin.call("POST", "/api/teams/" + other, {"action": "main"}, site=True)
        self.assertEqual(location_of(self.site.base + "/view"), self.site.base + "/t/%s/view" % other)
        self.assertEqual(location_of(self.site.base + "/t/" + other), self.site.base + "/t/%s/" % other)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.site.base + "/t/no-such-team/")
        self.assertEqual(ctx.exception.code, 404)

        # Deleting a team takes everything in it (and needs its name typed).
        self.assertEqual(admin.call("POST", "/api/teams/" + other, {"action": "delete", "confirm": "nope"}, site=True)[0], 400)
        status, body = admin.call("POST", "/api/teams/" + other, {"action": "delete", "confirm": "RAMP 2025"}, site=True)
        self.assertEqual(status, 200, body)
        self.assertEqual([t["slug"] for t in body["teams"] if t["slug"].startswith("ramp")], [self.team, "ramp-2025-2"])
        self.assertEqual(admin.for_team(other).call("GET", "/api/status")[0], 404)
        self.assertEqual(location_of(self.site.base + "/"), self.site.base + "/t/%s/" % self.team, "back to the first team")
        # A new team at the freed address starts empty.
        self.assertEqual(admin.create_team("RAMP 2025"), other)
        self.assertEqual(admin.for_team(other).call("GET", "/api/tags?since=0")[1]["changes"], [])
        self.assertFalse(admin.for_team(other).call("GET", "/api/status")[1]["taggerReady"])
        self.assertEqual(tagger_a.for_team(other).call("GET", "/api/hub")[0], 401)

    def test_admin_password_is_for_the_whole_site(self):
        admin = Api(self.site.base).login("editor", EDITOR_PW)
        other = admin.create_team("Second Club")
        # Signed in once, the admin can work on any team.
        self.assertEqual(admin.for_team(other).call("GET", "/api/settings")[0], 200)
        self.assertEqual(admin.for_team(self.team).call("GET", "/api/settings")[0], 200)
        # Signing in from a team's page is the same admin login.
        via_team = self.api(other).login("editor", EDITOR_PW)
        self.assertEqual(via_team.call("GET", "/api/teams", site=True)[0], 200)
        self.assertEqual(admin.call("POST", "/api/admin/password", {"password": "short"}, site=True)[0], 400)


class FirstRunSetupTests(unittest.TestCase):
    """A brand-new site with no EDITOR_PASSWORD secret is claimed with a
    one-time code from its own logs."""

    def test_setup_with_a_code_from_the_logs(self):
        site = LocalSite(editor_password=None)
        try:
            anon = Api(site.base)
            status = anon.call("GET", "/api/status")[1]
            self.assertTrue(status["setupNeeded"])
            self.assertFalse(status["editorReady"])
            self.assertEqual(anon.call("POST", "/api/login", {"role": "editor", "password": "x" * 12})[0], 409)
            # No code issued yet.
            self.assertEqual(anon.call("POST", "/api/setup", {"code": "AAAA-AAAA", "password": "y" * 12})[0], 401)

            self.assertEqual(anon.call("POST", "/api/setup/code", b"")[0], 200)
            code = site.setup_code()
            self.assertEqual(anon.call("POST", "/api/setup", {"code": "WRNG-CODE", "password": "y" * 12})[0], 401)
            self.assertEqual(anon.call("POST", "/api/setup", {"code": code, "password": "short"})[0], 400)
            # The code is case- and dash-insensitive, and signs the editor in.
            editor = Api(site.base)
            status_code, body = editor.call("POST", "/api/setup", {"code": code.lower().replace("-", ""), "password": "the-new-editor-pass"})
            self.assertEqual(status_code, 200, body)
            self.assertEqual(body["role"], "editor")
            self.assertEqual(editor.call("GET", "/api/teams")[0], 200)

            status = anon.call("GET", "/api/status")[1]
            self.assertFalse(status["setupNeeded"])
            self.assertTrue(status["editorReady"])
            # Setup is closed for good; the password works for signing in.
            self.assertEqual(anon.call("POST", "/api/setup/code", b"")[0], 409)
            self.assertEqual(anon.call("POST", "/api/setup", {"code": code, "password": "z" * 12})[0], 409)
            Api(site.base).login("editor", "the-new-editor-pass")
        finally:
            site.stop()

    def test_setup_in_the_browser(self):
        site = LocalSite(editor_password=None)
        pw = sync_playwright().start()
        try:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(site.base + "/")
            page.wait_for_selector("body[data-ready]")
            self.assertTrue(page.is_visible("#f-setup"))
            self.assertFalse(page.is_visible("#f-editor"))
            page.click("#setup-code")
            page.wait_for_selector("text=Code sent to the logs")
            page.fill("#f-setup [name=code]", site.setup_code())
            page.fill("#f-setup [name=password]", "browser-editor-pass")
            page.click("#f-setup button[type=submit]")
            page.wait_for_url("**/new")
            page.wait_for_selector("#f-new")  # signed in, ready to upload the first team
            self.assertEqual(errors, [])
            browser.close()
        finally:
            pw.stop()
            site.stop()


class PasswordResetTests(unittest.TestCase):
    """A forgotten editor password is reset with a one-time code from the logs."""

    @classmethod
    def setUpClass(cls):
        cls.site = LocalSite()

    @classmethod
    def tearDownClass(cls):
        cls.site.stop()

    def test_1_reset_rules(self):
        base = self.site.base
        old_session = Api(base).login("editor", EDITOR_PW)
        anon = Api(base)
        # Setup is closed on a site that has an editor password; reset is open.
        self.assertEqual(anon.call("POST", "/api/setup/code", b"")[0], 409)
        self.assertEqual(anon.call("POST", "/api/reset", {"code": "AAAA-AAAA", "password": "x" * 12})[0], 401,
                         "no reset code issued yet")
        self.assertEqual(anon.call("POST", "/api/reset/code", b"")[0], 200)
        code = self.site.setup_code("password reset code")
        self.assertEqual(anon.call("POST", "/api/reset", {"code": "WRNG-CODE", "password": "x" * 12})[0], 401)
        self.assertEqual(anon.call("POST", "/api/reset", {"code": code, "password": "short"})[0], 400)
        status, body = anon.call("POST", "/api/reset", {"code": code, "password": "the-reset-password"})
        self.assertEqual(status, 200, body)
        self.assertEqual(anon.call("GET", "/api/teams")[0], 200, "signed in by the reset")
        # Everyone on the old password is signed out; the old password no longer works.
        self.assertEqual(old_session.call("GET", "/api/teams")[0], 401)
        self.assertEqual(Api(base).call("POST", "/api/login", {"role": "editor", "password": EDITOR_PW})[0], 401)
        Api(base).login("editor", "the-reset-password")
        # The code is used up.
        self.assertEqual(anon.call("POST", "/api/reset", {"code": code, "password": "another-password"})[0], 401)

    def test_2_reset_in_the_browser(self):
        pw = sync_playwright().start()
        try:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.site.base + "/")
            page.wait_for_selector("body[data-ready]")
            self.assertFalse(page.is_visible("#f-setup"))
            page.click("#forgot")
            self.assertTrue(page.is_visible("#f-reset"))
            self.assertFalse(page.is_visible("#f-editor"))
            page.click("#reset-code")
            page.wait_for_selector("text=Code sent to the logs")
            page.fill("#f-reset [name=code]", self.site.setup_code("password reset code"))
            page.fill("#f-reset [name=password]", "browser-reset-pass")
            page.click("#f-reset button[type=submit]")
            page.wait_for_url("**/new")  # no teams on this site yet: on to upload one
            page.wait_for_selector("#f-new")
            self.assertEqual(errors, [])
            browser.close()
        finally:
            pw.stop()
        Api(self.site.base).login("editor", "browser-reset-pass")


class RateLimitTests(unittest.TestCase):
    def test_too_many_wrong_passwords(self):
        site = LocalSite()
        try:
            api = Api(site.base)
            codes = [api.call("POST", "/api/login", {"role": "editor", "password": "wrong-%d" % i})[0] for i in range(11)]
            self.assertEqual(codes[:10], [401] * 10)
            self.assertEqual(codes[10], 429)
            # Even the right password is refused until the window passes.
            self.assertEqual(api.call("POST", "/api/login", {"role": "editor", "password": EDITOR_PW})[0], 429)
        finally:
            site.stop()


class BrowserTests(unittest.TestCase):
    """The whole flow in a browser: first run, two taggers at once, a newer
    export, publishing and viewing, then a second team. One site, steps in order."""

    team = None  # the first team's address, made in test_1

    @classmethod
    def setUpClass(cls):
        cls.site = LocalSite()
        cls.base = cls.site.base
        cls.tmp = tempfile.TemporaryDirectory()
        cls.files = {}
        for name, data in (("partial.statto", without_earliest_game(example_bytes())), ("full.statto", example_bytes())):
            path = os.path.join(cls.tmp.name, name)
            with open(path, "wb") as f:
                f.write(data)
            cls.files[name] = path
        path = os.path.join(cls.tmp.name, "season_data.json")
        with open(path, "w") as f:
            json.dump(legacy_bundle({"0": "https://youtu.be/NH", "1": "https://youtu.be/TW"},
                                    tournaments=[{"id": "t1", "label": "Spring", "gameIndices": [1]}]), f)
        cls.files["season_data.json"] = path
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
        cls.errors = []

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.site.stop()
        cls.tmp.cleanup()

    def context(self):
        ctx = self.browser.new_context(accept_downloads=True)

        def watch(page):
            page.on("pageerror", lambda e: self.errors.append(str(e)))
            page.on("dialog", lambda d: d.accept())
        ctx.on("page", watch)
        return ctx

    def sign_in(self, ctx, role, password, name=None, go=None, team=None):
        """Sign in from the team's page; the admin lands on the home page, so
        `go` then opens another of the team's pages (e.g. "/editor" for Season setup)."""
        t = "/t/" + (team or BrowserTests.team)
        page = ctx.new_page()
        page.goto(self.base + t + "/")
        page.wait_for_selector("body[data-ready]")  # sign-in handlers attached
        if name:
            page.fill("#f-tagger [name=name]", name)
        if password is not None:
            page.fill("#f-%s [name=password]" % role, password)
        page.click("#f-%s button" % role)
        if role == "editor":
            page.wait_for_selector("#home:not([hidden])")
        if go:
            page.goto(self.base + t + go)
        return page

    def setup_rows(self, page):
        page.wait_for_selector("table.setup-games", timeout=30000)
        return page.eval_on_selector_all("table.setup-games tbody tr", """trs => trs.map(tr => [
            tr.cells[0].textContent.split('·')[0].replace('vs', '').trim(),
            tr.querySelector('input.setup-video-input').value,
            tr.querySelector('select').selectedOptions[0].textContent])""")

    def editor_api(self):
        return Api(self.base, BrowserTests.team).login("editor", EDITOR_PW)

    def test_1_first_run_brings_in_existing_work(self):
        ctx = self.context()
        # A site with no teams yet: the admin signs in at the plain address
        # and goes on to upload the first one.
        page = ctx.new_page()
        page.goto(self.base + "/")
        page.wait_for_selector("body[data-ready]")
        self.assertFalse(page.is_visible("#f-tagger"), "no teams yet, so no tagger sign-in")
        page.fill("#f-editor [name=password]", EDITOR_PW)
        page.click("#f-editor button")
        page.wait_for_url("**/new")
        page.wait_for_selector("#f-new")
        # Who's signed in shows even here.
        self.assertEqual(page.text_content(".site-account summary").replace("▾", "").strip(), "Admin")
        page.set_input_files("#f-new [name=statto]", self.files["partial.statto"])
        # The name is suggested from the export: the team and its latest year.
        wait_until(lambda: page.input_value("#f-new [name=name]").startswith(TEAM), message="suggested team name")
        page.fill("#f-new [name=name]", "Sample Club 2025")
        page.set_input_files("#f-new [name=data]", self.files["season_data.json"])
        page.click("#f-new button[type=submit]")
        page.wait_for_url("**/t/sample-club-2025/")
        BrowserTests.team = "sample-club-2025"
        page.wait_for_selector("#home:not([hidden])")
        self.assertIn("no video tagger and Team Report password", page.text_content("#home-notes"))
        page.goto(self.base + "/t/sample-club-2025/editor")
        self.assertEqual(self.setup_rows(page), [
            ["Night Herons", "https://youtu.be/NH", "— Unassigned —"],
            ["Tumbleweed", "https://youtu.be/TW", "Spring"],
        ])
        # The old index-keyed data is converted and saved back to the server.
        api = self.editor_api()
        wait_until(lambda: (api.call("GET", "/api/season")[1]["data"] or {}).get("setup", {}).get("version") == 2,
                   message="converted set-up saved")
        api.call("POST", "/api/settings", {"passwords": {"tagger": TAGGER_PW, "viewer": VIEWER_PW}})
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_2_two_taggers_on_one_game(self):
        alex_ctx, blake_ctx, editor_ctx = self.context(), self.context(), self.context()
        hub = self.sign_in(alex_ctx, "tagger", TAGGER_PW, "Alex")
        hub.wait_for_selector(".game")
        games = hub.eval_on_selector_all(".game .name", "e => e.map(x => x.textContent)")
        self.assertTrue(games[0].startswith("vs Tumbleweed"), games)  # newest first
        hub.click(".game >> nth=0 >> button:has-text('Claim')")
        hub.wait_for_selector(".game >> nth=0 >> text=Alex is on it")

        blake = self.sign_in(blake_ctx, "tagger", TAGGER_PW, "Blake")
        blake.wait_for_selector(".game")
        # Both open the same game.
        hub.click(".game >> nth=0 >> a:has-text('Tag')")
        blake.click(".game >> nth=0 >> a:has-text('Tag')")
        for p in (hub, blake):
            p.wait_for_selector("#topnav .tab.active")
            self.assertEqual(p.evaluate("() => REPORT.games[TAGONLY_GAME].opponent"), "Tumbleweed")
            self.assertEqual(p.evaluate("() => loadSetupData().videoLinks[TAGONLY_GAME]"), "https://youtu.be/TW")
        tag = """([i, hand]) => { const a = loadAnnotations(); const g = REPORT.games[TAGONLY_GAME];
            const p = g.points[0].passes[i]; a.passes[p.uuid] = { hand, timestamp: 10 + i }; saveAnnotations(a); return p.uuid; }"""
        p0 = hub.evaluate(tag, [0, "Flick"])
        p1 = blake.evaluate(tag, [1, "Backhand"])
        # Each sees the other's tag within a poll or two, and neither overwrites the other.
        for p in (hub, blake):
            wait_until(lambda p=p: set(p.evaluate("() => Object.keys(loadAnnotations().passes)")) >= {p0, p1},
                       message="tags from the other tagger")
            p.wait_for_selector(".app-status-saved")
        editor = self.editor_api()
        tags = {c["key"]: c for c in editor.call("GET", "/api/tags?since=0")[1]["changes"]}
        self.assertEqual(tags[p0]["data"]["hand"], "Flick")
        self.assertEqual(tags[p0]["by"], "Alex")
        self.assertEqual(tags[p1]["by"], "Blake")

        # Season setup gets them live too (for publishing); it has no tagging
        # tab of its own -- the admin tags in the hub like everyone else.
        ed = self.sign_in(editor_ctx, "editor", EDITOR_PW, go="/editor")
        self.setup_rows(ed)
        self.assertEqual(ed.eval_on_selector_all("#topnav button.tab", "b => b.map(x => x.textContent)"),
                         ["Set up", "Line set up", "Handedness"])
        self.assertIsNone(ed.query_selector("#data-editor"))
        blake.evaluate(tag, [2, "Hammer"])
        wait_until(lambda: len(ed.evaluate("() => Object.keys(loadAnnotations().passes)")) >= 3, message="editor sees new tags")

        # The hub shows progress and who's tagging now.
        blake.click(".site-bar a:has-text('Tagging hub')")
        blake.wait_for_selector(".game")
        text = blake.text_content(".game >> nth=0")
        self.assertIn("3/", text)
        self.assertIn("Alex tagging now", text)
        for c in (alex_ctx, blake_ctx, editor_ctx):
            c.close()
        self.assertEqual(self.errors, [])

    def test_3_newer_export_keeps_everything(self):
        ctx = self.context()
        page = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor")
        self.setup_rows(page)
        # The editor checks the new export, saves it, and reloads itself.
        with page.expect_navigation(timeout=30000):
            page.set_input_files("input[type=file][accept='.statto']", self.files["full.statto"])
        self.assertEqual(self.setup_rows(page), [
            ["Glass Cannons", "", "— Unassigned —"],
            ["Night Herons", "https://youtu.be/NH", "— Unassigned —"],
            ["Tumbleweed", "https://youtu.be/TW", "Spring"],
        ])
        counts = page.eval_on_selector_all(".setup-tag-count", "e => e.map(x => x.textContent)")
        self.assertTrue(counts[2].startswith("3/"), counts)
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_4_publish_and_view(self):
        ctx = self.context()
        page = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor")
        self.setup_rows(page)
        page.click("text=Publish Team Report")
        page.wait_for_selector(".app-dialog >> text=Team Report published")
        ctx.close()

        viewer_ctx = self.context()
        view = viewer_ctx.new_page()
        view.goto(self.base + "/view")  # the old address: sent to the main team
        view.wait_for_url("**/t/%s/?next=*" % BrowserTests.team)  # viewer password needed
        view.wait_for_selector("body[data-ready]")
        view.fill("#f-viewer [name=password]", VIEWER_PW)
        view.click("#f-viewer button")
        view.wait_for_selector("#topnav button.tab")
        self.assertIsNone(view.evaluate("() => APP"))
        self.assertEqual(view.evaluate("() => loadSetupData().videoLinks[2]"), "https://youtu.be/TW")
        # No guided tour pops up by itself; "? Guide" starts one.
        view.wait_for_timeout(800)
        self.assertFalse(view.is_visible(".tour-pop"))
        view.click(".tour-guide-btn")
        view.wait_for_selector(".tour-pop")
        view.keyboard.press("Escape")
        view.wait_for_selector(".tour-pop", state="detached")
        for tab in view.query_selector_all("#topnav button.tab[data-target]"):
            if tab.is_visible():
                tab.click()
        viewer_ctx.close()

        # Switch the viewer password off: anyone with the link gets straight in.
        self.editor_api().call("POST", "/api/settings", {"viewerOpen": True})
        open_ctx = self.context()
        view = open_ctx.new_page()
        view.goto(self.base + "/view")
        view.wait_for_selector("#topnav button.tab")
        open_ctx.close()
        self.assertEqual(self.errors, [])

    def test_6_home_page_and_top_bar(self):
        def bar_links(page):
            page.wait_for_selector(".site-bar")
            return page.eval_on_selector_all(".site-bar .site-links a", "e => e.map(x => x.textContent)")

        # The admin: a home page instead of the sign-in cards, with the bar.
        ctx = self.context()
        home = self.sign_in(ctx, "editor", EDITOR_PW)
        self.assertFalse(home.is_visible("#signin-cards"))
        cards = home.eval_on_selector_all(".home-card h3", "e => e.map(x => x.textContent)")
        self.assertEqual(cards, ["Season setup", "Tagging hub", "Team Report", "Player Report Generator", "Site settings"])
        self.assertIn("3 games", home.text_content(".home-card >> nth=0"))
        self.assertIn("events tagged", home.text_content(".home-card >> nth=1"))
        self.assertIn("Published", home.text_content(".home-card >> nth=2"))
        admin_links = ["Home", "Season setup", "Tagging hub", "Team Report", "Player Report Generator", "Site settings"]
        self.assertEqual(bar_links(home), admin_links)
        # Coming back to / while signed in stays on the home page.
        home.goto(self.base + "/")
        home.wait_for_selector("#home:not([hidden])")
        self.assertTrue(home.url.endswith("/t/%s/" % self.team), home.url)
        # The team name at the top left is the admin's team switcher.
        self.assertEqual(home.text_content(".site-teams summary").replace("▾", "").strip(), "Sample Club 2025")

        # The same bar on every page, with the current one marked.
        for path, current in (("/editor", "Season setup"), ("/tag", "Tagging hub"), ("/settings", "Site settings"), ("/view", "Team Report"), ("/players", "Player Report Generator")):
            page = ctx.new_page()
            page.goto(self.base + "/t/" + self.team + path)
            page.wait_for_selector(".site-teams summary", state="visible", timeout=10000)
            self.assertEqual(bar_links(page), admin_links, path)
            self.assertEqual(page.text_content(".site-bar .site-link.active"), current, path)
            page.close()
        editor = ctx.new_page()
        editor.goto(self.base + "/t/" + self.team + "/editor")
        editor.wait_for_selector("table.setup-games")
        self.assertEqual(editor.eval_on_selector_all("#topnav a", "e => e.length"), 0, "no stray links in the tab row")

        # The account menu signs out, back to the sign-in cards.
        home.click(".site-account summary")
        home.click(".site-menu button:has-text('Sign out')")
        home.wait_for_selector("#signin-cards:not([hidden])")
        self.assertFalse(home.is_visible(".site-bar"))
        self.assertTrue(home.url.endswith("/t/%s/" % self.team), home.url)
        ctx.close()

        # A tagger: hub and Team Report only; the tagging page explains live saving.
        tctx = self.context()
        hub = self.sign_in(tctx, "tagger", TAGGER_PW, "Casey")
        hub.wait_for_selector(".game")
        self.assertEqual(bar_links(hub), ["Tagging hub", "Team Report"])
        self.assertEqual(hub.get_attribute(".site-account summary", "title"), "Signed in as Casey · Tagger")
        self.assertFalse(hub.is_visible(".site-teams"), "only the admin can switch teams")
        hub.click(".game >> nth=0 >> .actions a.btn")  # "Tag" or "Continue"
        hub.wait_for_selector("#topnav .tab.active")
        self.assertEqual(bar_links(hub), ["Tagging hub", "Team Report"])
        # ...and on the tagging page itself, top right.
        self.assertEqual(hub.get_attribute(".site-account summary", "title"), "Signed in as Casey · Tagger")
        text = hub.text_content("#data-editor")
        self.assertIn("saves to the team site as you go", text)
        self.assertNotIn("Export annotations JSON", text)
        tctx.close()
        self.assertEqual(self.errors, [])

    def test_5_published_report_carries_no_site_data(self):
        status, html = Api(self.base, self.team).call("GET", "/api/report", raw=True)
        html = html.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertNotIn("window.__STATTO_APP__=", html)
        self.assertNotIn("window.__STATTO_SYNC__=", html)
        # (report.js mentions the stats engine's path for the editor's on-demand
        # loader; what matters is that nothing in the file loads it.)
        self.assertNotIn('<script src="/assets/stats.js"', html)

    def test_7_a_second_team_and_switching(self):
        ctx = self.context()
        home = self.sign_in(ctx, "editor", EDITOR_PW)
        # Upload new team, from the team switcher.
        home.click(".site-teams summary")
        home.click(".site-teams a:has-text('Upload new team')")
        home.wait_for_url("**/new")
        home.set_input_files("#f-new [name=statto]", self.files["full.statto"])
        home.fill("#f-new [name=name]", "Other Club")
        home.click("#f-new button[type=submit]")
        home.wait_for_url("**/t/other-club/")
        home.wait_for_selector("#home:not([hidden])")
        self.assertIn("3 games", home.text_content(".home-card >> nth=0"))
        self.assertIn("0 events tagged", home.text_content(".home-card >> nth=1"), "nothing shared with the first team")
        self.assertIn("Not published yet", home.text_content(".home-card >> nth=2"))

        # Both teams in the switcher; switching keeps you on the same page.
        editor = ctx.new_page()
        editor.goto(self.base + "/t/other-club/editor")
        editor.wait_for_selector("table.setup-games")
        self.assertEqual(editor.text_content(".site-teams summary").replace("▾", "").strip(), "Other Club")
        editor.click(".site-teams summary")
        names = editor.eval_on_selector_all(".site-teams .site-menu-item", "e => e.map(x => x.textContent)")
        self.assertEqual(names, ["Sample Club 2025", "✓ Other Club"])
        editor.click(".site-teams .site-menu-item:has-text('Sample Club 2025')")
        editor.wait_for_url("**/t/%s/editor" % self.team)
        rows = self.setup_rows(editor)
        self.assertEqual(rows[2], ["Tumbleweed", "https://youtu.be/TW", "Spring"], "the first team's set-up")
        ctx.close()

        # A tagger for the first team isn't signed in to the second...
        Api(self.base, "other-club").login("editor", EDITOR_PW).call(
            "POST", "/api/settings", {"passwords": {"tagger": "other-club-tagger"}})
        tctx = self.context()
        hub = self.sign_in(tctx, "tagger", TAGGER_PW, "Dana")
        hub.wait_for_selector(".game")
        other = tctx.new_page()
        other.goto(self.base + "/t/other-club/tag")
        other.wait_for_url("**/t/other-club/?next=*")
        other.wait_for_selector("#signin-cards:not([hidden])")
        # ...until they sign in to it too; then the menu lists the other team.
        other.fill("#f-tagger [name=name]", "Dana")
        other.fill("#f-tagger [name=password]", "other-club-tagger")
        other.click("#f-tagger button")
        other.wait_for_selector(".game")
        other.click(".site-account summary")
        self.assertIn("Sample Club 2025", other.text_content(".site-account .site-menu"))
        hub.reload()
        hub.wait_for_selector(".game")  # still signed in to the first team
        tctx.close()
        self.assertEqual(self.errors, [])

    def test_8_admin_uploads_a_tags_file(self):
        # An old annotations file (a helper's "Export annotations JSON") for one
        # of the second team's games, plus one tag for another game.
        passes = passes_by_game(example_bytes())
        game, others = "Glass Cannons", [g for g in passes if g != "Glass Cannons"]
        mine, theirs = passes[game][:5], passes[others[0]][:1]
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        # One of them is already tagged on the site (by a tagger), with a different field.
        Api(self.base, "other-club").login("tagger", "other-club-tagger", "Pat").call("POST", "/api/tags", {"changes": [{"kind": "passes", "key": mine[0]["uuid"], "game": mine[0]["game"],
                                                   "data": {"release": "Forceside"}}]})
        path = os.path.join(self.tmp.name, "old_annotations.json")
        with open(path, "w") as f:
            json.dump({"version": 1, "teamName": TEAM, "blocks": {}, "points": {},
                       "passes": {p["uuid"]: {"hand": "Flick", "timestamp": 30 + i} for i, p in enumerate(mine + theirs)}}, f)

        ctx = self.context()
        hub = self.sign_in(ctx, "editor", EDITOR_PW, go="/tag", team="other-club")
        row = ".game:has-text('vs %s')" % game
        hub.wait_for_selector(row)
        self.assertIn("1/", hub.text_content(row))
        with hub.expect_file_chooser() as fc:
            hub.click(row + " >> button:has-text('Upload tags')")
        fc.value.set_files(path)
        hub.wait_for_selector("#flash >> text=Uploaded 5 tagged events")
        self.assertIn("Skipped 1 for other games", hub.text_content("#flash"))
        hub.wait_for_selector(row + " >> text=5/")
        ctx.close()

        # Saved on the site for that game only, merged with what was there,
        # and not shown as someone "tagging now".
        tags = {c["key"]: c for c in api.call("GET", "/api/tags?since=0")[1]["changes"]}
        self.assertEqual(tags[mine[0]["uuid"]]["data"], {"release": "Forceside", "hand": "Flick", "timestamp": 30})
        self.assertTrue(all(tags[p["uuid"]]["game"] == p["game"] for p in mine))
        self.assertNotIn(theirs[0]["uuid"], tags)
        active = api.call("GET", "/api/hub")[1]["games"][mine[0]["game"]]["active"]
        self.assertEqual([a["name"] for a in active], ["Pat"], "the upload isn't someone tagging now")

        # A tagger's hub shows the progress; taggers get no upload button.
        tctx = self.context()
        thub = self.sign_in(tctx, "tagger", "other-club-tagger", "Erin", team="other-club")
        thub.wait_for_selector(row + " >> text=5/")
        self.assertEqual(thub.locator("button:has-text('Upload tags')").count(), 0)
        tctx.close()
        self.assertEqual(self.errors, [])

    def test_9_handedness_and_defensive_schemes(self):
        team_api = self.editor_api()

        def saved_setup():
            return team_api.call("GET", "/api/season")[1]["data"]["setup"]

        # A tagger already has a game open before the admin changes anything.
        # Its YouTube player is a stand-in that counts players and, like
        # YouTube with an id it can't embed, reports an error.
        tctx = self.context()
        tctx.add_init_script("""window.__ytPlayers = 0; window.YT = { Player: function (id, opts) {
            window.__ytPlayers++; this.loadVideoById = function () { window.__ytPlayers++; };
            setTimeout(function () { opts.events.onError({ data: 2 }); }, 0); } };""")
        hub = self.sign_in(tctx, "tagger", TAGGER_PW, "Fran")
        hub.wait_for_selector(".game")
        hub.click(".game >> nth=0 >> .actions a.btn")
        hub.wait_for_selector("#topnav .tab.active")
        self.assertEqual(hub.evaluate("() => defSchemeChoices()"),
                         ["Force forehand", "Force backhand", "Zone", "Force middle", "Force return"])
        self.assertIn("Receiver did not run through", hub.evaluate("() => ANNOTATION_VOCAB.turnoverReason"))

        ctx = self.context()
        page = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor")
        self.setup_rows(page)

        # Defensive schemes: untick one, add the team's own.
        schemes = page.eval_on_selector_all(".setup-scheme", "e => e.map(x => [x.textContent.trim(), x.querySelector('input').checked])")
        self.assertEqual(schemes, [[n, True] for n in ["Force forehand", "Force backhand", "Zone", "Force middle", "Force return"]])
        page.uncheck(".setup-scheme:has-text('Zone') input")
        page.fill(".setup-scheme-input", "Clam")
        page.press(".setup-scheme-input", "Enter")
        page.wait_for_selector(".setup-scheme:has-text('Clam') input:checked")
        want = ["Force forehand", "Force backhand", "Force middle", "Force return", "Clam"]
        wait_until(lambda: (saved_setup().get("defSchemes") or {}).get("selected") == want, message="schemes saved")
        # Saving the rest of the Set up tab keeps them.
        page.fill("table.setup-games tbody tr >> nth=0 >> input.setup-video-input", "https://youtu.be/GC")
        page.press("table.setup-games tbody tr >> nth=0 >> input.setup-video-input", "Tab")
        wait_until(lambda: saved_setup()["videoLinks"].get(page.evaluate("() => REPORT.games[0].uuid")) == "https://youtu.be/GC",
                   message="video link saved")
        self.assertEqual(saved_setup()["defSchemes"]["selected"], want)

        # The open tagging page picks them up by itself (it checks every 20s;
        # ask now rather than wait), keeping a value already tagged.
        self.assertEqual(hub.evaluate("() => window.__ytPlayers"), 1)
        hub.evaluate("() => syncSetupPoll()")
        wait_until(lambda: hub.evaluate("() => teamDefSchemes()") == want, message="tagging page has the new schemes")
        self.assertEqual(hub.evaluate("() => defSchemeChoices('Zone')"), want + ["Zone"])
        # This game's video link didn't change, so its player is left alone.
        hub.wait_for_timeout(300)
        self.assertEqual(hub.evaluate("() => window.__ytPlayers"), 1)
        tctx.close()

        # Handedness: every player, with throws to check on film.
        page.click("#topnav button.tab[data-target=handedness]")
        page.wait_for_selector("#handedness.active table.setup-hands")
        thrower = page.evaluate("() => REPORT.games[2].points[0].passes[0].thrower")
        row = "#handedness tr:has(td:text-is(%s))" % json.dumps(thrower)
        clips = page.eval_on_selector_all(row + " a.setup-hand-clip", "e => e.map(a => [a.textContent, a.href])")
        self.assertTrue(clips and len(clips) <= 3, clips)
        self.assertTrue(all("vs Tumbleweed" in t and "youtube.com/watch?v=TW&t=" in h for t, h in clips), clips)
        page.click(row + " button:has-text('Left')")
        wait_until(lambda: saved_setup().get("playerHands") == {thrower: "Left"}, message="handedness saved")
        self.assertEqual(page.get_attribute(row + " button:has-text('Left')", "aria-pressed"), "true")
        # In the machine-readable export, with the team's schemes.
        export = page.evaluate("() => buildRawDataExportJSON(REPORT.games.map((g, i) => i))")
        hands = {r["name"]: r["handedness"] for r in export["roster"]}
        self.assertEqual(hands[thrower], "Left")
        self.assertEqual(sum(1 for v in hands.values() if v), 1)
        self.assertEqual(export["defensiveSchemes"], want)
        # Clicking the chosen hand again clears it.
        page.click(row + " button:has-text('Left')")
        wait_until(lambda: saved_setup().get("playerHands") == {}, message="handedness cleared")
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_9b_tag_counts_agree_everywhere(self):
        """The hub, Season setup and the tagging page count a game's tags the
        same way: every taggable event, including pulls and defensive
        possessions (which once left the hub showing 0)."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        page = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(page)
        # Tag only point-level events of the second game: a pull and a defensive possession.
        gi = 1
        keys = page.evaluate("""gi => {
            const evs = StattoStats.gameEvents(REPORT.games[gi]);
            return [evs.find(e => e.kind === 'pull'), evs.find(e => e.kind === 'def')].map(e => e.uuid); }""", gi)
        game = page.evaluate("gi => REPORT.games[gi]", gi)
        api.call("POST", "/api/tags", {"changes": [
            {"kind": "points", "key": keys[0], "game": game["uuid"], "data": {"landX": 0.5, "landY": 0.5}},
            {"kind": "points", "key": keys[1], "game": game["uuid"], "data": {"defScheme": "Zone"}}]})
        page.reload()
        self.setup_rows(page)
        setup_count = page.text_content("table.setup-games tbody tr >> nth=%d >> .setup-tag-count" % gi)
        tagged, total = [int(x) for x in setup_count.split(" ")[0].split("/")]
        self.assertEqual(tagged, 2, setup_count)

        # The hub says the same...
        hub = ctx.new_page()
        hub.goto(self.base + "/t/other-club/tag")
        row = ".game:has-text('vs %s')" % game["opponent"]
        hub.wait_for_selector(row)
        self.assertIn("%d/%d tagged" % (tagged, total), hub.text_content(row))
        # ...and so does the game's tagging page (in its "All events" view).
        hub.click(row + " >> .actions a.btn")
        hub.wait_for_selector(".de-tagged-count")
        self.assertEqual(hub.text_content(".de-tagged-count"), "%d of %d events tagged in this view" % (tagged, total))
        # The home page counts the same events.
        home = ctx.new_page()
        home.goto(self.base + "/t/other-club/")
        home.wait_for_selector("#home:not([hidden])")
        n_tags = sum(1 for c in api.call("GET", "/api/tags?since=0")[1]["changes"] if c["data"])
        self.assertIn("%d events tagged" % n_tags, home.text_content(".home-card >> nth=1"))
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_9c_pull_out_of_bounds_tap_in(self):
        """An out-of-bounds pull stays tagged out of bounds, and a click on the
        field marks where it was tapped in, snapped to the middle of the field."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        page = self.sign_in(ctx, "tagger", "other-club-tagger", "Gale", team="other-club")
        page.wait_for_selector(".game")
        page.click(".game >> nth=0 >> .actions a.btn")
        page.wait_for_selector(".de-tagged-count")
        for _ in range(60):  # step to the first pull
            if page.text_content(".de-panel-title") == "Pull":
                break
            page.keyboard.press("ArrowRight")
        self.assertEqual(page.text_content(".de-panel-title"), "Pull")
        landing = "label.de-field:has-text('Landing') select"
        self.assertEqual(page.eval_on_selector_all(landing + " option", "e => e.map(o => o.textContent)"),
                         ["In-bounds (click the field)", "Out-of-bounds (click the field where disc tapped in)"])
        key = page.evaluate("() => StattoStats.gameEvents(REPORT.games[TAGONLY_GAME]).find(e => e.kind === 'pull').uuid")

        def saved():
            tags = {c["key"]: c["data"] for c in api.call("GET", "/api/tags?since=0")[1]["changes"] if c["kind"] == "points"}
            return tags.get(key) or {}

        def click_field(fx, fy):
            box = page.locator(".de-pitch svg").bounding_box()
            page.click(".de-pitch svg", position={"x": box["width"] * fx, "y": box["height"] * fy})

        # In bounds: the click is where it landed.
        click_field(0.2, 0.3)
        wait_until(lambda: saved().get("landX") is not None, message="landing saved")
        self.assertAlmostEqual(saved()["landX"], 0.2, delta=0.03)
        self.assertNotIn("outOfBounds", saved())

        # Out of bounds: the click is the tap-in spot, snapped to the middle.
        page.select_option(landing, "oob")
        page.wait_for_selector(".de-pull-status:has-text('click the field where the disc was tapped in')")
        click_field(0.1, 0.4)
        wait_until(lambda: saved().get("tapInY") is not None, message="tap-in saved")
        rec = saved()
        self.assertTrue(rec["outOfBounds"])
        self.assertEqual(rec["tapInX"], 0.5)
        self.assertAlmostEqual(rec["tapInY"], 0.4, delta=0.03)
        self.assertNotIn("landX", rec, "an out-of-bounds pull has no landing spot")
        page.wait_for_selector(".de-pull-status:has-text('tapped in at y')")
        self.assertEqual(page.locator(".de-pitch svg circle[stroke-dasharray]").count(), 1, "the tap-in marker")

        # The export marks it out of bounds with its tap-in spot.
        ectx = self.context()
        ed = self.sign_in(ectx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(ed)
        pulls = [p for p in ed.evaluate("() => buildRawDataExportJSON(REPORT.games.map((g, i) => i)).pullEvents") if p["outOfBounds"]]
        self.assertEqual(len(pulls), 1)
        self.assertEqual((pulls[0]["tapInX"], pulls[0]["landX"]), (0.5, None))
        self.assertAlmostEqual(pulls[0]["tapInY"], rec["tapInY"])
        ectx.close()

        # Back to in bounds: the tap-in spot goes.
        page.select_option(landing, "")
        wait_until(lambda: "tapInY" not in saved() and not saved().get("outOfBounds"), message="back to in bounds")
        ctx.close()
        self.assertEqual(self.errors, [])
    def test_9d_ignore_an_event(self):
        """"Ignore this event" leaves a pass out of every count and of the
        published Team Report's stats; "Stop ignoring" brings it back."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        page = self.sign_in(ctx, "tagger", "other-club-tagger", "Hal", team="other-club")
        page.wait_for_selector(".game")
        page.click(".game >> nth=0 >> .actions a.btn")
        page.wait_for_selector(".de-tagged-count")
        # Step to the game's first plain completed pass.
        target = page.evaluate("""() => {
            const evs = StattoStats.gameEvents(REPORT.games[TAGONLY_GAME]);
            const i = evs.findIndex(e => e.kind === 'pass' && !e.item.turnover && !e.item.assist && e.item.thrower);
            return { i, uuid: evs[i].uuid, thrower: evs[i].item.thrower, game: REPORT.games[TAGONLY_GAME].uuid }; }""")
        for _ in range(target["i"]):
            page.keyboard.press("ArrowRight")
        self.assertIn(target["thrower"], page.text_content(".de-panel-title"))
        before = page.text_content(".de-tagged-count")
        tagged, total = [int(x) for x in before.split(" events")[0].split(" of ")]

        page.click("button:has-text('Ignore this event')")
        page.wait_for_selector(".de-ignored-note")
        self.assertEqual(page.text_content(".de-tagged-count"),
                         "%d of %d events tagged in this view (1 ignored)" % (tagged, total - 1))

        def server_rec():
            tags = {c["key"]: c["data"] for c in api.call("GET", "/api/tags?since=0")[1]["changes"] if c["kind"] == "passes"}
            return tags.get(target["uuid"])
        wait_until(lambda: (server_rec() or {}).get("ignored") is True, message="ignore saved")

        # The hub leaves it out of the game's total.
        hub = ctx.new_page()
        hub.goto(self.base + "/t/other-club/tag")
        hub.wait_for_selector(".game")
        rows = hub.eval_on_selector_all(".game .meta", "e => e.map(x => x.textContent)")
        self.assertTrue(any("/%d tagged" % (total - 1) in r for r in rows), rows)

        # Published, the Team Report has no trace of it, and the thrower's throws drop by one.
        ectx = self.context()
        ed = self.sign_in(ectx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(ed)
        full_throws = ed.evaluate("t => REPORT.seasonLeaderboard.find(r => r.player === t).throws", target["thrower"])

        def publish_and_read():
            ed.click("text=Publish Team Report")
            ed.wait_for_selector(".app-dialog >> text=Team Report published")
            ed.click(".app-dialog button:has-text('Done')")
            html = api.call("GET", "/api/report", raw=True)[1].decode("utf-8")
            data = html.split('<script id="report-data" type="application/json">', 1)[1].split("</script>", 1)[0]
            return html, json.loads(data)
        html, report = publish_and_read()
        self.assertNotIn(target["uuid"], html)
        self.assertEqual(next(r for r in report["seasonLeaderboard"] if r["player"] == target["thrower"])["throws"], full_throws - 1)

        # Stop ignoring: it's back everywhere.
        page.click("button:has-text('Stop ignoring this event')")
        page.wait_for_selector("button:has-text('Ignore this event')")
        self.assertEqual(page.text_content(".de-tagged-count"), before)
        wait_until(lambda: not (server_rec() or {}).get("ignored"), message="un-ignore saved")

        # "Out of timeout" (above the ignore button) tags the throw, and clears.
        self.assertEqual(page.eval_on_selector_all(".de-flag-row ~ .de-ignore-row, .de-flag-row", "e => e.map(x => x.className)"),
                         ["controls-row de-flag-row", "controls-row de-ignore-row"])
        page.click("button:has-text('Out of timeout')")
        page.wait_for_selector("button.de-flag-btn[aria-pressed=true]")
        wait_until(lambda: (server_rec() or {}).get("outOfTimeout") is True, message="out of timeout saved")
        self.assertIn("Out of timeout", page.evaluate("k => filmTagValues(loadAnnotations().passes[k], FILM_PASS_TAG_KEYS)", target["uuid"]))
        page.click("button.de-flag-btn")
        page.wait_for_selector("button.de-flag-btn[aria-pressed=false]")
        wait_until(lambda: not (server_rec() or {}).get("outOfTimeout"), message="out of timeout cleared")

        # "Edit" (below the ignore button) corrects the thrower; the published
        # report credits the new one.
        page.click("button.de-edit-btn")
        thrower_sel = ".de-edit select[aria-label=Thrower]"
        page.wait_for_selector(thrower_sel)
        options = page.eval_on_selector_all(thrower_sel + " option", "e => e.map(o => o.value)")
        new_thrower = next(n for n in options if n != target["thrower"])
        page.select_option(thrower_sel, new_thrower)
        wait_until(lambda: ((server_rec() or {}).get("edit") or {}).get("thrower") == new_thrower, message="edit saved")
        self.assertIn(new_thrower + " →", page.text_content(".de-panel-title"))
        self.assertIn("Thrower was " + target["thrower"], page.text_content(".de-edit"))
        ed.reload()
        self.setup_rows(ed)
        new_full = ed.evaluate("t => (REPORT.seasonLeaderboard.find(r => r.player === t) || {}).throws || 0", new_thrower)
        html, report = publish_and_read()
        passes = [p for g in report["games"] for pt in g["points"] for p in pt["passes"] if p["uuid"] == target["uuid"]]
        self.assertEqual(passes[0]["thrower"], new_thrower)
        self.assertEqual(next(r for r in report["seasonLeaderboard"] if r["player"] == new_thrower)["throws"], new_full + 1)
        page.click("button:has-text('Back to what Statto has')")
        wait_until(lambda: not (server_rec() or {}).get("edit"), message="edit cleared")
        self.assertIn(target["thrower"] + " →", page.text_content(".de-panel-title"))
        ed.reload()
        self.setup_rows(ed)
        html, report = publish_and_read()
        self.assertIn(target["uuid"], html)
        self.assertEqual(next(r for r in report["seasonLeaderboard"] if r["player"] == target["thrower"])["throws"], full_throws)
        ectx.close()
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_9e_opponent_called_timeout(self):
        """A defensive possession can be tagged "Opponent called timeout"."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        page = self.sign_in(ctx, "tagger", "other-club-tagger", "Ivy", team="other-club")
        page.wait_for_selector(".game")
        page.click(".game >> nth=0 >> .actions a.btn")
        page.wait_for_selector(".de-tagged-count")
        target = page.evaluate("""() => {
            const evs = StattoStats.gameEvents(REPORT.games[TAGONLY_GAME]);
            const i = evs.findIndex(e => e.kind === 'def');
            return { i, uuid: evs[i].uuid }; }""")
        for _ in range(target["i"]):
            page.keyboard.press("ArrowRight")
        self.assertTrue(page.text_content(".de-panel-title").startswith("Defensive possession"))
        # Above the ignore button.
        self.assertEqual(page.eval_on_selector_all(".de-flag-row, .de-ignore-row", "e => e.map(x => x.className)"),
                         ["controls-row de-flag-row", "controls-row de-ignore-row"])

        def server_rec():
            tags = {c["key"]: c["data"] for c in api.call("GET", "/api/tags?since=0")[1]["changes"] if c["kind"] == "points"}
            return tags.get(target["uuid"]) or {}
        page.click("button:has-text('Opponent called timeout')")
        page.wait_for_selector("button.de-flag-btn[aria-pressed=true]")
        wait_until(lambda: server_rec().get("oppTimeout") is True, message="opponent timeout saved")
        self.assertIn("Opponent called timeout", page.evaluate("k => filmTagValues(loadAnnotations().points[k], ['defScheme', 'oppTimeout'])", target["uuid"]))
        page.click("button.de-flag-btn")
        wait_until(lambda: not server_rec().get("oppTimeout"), message="cleared")
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_9f_turnover_pies_on_game_pages(self):
        """A game page in the Team Report shows our and the opponent's
        turnovers by tagged type, once any of them is tagged."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        ed = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(ed)
        pick = ed.evaluate("""() => {
            for (let gi = 0; gi < REPORT.games.length; gi++) {
                const evs = StattoStats.gameEvents(REPORT.games[gi]);
                const to = evs.find(e => e.kind === 'pass' && e.item.turnover);
                const bl = evs.find(e => e.kind === 'block');
                if (to && bl) return { gi, game: REPORT.games[gi].uuid, to: to.uuid, bl: bl.uuid,
                    turnovers: evs.filter(e => e.kind === 'pass' && e.item.turnover).length };
            }
            return null; }""")
        self.assertIsNotNone(pick)
        api.call("POST", "/api/tags", {"changes": [
            {"kind": "passes", "key": pick["to"], "game": pick["game"], "data": {"turnoverReason": ["Drop", "Miscommunication"]}},
            {"kind": "blocks", "key": pick["bl"], "game": pick["game"], "data": {"type": "Sky/boxout"}}]})
        ed.reload()
        self.setup_rows(ed)
        ed.click("text=Publish Team Report")
        ed.wait_for_selector(".app-dialog >> text=Team Report published")
        view = ctx.new_page()
        view.goto(self.base + "/t/other-club/view")
        view.wait_for_selector("#topnav button.tab")
        gid = "game-%d" % pick["gi"]
        view.evaluate("id => showView(id)", gid)
        cards = "#%s .pie-card" % gid
        view.wait_for_selector(cards)
        ours = view.eval_on_selector_all(cards + " >> nth=0 >> .pie-legend .pie-label", "e => e.map(x => x.textContent)")
        self.assertIn("Drop", ours)
        self.assertIn("Miscommunication", ours)
        if pick["turnovers"] > 1:
            self.assertIn("Not tagged", ours)
        self.assertEqual(view.text_content(cards + " >> nth=0 >> .pie-center-big"), str(pick["turnovers"]))
        self.assertIn("Sky/boxout", view.eval_on_selector_all(cards + " >> nth=1 >> .pie-legend .pie-label", "e => e.map(x => x.textContent)"))
        ctx.close()
        self.assertEqual(self.errors, [])


    def test_9g_film_analysis_tabs(self):
        """Tags feed the film sections: a player's throwing profile, the
        Season's turnover trend, the Defense tab and My clips."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        ed = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(ed)
        pick = ed.evaluate("""() => {
            for (let gi = 0; gi < REPORT.games.length; gi++) {
                const evs = StattoStats.gameEvents(REPORT.games[gi]);
                const pa = evs.find(e => e.kind === 'pass' && !e.item.turnover && e.item.thrower);
                const pull = evs.find(e => e.kind === 'pull');
                const def = evs.find(e => e.kind === 'def');
                if (pa && pull && def) return { game: REPORT.games[gi].uuid, pass: pa.uuid, thrower: pa.item.thrower,
                    pull: pull.uuid, def: def.uuid };
            }
            return null; }""")
        self.assertIsNotNone(pick)
        api.call("POST", "/api/tags", {"changes": [
            {"kind": "passes", "key": pick["pass"], "game": pick["game"], "data": {"hand": "Backhand", "timestamp": 75}},
            {"kind": "points", "key": pick["pull"], "game": pick["game"], "data": {"puller": pick["thrower"], "outOfBounds": True, "timestamp": 30}},
            {"kind": "points", "key": pick["def"], "game": pick["game"], "data": {"defScheme": "Person"}}]})
        ed.reload()
        self.setup_rows(ed)
        ed.click("text=Publish Team Report")
        ed.wait_for_selector(".app-dialog >> text=Team Report published")
        # The tagging page's player has the film-room controls too.
        tagp = ctx.new_page()
        tagp.goto(self.base + "/t/other-club/tag?game=" + pick["game"])
        tagp.wait_for_selector("#data-editor .de-film .film-bar", state="attached")
        self.assertEqual(tagp.eval_on_selector_all("#data-editor .film-bar .film-speed", "b => b.length"), 5)
        tagp.close()
        view = ctx.new_page()
        view.goto(self.base + "/t/other-club/view")
        view.wait_for_selector("#topnav button.tab")
        view.evaluate("() => showView('defense')")
        view.wait_for_selector("#defense .film-table")
        text = view.text_content("#defense")
        self.assertIn("Schemes", text)
        self.assertIn("Person", text)
        self.assertIn("Pullers", text)
        self.assertIn(pick["thrower"], text)
        # Every Defense table sorts by any column, both ways; "Not tagged" stays last.
        schemes = "#defense .film-table >> nth=0"
        head = schemes + " >> th >> nth=1"
        view.click(head)
        self.assertEqual(view.get_attribute(head, "aria-sort"), "descending")
        view.click(head)
        self.assertEqual(view.get_attribute(head, "aria-sort"), "ascending")
        self.assertEqual(view.text_content(schemes + " >> tbody tr >> nth=-1 >> td >> nth=0"), "Not tagged")
        self.assertEqual(view.eval_on_selector_all("#defense .film-table", "ts => ts.every(t => t.classList.contains('sortable'))"), True)
        # Field Analysis's video player has the same controls.
        view.evaluate("() => showView('field-analysis')")
        self.assertEqual(view.eval_on_selector_all("#field-analysis .film-bar .film-speed", "b => b.length"), 5)
        view.evaluate("() => showView('my-clips')")
        view.wait_for_selector("#my-clips select")
        view.select_option("#my-clips select", pick["thrower"])
        view.wait_for_selector("#my-clips .my-clips li")
        clips = view.text_content("#my-clips")
        self.assertIn("Throw to", clips)
        self.assertIn("Pull", clips)
        self.assertIn("Backhand", clips)
        # A timestamped link plays in the page, started at its second (YouTube's
        # own page would resume wherever you last stopped watching).
        view.evaluate("""() => { const a = document.createElement('a');
            a.href = 'https://www.youtube.com/watch?v=abcDEF12345&t=75s'; a.id = 'clip-test'; a.textContent = '▶ Pt 3 · Throw';
            document.querySelector('#my-clips').appendChild(a); }""")
        referers = []
        def fake_youtube(route):
            referers.append(route.request.headers.get("referer"))
            route.fulfill(body=FAKE_EMBED, content_type="text/html")
        view.route("https://www.youtube.com/**", fake_youtube)
        view.click("#clip-test")
        frame = view.wait_for_selector(".clip-dock iframe")
        src = frame.get_attribute("src")
        self.assertIn("/embed/abcDEF12345?start=75&autoplay=1", src)
        self.assertIn("origin=" + urllib.parse.quote(self.base, safe=""), src)
        self.assertEqual(frame.get_attribute("referrerpolicy"), "strict-origin-when-cross-origin")
        self.assertEqual(view.text_content(".clip-dock-title"), "Pt 3 · Throw")
        # YouTube refuses an embed that arrives without a Referer (Error 153).
        wait_until(lambda: referers, message="the embed request")
        self.assertTrue(referers[0] and referers[0].startswith(self.base), referers)
        # Docked beside the links, not over them: the page makes room for it.
        self.assertTrue(view.evaluate("() => document.body.classList.contains('clip-dock-open')"))
        box = view.query_selector(".clip-dock").bounding_box()
        main = view.query_selector("main").bounding_box()
        self.assertLessEqual(main["x"] + main["width"], box["x"])
        # Film-room controls under it: buttons and keys drive the player.
        view.wait_for_selector(".clip-dock .film-bar .film-speed")
        self.assertEqual(view.eval_on_selector_all(".clip-dock .film-speed", "b => b.map(x => x.textContent)"),
                         ["0.25×", "0.5×", "1×", "1.5×", "2×"])
        wait_until(lambda: embed_commands(view) is not None, message="the embed")
        view.click(".clip-dock .film-speed >> text=0.5×")
        wait_until(lambda: ["setPlaybackRate", [0.5]] in embed_commands(view), message="speed 0.5")
        view.keyboard.press("k")
        wait_until(lambda: ["pauseVideo", []] in embed_commands(view), message="K pauses")
        view.keyboard.press("Shift+Period")  # ">" : one frame on
        wait_until(lambda: any(c[0] == "seekTo" and 75.02 < c[1][0] < 75.05 for c in embed_commands(view)), message="a frame step")
        view.keyboard.press("BracketRight")  # faster: 0.5 -> 1
        wait_until(lambda: ["setPlaybackRate", [1]] in embed_commands(view), message="] speeds up")
        # Hold J to rewind: a run of seeks backwards; let go and it stops.
        view.keyboard.down("j")
        view.wait_for_timeout(900)
        view.keyboard.up("j")
        seeks = [c[1][0] for c in embed_commands(view) if c[0] == "seekTo"]
        self.assertGreaterEqual(len(seeks), 4)
        self.assertLess(seeks[-1], 75)
        n = len(embed_commands(view))
        view.wait_for_timeout(400)
        self.assertFalse(any(c[0] == "seekTo" for c in embed_commands(view)[n:]), "rewinding stopped")
        # Tap L: jump forward 5s. R: back to the clip's start.
        view.keyboard.press("l")
        wait_until(lambda: abs(embed_commands(view)[-1][1][0] - (seeks[-1] + 5)) < 0.6 if embed_commands(view)[-1][0] == "seekTo" else False,
                   message="L jumps 5s")
        view.keyboard.press("r")
        wait_until(lambda: ["seekTo", [75, True]] in embed_commands(view), message="R goes back to the clip")
        # Loop the play.
        view.click(".clip-dock .film-loop")
        self.assertIn("on", view.get_attribute(".clip-dock .film-loop", "class"))

        # Drag its left edge to resize it; the page follows, and the size sticks.
        handle = view.query_selector(".clip-dock-resizer").bounding_box()
        x, y = handle["x"] + handle["width"] / 2, handle["y"] + handle["height"] / 2
        view.mouse.move(x, y)
        view.mouse.down()
        view.mouse.move(x - 150, y, steps=5)
        view.mouse.up()
        wider = view.query_selector(".clip-dock").bounding_box()
        self.assertAlmostEqual(wider["width"], box["width"] + 150, delta=4)
        self.assertLessEqual(view.query_selector("main").bounding_box()["x"] + view.query_selector("main").bounding_box()["width"], wider["x"])
        self.assertIn('"w":', view.evaluate("() => localStorage.getItem('statto-clip-dock-size')"))

        # Pop it out into a window of its own (to move to another screen).
        popup_requests = []
        def popup_youtube(route):
            popup_requests.append((route.request.url, route.request.headers.get("referer")))
            route.fulfill(body=FAKE_EMBED, content_type="text/html")
        view.context.route("https://www.youtube.com/**", popup_youtube)
        with view.context.expect_page() as popup:
            view.click(".clip-dock-popout")
        win = popup.value
        frame = win.wait_for_selector("#stage iframe")
        self.assertIn("/embed/abcDEF12345?start=", frame.get_attribute("src"))
        self.assertEqual(win.text_content("#title"), "Pt 3 · Throw")
        win.wait_for_selector("#film .film-bar .film-speed")
        wait_until(lambda: embed_commands(win) is not None, message="the pop-out's embed")
        win.keyboard.press("k")
        wait_until(lambda: ["pauseVideo", []] in embed_commands(win), message="K pauses in the pop-out")
        # It keeps the report's address, so YouTube gets a Referer (no Error 153).
        wait_until(lambda: any("start=" in u for u, _ in popup_requests), message="the pop-out's embed request")
        self.assertTrue(all(r and r.startswith(self.base) for _, r in popup_requests), popup_requests)
        self.assertIsNone(view.query_selector(".clip-dock"))
        # While it's open, clip links play there.
        view.evaluate("""() => { const a = document.createElement('a');
            a.href = 'https://www.youtube.com/watch?v=xyzXYZ98765&t=200s'; a.id = 'clip-test-2'; a.textContent = '▶ Pt 9 · Block';
            document.querySelector('#my-clips').appendChild(a); }""")
        view.click("#clip-test-2")
        wait_until(lambda: "start=200" in (win.get_attribute("#stage iframe", "src") or ""), message="the next clip in the pop-out")
        self.assertEqual(win.text_content("#title"), "Pt 9 · Block")
        self.assertIsNone(view.query_selector(".clip-dock"))
        # Back into the page: the dock returns with the same clip.
        win.click("#back")
        view.wait_for_selector(".clip-dock iframe")
        self.assertIn("/embed/xyzXYZ98765?start=", view.get_attribute(".clip-dock iframe", "src"))
        self.assertEqual(view.text_content(".clip-dock-title"), "Pt 9 · Block")
        view.click(".clip-dock-close")
        self.assertIsNone(view.query_selector(".clip-dock"))
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_9h_publishing_shows_progress_and_errors(self):
        """Publish says what it's doing while it works, and an error stays on
        screen instead of the button seeming to do nothing."""
        ctx = self.context()
        ed = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(ed)
        # Hold the upload so the progress is visible, then let it fail.
        held = []
        ed.route("**/api/report", lambda route: held.append(route) if route.request.method == "PUT" else route.continue_())
        ed.click("text=Publish Team Report")
        ed.wait_for_selector(".publish-dialog >> text=Publishing the Team Report")
        wait_until(lambda: held, message="the upload")
        self.assertIn("Uploading the Team Report", ed.text_content(".publish-dialog .publish-step"))
        self.assertTrue(ed.is_disabled(".publish-dialog .cropper-actions button"))
        held[0].fulfill(status=500, content_type="application/json", body=json.dumps({"error": "Something broke on the site."}))
        ed.wait_for_selector(".publish-failed >> text=Couldn’t publish the Team Report")
        self.assertIn("Something broke on the site.", ed.text_content(".publish-failed"))
        self.assertIn("still sees the last Team Report", ed.text_content(".publish-failed"))
        ed.click(".publish-failed button:has-text('Close')")
        # And once the site answers, it publishes as before.
        ed.unroute("**/api/report")
        ed.click("text=Publish Team Report")
        ed.wait_for_selector(".app-dialog >> text=Team Report published")
        self.assertIsNone(ed.query_selector(".publish-dialog"))
        ed.click(".app-dialog button:has-text('Done')")

        # The preview's clips play too: its page has a real address, so the
        # embed carries a Referer (a blob: preview sent none: Error 153).
        with ctx.expect_page() as popup:
            ed.click("text=Preview Team Report")
        pv = popup.value
        pv.wait_for_selector("#topnav button.tab")
        referers = []
        def fake_youtube(route):
            referers.append(route.request.headers.get("referer"))
            route.fulfill(body=FAKE_EMBED, content_type="text/html")
        pv.route("https://www.youtube.com/**", fake_youtube)
        pv.evaluate("""() => { const a = document.createElement('a');
            a.href = 'https://www.youtube.com/watch?v=abcDEF12345&t=12s'; a.id = 'clip-test'; a.textContent = '▶ clip';
            document.querySelector('main').prepend(a); }""")
        pv.click("#clip-test")
        pv.wait_for_selector(".clip-dock iframe")
        wait_until(lambda: referers, message="the preview's embed request")
        self.assertTrue(referers[0] and referers[0].startswith(self.base), referers)
        ctx.close()
        self.assertEqual(self.errors, [])

    def test_9i_player_report_generator(self):
        """The admin's Player Report Generator: one player's Player Analysis,
        Defense, Offense and Puller sections, from the latest data, with
        sortable tables and pulls that play in the docked player."""
        api = Api(self.base, "other-club").login("editor", EDITOR_PW)
        ctx = self.context()
        ed = self.sign_in(ctx, "editor", EDITOR_PW, go="/editor", team="other-club")
        self.setup_rows(ed)
        # A pull in the first game (it has a video link), landing in bounds.
        pick = ed.evaluate("""() => {
            const g = REPORT.games[0];
            const evs = StattoStats.gameEvents(g);
            const pull = evs.find(e => e.kind === 'pull');
            const pt = pull.pt;
            return { game: g.uuid, pull: pull.uuid, puller: pt.lineup[0].player }; }""")
        api.call("POST", "/api/tags", {"changes": [
            {"kind": "points", "key": pick["pull"], "game": pick["game"],
             "data": {"puller": pick["puller"], "landX": 0.4, "landY": 0.3, "timestamp": 42}}]})
        ed.fill("table.setup-games tbody tr >> nth=0 >> input.setup-video-input", "https://youtu.be/abcDEF12345")
        ed.press("table.setup-games tbody tr >> nth=0 >> input.setup-video-input", "Tab")
        wait_until(lambda: (((api.call("GET", "/api/season")[1].get("data") or {}).get("setup") or {}).get("videoLinks") or {}).get(pick["game"]) == "https://youtu.be/abcDEF12345",
                   message="the video link to save")
        ctx.close()

        ctx = self.context()
        page = self.sign_in(ctx, "editor", EDITOR_PW, go="/players", team="other-club")
        page.route("https://www.youtube.com/**", lambda route: route.fulfill(body=FAKE_EMBED, content_type="text/html"))
        page.wait_for_selector("#player-report select.pr-player")
        self.assertEqual(page.text_content(".site-bar .site-link.active"), "Player Report Generator")
        page.select_option("#player-report select.pr-player", pick["puller"])
        page.wait_for_selector("#pr-puller")
        self.assertEqual(page.text_content("#player-report .pr-name"), pick["puller"])
        report = page.text_content("#player-report")
        for heading in ("Season Totals", "Defense", "Blocks", "Defensive possessions", "Offense",
                        "Offensive possessions", "Thrower / receiver map", "Throws breakdown",
                        "Their turnovers", "Turnovers that weren’t their fault", "Puller"):
            self.assertIn(heading, report)
        # The peer group: a guess with its reasons, the others in it, and the
        # peer columns on Season Totals.
        label = page.text_content("#player-report .pr-bucket-label")
        self.assertRegex(label, r"^[OD]-line (handler|cutter)")
        self.assertIn("-line", page.text_content("#player-report .pr-bucket-why"))
        heads = page.eval_on_selector_all("#player-report .pr-peer-table thead th", "t => t.map(x => x.textContent)")
        self.assertEqual(heads[2:], ["Peer average", "Team percentile", "Peer percentile"])
        self.assertRegex(page.text_content("#player-report .pr-peer-table tbody tr >> nth=0"), r"\d+(st|nd|rd|th)")
        # Overriding the line saves with the season and moves them.
        other = "D" if label.startswith("O") else "O"
        page.select_option("#player-report .pr-bucket select[data-field=line]", other)
        page.wait_for_selector("#player-report .pr-bucket-label:has-text('%s-line')" % other)
        page.wait_for_selector("#player-report .pr-bucket-status:has-text('Saved')")
        roles = (api.call("GET", "/api/season")[1].get("data") or {}).get("playerRoles") or {}
        self.assertEqual(roles["players"][pick["puller"]], {"line": other})
        page.select_option("#player-report .pr-bucket select[data-field=line]", "")
        page.wait_for_selector("#player-report .pr-bucket-label:has-text('%s')" % label.split(" ")[0])
        page.wait_for_selector("#player-report .pr-bucket-status:has-text('Saved')")

        # Possessions tables sort both ways from their headings.
        first = lambda: page.text_content("#pr-offense .film-table tbody tr:not(.film-foot) td:nth-child(3) >> nth=0")
        page.click("#pr-offense .film-table >> nth=0 >> th:has-text('Touches')")
        hi = first()
        page.click("#pr-offense .film-table >> nth=0 >> th:has-text('Touches')")
        lo = first()
        self.assertGreaterEqual(int(hi), int(lo))
        self.assertEqual(page.get_attribute("#pr-offense .film-table >> nth=0 >> th:has-text('Touches')", "aria-sort"), "ascending")
        # The map's arrows are clickable; their pull plays beside the map.
        self.assertGreater(page.eval_on_selector_all("#pr-offense .pr-map line", "l => l.length"), 0)
        self.assertGreater(page.eval_on_selector_all("#pr-puller .pr-pull-mine", "g => g.length"), 0)
        page.click("#pr-puller .pr-pull-mine >> nth=0", force=True)
        page.wait_for_selector(".clip-dock iframe")
        self.assertIn("start=42", page.get_attribute(".clip-dock iframe", "src"))
        # A player with a throwaway: it's marked on their possession and listed
        # in their turnovers, with the receiver's WMP/MMP.
        who = page.evaluate("""() => { for (const g of REPORT.games) for (const pt of g.points) for (const p of pt.passes || [])
            if (p.turnover && p.throwerError && !p.receiverError && p.receiver && REPORT.playerGenders[p.receiver] != null) return [p.thrower, p.receiver];
            return null; }""")
        self.assertIsNotNone(who)
        page.select_option("#player-report select.pr-player", who[0])
        page.wait_for_selector("#pr-offense tr.pr-err")
        self.assertIn("Throwing error", page.text_content("#pr-offense tr.pr-err"))
        heads = page.eval_on_selector_all("#pr-offense .film-table >> nth=1 >> th", "t => t.map(x => x.textContent)")
        self.assertEqual(heads[:4], ["Game · Point", "Kind", "Other player", "Other is"])
        turnovers = page.text_content("#pr-offense .film-table >> nth=1")
        self.assertIn(who[1], turnovers)
        self.assertRegex(turnovers, "WMP|MMP")
        page.click("#pr-offense .film-table >> nth=1 >> th:has-text('Kind')")
        self.assertEqual(page.get_attribute("#pr-offense .film-table >> nth=1 >> th:has-text('Kind')", "aria-sort"), "ascending")
        # The throws breakdown switches to the receiver's side.
        page.click("#pr-offense .pr-tb-head button:has-text('Receiver')")
        page.wait_for_selector("#pr-offense .pr-tb-head:has-text('Receiver breakdown')")
        self.assertIn("throws to " + who[0], page.text_content("#pr-offense .pr-tb"))
        page.click("#pr-offense .pr-tb-head button:has-text('Thrower')")
        page.wait_for_selector("#pr-offense .pr-tb-head:has-text('Throws breakdown')")
        # Every column filters, and filters on several columns combine.
        poss = "#pr-offense .film-table >> nth=0"
        total = page.eval_on_selector_all(poss + " >> tbody tr:not(.film-foot)", "r => r.length")
        page.fill(poss + " >> tr.film-filter-row th:nth-child(3) input[placeholder=min]", "1")
        touches = page.eval_on_selector_all(poss + " >> tbody tr", "r => r.map(x => Number(x.cells[2].textContent))")
        self.assertTrue(touches and all(t >= 1 for t in touches), touches)
        self.assertLess(len(touches), total)
        self.assertEqual(page.eval_on_selector_all(poss + " >> tbody tr.film-foot", "r => r.length"), 0)
        page.click(poss + " >> tr.film-filter-row th:nth-child(2) .film-filter-btn")
        page.click(".film-filter-panel:visible button:has-text('None')")
        page.click(".film-filter-panel:visible label:has-text('Throwing error')")
        page.click("body", position={"x": 5, "y": 5})
        rows = page.eval_on_selector_all(poss + " >> tbody tr", "r => r.map(x => x.className)")
        self.assertTrue(rows and all(c == "pr-err" for c in rows), rows)
        self.assertIn("Showing %d of %d rows" % (len(rows), total), page.text_content("#pr-offense .film-filter-count >> nth=0"))
        page.click("#pr-offense .film-filter-count >> nth=0 >> text=Clear filters")
        self.assertEqual(page.eval_on_selector_all(poss + " >> tbody tr:not(.film-foot)", "r => r.length"), total)
        ctx.close()
        self.assertEqual(self.errors, [])

# A stand-in for YouTube's embed: it speaks the same postMessage protocol as
# the real player (commands in, "infoDelivery" reports out) and logs every
# command, so the film-room controls can be checked without YouTube.
FAKE_EMBED = """<!doctype html><body style="margin:0;background:#222"><script>
const q = new URLSearchParams(location.search);
let t = Number(q.get('start') || 0), state = 1, rate = 1;
window.cmds = [];
function send() {
  parent.postMessage(JSON.stringify({ event: 'infoDelivery', info: { currentTime: t, playerState: state, playbackRate: rate,
    availablePlaybackRates: [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2] } }), '*');
}
addEventListener('message', (e) => {
  let d; try { d = JSON.parse(e.data); } catch (err) { return; }
  if (d.event === 'command') {
    window.cmds.push([d.func, d.args]);
    if (d.func === 'seekTo') t = d.args[0];
    if (d.func === 'pauseVideo') state = 2;
    if (d.func === 'playVideo') state = 1;
    if (d.func === 'setPlaybackRate') rate = d.args[0];
  }
  send();
});
</script></body>"""


def embed_commands(page):
    """The commands the (fake) embedded player on this page has received."""
    for f in page.frames:
        if "/embed/" in f.url:
            return f.evaluate("() => window.cmds")
    return None


def passes_by_game(statto):
    """{opponent: [{uuid, game}]} for every pass in a .statto export."""
    import io
    import zipfile
    rel = json.loads(zipfile.ZipFile(io.BytesIO(statto)).read("data.json"))["teams"][0]["data"]["relations"]
    games = {g["uuid"]: g["opponent"] for g in rel["games"]}
    point_game = {p["uuid"]: p["gameUUID"] for p in rel["points"]}
    poss_game = {p["uuid"]: point_game.get(p["pointUUID"]) for p in rel["possessions"]}
    out = {}
    for pa in rel["passes"]:
        g = poss_game.get(pa.get("possessionUUID"))
        if g in games:
            out.setdefault(games[g], []).append({"uuid": pa["uuid"], "game": g})
    return out


def v1_database(statto, tagger_pw, session_token):
    """SQL for a site from before teams (schema 1): one team's data in
    team-less tables, with a signed-in tagger."""
    import base64
    import hashlib

    def pw_hash(pw):
        salt = b"0123456789abcdef"
        bits = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 10000)
        return "pbkdf2$10000$%s$%s" % (base64.b64encode(salt).decode(), base64.b64encode(bits).decode())

    def q(v):
        return "'" + str(v).replace("'", "''") + "'"
    token_hash = base64.b64encode(hashlib.sha256(session_token.encode()).digest()).decode()
    season = json.dumps({"statto": "custom-data", "setup": {"version": 2, "note": "from before teams"}})
    now = int(time.time())
    return ";\n".join([
        "CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
        "CREATE TABLE sessions (token_hash TEXT PRIMARY KEY, role TEXT NOT NULL, name TEXT, created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL)",
        "CREATE TABLE login_failures (ip TEXT NOT NULL, at INTEGER NOT NULL)",
        "CREATE TABLE blob_parts (name TEXT NOT NULL, part INTEGER NOT NULL, data BLOB NOT NULL, PRIMARY KEY (name, part))",
        "CREATE TABLE blobs (name TEXT PRIMARY KEY, parts INTEGER NOT NULL, size INTEGER NOT NULL, content_type TEXT, revision INTEGER NOT NULL DEFAULT 0, updated_at INTEGER NOT NULL, updated_by TEXT)",
        "CREATE TABLE tags (kind TEXT NOT NULL, key TEXT NOT NULL, game TEXT, data TEXT, updated_by TEXT, updated_at INTEGER NOT NULL, seq INTEGER NOT NULL, PRIMARY KEY (kind, key))",
        "CREATE TABLE claims (game TEXT PRIMARY KEY, name TEXT, status TEXT NOT NULL, updated_at INTEGER NOT NULL)",
        "CREATE TABLE activity (game TEXT NOT NULL, name TEXT NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (game, name))",
        "INSERT INTO settings VALUES ('schema_version', '1'), ('team_name', 'RAMP 2026'), ('viewer_open', '1'), ('game_count', '3'), "
        "('password_tagger', %s), ('password_editor', %s)" % (q(pw_hash(tagger_pw)), q(pw_hash(EDITOR_PW))),
        "INSERT INTO blob_parts VALUES ('statto', 0, X'%s'), ('season', 0, X'%s')" % (statto.hex(), season.encode().hex()),
        "INSERT INTO blobs VALUES ('statto', 1, %d, 'application/octet-stream', 1, %d, 'Admin'), "
        "('season', 1, %d, 'application/json', 4, %d, 'Admin')" % (len(statto), now, len(season.encode()), now),
        "INSERT INTO tags VALUES ('passes', 'P1', 'G1', '{\"hand\":\"Flick\"}', 'Alex', %d, 1), "
        "('blocks', 'B1', 'G1', '{\"kind\":\"Layout\"}', 'Alex', %d, 2)" % (now, now),
        "INSERT INTO claims VALUES ('G1', 'Alex', 'tagging', %d)" % now,
        "INSERT INTO sessions VALUES (%s, 'tagger', 'Alex', %d, %d)" % (q(token_hash), now, now + 86400),
    ]) + ";\n"


class UpgradeTests(unittest.TestCase):
    """A site from before teams: its data becomes the first team, and old
    links and sign-ins keep working."""

    def test_upgrade_from_one_team(self):
        state = tempfile.mkdtemp()
        try:
            sql = os.path.join(state, "v1.sql")
            with open(sql, "w") as f:
                f.write(v1_database(example_bytes(), TAGGER_PW, "old-tagger-token"))
            subprocess.run([WRANGLER, "d1", "execute", "statto-team-site", "--local", "--persist-to", state, "--file", sql],
                           cwd=SITE, check=True, capture_output=True, timeout=120)
            site = LocalSite(editor_password=None, persist_to=state)
            try:
                base = site.base + "/t/ramp-2026"
                # The old addresses open the converted team.
                self.assertEqual(location_of(site.base + "/"), base + "/")
                self.assertEqual(location_of(site.base + "/tag?game=G1"), base + "/tag?game=G1")
                status = Api(site.base, "ramp-2026").call("GET", "/api/status")[1]
                self.assertEqual(status["teamName"], "RAMP 2026")
                self.assertTrue(status["taggerReady"])
                self.assertTrue(status["viewerOpen"], "team settings carried over")
                # The tagger who was signed in still is, on the team.
                tagger = Api(site.base, "ramp-2026")
                tagger.cookies["statto_session"] = "old-tagger-token"
                tags = tagger.call("GET", "/api/tags?since=0")[1]
                self.assertEqual(sorted(c["key"] for c in tags["changes"]), ["B1", "P1"])
                self.assertEqual(tags["seq"], 2)
                self.assertEqual(tagger.call("GET", "/api/hub")[1]["games"]["G1"]["claim"]["name"], "Alex")
                self.assertEqual(tagger.call("GET", "/api/season")[1]["data"]["setup"]["note"], "from before teams")
                self.assertEqual(tagger.call("GET", "/api/statto", raw=True)[1], example_bytes())
                self.assertEqual(tagger.call("GET", "/api/teams", site=True)[0], 401, "a tagger session isn't the admin")
                # The passwords still work: the tagger's for the team, the admin's for everything.
                Api(site.base, "ramp-2026").login("tagger", TAGGER_PW, "Blake")
                admin = Api(site.base).login("editor", EDITOR_PW)
                self.assertEqual([t["slug"] for t in admin.call("GET", "/api/teams")[1]["teams"]], ["ramp-2026"])
                # New tags carry on from the old sequence.
                self.assertEqual(tagger.call("POST", "/api/tags", {"changes": [{"kind": "passes", "key": "P2", "game": "G1", "data": {}}]})[1]["seq"], 3)
            finally:
                site.stop()
        finally:
            shutil.rmtree(state, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
