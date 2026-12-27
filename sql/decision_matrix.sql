-- Join fictional supplier-level commercial estimates to public national logistics scores.
SELECT s.supplier, l.country, l.country_code,
       s.landed_cost_eur, s.lead_time_days, s.otif_pct, s.recovery_days,
       l.lpi_score, l.lpi_year
FROM suppliers s
JOIN lpi_2023 l ON l.country_code = s.country_code
ORDER BY s.supplier;
