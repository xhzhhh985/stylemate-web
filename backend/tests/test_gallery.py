from test_community import ApiFixture, PNG_ONE_PIXEL


class GalleryTest(ApiFixture):
    def test_cover_swap_permissions_sync_topics_and_withdraw(self):
        a, b = self.author, self.reader
        for i, client in enumerate([a, b]):
            client.post("/api/v1/auth/register", json=dict(
                username=f"user{i}", nickname=f"user{i}", password="temporary123")).raise_for_status()
        body = dict(title="搭配", scene="逛街", season="春", tags=["#散步", "散步"],
                    imageUrl=PNG_ONE_PIXEL, gallery=[PNG_ONE_PIXEL, PNG_ONE_PIXEL])
        path = "/api/v1/outfits"
        self.assertEqual(a.post(path, json={**body, "gallery": [PNG_ONE_PIXEL] * 9}).status_code, 422)
        saved = a.post(path, json=body)
        saved.raise_for_status()
        data = saved.json()
        self.assertEqual(len(data["gallery"]), 2)
        for url in data["gallery"]:
            self.assertEqual(a.get(url).status_code, 200)
            self.assertEqual(b.get(url).status_code, 404)
        post = a.post(path + "/1/publish").json()
        self.assertEqual(post["tags"], ["散步"])
        self.assertEqual(b.get("/api/v1/community/feed", params={"q": "#散步"}).json()["total"], 1)
        self.assertEqual(b.get(post["gallery"][0]).status_code, 200)
        update = dict(body, imageUrl=data["gallery"][0], gallery=[data["imageUrl"]], syncPostId=post["id"])
        a.put(path + "/1", json=update).raise_for_status()
        self.assertEqual(b.get(post["gallery"][0]).status_code, 404)
        public = "/api/v1/community/outfits/1"
        changed = b.get("/api/v1/community/outfits").json()[0]
        self.assertEqual(len(changed["gallery"]), 1)
        a.patch(public, json=dict(body, imageUrl=changed["gallery"][0], gallery=[changed["imageUrl"]])).raise_for_status()
        a.put(public + "/visibility", json={"withdrawn": True}).raise_for_status()
        self.assertEqual(b.get(changed["imageUrl"]).status_code, 404)
        self.assertEqual(a.get(changed["imageUrl"]).status_code, 200)
