from concurrent.futures import ThreadPoolExecutor

from test_community import ApiFixture
from test_wardrobe import SHIRT, G, O

D = "/api/v1/try-on/drafts"


class TrialsTest(ApiFixture):
    def setUp(self):
        super().setUp()
        for client, name in [(self.author, "alpha"), (self.reader, "beta")]:
            client.post("/api/v1/auth/register", json=dict(username=name, nickname=name, password="test-password"))
        self.item = self.author.post(G, json=SHIRT).json()["id"]
        self.body = dict(token="one-photo", product=dict(SHIRT, category="外套"), title="试搭", itemIds=[self.item])
        self.rows = [self.author.post(D, json=self.body).json() for _ in range(3)]
        self.path = f"/api/v1/try-on/products/{self.rows[0]['productId']}/purchase"
        self.request = dict(requestKey="buy-once", drafts={str(d["id"]):1 for d in self.rows[:2]})

    def test_privacy_edit_delete(self):
        row = self.rows[0]
        url = D + "/" + str(row["id"])
        for path in [url, row["product"]["imageUrl"], row["items"][0]["imageUrl"]]:
            self.assertEqual(self.reader.get(path).status_code, 404)
            self.assertEqual(self.author.get(path).status_code, 200)
        self.assertEqual(self.reader.post(self.path,json=self.request).status_code,404)
        self.assertEqual(self.reader.get(D).json(), [])
        self.assertEqual(self.author.put(url, json=dict(self.body, title="修改")).json()["version"],2)
        self.assertEqual(self.author.delete(url+"?version=1").status_code,409)
        self.assertEqual(self.author.delete(url+"?version=2").status_code,204)

    def test_atomic_and_concurrent(self):
        bad = dict(self.request, drafts={"1":1,"2":3})
        self.assertEqual(self.author.post(self.path,json=bad).status_code,409)
        self.assertEqual(self.author.get(O).json(), [])
        self.assertEqual(len(self.author.get(G).json()), 1)
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(lambda _: self.author.post(self.path,json=self.request), range(2)))
        self.assertEqual([r.status_code for r in replies],[200,200])
        self.assertEqual(replies[0].json(), replies[1].json())
        self.assertEqual(len(self.author.get(G).json()),2)
        self.assertEqual(len(self.author.get(O).json()),2)
        remaining = self.author.get(D).json()
        self.assertEqual(len(remaining),1)
        self.assertTrue(remaining[0]["purchased"])
        last = dict(requestKey="next-draft",drafts={"3":1})
        self.assertEqual(self.author.post(self.path,json=last).status_code,200)
        self.assertEqual(len(self.author.get(G).json()),2)
        self.assertEqual(len(self.author.get(O).json()),3)
        self.assertEqual(self.author.get(D).json(),[])

    def test_missing_item_keeps_snapshot(self):
        self.author.delete(G+"/"+str(self.item))
        self.assertEqual(self.author.get(D).json()[0]["items"][0]["name"], SHIRT["name"])
        self.assertEqual(self.author.post(self.path,json=self.request).status_code,409)
        self.assertEqual(self.author.get(G).json(),[])


    def test_relink_and_cleanup(self):
        buy = dict(requestKey="buy-only",drafts={})
        record = self.author.post(self.path,json=buy).json()
        self.author.delete(G+"/"+str(record["garmentId"]))
        self.assertEqual(self.author.post(self.path,json=self.request).status_code,409)
        other = self.author.post(G,json=self.body["product"]).json()["id"]
        reply = self.author.post(self.path,json=dict(self.request,linkId=other))
        self.assertEqual(reply.status_code,200)
        self.assertEqual(reply.json()["garmentId"],other)
        self.assertEqual(self.author.delete(D+"/3?version=1").status_code,204)
        self.assertEqual(self.author.get(self.rows[0]["product"]["imageUrl"]).status_code,404)
        self.assertEqual(len(self.author.get(O).json()),2)

