import json
import os
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from src.model_provider import ModelError, OllamaProvider
from src.openai_provider import OpenAIProvider
from src.provider_factory import create_provider


class OpenAIProviderTests(unittest.TestCase):
    @patch("src.openai_provider.build_opener")
    def test_bounded_schema_request(self, build_opener):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "status": "completed",
            "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"answer":"OK"}'}]}],
            "usage": {"input_tokens": 17, "output_tokens": 10},
        }).encode()
        build_opener.return_value.open.return_value = response
        schema = {"type": "object", "properties": {"answer": {"type": "string"}}}
        provider = OpenAIProvider(api_key="test-only")
        result = provider.generate("Return OK", schema=schema)
        self.assertEqual(json.loads(result.text), {"answer": "OK"})
        self.assertEqual((result.input_tokens, result.output_tokens), (17, 10))
        request = build_opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-only")
        payload = json.loads(request.data)
        self.assertFalse(payload["store"])
        self.assertEqual(payload["max_output_tokens"], 128)
        self.assertEqual(payload["text"]["format"]["schema"], schema)
        self.assertTrue(payload["text"]["format"]["strict"])
        self.assertNotIn("test-only", repr(provider))

    @patch("src.openai_provider.build_opener")
    def test_quota_failure_no_retry(self, build_opener):
        build_opener.return_value.open.side_effect = HTTPError(
            "https://api.openai.com/v1/responses", 429, "quota", {}, None,
        )
        with self.assertRaisesRegex(ModelError, r"HTTP 429"):
            OpenAIProvider(api_key="test-only").generate("Test")
        self.assertEqual(build_opener.return_value.open.call_count, 1)

    @patch("src.openai_provider.build_opener")
    def test_refusal_fails_closed(self, build_opener):
        response = build_opener.return_value.open.return_value
        response.__enter__.return_value.read.return_value = json.dumps({
            "status": "completed",
            "output": [{"type": "message", "content": [{"type": "refusal", "refusal": "No"}]}],
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }).encode()
        with self.assertRaises(ModelError):
            OpenAIProvider(api_key="test-only").generate("Test")

    @patch.dict(os.environ, {}, clear=True)
    def test_default_is_keyless_ollama(self):
        self.assertIsInstance(create_provider(), OllamaProvider)

    @patch.dict(os.environ, {"LLM_PROVIDER": "openai"}, clear=True)
    def test_explicit_openai_requires_credential(self):
        with self.assertRaisesRegex(ModelError, "credential is not configured"):
            create_provider()

    @patch.dict(os.environ, {"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "test-only"}, clear=True)
    def test_explicit_openai_selects_adapter(self):
        self.assertIsInstance(create_provider(), OpenAIProvider)

    @patch.dict(os.environ, {"LLM_PROVIDER": "invalid"}, clear=True)
    def test_unknown_provider_is_rejected(self):
        with self.assertRaises(ValueError):
            create_provider()
