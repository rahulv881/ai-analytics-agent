import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from src.model_provider import ModelError, OllamaProvider


class ModelProviderTest(unittest.TestCase):
    @patch("src.model_provider.urlopen")
    def test_bounded_generation_with_schema(self, urlopen):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "done": True, "message": {"content": '{"answer":"OK"}'},
            "prompt_eval_count": 12, "eval_count": 6
        }).encode()
        urlopen.return_value = response
        schema = {"type": "object"}
        result = OllamaProvider().generate("Return OK", schema=schema)
        self.assertEqual(json.loads(result.text), {"answer": "OK"})
        self.assertEqual((result.input_tokens, result.output_tokens), (12, 6))
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        payload = json.loads(request.data)
        self.assertEqual(payload["format"], schema)
        self.assertFalse(payload["stream"])
        self.assertFalse(payload["think"])
        self.assertEqual(payload["options"]["num_predict"], 128)
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 90)

    @patch("src.model_provider.urlopen", side_effect=URLError("unavailable"))
    def test_failure_is_sanitized(self, _urlopen):
        with self.assertRaisesRegex(ModelError, "^Ollama request failed$"):
            OllamaProvider().generate("test")

    @patch("src.model_provider.urlopen")
    def test_incomplete_response_fails_closed(self, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = b'{"done":false}'
        with self.assertRaises(ModelError):
            OllamaProvider().generate("test")

    def test_prompt_limit(self):
        with self.assertRaises(ValueError):
            OllamaProvider().generate("x" * 12001)
