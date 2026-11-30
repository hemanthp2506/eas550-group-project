-- Index compared in the performance note: lets a single-seller lookup read only that
-- seller's rows instead of scanning the whole fact table.
CREATE INDEX fct_order_items_seller_id_idx ON analytics.fct_order_items (seller_id);
