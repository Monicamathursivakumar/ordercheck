# Database schema

The normalised SQLite schema includes roles, users, departments, department budgets, categories, products, carts, cart items, wishlists, purchase orders, order items, approval records, status history, policies, inventory reservations, budget reservations, risk assessments, notifications and audit logs.

## Example validation queries

```sql
SELECT status, COUNT(*) FROM purchase_orders GROUP BY status;

SELECT d.name,
       b.allocated_paise,
       b.approved_paise,
       b.reserved_paise,
       b.allocated_paise - b.approved_paise - b.reserved_paise AS available_paise
FROM departments d
JOIN department_budgets b ON b.department_id = d.id;

SELECT o.order_number, o.total_paise, o.status, o.policy_version
FROM purchase_orders o
WHERE o.status LIKE 'Pending%';
```
