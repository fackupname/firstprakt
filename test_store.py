import unittest
from app import StoreApp

class TestStore(unittest.TestCase):
    def setUp(self):
        self.app = StoreApp(":memory:")

    def test_unit_login(self):
        self.assertTrue(self.app.login("ivan@mail.ru", "1234"))
        self.assertFalse(self.app.login("ivan@mail.ru", "0000"))

    def test_unit_stock_limit(self):
        with self.assertRaises(ValueError):
            self.app.add_to_cart(1, 999)

    def test_unit_role_guard(self):
        self.app.login("ivan@mail.ru", "1234")
        with self.assertRaises(PermissionError):
            self.app.update_item(1, 100, 5)

    def test_blackbox_order(self):
        self.app.login("ivan@mail.ru", "1234")
        self.app.add_to_cart(1, 2)
        oid = self.app.checkout("СБП")
        self.assertGreater(oid, 0)

    def test_blackbox_admin(self):
        self.app.login("ivan@mail.ru", "1234")
        self.app.add_to_cart(3, 1)
        oid = self.app.checkout("Карта")
        self.app.login("admin@mail.ru", "admin")
        self.app.update_item(3, 3100.0, 20)
        self.app.update_order_status(oid, "Выдан")
        self.assertEqual(self.app.get_all_orders()[0]["status"], "Выдан")

if __name__ == "__main__":
    unittest.main()
