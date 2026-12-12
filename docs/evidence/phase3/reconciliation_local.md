# Analytical query results

Database: `localhost:5432/olist`

## Reconciliation: row counts and money totals at each layer, from the load to the star schema.

SQL: `sql/reconciliation.sql` (14 rows)

| measure_name | recorded_at_load | olist_3nf | staging | star_schema | status |
|---|---|---|---|---|---|
| Orders | 9901 | 9901 | 9901 |  | match |
| Orders with at least one item |  | 9843 | 9843 | 9843 | match |
| Units sold (order items) | 11242 | 11242 | 11242 | 11242 | match |
| Order lines (one product in one order) | 10231 | 10231 | 10231 | 10231 | match |
| Seller shipments (one seller in one order) | 9997 | 9997 | 9997 | 9997 | match |
| Item price total (BRL) | 1329141.86 | 1329141.86 | 1329141.86 | 1329141.86 | match |
| Freight total (BRL) | 224877.74 | 224877.74 | 224877.74 | 224877.74 | match |
| Customer records (one per order) | 9901 | 9901 | 9901 | 9901 | match |
| Customers (people) | 9866 | 9866 | 9866 | 9866 | match |
| Products | 6619 | 6619 | 6619 | 6619 | match |
| Sellers | 1617 | 1617 | 1617 | 1617 | match |
| Product categories | 71 | 71 | 71 | 71 | match |
| Calendar days, first to last purchase |  | 729 | 729 | 729 | match |
| Fact rows without a matching dimension row |  |  |  | 0 | match |
