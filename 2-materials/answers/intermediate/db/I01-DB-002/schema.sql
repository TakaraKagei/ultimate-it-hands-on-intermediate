-- こもれび珈琲の注文データの表（正規化したもの）

CREATE TABLE customers (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE           -- 同じお客さまを2回登録しない
);

CREATE TABLE menu_items (
    id       INTEGER PRIMARY KEY,
    name     TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    price    INTEGER NOT NULL CHECK (price > 0)   -- 今の値段
);

CREATE TABLE orders (
    id          INTEGER PRIMARY KEY,
    ordered_on  TEXT NOT NULL,
    customer_id INTEGER REFERENCES customers(id)  -- 会員でなければ NULL
);

CREATE TABLE order_items (
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    item_id    INTEGER NOT NULL REFERENCES menu_items(id),
    unit_price INTEGER NOT NULL CHECK (unit_price > 0),  -- 注文したときの値段
    qty        INTEGER NOT NULL CHECK (qty >= 1),
    PRIMARY KEY (order_id, item_id)
);
