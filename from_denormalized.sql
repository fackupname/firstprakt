INSERT INTO roles (id, name) VALUES 
(1, 'user'),
(2, 'manager'),
(3, 'admin');

INSERT INTO users (id, full_name, email, steam_trade_url, password_hash, role_id) VALUES
(1, 'Иван Иванов', 'ivan@mail.ru', 'https://steamcommunity.com', '12345', 1),
(2, 'Анна Смирнова', 'anna@mail.ru', 'https://steamcommunity.com', '12345', 1),
(3, 'Администратор', 'admin@dotamarket.ru', NULL, 'admin', 3);

INSERT INTO heroes (id, name, primary_attribute) VALUES
(1, 'Pudge', 'Strength'),
(2, 'Phantom Assassin', 'Agility'),
(3, 'Shadow Fiend', 'Agility'),
(4, 'Faceless Void', 'Agility');

INSERT INTO rarities (id, name, color_hex) VALUES
(1, 'Immortal', '#E4AE39'),
(2, 'Arcana', '#ADE55C'),
(3, 'Mythical', '#8847FF');

INSERT INTO slots (id, name) VALUES
(1, 'Weapon'),
(2, 'Head'),
(3, 'Back');

INSERT INTO items (id, name, hero_id, rarity_id, slot_id, price, stock_quantity) VALUES
(1, 'Dragonclaw Hook', 1, 1, 1, 45000.00, 3),
(2, 'Manifold Paradox', 2, 2, 1, 2500.00, 12),
(3, 'Demon Eater', 3, 2, 2, 2800.00, 8),
(4, 'Mace of Aeons', 4, 1, 1, 19000.00, 4);

INSERT INTO orders (id, user_id, order_date, payment_method, total_amount, status) VALUES
(101, 1, '2026-12-10 14:20:00', 'СБП', 47500.00, 'Выдан'),
(102, 2, '2026-12-11 18:05:00', 'Банковская карта', 5600.00, 'Оплачен'),
(103, 1, '2026-12-12 09:40:00', 'СБП', 19000.00, 'Ожидает');

INSERT INTO order_items (order_id, item_id, quantity, price_at_purchase) VALUES
(101, 1, 1, 45000.00),
(101, 2, 1, 2500.00),
(102, 3, 2, 2800.00),
(103, 4, 1, 19000.00);
