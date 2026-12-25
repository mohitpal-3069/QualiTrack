SELECT inspection_id, sampled_at, group_id, order_id, supplier, machine,
 operator_code, shift_name, diameter, shaft_length, defect, disposition,
 material, labour, retest, material+labour+retest AS copq
FROM inspection JOIN sample_group USING(group_id)
JOIN machine USING(machine_id) JOIN technician USING(operator_id)
JOIN work_order USING(order_id) JOIN supplier USING(supplier_id)
WHERE sampled_at >= :start AND sampled_at < :stop
ORDER BY sampled_at, inspection_id
