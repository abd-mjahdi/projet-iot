# Power BI

Connect Power BI Desktop to **AWS RDS MySQL** (`iot_db`). The web dashboard does not use RDS; it reads local MariaDB through FastAPI.

Keep RDS credentials in `.env`. Do not commit `.env` or `.pbix` files.

## Setup

1. Install Power BI Desktop (Windows).
2. Create the schema and views on RDS:

   ```bash
   mysql -h "$RDS_HOST" -P "${RDS_PORT:-3306}" -u "$RDS_USER" -p"$RDS_PASSWORD" \
     < database/schema.sql
   mysql -h "$RDS_HOST" -P "${RDS_PORT:-3306}" -u "$RDS_USER" -p"$RDS_PASSWORD" \
     iot_db < database/views_powerbi.sql
   ```

   Skip the `CREATE USER` / `GRANT` block at the end of `schema.sql` (that account is for MariaDB on the Pi). RDS uses `RDS_USER` from `.env`.

3. In the AWS security group, open port **3306** to your PC’s public IP.
4. Run acquisition on the Pi so `mesures` has rows. Empty visuals mean there is no data yet.

## Load data

1. Power BI Desktop → **Home** → **Get data** → **More…**
2. Choose **MySQL database**. If the connector is missing, install [MySQL Connector/NET](https://dev.mysql.com/downloads/connector/net/) and restart Power BI.
3. Server = `RDS_HOST` (add `:3306` if needed). Database = `iot_db`. Mode: **Import** (or DirectQuery for live queries).
4. Authentication: database user `RDS_USER` and password `RDS_PASSWORD`.
5. Select `mesures`, `alertes`, optionally `plantes`, and views `v_kpi`, `v_mesures_heure`, `v_confort`, `v_alertes_jour`. Then **Load**.

Suggested types: `datee` as Date/time; temperature and humidity as Decimal; ids as Whole number. Relationship: `plantes[id]` 1—* `mesures[plante_id]`.

## DAX measures

In the `mesures` table, create measures from [`dax_mesures.txt`](dax_mesures.txt):

| Measure | Meaning |
|---------|---------|
| Temp Moyenne, Hum Moyenne, Nb Mesures | Averages and count |
| Temp Min / Max, Hum Min / Max | Extremes |
| % Temps Confort | Share of rows in 18–26 °C and 40–60 % RH |
| Nb Alertes 24h | Alerts in the last 24 hours |
| Score Confort | 0–100 (100 = in range) |

Reference lines: temperature 18 / 26, humidity 40 / 60.

## Report pages

1. **Overview** — cards for averages, count, comfort score, alerts; humidity gauge 0–100; date slicer.
2. **Time series** — temperature and humidity charts with the comfort thresholds.
3. **Scatter** — humidity vs temperature; comfort rectangle 18–26 × 40–60.
4. **Alerts** — table of `alertes` and daily bars from `v_alertes_jour`.

Use **Home → Refresh** after new samples (Import mode). If RDS is offline, the web dashboard on the Pi still shows local data.
