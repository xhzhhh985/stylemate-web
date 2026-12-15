from test_community import ApiFixture
from test_wardrobe import SHIRT

FEED = "/api/v1/community/feed"
POSTS = "/api/v1/community/outfits"


class DiscoveryTest(ApiFixture):
    def test_paging_filters_ranking_and_visibility(self):
        a, b = self.author, self.reader
        self.assertEqual(b.get(FEED, params={"favorites": True}).status_code, 401)
        for client, name in [(a, "author"), (b, "reader")]:
            client.post("/api/v1/auth/register", json=dict(
                username=name, nickname=name, password="test-password"
            )).raise_for_status()
        for n in range(24):
            body = dict(title=f"搭配 {n}", scene="通勤" if n == 0 else "旅行", season="秋",
                        style="复古", color="白", garments=[
                            dict(SHIRT, name="羊毛衫", imageUrl=None, id=1),
                            dict(SHIRT, category="下装", imageUrl=None, id=2),
                        ])
            a.post(POSTS, json=body).raise_for_status()
        b.put(POSTS + "/1/reactions/like").raise_for_status()
        b.put(POSTS + "/1/reactions/favorite").raise_for_status()
        self.assertEqual(a.get("/api/v1/community/me").json()["posts"][-1]["likes"], 1)
        first = b.get(FEED).json()
        self.assertEqual(len(first["items"]), 20)
        self.assertTrue(first["hasMore"])
        self.assertEqual(first["items"][0]["id"], 24)
        second = b.get(FEED, params={"before": first["items"][-1]["id"]}).json()
        self.assertFalse(second["hasMore"])
        self.assertEqual([p["id"] for p in second["items"]], [4, 3, 2, 1])
        ranked = b.get(FEED, params={"sort": "likes", "limit": 1}).json()
        self.assertEqual(ranked["items"][0]["id"], 1)
        rest = b.get(FEED, params=dict(sort="likes", before=1, beforeLikes=1, limit=30)).json()
        self.assertEqual([p["id"] for p in rest["items"]], list(range(24, 1, -1)))
        query = dict(q="秋季 绿色 羊毛 AUTHOR", category="下装", style="通勤", color="绿", season="秋")
        result = b.get(FEED, params=query).json()
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["likes"], 1)
        for mismatch in [dict(color="紫"), dict(category="鞋子"), dict(season="春"), dict(q="%"), dict(author=2)]:
            self.assertEqual(b.get(FEED, params={**query, **mismatch}).json()["total"], 0)
        self.assertEqual(b.get(FEED, params={"favorites": True}).json()["total"], 1)
        self.assertEqual(a.get(FEED, params={"favorites": True}).json()["total"], 0)
        a.put(POSTS + "/1/visibility", json={"withdrawn": True}).raise_for_status()
        self.assertEqual(b.get(FEED, params=query).json()["total"], 0)
        self.assertEqual(b.get(FEED, params={"favorites": True}).json()["total"], 0)
