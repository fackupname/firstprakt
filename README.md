# DotaMarket — интернет-магазин предметов Dota 2

## Техническое задание
- **Цель разработки:** Создать реляционную базу данных (8 таблиц, 3НФ) для учета товаров, пользователей, ролей и заказов.
- **Стек:** SQLite 3, Python, dbdiagram.io, GitHub.

### Исходные ненормализованные данные

| OrderID | OrderDate | Customer | CustomerContact | Role | PaymentMethod | Items | Quantities | TotalPrice | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 101 | 2026-12-10 | Иван Иванов | ivan@mail.ru, steamcommunity.com | user | СБП | Dragonclaw Hook (Pudge, Immortal, Weapon); Manifold Paradox (Phantom Assassin, Arcana, Weapon) | 1; 1 | 47500.00 | Выдан |
| 102 | 2026-12-11 | Анна Смирнова | anna@mail.ru, steamcommunity.com | user | Банковская карта | Demon Eater (Shadow Fiend, Arcana, Head) | 2 | 5600.00 | Оплачен |
| 103 | 2026-12-12 | Иван Иванов | ivan@mail.ru, steamcommunity.com | user | СБП | Mace of Aeons (Faceless Void, Immortal, Weapon) | 1 | 19000.00 | Ожидает |
