import json
from django.test import TestCase, Client


def jpost(c, url, data, token=None):
    h = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
    return c.post(url, json.dumps(data), content_type="application/json", **h)


def jget(c, url, token=None):
    h = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
    return c.get(url, **h)


class NoteVaultTests(TestCase):
    def setUp(self):
        self.c = Client()

    def register(self, u="alice", p="secret1"):
        return jpost(self.c, "/api/register", {"username": u, "password": p})

    def test_health(self):
        r = self.c.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

    def test_register_ok(self):
        r = self.register()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["username"], "alice")
        self.assertEqual(len(r.json()["token"]), 48)

    def test_register_duplicate(self):
        self.register()
        r = self.register()
        self.assertEqual(r.status_code, 409)

    def test_register_short_password(self):
        r = self.register(p="123")
        self.assertEqual(r.status_code, 400)

    def test_login_ok_and_bad(self):
        self.register()
        ok = jpost(self.c, "/api/login", {"username": "alice", "password": "secret1"})
        self.assertEqual(ok.status_code, 200)
        bad = jpost(self.c, "/api/login", {"username": "alice", "password": "wrong1"})
        self.assertEqual(bad.status_code, 401)

    def test_notes_require_auth(self):
        self.assertEqual(self.c.get("/api/notes").status_code, 401)
        self.assertEqual(jpost(self.c, "/api/notes", {"title": "x"}).status_code, 401)

    def test_create_and_list_note(self):
        tok = self.register().json()["token"]
        r = jpost(self.c, "/api/notes", {"title": "Shopping", "body": "milk", "tags": ["home", "errands"]}, tok)
        self.assertEqual(r.status_code, 201)
        lst = jget(self.c, "/api/notes", tok).json()["notes"]
        self.assertEqual(len(lst), 1)
        self.assertEqual(lst[0]["tags"], ["home", "errands"])

    def test_title_required(self):
        tok = self.register().json()["token"]
        r = jpost(self.c, "/api/notes", {"title": "  "}, tok)
        self.assertEqual(r.status_code, 400)

    def test_ownership_isolation(self):
        t1 = self.register("alice", "secret1").json()["token"]
        t2 = self.register("bob", "secret2").json()["token"]
        n = jpost(self.c, "/api/notes", {"title": "private"}, t1).json()
        self.assertEqual(jget(self.c, f"/api/notes/{n['id']}", t2).status_code, 404)
        self.assertEqual(jget(self.c, "/api/notes", t2).json()["notes"], [])

    def test_update_note(self):
        tok = self.register().json()["token"]
        n = jpost(self.c, "/api/notes", {"title": "old"}, tok).json()
        h = {"HTTP_AUTHORIZATION": f"Bearer {tok}"}
        r = self.c.put(f"/api/notes/{n['id']}", json.dumps({"title": "new", "body": "b"}), content_type="application/json", **h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["title"], "new")

    def test_delete_note(self):
        tok = self.register().json()["token"]
        n = jpost(self.c, "/api/notes", {"title": "bye"}, tok).json()
        h = {"HTTP_AUTHORIZATION": f"Bearer {tok}"}
        r = self.c.delete(f"/api/notes/{n['id']}", **h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(jget(self.c, "/api/notes", tok).json()["notes"], [])

    def test_search(self):
        tok = self.register().json()["token"]
        jpost(self.c, "/api/notes", {"title": "Deploy checklist", "body": "vercel steps"}, tok)
        jpost(self.c, "/api/notes", {"title": "Grocery list", "body": "rice"}, tok)
        r = jget(self.c, "/api/notes?q=vercel", tok).json()["notes"]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["title"], "Deploy checklist")

    def test_tag_filter(self):
        tok = self.register().json()["token"]
        jpost(self.c, "/api/notes", {"title": "a", "tags": ["work"]}, tok)
        jpost(self.c, "/api/notes", {"title": "b", "tags": ["home"]}, tok)
        r = jget(self.c, "/api/notes?tag=work", tok).json()["notes"]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["title"], "a")
