import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch

from pydantic import BaseModel

from app import ai_provider as ai


class Result(BaseModel):
    name: str


class ProviderTest(unittest.IsolatedAsyncioTestCase):
    async def test_modes(self):
        args = (42, "system", "data", Result, {"name": "sample"})
        with patch.dict(os.environ, AI_MODE="zhipu", AI_API_KEY=""), patch.object(
                ai.httpx.AsyncClient, "post", new_callable=AsyncMock) as post:
            self.assertEqual(await ai.ask(*args), ("local", None))
            os.environ["AI_MODE"] = "mock"
            self.assertEqual((await ai.ask(*args))[1].name, "sample")
            post.assert_not_called()
            os.environ.update(AI_MODE="zhipu", AI_API_KEY="fake")
            ai._calls.clear()
            post.side_effect = asyncio.TimeoutError
            self.assertEqual(await ai.ask(*args), ("fallback", None))
            post.side_effect = None
            post.return_value = ai.httpx.Response(429)
            self.assertEqual(await ai.ask(*args), ("limited", None))
            post.return_value = ai.httpx.Response(200, json={}, request=ai.httpx.Request("POST", ai.URL))
            self.assertEqual(await ai.ask(*args), ("fallback", None))
            post.return_value = ai.httpx.Response(200, json={"choices":[{"message":{"content":'{"name":"ok"}'}}]},
                                                 request=ai.httpx.Request("POST", ai.URL))
            self.assertEqual((await ai.ask(*args, image="data:img"))[1].name, "ok")
            self.assertEqual(post.call_args.kwargs["json"]["model"], ai.VISION)
            await ai.ask(*args)
            self.assertEqual(post.call_args.kwargs["json"]["model"], ai.TEXT)
            self.assertEqual(await ai.ask(*args), ("limited", None))
            self.assertEqual(post.call_count, 5)
            ai._calls.clear()

