WITH losses AS (
 SELECT order_id, SUM(material+labour+retest) AS loss_inr,
 SUM(disposition='Rework') AS rework, SUM(disposition='Scrap') AS scrap
 FROM inspection JOIN sample_group USING(group_id)
 GROUP BY order_id
)
SELECT m.*, loss_inr, rework, scrap,
 DENSE_RANK() OVER (PARTITION BY stage ORDER BY loss_inr DESC) AS cost_rank
FROM milestone m JOIN losses USING(order_id)
ORDER BY planned_start, order_id
