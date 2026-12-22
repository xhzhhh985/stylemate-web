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


    @patch.dict(os.environ, AI_MODE="mock")
    def test_guest_rank_uses_only_supplied_tags(self):
        tags = dict(category="上衣", color="蓝", season="夏", style="通勤")
        body = dict(looks=[[1, 2]], required=[1], target=dict(valid=True, season="夏"),
                    garments={"1": tags, "2": dict(tags, category="下装")})
        with patch("app.styling.owned", side_effect=AssertionError("private lookup")):
            response = self.reader.post(AI+"guest/rank", json=body)
            self.assertEqual(response.json()["picks"][0]["index"], 0)
            for change in [dict(garments={}), dict(required=[3]), dict(target=dict(valid=True, season="冬"))]:
                self.assertEqual(self.reader.post(AI+"guest/rank", json=dict(body, **change)).status_code, 422)
        self.assertEqual(self.reader.post(AI+"rank", json=body).status_code, 401)
        self.assertEqual(self.reader.post(AI+"guest/intent", json=dict(text="夏天上班")).json()["source"], "mock")

    @patch.dict(os.environ, AI_MODE="mock")
    def test_guest_identification_only_accepts_product_photos(self):
        url = AI + "guest/identify"
        photo = dict(image=PNG_ONE_PIXEL, purpose="product")
        result = self.reader.post(url, json=photo)
        self.assertEqual(result.json()["tags"]["status"], "ok")
        self.assertEqual(self.reader.post(AI+"identify", json=photo).status_code, 401)
        for invalid in [dict(purpose="garment"), dict(image="https://example.org/image.png"),
                        dict(image=PNG_ONE_PIXEL[:34])]:
            self.assertEqual(self.reader.post(url, json=dict(photo, **invalid)).status_code, 422)
        self.assertEqual(self.reader.get("/api/v1/garments").status_code, 401)

    def test_remote_rank_cannot_introduce_other_items_or_send_photos(self):
        from app.styling import Choice, Ranking
        from test_wardrobe import SHIRT
        ids = [self.author.post("/api/v1/garments", json=dict(SHIRT, category=c, name="private-name")).json()["id"]
               for c in ["上衣", "下装"]]
        body = dict(looks=[ids], target=dict(valid=True, season="春"))
        with patch("app.styling.ask", return_value=("zhipu", Ranking(
                picks=[Choice(index=6, reason="季节协调")]))) as ask:
            result = self.author.post(AI+"rank", json=body).json()
            self.assertEqual(result, dict(source="fallback", picks=[]))
            prompt = ask.call_args.args[2]
            self.assertNotIn("private-name", prompt)
            self.assertNotIn("image", prompt)
            self.assertNotIn("base64", prompt)

    def test_unknown_and_non_image_inputs(self):
        from app.styling import Tags
        with patch("app.styling.ask", return_value=("zhipu", Tags(status="unknown"))) as ask:
            for _ in range(5):
                invalid = self.author.post(AI+"identify", json=dict(image="data:image/png;base64,AAAA", purpose="product"))
                self.assertEqual(invalid.status_code, 422)
            ask.assert_not_called()
            result = self.author.post(AI+"identify", json=dict(image=PNG_ONE_PIXEL, purpose="garment"))
            self.assertEqual(result.json()["tags"]["status"], "unknown")
            self.assertTrue(ask.call_args.args[-1].startswith("data:image/jpeg;base64,"))


    def test_preferences_private_and_advice(self):
        from app.styling import Choice, Ranking
        from test_wardrobe import SHIRT
        path = AI+"preferences"
        prefs = dict(height=178, weight=63.5, styles=["通勤"])
        self.assertEqual(self.reader.get(path).status_code, 401)
        self.assertEqual(self.author.put(path, json=prefs).json(), prefs)
        self.assertEqual(self.author.get(path).json(), prefs)
        self.assertEqual(self.author.put(path, json=dict(prefs,height=400)).status_code,422)
        ids = [self.author.post("/api/v1/garments", json=dict(SHIRT, category=c, season=s, color="卡其")).json()["id"]
               for c,s in [("上衣","春秋"),("下装","秋冬")]]
        body = dict(looks=[ids], target=dict(valid=True,season="秋"))
        advice = "卡其色上下装同色呼应，可把上衣下摆收进腰间。"
        with patch("app.styling.ask",return_value=("qwen",Ranking(picks=[
                Choice(index=0,reason="色彩呼应",advice=advice)]))) as ask:
            self.assertEqual(self.author.post(AI+"rank",json=body).json()["picks"][0]["reason"],advice)
            prompt = ask.call_args.args[2]
            self.assertIn("通勤",prompt)
            self.assertNotIn("178",prompt)
            self.assertNotIn("63.5",prompt)
        self.reader.post("/api/v1/auth/register",json=dict(username="other",nickname="乙",password="test-password"))
        self.assertEqual(self.reader.get(path).json(),dict(height=None,weight=None,styles=[]))
        self.assertEqual(self.author.put(path,json={}).json(),dict(height=None,weight=None,styles=[]))

    def test_bad_season_in_model_advice_is_replaced(self):
        from app.styling import Choice, Intent, advice_for
        tags = [dict(category="上衣", season="春夏", color="蓝"), dict(category="下装", season="春", color="白")]
        text = advice_for(Choice(index=0,reason="季节协调",advice="春夏都可以穿"),tags,Intent(valid=True))
        self.assertIn("春", text)
        self.assertNotIn("夏", text)

    def test_cloud_activity_survives_ambiguous_attributes(self):
        from app.styling import ParsedIntent
        result = ParsedIntent.model_validate(dict(valid=True, scene="看画展",
            category=["上衣", "下装", "鞋子"], style=["休闲", "简约"], season=["春"]))
        self.assertEqual(result.scene, "看画展")
        self.assertIsNone(result.category)
        self.assertIsNone(result.style)
        self.assertEqual(result.season, "春")
