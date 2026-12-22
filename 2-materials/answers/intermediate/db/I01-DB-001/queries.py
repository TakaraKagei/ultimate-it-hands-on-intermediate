"""こもれび珈琲の1月の売上を集計するSQL。"""

# 日ごとの売上（day, sales）。売上は 数量×値段 の合計。日付の順
SALES_BY_DAY = """
SELECT o.ordered_on AS day, SUM(oi.qty * m.price) AS sales
FROM orders AS o
JOIN order_items AS oi ON oi.order_id = o.id
JOIN menu_items AS m ON m.id = oi.item_id
GROUP BY o.ordered_on
ORDER BY o.ordered_on
"""

# よく出た商品の上位3つ（name, qty）。数量の多い順、同じなら名前の順
TOP_ITEMS = """
SELECT m.name, SUM(oi.qty) AS qty
FROM order_items AS oi
JOIN menu_items AS m ON m.id = oi.item_id
GROUP BY m.id
ORDER BY qty DESC, m.name
LIMIT 3
"""

# 売上が50000円以上の分類（category, sales）。売上の多い順
BIG_CATEGORIES = """
SELECT m.category, SUM(oi.qty * m.price) AS sales
FROM order_items AS oi
JOIN menu_items AS m ON m.id = oi.item_id
GROUP BY m.category
HAVING SUM(oi.qty * m.price) >= 50000
ORDER BY sales DESC
"""

# 1回も注文されていない商品（name）。名前の順
NEVER_ORDERED = """
SELECT m.name
FROM menu_items AS m
LEFT JOIN order_items AS oi ON oi.item_id = m.id
WHERE oi.item_id IS NULL
ORDER BY m.name
"""

# 10回以上注文したお客さま（name, orders）。回数の多い順、同じなら名前の順
REGULARS = """
SELECT c.name, COUNT(*) AS orders
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
GROUP BY c.id
HAVING COUNT(*) >= 10
ORDER BY orders DESC, c.name
"""
