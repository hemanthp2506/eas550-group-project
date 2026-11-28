# CI fixture

A small, made-up dataset in the exact format of the six Olist files we load: 20 orders,
25 order items, 11 products, 5 sellers and 7 category translations. Every identifier is
synthetic and no row comes from the real dataset, so the fixture can be shared freely and
CI never has to download Olist.

It is small but covers the cases the model has to handle: repeat customers, a product bought
twice in one order, an order with two sellers, a product sold by two sellers, free shipping,
an uncategorized product, a category without an English name, late and on-time deliveries,
canceled and unavailable orders without items, and every other order status. Order ids are
chosen so that the sha256 subset rule keeps every order.

CI loads it with:

    uv run olist-db init
    uv run olist-ingest --data-dir tests/fixtures/olist --allow-source-change
    uv run olist-dbt build
