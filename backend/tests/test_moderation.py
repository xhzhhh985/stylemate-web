from sqlalchemy import update

from app.models import User
from test_community import ApiFixture, PNG_ONE_PIXEL

ADMIN = "/api/v1/admin/content"
POST = "/api/v1/community/outfits/1"


class ModerationTest(ApiFixture):
    def test_report_access_comment_and_post_review(self):
        a, b = self.author, self.reader
        self.assertEqual(b.get(ADMIN + "?section=reports").status_code, 401)
        for i, client in enumerate([a, b]):
            client.post("/api/v1/auth/register", json=dict(
                username=f"user{i}", nickname=f"user{i}", password="temporary123")).raise_for_status()
        with self.engine.begin() as conn:
            conn.execute(update(User).where(User.id == 2).values(is_admin=True))
        result = a.post(POST[:-2], json=dict(title="春", scene="日常", season="春", imageUrl=PNG_ONE_PIXEL,
                                             gallery=[PNG_ONE_PIXEL]))
        url = result.json()["gallery"][0]
        self.assertEqual(a.get(ADMIN + "?section=reports").status_code, 403)
        decision = dict(action="hide", reason="不当内容")
        self.assertEqual(a.post(ADMIN + "/1", json=decision).status_code, 403)
        b.post(POST + "/comments", json={"body": "待处理"}).raise_for_status()
        report = dict(commentId=1, reason="广告")
        a.post(POST + "/reports", json=report).raise_for_status()
        self.assertEqual(a.post(POST + "/reports", json=report).status_code, 409)
        self.assertEqual(b.get(ADMIN + "?section=reports").json()["pending"], 1)
        b.post(ADMIN + "/1", json=dict(decision, commentId=1)).raise_for_status()
        self.assertEqual(a.get(POST + "/comments").json()["total"], 0)
        self.assertNotIn("待处理", a.get("/api/v1/community/inbox").text)
        self.assertEqual(b.get(ADMIN + "?section=comments").json()["items"][0]["hidden"], True)
        b.post(ADMIN + "/1", json=dict(decision, commentId=1, action="restore")).raise_for_status()
        self.assertEqual(a.get(POST + "/comments").json()["total"], 1)
        b.post(POST + "/reports", json={"reason": "重复"}).raise_for_status()
        b.post(ADMIN + "/1", json=dict(decision, action="dismiss")).raise_for_status()
        self.assertEqual(b.get(ADMIN + "?section=reports").json()["pending"], 0)
        b.post(ADMIN + "/1", json=decision).raise_for_status()
        self.assertEqual(b.get(POST).status_code, 404)
        self.assertEqual(b.get(url).status_code, 404)
        self.assertEqual(a.put(POST + "/visibility", json={"withdrawn": False}).status_code, 409)
        self.assertTrue(b.get(ADMIN + "?section=posts").json()["items"][0]["hidden"])
        b.post(ADMIN + "/1", json=dict(decision, action="restore")).raise_for_status()
        self.assertEqual(b.get(POST).status_code, 404)
        a.put(POST + "/visibility", json={"withdrawn": False}).raise_for_status()
        self.assertEqual(b.get(url).status_code, 200)
        self.assertGreaterEqual(len(b.get(ADMIN + "?section=history").json()["items"]), 5)
        a.delete(POST).raise_for_status()
        self.assertEqual(b.get(ADMIN + "?section=history").json()["items"][0]["postId"], None)
