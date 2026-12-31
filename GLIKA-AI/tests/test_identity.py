import unittest

from backend.identity import apply_glika_identity, load_identity_prompt


class IdentityPromptTests(unittest.TestCase):
    def test_prompt_contains_required_identity(self):
        prompt = load_identity_prompt()
        self.assertIn("Я GLIKA AI — твой интеллектуальный помощник", prompt)
        self.assertIn("Меня зовут GLIKA", prompt)

    def test_adds_system_message_when_missing(self):
        source = [{"role": "user", "content": "Кто ты?"}]
        result = apply_glika_identity(source)
        self.assertEqual(result[0]["role"], "system")
        self.assertIn("GLIKA AI", result[0]["content"])
        self.assertEqual(source, [{"role": "user", "content": "Кто ты?"}])

    def test_preserves_existing_system_message(self):
        source = [
            {"role": "system", "content": "Отвечай кратко."},
            {"role": "user", "content": "Привет"},
        ]
        result = apply_glika_identity(source)
        self.assertIn("GLIKA AI", result[0]["content"])
        self.assertIn("Отвечай кратко.", result[0]["content"])
        self.assertEqual(len(result), 2)

    def test_does_not_duplicate_identity(self):
        once = apply_glika_identity([{"role": "user", "content": "Кто ты?"}])
        twice = apply_glika_identity(once)
        self.assertEqual(twice[0]["content"].count("Ты — GLIKA AI"), 1)


if __name__ == "__main__":
    unittest.main()
