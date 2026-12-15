from test_community import ApiFixture, PNG_ONE_PIXEL


BASE = "/api/v1/community"
AUTHOR = BASE + "/authors/1"
FOLLOW = AUTHOR + "/follow"
FEED = BASE + "/feed?following=true"
LIST = BASE + "/me/connections/"
POSTS = BASE + "/outfits"


class SocialTest(ApiFixture):
    def test_permissions_privacy_and_reciprocal_follow(self):
        a, b = self.author, self.reader
        a.post("/api/v1/auth/register", json=dict(
            username="alice", nickname="小林", password="temporary123")).raise_for_status()
        self.assertEqual(b.get(FEED).status_code, 401)
        self.assertEqual(b.put(FOLLOW).status_code, 401)
        self.assertEqual(b.get(LIST + "followers").status_code, 401)
        self.assertEqual(a.put(FOLLOW).status_code, 400)
        public = b.get(AUTHOR).json()
        self.assertEqual(set(public), {"id", "nickname", "avatarUrl", "followers", "following",
                                       "isFollowing", "followsYou", "published", "likes"})
        self.assertFalse(public["isFollowing"])
        b.post("/api/v1/auth/register", json=dict(
            username="bob", nickname="小夏", password="temporary123")).raise_for_status()
        self.assertEqual(b.put(BASE + "/authors/999/follow").status_code, 404)
        self.assertEqual(b.put(FOLLOW, headers={"X-StyleMate-User": "1"}).status_code, 409)
        for _ in range(2):
            self.assertEqual(b.put(FOLLOW).status_code, 204)
        self.assertTrue(b.get(AUTHOR).json()["isFollowing"])
        self.assertEqual(a.get(AUTHOR).json()["followers"], 1)
        self.assertEqual(a.get(LIST + "followers").json()["items"][0]["nickname"], "小夏")
        self.assertEqual(b.get(LIST + "followers").json()["items"], [])
        self.assertEqual(b.get(LIST + "following").json()["items"][0]["id"], 1)
        a.put(BASE + "/authors/2/follow").raise_for_status()
        self.assertTrue(b.get(AUTHOR).json()["followsYou"])
        for _ in range(2):
            self.assertEqual(b.delete(FOLLOW).status_code, 204)
        self.assertEqual(a.get(AUTHOR).json()["followers"], 0)
        self.assertTrue(b.get(AUTHOR).json()["followsYou"])

    def test_feed_paging_filter_and_public_counts(self):
        a, b = self.author, self.reader
        for i, client in enumerate([a, b]):
            client.post("/api/v1/auth/register", json=dict(
                username=f"user{i}", nickname=f"user{i}", password="temporary123")).raise_for_status()
        for client, name in [(a, "春日"), (a, "早晨"), (b, "自己的")]:
            client.post(POSTS, json=dict(title=name, season="春", scene="通勤",
                        imageUrl=PNG_ONE_PIXEL, garments=[])).raise_for_status()
        self.assertEqual(b.get(FEED).json()["total"], 0)
        b.put(FOLLOW).raise_for_status()
        b.put(POSTS + "/1/reactions/like").raise_for_status()
        self.assertEqual(b.get(AUTHOR).json()["likes"], 1)
        self.assertEqual(b.get(FEED + "&sort=likes").json()["items"][0]["id"], 1)
        page = b.get(FEED + "&limit=1").json()
        self.assertEqual(page["total"], 2)
        self.assertTrue(page["hasMore"])
        self.assertEqual(page["items"][0]["id"], 2)
        self.assertEqual(b.get(FEED + "&before=2").json()["items"][0]["id"], 1)
        self.assertEqual(b.get(FEED + "&q=春日&style=通勤").json()["total"], 1)
        a.put(POSTS + "/1/visibility", json={"withdrawn": True}).raise_for_status()
        self.assertEqual(b.get(AUTHOR).json()["likes"], 0)
        self.assertEqual(b.get(AUTHOR).json()["published"], 1)
        self.assertEqual(b.get(FEED).json()["total"], 1)
        b.delete(FOLLOW).raise_for_status()
        self.assertEqual(b.get(FEED).json()["total"], 0)
