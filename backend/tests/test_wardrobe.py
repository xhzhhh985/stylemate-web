from fastapi.testclient import TestClient

from app.main import app
from test_community import ApiFixture, PNG_ONE_PIXEL

G = "/api/v1/garments"
O = "/api/v1/outfits"
IMPORT = "/api/v1/wardrobe/import"
PUBLIC = "/api/v1/community/outfits"
SHIRT = dict(name="春日上衣", category="上衣", color="绿", season="春", style="通勤",
             tone="#abcdef", surface="#123456", imageUrl=PNG_ONE_PIXEL)
LOOK = dict(title="通勤", scene="上班", season="春", imageUrl=PNG_ONE_PIXEL)


class WardrobeTest(ApiFixture):
    def setUp(self):
        super().setUp()
        for client, name in [(self.author, "first"), (self.reader, "second")]:
            response = client.post("/api/v1/auth/register", json=dict(
                username=name, nickname=name, password="test-password",
            ))
            self.assertEqual(response.status_code, 201)
            self.assertEqual(client.get(G).json(), [])
            self.assertEqual(client.get(O).json(), [])

    def test_isolation_login_again_and_snapshots(self):
        a, b = self.author, self.reader
        one = a.post(G, json=SHIRT).json()
        two = a.post(G, json=dict(SHIRT, name="长裤", category="下装")).json()
        body = dict(LOOK, itemIds=[two["id"], one["id"]])
        look = a.post(O, json=body).json()
        self.assertEqual([i["name"] for i in look["garments"]], ["长裤", "春日上衣"])
        self.assertEqual(b.post(O, json=body).status_code, 404)
        self.assertEqual(a.post(O, json=dict(body, itemIds=[one["id"]]*2)).status_code, 422)
        self.assertEqual(b.get(PUBLIC).json(), [])
        garment, outfit = f"{G}/{one['id']}", f"{O}/{look['id']}"
        with TestClient(app) as other:
            self.assertEqual(other.get(G).status_code, 401)
            self.assertEqual(other.get(one["imageUrl"]).status_code, 401)
            other.post("/api/v1/auth/login", json=dict(username="first", password="test-password"))
            self.assertEqual(other.get(G).json(), [two, one])
            self.assertEqual(other.get(O).json(), [look])
        for path, payload in [(garment, SHIRT), (outfit, body)]:
            self.assertEqual(b.get(path).status_code, 404)
            self.assertEqual(b.put(path, json=payload).status_code, 404)
            self.assertEqual(b.delete(path).status_code, 404)
        self.assertEqual(b.post(outfit+"/publish").status_code, 404)
        for record in [one, look, *look["garments"]]:
            self.assertEqual(a.get(record["imageUrl"]).status_code, 200)
            self.assertEqual(b.get(record["imageUrl"]).status_code, 404)
        self.assertEqual(a.put(garment, json=dict(one, name="改名")).json()["name"], "改名")
        self.assertEqual(a.delete(garment).status_code, 204)
        self.assertEqual(a.get(outfit).json(), look)
        self.assertEqual(a.get(look["garments"][1]["imageUrl"]).status_code, 200)
        post = a.post(outfit+"/publish")
        self.assertEqual(post.status_code, 201)
        self.assertEqual(a.post(outfit+"/publish").status_code, 409)
        edited = a.put(outfit, json=dict(LOOK, title="新名字")).json()
        self.assertEqual(edited["serverId"], post.json()["id"])
        self.assertEqual(edited["garments"], look["garments"])
        self.assertEqual(a.delete(outfit).status_code, 204)
        self.assertEqual(a.get(look["imageUrl"]).status_code, 404)
        public = b.get(PUBLIC).json()[0]
        self.assertEqual(public["title"], "通勤")
        for record in [public, *public["garments"]]:
            self.assertEqual(b.get(record["imageUrl"]).status_code, 200)

    def test_replace_one_slot_preserves_retired_snapshot_and_separate_post(self):
        a, b = self.author, self.reader
        first, second, third = [a.post(G, json=dict(SHIRT, name=name)).json()
                                for name in ("上衣", "原下装", "新下装")]
        foreign = b.post(G, json=SHIRT).json()
        created = a.post(O, json=dict(LOOK, itemIds=[first["id"], second["id"]])).json()
        path = f"{O}/{created['id']}"
        post = a.post(path + "/publish").json()
        public = f"{PUBLIC}/{post['id']}"
        a.delete(f"{G}/{first['id']}")
        change = dict(LOOK, imageUrl="", title="换装", season="冬", style="复古",
                      itemIds=[first["id"], third["id"]])
        for endpoint, method in [(path, a.put), (public, a.patch)]:
            invalid = dict(change, itemIds=[first["id"], foreign["id"]])
            self.assertEqual(method(endpoint, json=invalid).status_code, 404)
            self.assertEqual(method(endpoint, json=dict(change, itemIds=[first["id"]])).status_code, 422)
        edited = a.put(path, json=change).json()
        self.assertEqual(edited["id"], created["id"])
        self.assertEqual(edited["garments"][0], created["garments"][0])
        self.assertEqual(edited["garments"][1]["name"], "新下装")
        self.assertEqual(edited["style"], "复古")
        self.assertIsNone(edited["imageUrl"])
        self.assertEqual(a.get(O).json(), [edited])
        self.assertEqual(b.get(PUBLIC).json()[0]["garments"], post["garments"])
        self.assertEqual(a.put(public + "/visibility", json={"withdrawn": True}).status_code, 200)
        changed = a.patch(public, json=dict(change, title="公开换装")).json()
        self.assertEqual(changed["id"], post["id"])
        self.assertEqual(changed["garments"][0], post["garments"][0])
        photo = changed["garments"][1]["imageUrl"]
        self.assertEqual(b.get(photo).status_code, 404)
        self.assertEqual(a.get(photo).status_code, 200)
        self.assertEqual(a.put(public + "/visibility", json={"withdrawn": False}).status_code, 200)
        self.assertEqual(b.get(photo).status_code, 200)
        self.assertEqual(b.get(PUBLIC).json()[0]["title"], "公开换装")
        self.assertEqual(a.get(O).json(), [edited])

    def test_sync_is_optional_and_keeps_post_identity_reactions_and_visibility(self):
        a, b = self.author, self.reader
        private = a.post(O, json=LOOK).json()
        path = f"{O}/{private['id']}"
        post = a.post(path + "/publish").json()
        public = f"{PUBLIC}/{post['id']}"
        for kind in ("like", "favorite"):
            b.put(public + "/reactions/" + kind).raise_for_status()
        a.put(path, json=dict(LOOK, title="仅私人")).raise_for_status()
        self.assertEqual(b.get(PUBLIC).json()[0]["title"], LOOK["title"])
        data = dict(LOOK, title="新穿搭", syncPostId=post["id"])
        self.assertEqual(a.put(path, json=dict(data, syncPostId=999)).status_code, 409)
        self.assertEqual(b.put(path, json=data).status_code, 404)
        self.assertEqual(a.get(path).json()["title"], "仅私人")
        a.put(public + "/visibility", json={"withdrawn": True}).raise_for_status()
        ids = [a.post(G, json=dict(SHIRT, name=name)).json()["id"] for name in ("新衣", "长裤")]
        data.update(itemIds=ids, imageUrl="")
        synced = a.put(path, json=data).json()
        self.assertEqual(synced["serverId"], post["id"])
        self.assertEqual(b.get(PUBLIC).json(), [])
        hidden = a.get("/api/v1/community/me").json()["posts"][0]
        self.assertTrue(hidden["withdrawn"])
        self.assertEqual(hidden["title"], "新穿搭")
        self.assertEqual(b.get(hidden["garments"][0]["imageUrl"]).status_code, 404)
        a.put(public + "/visibility", json={"withdrawn": False}).raise_for_status()
        a.put(path, json=dict(data, title="再次同步")).raise_for_status()
        visible, = b.get(PUBLIC).json()
        self.assertEqual(visible["id"], post["id"])
        self.assertEqual(visible["title"], "再次同步")
        self.assertEqual(visible["likes"], 1)
        self.assertEqual(b.get("/api/v1/community/me").json()["favorites"], [post["id"]])
        self.assertEqual(b.get(visible["garments"][0]["imageUrl"]).status_code, 200)
        self.assertEqual(b.get(post["imageUrl"]).status_code, 404)

    def test_import_atomic_idempotent_and_private(self):
        a = self.author
        item = dict(SHIRT, id=1700000000000)
        look = dict(LOOK, id=1700000000001, garments=[item, dict(item, id=20)])
        body = dict(garments=[item], outfits=[look])
        invalid = dict(body, outfits=[dict(look, imageUrl="bad")])
        self.assertEqual(a.post(IMPORT, json=invalid).status_code, 422)
        self.assertEqual(a.get(G).json(), [])
        self.assertEqual(a.post(IMPORT, json=body).json(), {"imported": 2})
        self.assertEqual(a.post(IMPORT, json=body).json(), {"imported": 0})
        row = a.get(O).json()[0]
        self.assertEqual(len(row["garments"]), 2)
        self.assertEqual(a.put(f"{O}/{row['id']}", json=dict(LOOK, itemIds=[])).json()["garments"], [])
        self.assertEqual(self.reader.get(O).json(), [])
        self.assertEqual(self.reader.get(G).json(), [])
        self.assertEqual(a.get(PUBLIC).json(), [])
        self.assertEqual(a.post(IMPORT, headers={"X-StyleMate-User": "999"}, json=body).status_code, 409)
