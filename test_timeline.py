import os
import unittest
from unittest.mock import patch

with patch.dict(os.environ, {"GEMINI_API_KEY": "offline", "BLIPBIRD_API_KEY": "new"}, clear=True):
    with patch("google.genai.Client"):
        import main


class TimelineTest(unittest.TestCase):
    @patch.object(main.requests, "get")
    def test_blipbird_conserva_autor_y_texto(self, get):
        get.return_value.is_redirect = False
        get.return_value.json.return_value = {"data": {"tweets": [{
            "text": "RT", "createdAt": "hoy",
            "retweeted_tweet": {"text": "original", "author": {"userName": "ana"}},
        }]}, "has_next_page": True, "next_cursor": "unused"}
        with patch.object(main, "TWITTERAPI_KEY", "old"):
            rows = main.obtener_tweets_twitterapi("demo")
        self.assertEqual(rows, ["(Publicado: hoy) [RE-TWEET de @ana] original"])
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/user/last_tweets")
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "new"})
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    @patch.object(main.requests, "get")
    def test_clave_anterior(self, get):
        get.return_value.is_redirect = False
        get.return_value.json.return_value = {"tweets": [{"text": "hola", "createdAt": "hoy"}]}
        with patch.object(main, "BLIPBIRD_API_KEY", ""), patch.object(main, "TWITTERAPI_KEY", "old"):
            self.assertEqual(main.obtener_tweets_twitterapi("demo"), ["(Publicado: hoy) hola"])
        self.assertIn("api.twitterapi.io/", get.call_args.args[0])
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "old")

    @patch.object(main.requests, "get")
    def test_error_sin_segunda_consulta(self, get):
        get.return_value.is_redirect = False
        get.return_value.json.return_value = {"status": "error", "tweets": [{"text": "ignorar"}]}
        with patch("builtins.print") as aviso:
            self.assertEqual(main.obtener_tweets_twitterapi("demo"), [])
        aviso.assert_called_once()
        get.assert_called_once()
