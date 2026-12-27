import unittest

from cors import DEFAULT_CORS_ORIGINS, parse_cors_origins


class ParseCorsOriginsTest(unittest.TestCase):
    def test_unset_uses_localhost_defaults(self):
        self.assertEqual(parse_cors_origins(None), list(DEFAULT_CORS_ORIGINS))
        self.assertNotIn("*", parse_cors_origins(None))

    def test_blank_uses_defaults(self):
        self.assertEqual(parse_cors_origins("  "), list(DEFAULT_CORS_ORIGINS))

    def test_env_list_is_split_and_trimmed(self):
        self.assertEqual(
            parse_cors_origins("https://example.com, http://localhost:3000,,"),
            ["https://example.com", "http://localhost:3000"],
        )


if __name__ == "__main__":
    unittest.main()
