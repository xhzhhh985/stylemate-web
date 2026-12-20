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

