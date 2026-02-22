--supply_vendor_performance_scorecard.hql
--description: Build vendor performance metrics using delivery timeliness, defect rates, and fill rates
--Dependent table: raw.purchase_orders, dim.vendor
--author: Abhi
--Version date: 2026-01-25

INSERT OVERWRITE TABLE mart.vendor_performance
SELECT
    v.vendor_sk,
    v.vendor_name,
    COUNT(po.po_id) AS total_pos,
    AVG(DATEDIFF(po.actual_delivery_date, po.expected_delivery_date)) AS avg_delivery_delay_days,
    SUM(CASE WHEN po.defect_flag = 'Y' THEN 1 ELSE 0 END) / COUNT(*) AS defect_rate,
    SUM(po.received_qty) / SUM(po.ordered_qty) AS fill_rate
FROM raw.purchase_orders po
JOIN dim.vendor v
  ON po.vendor_id = v.vendor_id
GROUP BY v.vendor_sk, v.vendor_name;
