# Analytical query results

Database: `localhost:5432/olist`

## Q1. Which product categories bring in the most item revenue each month?

SQL: `sql/analytics/q1_top_categories_by_month.sql` (64 rows)

| year_month | rank_in_month | category | units_sold | orders | item_revenue | pct_of_month |
|---|---|---|---|---|---|---|
| 2016-10 | 1 | toys | 3 | 3 | 759.88 | 22.1 |
| 2016-10 | 2 | office_furniture | 1 | 1 | 689.99 | 20.1 |
| 2016-10 | 3 | furniture_decor | 4 | 4 | 481.79 | 14.0 |
| 2017-01 | 1 | consoles_games | 3 | 3 | 1633.67 | 13.2 |
| 2017-01 | 2 | furniture_decor | 28 | 19 | 1508.77 | 12.2 |
| 2017-01 | 3 | cool_stuff | 9 | 5 | 1492.94 | 12.1 |
| 2017-02 | 1 | cool_stuff | 11 | 11 | 3022.28 | 12.3 |
| 2017-02 | 2 | health_beauty | 17 | 17 | 2724.69 | 11.1 |
| 2017-02 | 3 | auto | 12 | 11 | 2622.70 | 10.7 |
| 2017-03 | 1 | small_appliances | 6 | 6 | 3027.80 | 9.5 |
| 2017-03 | 2 | pet_shop | 3 | 3 | 2595.13 | 8.2 |
| 2017-03 | 3 | cool_stuff | 13 | 12 | 2290.25 | 7.2 |
| 2017-04 | 1 | small_appliances | 2 | 2 | 5589.00 | 13.3 |
| 2017-04 | 2 | health_beauty | 24 | 21 | 3166.63 | 7.5 |
| 2017-04 | 3 | toys | 16 | 13 | 3039.25 | 7.2 |
| 2017-05 | 1 | cool_stuff | 28 | 27 | 4744.34 | 10.3 |
| 2017-05 | 2 | sports_leisure | 33 | 26 | 4219.06 | 9.2 |
| 2017-05 | 3 | health_beauty | 29 | 29 | 4015.61 | 8.7 |
| 2017-06 | 1 | bed_bath_table | 57 | 47 | 5278.47 | 11.5 |
| 2017-06 | 2 | auto | 8 | 8 | 4262.39 | 9.3 |
| 2017-06 | 3 | housewares | 40 | 35 | 3768.47 | 8.2 |
| 2017-07 | 1 | watches_gifts | 24 | 23 | 6410.26 | 12.2 |
| 2017-07 | 2 | bed_bath_table | 50 | 46 | 5435.13 | 10.3 |
| 2017-07 | 3 | cool_stuff | 32 | 30 | 5291.45 | 10.1 |
| 2017-08 | 1 | computers | 5 | 5 | 5800.00 | 10.5 |
| 2017-08 | 2 | bed_bath_table | 41 | 36 | 5452.53 | 9.9 |
| 2017-08 | 3 | furniture_decor | 38 | 33 | 4974.81 | 9.0 |
| 2017-09 | 1 | bed_bath_table | 63 | 51 | 6603.86 | 10.9 |
| 2017-09 | 2 | sports_leisure | 49 | 44 | 6349.87 | 10.5 |
| 2017-09 | 3 | watches_gifts | 27 | 27 | 5716.88 | 9.4 |
| 2017-10 | 1 | watches_gifts | 27 | 25 | 6772.00 | 11.8 |
| 2017-10 | 2 | sports_leisure | 43 | 37 | 4776.99 | 8.3 |
| 2017-10 | 3 | computers_accessories | 35 | 27 | 4588.49 | 8.0 |
| 2017-11 | 1 | bed_bath_table | 110 | 88 | 10774.44 | 10.0 |
| 2017-11 | 2 | computers_accessories | 60 | 51 | 10168.52 | 9.4 |
| 2017-11 | 3 | watches_gifts | 50 | 47 | 9188.47 | 8.5 |
| 2017-12 | 1 | health_beauty | 47 | 44 | 6816.46 | 8.9 |
| 2017-12 | 2 | bed_bath_table | 74 | 56 | 6745.71 | 8.9 |
| 2017-12 | 3 | toys | 41 | 41 | 5799.31 | 7.6 |
| 2018-01 | 1 | watches_gifts | 40 | 38 | 12045.66 | 13.7 |
| 2018-01 | 2 | sports_leisure | 67 | 60 | 7782.39 | 8.8 |
| 2018-01 | 3 | furniture_decor | 67 | 57 | 7775.15 | 8.8 |
| 2018-02 | 1 | sports_leisure | 68 | 63 | 9232.12 | 11.1 |
| 2018-02 | 2 | health_beauty | 76 | 67 | 9002.97 | 10.8 |
| 2018-02 | 3 | computers_accessories | 87 | 78 | 7362.01 | 8.8 |
| 2018-03 | 1 | watches_gifts | 47 | 44 | 10622.49 | 10.3 |
| 2018-03 | 2 | health_beauty | 78 | 67 | 9775.11 | 9.5 |
| 2018-03 | 3 | computers_accessories | 107 | 82 | 9441.77 | 9.1 |
| 2018-04 | 1 | computers_accessories | 58 | 50 | 8306.84 | 8.9 |
| 2018-04 | 2 | health_beauty | 71 | 63 | 8210.57 | 8.8 |
| 2018-04 | 3 | bed_bath_table | 94 | 65 | 8129.88 | 8.7 |
| 2018-05 | 1 | watches_gifts | 61 | 58 | 10800.16 | 12.6 |
| 2018-05 | 2 | furniture_decor | 75 | 57 | 7370.45 | 8.6 |
| 2018-05 | 3 | health_beauty | 60 | 55 | 6856.68 | 8.0 |
| 2018-06 | 1 | health_beauty | 90 | 88 | 10311.91 | 13.6 |
| 2018-06 | 2 | watches_gifts | 46 | 45 | 8491.35 | 11.2 |
| 2018-06 | 3 | bed_bath_table | 85 | 73 | 7072.35 | 9.3 |
| 2018-07 | 1 | health_beauty | 64 | 64 | 12726.15 | 15.1 |
| 2018-07 | 2 | watches_gifts | 42 | 40 | 7530.58 | 8.9 |
| 2018-07 | 3 | sports_leisure | 44 | 41 | 7225.23 | 8.5 |
| 2018-08 | 1 | health_beauty | 79 | 75 | 13551.13 | 15.4 |
| 2018-08 | 2 | bed_bath_table | 80 | 67 | 6884.99 | 7.8 |
| 2018-08 | 3 | watches_gifts | 40 | 35 | 6824.53 | 7.7 |
| 2018-09 | 1 | kitchen_dining_laundry_garden_furniture | 1 | 1 | 145.00 | 100.0 |

