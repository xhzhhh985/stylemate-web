from test_community import ApiFixture, PNG_ONE_PIXEL

BOX = "/api/v1/community/inbox"
POST = "/api/v1/community/outfits/1"


class InboxTest(ApiFixture):
    def test_private_read_receipts_undo_and_hidden_posts(self):
        a, b = self.author, self.reader
        self.assertEqual(b.get(BOX).status_code, 401)
        for i, client in enumerate([a, b]):
            client.post("/api/v1/auth/register", json=dict(
                username=f"user{i}", nickname=f"user{i}", password="temporary123")).raise_for_status()
        a.post(POST[:-2], json=dict(title="春", scene="日常", season="春", imageUrl=PNG_ONE_PIXEL)).raise_for_status()
        a.put(POST + "/reactions/like").raise_for_status()
        b.put("/api/v1/community/authors/1/follow").raise_for_status()
        for kind in ["like", "favorite", "like"]:
            b.put(POST + "/reactions/" + kind).raise_for_status()
        b.post(POST + "/comments", json={"body": "不错"}).raise_for_status()
        data = a.get(BOX).json()
        self.assertEqual(data["unread"], 4)
        self.assertIsNone(data["items"][1]["actorId"])
        self.assertEqual(b.get(BOX).json()["items"], [])
        b.put(BOX + "/read").raise_for_status()
        self.assertEqual(a.get(BOX).json()["unread"], 4)
        a.put(BOX + "/read?notice=1").raise_for_status()
        self.assertEqual(a.get(BOX).json()["unread"], 3)
        a.post(POST + "/comments", json={"body": "谢谢", "parentId": 1}).raise_for_status()
        self.assertEqual(b.get(BOX).json()["items"][0]["kind"], "reply")
        b.delete(POST + "/comments/1").raise_for_status()
        b.delete(POST + "/reactions/like").raise_for_status()
        self.assertEqual(a.get(BOX).json()["unread"], 1)
        a.put(POST + "/visibility", json={"withdrawn": True}).raise_for_status()
        self.assertEqual(b.get(BOX).json()["items"], [])
        self.assertEqual(b.get(POST).status_code, 404)
        self.assertEqual(a.get(BOX).json()["unread"], 0)
