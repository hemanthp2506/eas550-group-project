# Performance runs: seller query without and with an index

Query: `sql/performance/seller_monthly_sales.sql`. Index: `sql/performance/seller_index.sql`. 5 EXPLAIN (ANALYZE, BUFFERS) runs per version, one after the other, after VACUUM ANALYZE on the same database.

## Environment

| setting | value |
|---|---|
| server_version | 16.12 |
| shared_buffers | 128MB |
| work_mem | 4MB |
| effective_cache_size | 4GB |
| random_page_cost | 4 |
| seq_page_cost | 1 |

## Table sizes (after VACUUM ANALYZE, with the index)

| table | rows | pages (8 kB) | table | indexes | total |
|---|---:|---:|---:|---:|---:|
| fct_order_items | 11,242 | 388 | 3,104 kB | 184 kB | 3,328 kB |
| dim_customers | 9,901 | 145 | 1,160 kB | 0 kB | 1,200 kB |
| dim_products | 6,619 | 99 | 792 kB | 0 kB | 832 kB |
| dim_sellers | 1,617 | 17 | 136 kB | 0 kB | 176 kB |
| dim_dates | 729 | 7 | 56 kB | 0 kB | 96 kB |

## Without index

| run | execution (ms) | planning (ms) | shared hit | shared read |
|---:|---:|---:|---:|---:|
| 1 | 0.823 | 0.037 | 395 | 0 |
| 2 | 0.846 | 0.031 | 395 | 0 |
| 3 | 0.756 | 0.027 | 395 | 0 |
| 4 | 0.742 | 0.024 | 395 | 0 |
| 5 | 0.817 | 0.036 | 395 | 0 |

Execution time: min 0.742 ms, median 0.817 ms, max 0.846 ms. Rows returned: 20.

## With index

| run | execution (ms) | planning (ms) | shared hit | shared read |
|---:|---:|---:|---:|---:|
| 1 | 0.306 | 0.042 | 158 | 0 |
| 2 | 0.313 | 0.029 | 158 | 0 |
| 3 | 0.342 | 0.046 | 158 | 0 |
| 4 | 0.332 | 0.033 | 158 | 0 |
| 5 | 0.339 | 0.045 | 158 | 0 |

Execution time: min 0.306 ms, median 0.332 ms, max 0.342 ms. Rows returned: 20.

## Same results in both versions: yes