## Q2. Which sellers charge the most freight compared with the price of what they sell?

SQL: `sql/analytics/q2_seller_freight_share.sql` (10 rows)

| seller_id | city | state | units_sold | orders | avg_unit_price | avg_unit_freight | freight_pct_of_price |
|---|---|---|---|---|---|---|---|
| 8b321bb669392f5163d04c59e235e066 | sao paulo | SP | 96 | 86 | 17.07 | 15.64 | 91.7 |
| 92eb0f42c21942b6552362b9b114707d | sao paulo | SP | 44 | 41 | 16.04 | 12.33 | 76.9 |
| 128639473a139ac0f3e5f5ade55873a5 | maringa | PR | 67 | 64 | 21.54 | 16.02 | 74.4 |
| 85d9eb9ddc5d00ca9336a2219c97bb13 | belo horizonte | MG | 58 | 57 | 29.38 | 18.60 | 63.3 |
| ea8482cd71df3c1969d7b9473ff13abc | sao paulo | SP | 115 | 109 | 30.37 | 15.67 | 51.6 |
| 2138ccb85b11a4ec1e37afbd1c8eda1f | sao paulo | SP | 44 | 39 | 27.05 | 13.83 | 51.1 |
| ef506c96320abeedfb894c34db06f478 | sao paulo | SP | 37 | 33 | 30.60 | 15.27 | 49.9 |
| d2374cbcbb3ca4ab1086534108cc3ab7 | ibitinga | SP | 64 | 51 | 34.72 | 16.90 | 48.7 |
| 06a2c3af7b3aee5d69171b0e14f0ee87 | sao luis | MA | 55 | 54 | 95.34 | 36.17 | 37.9 |
| 53e4c6e0f4312d4d2107a8c9cddf45cd | pedreira | SP | 51 | 45 | 63.35 | 22.82 | 36.0 |

## Q3. How long do deliveries take in each customer state, and how often are they late?

SQL: `sql/analytics/q3_delivery_by_customer_state.sql` (17 rows)

| customer_state | delivered_orders | avg_days_to_deliver | pct_late | avg_order_value |
|---|---|---|---|---|
| MA | 62 | 20.2 | 17.7 | 210.66 |
| CE | 125 | 20.7 | 16.0 | 192.51 |
| BA | 335 | 20.1 | 11.3 | 189.97 |
| RJ | 1260 | 15.5 | 11.3 | 164.33 |
| PA | 86 | 22.0 | 10.5 | 231.65 |
| MS | 70 | 15.0 | 10.0 | 231.92 |
| PE | 137 | 18.1 | 8.8 | 181.55 |
| GO | 192 | 16.1 | 7.8 | 152.90 |
| SC | 346 | 14.4 | 7.5 | 164.38 |
| MT | 81 | 18.4 | 7.4 | 194.67 |
| ES | 185 | 16.3 | 6.5 | 159.57 |
| PB | 62 | 19.5 | 6.5 | 250.44 |
| RS | 578 | 15.4 | 6.1 | 164.41 |
| DF | 205 | 13.6 | 5.9 | 136.04 |
| MG | 1129 | 12.4 | 5.4 | 151.74 |
| SP | 4031 | 8.8 | 4.8 | 141.82 |
| PR | 505 | 12.1 | 3.0 | 164.67 |
