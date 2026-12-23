from base64 import b64encode
from io import BytesIO

from fastapi import HTTPException
from PIL import Image
from sqlalchemy import event

from app.images import validate_upload
from test_community import ApiFixture, PNG_ONE_PIXEL


class RequestTest(ApiFixture):
    def test_validation_and_limits(self):
        url = "/api/v1/auth/register"
        invalid = dict(username="example", nickname="private-name", password="secret")
        result = self.author.post(url, json=invalid)
        self.assertEqual(result.status_code, 422)
        self.assertNotIn("secret", result.text)
        self.assertNotIn("private-name", result.text)
        cross = self.author.post(url, json=invalid, headers={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(cross.status_code, 403)
        headers = {"Content-Type": "application/json"}
        for body in (b"x" * 9000, iter([b"x" * 5000, b"x" * 4000])):
            self.assertEqual(self.author.post(url, content=body, headers=headers).status_code, 413)

    def test_decode_before_storage(self):
        self.assertEqual(validate_upload(PNG_ONE_PIXEL)[0], "png")
        stream = BytesIO()
        with Image.new("1", (4001, 4000)) as img:
            img.save(stream, "PNG")
        for raw in (stream.getvalue(), stream.getvalue()[:12]):
            with self.assertRaises(HTTPException) as error:
                validate_upload("data:image/png;base64," + b64encode(raw).decode())
            self.assertEqual(error.exception.status_code, 422)

    def test_feed_query_budget(self):
        self.author.post("/api/v1/auth/register", json=dict(
            username="author", nickname="昵称", password="test-password")).raise_for_status()
        self.author.post("/api/v1/community/outfits", json=dict(
            title="搭配", scene="日常", season="春", imageUrl=PNG_ONE_PIXEL)).raise_for_status()
        queries = []
        @event.listens_for(self.engine, "before_cursor_execute")
        def record(conn, cursor, statement, *args):
            queries.append(statement)
        for sort in ("latest", "likes"):
            queries.clear()
            response = self.reader.get("/api/v1/community/feed", params={"sort": sort})
            self.assertEqual(response.json()["items"][0]["author"], "昵称")
            self.assertEqual(len(queries), 2)
            self.assertNotIn("password_hash", " ".join(queries))
