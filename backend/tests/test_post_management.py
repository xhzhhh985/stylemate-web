from test_community import ApiFixture, PNG_ONE_PIXEL

BASE = "/api/v1/community"
POSTS = BASE + "/outfits"
ME = BASE + "/me"
DRAFT = dict(title="春日", scene="日常", season="春", imageUrl=PNG_ONE_PIXEL)


class PostManagementTest(ApiFixture):
    def setUp(self):
        super().setUp()
        for client, name in [(self.author, "author"), (self.reader, "reader")]:
            result = client.post("/api/v1/auth/register", json=dict(
                username=name, nickname="同名", password="test-password"
            ))
            self.assertEqual(result.status_code, 201)
        self.post = self.author.post(POSTS, json=DRAFT).json()
        self.path = POSTS + "/" + str(self.post["id"])

    def test_restore_legacy_and_edit_independently(self):
        a, b, path = self.author, self.reader, self.path
        self.assertEqual(a.get("/api/v1/outfits").json(), [])
        self.assertEqual(b.get(ME).json()["posts"], [])
        self.assertEqual(b.post(path + "/save").status_code, 404)
        self.assertEqual(b.delete(path).status_code, 404)
        change = dict(title="新标题", season="春", scene="旅行")
        self.assertEqual(b.patch(path, json=change).status_code, 404)
        restored = a.post(path + "/save").json()
        self.assertEqual(a.post(path + "/save").json()["id"], restored["id"])
        self.assertEqual(a.patch(path, json=change).json()["title"], "新标题")
        self.assertEqual(b.get(POSTS).json()[0]["title"], "新标题")
        self.assertEqual(a.delete(path).status_code, 204)
        self.assertEqual(b.get(self.post["imageUrl"]).status_code, 404)
        self.assertEqual(a.get(restored["imageUrl"]).status_code, 200)
        private = a.get("/api/v1/outfits").json()
        self.assertEqual(len(private), 1)
        self.assertIsNone(private[0]["serverId"])
        self.assertEqual(private[0]["title"], "春日")

    def test_hidden_posts_and_reactions(self):
        a, b, path = self.author, self.reader, self.path
        for kind in ("favorite", "like"):
            for _ in range(2):
                self.assertEqual(b.put(path + "/reactions/" + kind).status_code, 204)
        self.assertEqual(b.get(ME).json()["favorites"], [self.post["id"]])
        self.assertEqual(a.get(ME).json()["favorites"], [])
        self.assertEqual(a.get(POSTS).json()[0]["likes"], 1)
        self.assertEqual(b.put(path + "/visibility", json={"withdrawn": True}).status_code, 404)
        self.assertEqual(a.put(path + "/visibility", json={"withdrawn": True}).status_code, 200)
        self.assertEqual(a.get(POSTS).json(), [])
        self.assertTrue(a.get(ME).json()["posts"][0]["withdrawn"])
        self.assertEqual(b.get(ME).json()["favorites"], [])
        self.assertEqual(b.get(self.post["imageUrl"]).status_code, 404)
        self.assertEqual(a.get(self.post["imageUrl"]).status_code, 200)
        self.assertEqual(a.put(path + "/visibility", json={"withdrawn": False}).status_code, 200)
        self.assertEqual(b.get(ME).json()["favorites"], [self.post["id"]])
        self.assertEqual(b.delete(path + "/reactions/favorite").status_code, 204)
        self.assertEqual(b.get(ME).json()["favorites"], [])
        a.delete(path)
        self.assertEqual(b.get(ME).json()["likes"], [])
