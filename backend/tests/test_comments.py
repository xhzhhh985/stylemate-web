from sqlalchemy import select

from app.models import PostComment
from test_community import ApiFixture, PNG_ONE_PIXEL

POSTS = "/api/v1/community/outfits"
URL = POSTS + "/1/comments"


class CommentTest(ApiFixture):
    def setUp(self):
        super().setUp()
        self.author.post("/api/v1/auth/register", json=dict(
            username="author", nickname="小林", password="temporary123")).raise_for_status()
        for i in range(2):
            self.author.post(POSTS, json=dict(title="春天", season="春", scene="通勤",
                             imageUrl=PNG_ONE_PIXEL, garments=[])).raise_for_status()

    def test_permissions_thread_deletion_and_visibility(self):
        a, b = self.author, self.reader
        root = a.post(URL, json={"body": "  配色参考  "}).json()["id"]
        self.assertEqual(b.get(URL).json()["items"][0]["body"], "配色参考")
        self.assertEqual(b.post(URL, json={"body": "你好"}).status_code, 401)
        self.assertEqual(b.delete(URL + "/1").status_code, 401)
        b.post("/api/v1/auth/register", json=dict(
            username="reader", nickname="小夏", password="temporary123")).raise_for_status()
        reply = {"body": "什么面料？", "parentId": root}
        self.assertEqual(b.post(POSTS + "/2/comments", json=reply).status_code, 404)
        self.assertEqual(b.delete(URL + "/1").status_code, 404)
        child = b.post(URL, json=reply).json()["id"]
        nested = a.post(URL, json={"body": "亚麻", "parentId": child}).json()
        self.assertEqual(nested["rootId"], root)
        self.assertEqual(b.get(URL).json()["items"][0]["replyCount"], 2)
        self.assertEqual(b.get(URL + "?root=1").json()["items"][0]["replyTo"], "小夏")
        for hidden in (True, False):
            a.put(POSTS + "/1/visibility", json={"withdrawn": hidden}).raise_for_status()
            if hidden:
                self.assertEqual(b.get(URL).status_code, 404)
                self.assertEqual(b.post(URL, json=reply).status_code, 404)
        self.assertEqual(a.delete(URL + "/1").status_code, 204)
        self.assertEqual(b.post(URL, json=reply).status_code, 404)
        deleted = b.get(URL).json()
        self.assertEqual(deleted["total"], 2)
        self.assertIsNone(deleted["items"][0]["authorId"])
        self.assertNotIn("配色参考", str(deleted))
        self.assertEqual(b.delete(URL + f"/{child}").status_code, 204)
        self.assertEqual(a.get(URL + "?root=1").json()["items"][0]["replyTo"], "已删除的评论")
        a.delete(POSTS + "/1").raise_for_status()
        with self.engine.connect() as conn:
            self.assertIsNone(conn.execute(select(PostComment)).first())

    def test_validation_and_paging(self):
        for data in [{"body": "  "}, {"body": "字" * 301}, {"body": "a", "user_id": 2}]:
            self.assertEqual(self.author.post(URL, json=data).status_code, 422)
        for i in range(3):
            self.author.post(URL, json={"body": str(i)}).raise_for_status()
        page = self.reader.get(URL + "?limit=2").json()
        self.assertTrue(page["hasMore"])
        self.assertEqual([c["id"] for c in page["items"]], [3, 2])
        self.assertEqual(self.reader.get(URL + "?before=2").json()["items"][0]["id"], 1)
