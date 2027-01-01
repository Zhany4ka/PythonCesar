import unittest

from caesar import CaesarCipher


class TransformTests(unittest.TestCase):
    def setUp(self):
        self.cipher = CaesarCipher("EU")

    def test_positive_transform_matches_encrypt(self):
        self.assertEqual(self.cipher.transform("Attack at dawn", 5),
                         self.cipher.encrypt("Attack at dawn", 5))

    def test_negative_transform_matches_decrypt(self):
        self.assertEqual(self.cipher.transform("Fyyfhp fy ifbs", -5),
                         self.cipher.decrypt("Fyyfhp fy ifbs", 5))

    def test_zero_transform_is_identity(self):
        self.assertEqual(self.cipher.transform("Unchanged 123", 0), "Unchanged 123")

    def test_transform_accepts_keyword_arguments(self):
        self.assertEqual(self.cipher.transform(message="HELLO", shift=3), "KHOOR")

    def test_transform_validates_arguments(self):
        with self.assertRaises(TypeError):
            self.cipher.transform(None, 3)
        with self.assertRaises(TypeError):
            self.cipher.transform("HELLO", "3")


class AliasTests(unittest.TestCase):
    def setUp(self):
        self.cipher = CaesarCipher("RU")

    def test_encode_matches_encrypt(self):
        message = "Проверка связи"
        self.assertEqual(self.cipher.encode(message, 7), self.cipher.encrypt(message, 7))

    def test_decode_matches_decrypt(self):
        message = "Проверка связи"
        encrypted = self.cipher.encrypt(message, 7)
        self.assertEqual(self.cipher.decode(encrypted, 7), message)
        self.assertEqual(self.cipher.decode(encrypted, 7), self.cipher.decrypt(encrypted, 7))

    def test_encode_and_decode_accept_keywords(self):
        encrypted = self.cipher.encode(message="Текст", shift=4)
        self.assertEqual(self.cipher.decode(message=encrypted, shift=4), "Текст")

    def test_aliases_validate_arguments(self):
        with self.assertRaises(TypeError):
            self.cipher.encode("Текст", True)
        with self.assertRaises(TypeError):
            self.cipher.decode(123, 1)

    def test_brute_force_candidates_are_decryptions(self):
        self.assertEqual(self.cipher.brute_force("Текст")[0][1], self.cipher.decrypt("Текст", 0))


if __name__ == "__main__":
    unittest.main()
