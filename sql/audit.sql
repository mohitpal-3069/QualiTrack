-- Independent reconciliation, one row per first inspection.
SELECT COUNT(*) AS units, SUM(disposition='Pass') AS accepted,
 SUM(disposition='Rework') AS rework, SUM(disposition='Scrap') AS scrap,
 SUM(material+labour+retest) AS copq_inr, AVG(disposition='Pass') AS fpy
FROM inspection;
SELECT COUNT(DISTINCT DATE(sampled_at)) AS production_days, COUNT(*) AS subgroups_count
FROM sample_group;
SELECT stage, COUNT(*) AS gates, COUNT(actual_finish) AS completed,
 SUM(actual_finish>planned_finish) AS late FROM milestone GROUP BY stage;
