import unittest
from unittest.mock import patch

from werkzeug.security import check_password_hash, generate_password_hash

from app.models.user import User


class UserModelTests(unittest.TestCase):
    def test_create_normalizes_name_and_email_and_hashes_password(self):
        with patch("app.models.user.Database") as database_class:
            database_class.return_value.create_user.return_value = 7

            user_id = User.create(
                " Ali ", "Ali@Example.com ", "secret123", "candidate"
            )

        self.assertEqual(user_id, 7)
        database_class.return_value.create_user.assert_called_once()
        name, email, password_hash, role, company_name = (
            database_class.return_value.create_user.call_args.args
        )
        self.assertEqual(name, "Ali")
        self.assertEqual(email, "ali@example.com")
        self.assertEqual(role, "candidate")
        self.assertIsNone(company_name)
        self.assertNotEqual(password_hash, "secret123")
        self.assertTrue(check_password_hash(password_hash, "secret123"))

    def test_check_password_uses_stored_hash(self):
        stored_hash = generate_password_hash("secret123")
        self.assertTrue(User.check_password({"password": stored_hash}, "secret123"))
        self.assertFalse(
            User.check_password({"password": stored_hash}, "wrong-password")
        )


if __name__ == "__main__":
    unittest.main()
