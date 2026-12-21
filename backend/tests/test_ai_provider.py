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
            self.assertEqual((await ai.ask(*args))[0], "zhipu")
            self.assertEqual(post.call_count, 6)

    async def test_qwen_credentials_and_image(self):
        args = (42, "system", "data", Result, {"name": "sample"})
        with patch.dict(os.environ, AI_MODE="qwen", DASHSCOPE_API_KEY="", AI_API_KEY="other"), patch.object(
                ai.httpx.AsyncClient, "post", new_callable=AsyncMock) as post:
            self.assertEqual(await ai.ask(*args), ("local", None))
            post.assert_not_called()
            os.environ["DASHSCOPE_API_KEY"] = "test-key"
            post.return_value = ai.httpx.Response(
                200, json={"choices": [{"message": {"content": '{"name":"ok"}'}}]},
                request=ai.httpx.Request("POST", ai.QWEN_URL))
            self.assertEqual((await ai.ask(*args, image="data:img"))[0], "qwen")
            self.assertEqual(post.call_args.args[0], ai.QWEN_URL)
            self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-key")
            body = post.call_args.kwargs["json"]
            self.assertFalse(body["enable_thinking"])
            self.assertEqual(body["messages"][1]["content"][1]["image_url"]["url"], "data:img")
            post.return_value = ai.httpx.Response(429)
            self.assertEqual(await ai.ask(*args), ("limited", None))
            self.assertEqual(post.call_count, 2)
