import sqlite3
import sys

class StoreApp:
    def __init__(self, db_path="dotamarket.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.current_user = None
        self.cart = {}
        self._init_db()

    def _init_db(self):
        c = self.conn.cursor()
        c.executescript("""
            CREATE TABLE IF NOT EXISTS roles(id INTEGER PRIMARY KEY, name TEXT UNIQUE);
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, full_name TEXT, email TEXT UNIQUE, password TEXT, role_id INTEGER);
            CREATE TABLE IF NOT EXISTS heroes(id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE IF NOT EXISTS rarities(id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE IF NOT EXISTS slots(id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, name TEXT, price REAL, stock INTEGER, hero_id INTEGER, rarity_id INTEGER, slot_id INTEGER);
            CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, payment_method TEXT, total_price REAL, status TEXT);
            CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY, order_id INTEGER, item_id INTEGER, quantity INTEGER, price_at_purchase REAL);
        """)
        if c.execute("SELECT COUNT(*) FROM roles").fetchone()[0] == 0:
            c.executemany("INSERT INTO roles(name) VALUES(?)", [("user",), ("manager",), ("admin",)])
            c.executemany("INSERT INTO users(full_name,email,password,role_id) VALUES(?,?,?,?)", [
                ("Иван Иванов", "ivan@mail.ru", "1234", 1),
                ("Менеджер Олег", "manager@mail.ru", "1234", 2),
                ("Админ Алексей", "admin@mail.ru", "admin", 3)
            ])
            c.executemany("INSERT INTO heroes(name) VALUES(?)", [("Pudge",), ("Phantom Assassin",), ("Shadow Fiend",), ("Faceless Void",)])
            c.executemany("INSERT INTO rarities(name) VALUES(?)", [("Immortal",), ("Arcana",)])
            c.executemany("INSERT INTO slots(name) VALUES(?)", [("Weapon",), ("Head",)])
            c.executemany("INSERT INTO items(name,price,stock,hero_id,rarity_id,slot_id) VALUES(?,?,?,?,?,?)", [
                ("Dragonclaw Hook", 25000.0, 5, 1, 1, 1),
                ("Manifold Paradox", 22500.0, 8, 2, 2, 1),
                ("Demon Eater", 2800.0, 15, 3, 2, 2),
                ("Mace of Aeons", 19000.0, 3, 4, 1, 1)
            ])
        self.conn.commit()

    def login(self, email, password):
        if not email.strip() or not password.strip():
            raise ValueError("Пустой логин или пароль")
        r = self.conn.execute(
            "SELECT u.id, u.full_name, u.email, r.name AS role FROM users u JOIN roles r ON u.role_id=r.id WHERE u.email=? AND u.password=?",
            (email.strip(), password.strip())
        ).fetchone()
        if not r:
            return False
        self.current_user = dict(r)
        self.cart.clear()
        return True

    def get_items(self, search="", rarity="", sort_by="id", desc=False):
        col = {"id": "i.id", "price": "i.price", "name": "i.name"}.get(sort_by, "i.id")
        d = "DESC" if desc else "ASC"
        q = "SELECT i.id, i.name, i.price, i.stock, h.name AS hero, r.name AS rarity, s.name AS slot FROM items i LEFT JOIN heroes h ON i.hero_id=h.id LEFT JOIN rarities r ON i.rarity_id=r.id LEFT JOIN slots s ON i.slot_id=s.id WHERE i.name LIKE ?"
        p = [f"%{search}%"]
        if rarity:
            q += " AND LOWER(r.name)=LOWER(?)"
            p.append(rarity.strip())
        return [dict(x) for x in self.conn.execute(f"{q} ORDER BY {col} {d}", p).fetchall()]

    def add_to_cart(self, item_id, quantity):
        if quantity <= 0:
            raise ValueError("Количество должно быть больше 0")
        it = self.conn.execute("SELECT id, stock FROM items WHERE id=?", (item_id,)).fetchone()
        if not it:
            raise LookupError("Товар не найден")
        if self.cart.get(item_id, 0) + quantity > it["stock"]:
            raise ValueError(f"Недостаточно на складе (доступно: {it['stock']})")
        self.cart[item_id] = self.cart.get(item_id, 0) + quantity

    def checkout(self, pay):
        if not self.current_user:
            raise PermissionError("Нужна авторизация")
        if not self.cart:
            raise ValueError("Корзина пуста")
        if not pay.strip():
            raise ValueError("Укажите способ оплаты")
        total, lines = 0.0, []
        for iid, q in self.cart.items():
            it = self.conn.execute("SELECT price, stock FROM items WHERE id=?", (iid,)).fetchone()
            if not it or it["stock"] < q:
                raise ValueError("Товара не хватает")
            total += it["price"] * q
            lines.append((iid, q, it["price"]))
        c = self.conn.cursor()
        c.execute("INSERT INTO orders(user_id,payment_method,total_price,status) VALUES(?,?,?,'Ожидает')", (self.current_user["id"], pay.strip(), total))
        oid = c.lastrowid
        for iid, q, pr in lines:
            c.execute("INSERT INTO order_items(order_id,item_id,quantity,price_at_purchase) VALUES(?,?,?,?)", (oid, iid, q, pr))
            c.execute("UPDATE items SET stock=stock-? WHERE id=?", (q, iid))
        self.conn.commit()
        self.cart.clear()
        return oid

    def update_item(self, item_id, price, stock):
        if not self.current_user or self.current_user["role"] not in ("admin", "manager"):
            raise PermissionError("Нет прав доступа")
        if price < 0 or stock < 0:
            raise ValueError("Отрицательные значения запрещены")
        if not self.conn.execute("SELECT id FROM items WHERE id=?", (item_id,)).fetchone():
            raise LookupError("Товар не найден")
        self.conn.execute("UPDATE items SET price=?, stock=? WHERE id=?", (price, stock, item_id))
        self.conn.commit()

    def add_item(self, name, price, stock):
        if not self.current_user or self.current_user["role"] not in ("admin", "manager"):
            raise PermissionError("Нет прав доступа")
        if not name.strip() or price < 0 or stock < 0:
            raise ValueError("Некорректные данные товара")
        self.conn.execute("INSERT INTO items(name,price,stock,hero_id,rarity_id,slot_id) VALUES(?,?,?,1,1,1)", (name.strip(), price, stock))
        self.conn.commit()

    def get_all_orders(self):
        return [dict(x) for x in self.conn.execute("SELECT o.id, u.full_name, o.payment_method, o.total_price, o.status FROM orders o JOIN users u ON o.user_id=u.id ORDER BY o.id DESC").fetchall()]

    def update_order_status(self, oid, status):
        if not self.current_user or self.current_user["role"] not in ("admin", "manager"):
            raise PermissionError("Нет прав доступа")
        if status not in ("Ожидает", "Оплачен", "Выдан", "Отменен"):
            raise ValueError("Неверный статус")
        c = self.conn.cursor()
        c.execute("UPDATE orders SET status=? WHERE id=?", (status, oid))
        if c.rowcount == 0:
            raise LookupError("Заказ не найден")
        self.conn.commit()

def run_cli():
    app = StoreApp()
    print("=== DotaMarket ===")
    while True:
        try:
            if not app.current_user:
                ch = input("\n[Авторизация] 1-Войти | 0-Выход: ").strip()
                if ch == "1":
                    if app.login(input("Email (ivan@mail.ru / admin@mail.ru): "), input("Пароль (1234 / admin): ")):
                        print(f"Вход: {app.current_user['full_name']} [{app.current_user['role']}]")
                    else:
                        print("Ошибка: неверные данные")
                elif ch == "0":
                    sys.exit(0)
                else:
                    print("Выберите 1 или 0")
            else:
                r = app.current_user["role"]
                adm = " | 4-Товары(Адм) | 5-Заказы(Адм)" if r in ("admin", "manager") else ""
                print(f"\n[Меню: {app.current_user['full_name']} ({r})] 1-Каталог | 2-В корзину | 3-Корзина/Заказ{adm} | 9-Выход из акк | 0-Закрыть")
                ch = input("Окно: ").strip()
                if ch == "1":
                    for it in app.get_items(input("Поиск: "), input("Редкость (Immortal/Arcana): "), input("Сорт (price/name/id): ").strip() or "id", input("Убыв? (y/n): ").lower() == "y"):
                        print(f"ID:{it['id']} | {it['name']} ({it['hero']}, {it['rarity']}) - {it['price']}р [Ост:{it['stock']}]")
                elif ch == "2":
                    app.add_to_cart(int(input("ID товара: ")), int(input("Кол-во: ")))
                    print("Добавлено в корзину!")
                elif ch == "3":
                    if not app.cart:
                        print("Корзина пуста")
                        continue
                    for k, v in app.cart.items():
                        print(f"ID {k}: {v} шт.")
                    a = input("1-Оформить | 2-Очистить | 0-Назад: ").strip()
                    if a == "1" and input("Подтвердить неотвратимый заказ? [y/n]: ").lower() == "y":
                        oid = app.checkout(input("Оплата (СБП/Карта): "))
                        print(f"Заказ #{oid} оформлен!")
                    elif a == "2" and input("Очистить корзину? [y/n]: ").lower() == "y":
                        app.cart.clear()
                        print("Очищено")
                elif ch == "5" and r in ("admin", "manager"):
                    for o in app.get_all_orders():
                        print(f"#{o['id']} | {o['full_name']} | {o['total_price']}р | {o['status']}")
                    oid = int(input("ID заказа (0-назад): "))
                    if oid:
                        app.update_order_status(oid, input("Статус (Ожидает/Оплачен/Выдан/Отменен): ").strip())
                        print("Статус обновлен!")
                elif ch == "9":
                    app.current_user = None
                elif ch == "0":
                    sys.exit(0)
                else:
                    print("Неверная команда")
        except Exception as e:
            print(f"[Ошибка]: {e}")

if __name__ == "__main__":
    run_cli()

