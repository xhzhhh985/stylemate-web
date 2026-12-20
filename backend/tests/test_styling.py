import os
from unittest.mock import patch

from test_community import ApiFixture, PNG_ONE_PIXEL

AI = "/api/v1/ai/"


class StylingTest(ApiFixture):
    def setUp(self):
        super().setUp()
        self.author.post("/api/v1/auth/register", json=dict(
            username="stylist", nickname="测试", password="test-password"))

    @patch.dict(os.environ, AI_MODE="mock")
    def test_consent_and_images(self):
        data = dict(image=PNG_ONE_PIXEL, purpose="product")
        self.assertEqual(self.reader.post(AI+"identify", json=data).status_code, 401)
        result = self.author.post(AI+"identify", json=data)
        self.assertEqual(result.json()["source"], "mock", result.text)
        self.assertEqual(self.author.get("/api/v1/garments").json(), [])
        for value in ["http://not-an-image", PNG_ONE_PIXEL[:34]]:
            self.assertEqual(self.author.post(AI+"identify", json=dict(data, image=value)).status_code, 422)


    @patch.dict(os.environ, AI_MODE="mock")
    def test_rank_checks_owner_and_conditions(self):
        from test_wardrobe import SHIRT
        ids = [self.author.post("/api/v1/garments", json=dict(SHIRT, category=c)).json()["id"]
               for c in ["上衣", "下装"]]
        body = dict(looks=[ids], target=dict(valid=True, season="春"))
        self.assertEqual(self.author.post(AI+"rank", json=body).json()["picks"][0]["index"], 0)
        self.reader.post("/api/v1/auth/register", json=dict(username="other", nickname="乙", password="test-password"))
        self.assertEqual(self.reader.post(AI+"rank", json=body).status_code, 404)
        for change in [dict(required=[100]), dict(target=dict(valid=True, season="秋")), dict(looks=[[ids[0]]])]:
            self.assertEqual(self.author.post(AI+"rank", json=dict(body, **change)).status_code, 422)

