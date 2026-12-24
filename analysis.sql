-- Одна строка исходной таблицы = один клиент, активный в начале месяца.
-- Группируем клиентов по тарифу; считаем метрики за условный месяц.
SELECT
    plan,
    COUNT(*) AS customers,                          -- размер базы на начало месяца
    SUM(billed_kzt) AS revenue_kzt,                 -- сумма начислений, тенге
    ROUND(AVG(billed_kzt), 2) AS arpu_kzt,           -- среднее начисление на клиента
    SUM(churned) AS churned_customers,              -- число ушедших (флаг 0/1)
    ROUND(100.0 * AVG(churned), 2) AS churn_pct,      -- доля ушедших, %
    ROUND(100.0 * (1 - AVG(churned)), 2) AS retention_pct
FROM customers
GROUP BY plan
ORDER BY churn_pct DESC;
-- AVG бинарного признака 0/1 = доля единиц.
-- Retention = 100% - churn, так как активная база фиксирована на начало месяца.
