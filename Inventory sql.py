# ============================================================
# SQL VIEW THAT COMBINES THE THREE SEPARATE FILES
# Works in both SQLite and PostgreSQL.
#
# stock         -> opening stock and reorder level (the "stock file")
# donations     -> approved donations add stock     (the "purchase file")
# distribution  -> units issued to hospitals        (the "sales file")
# ============================================================

DROP_VIEW_SQL = "DROP VIEW IF EXISTS blood_inventory_summary"

VIEW_SQL = """
CREATE VIEW blood_inventory_summary AS
SELECT
    s.blood_group,
    s.component,
    s.opening_stock,
    s.reorder_level,
    COALESCE(d.total_donated, 0) AS total_donated,
    COALESCE(x.total_issued, 0)  AS total_issued,
    s.opening_stock
        + COALESCE(d.total_donated, 0)
        - COALESCE(x.total_issued, 0) AS calculated_stock
FROM blood_stock s
LEFT JOIN (
    SELECT blood_group, component, SUM(units) AS total_donated
    FROM donations
    WHERE LOWER(TRIM(screening_status)) = 'approved'
    GROUP BY blood_group, component
) d
    ON  s.blood_group = d.blood_group
    AND s.component   = d.component
LEFT JOIN (
    SELECT blood_group, component, SUM(units_issued) AS total_issued
    FROM distribution
    GROUP BY blood_group, component
) x
    ON  s.blood_group = x.blood_group
    AND s.component   = x.component
"""