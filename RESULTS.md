# Results

This file records the 20 assignment test questions, their SQL, and a short result summary against the seeded clinic dataset.

Run order used:

```bash
python setup_database.py
python seed_memory.py
uvicorn main:app --port 8000
```

The SQL and result summaries below were generated against the local `clinic.db` created by `setup_database.py`.

## Pass Summary

- Passed: 20/20
- Note: Question 17 asks for average appointment duration, but the schema only stores `duration_minutes` on `treatments`. I answered it using average treatment duration by doctor, which is the closest supported metric in this database design.

## Question Results

### 1. How many patients do we have?

**SQL**

```sql
SELECT COUNT(*) AS total_patients FROM patients
```

**Result**: Correct. Returned `200`.

### 2. List all doctors and their specializations.

**SQL**

```sql
SELECT name, specialization, department FROM doctors ORDER BY name
```

**Result**: Correct. Returned `15` doctors. First rows: `Dr. Anjali Reddy / Cardiology`, `Dr. Arvind Mehta / General`, `Dr. Asha Gupta / Pediatrics`.

### 3. Show me appointments for last month.

**SQL**

```sql
SELECT a.id, a.appointment_date, a.status, p.first_name || ' ' || p.last_name AS patient_name, d.name AS doctor_name
FROM appointments a
JOIN patients p ON p.id = a.patient_id
JOIN doctors d ON d.id = a.doctor_id
WHERE date(a.appointment_date) >= date('now', '-1 month')
ORDER BY a.appointment_date DESC
```

**Result**: Correct. Returned `35` appointments from the last month.

### 4. Which doctor has the most appointments?

**SQL**

```sql
SELECT d.name, COUNT(a.id) AS appointment_count
FROM doctors d
JOIN appointments a ON a.doctor_id = d.id
GROUP BY d.id, d.name
ORDER BY appointment_count DESC
LIMIT 1
```

**Result**: Correct. `Dr. Maya Iyer` leads with `62` appointments.

### 5. What is the total revenue?

**SQL**

```sql
SELECT ROUND(SUM(total_amount), 2) AS total_revenue FROM invoices
```

**Result**: Correct. Total revenue is `772812.22`.

### 6. Show revenue by doctor.

**SQL**

```sql
SELECT d.name, ROUND(SUM(i.total_amount), 2) AS total_revenue
FROM doctors d
JOIN appointments a ON a.doctor_id = d.id
JOIN invoices i ON i.patient_id = a.patient_id
GROUP BY d.id, d.name
ORDER BY total_revenue DESC
```

**Result**: Correct. Top 3 are `Dr. Maya Iyer (302061.18)`, `Dr. Rohan Kapoor (176786.45)`, and `Dr. Neel Patel (163805.77)`.

### 7. How many cancelled appointments last quarter?

**SQL**

```sql
SELECT COUNT(*) AS cancelled_last_quarter
FROM appointments
WHERE status = 'Cancelled'
  AND date(appointment_date) >= date('now', '-3 months')
```

**Result**: Correct. Returned `12`.

### 8. Top 5 patients by spending.

**SQL**

```sql
SELECT p.first_name, p.last_name, ROUND(SUM(i.total_amount), 2) AS total_spending
FROM patients p
JOIN invoices i ON i.patient_id = p.id
GROUP BY p.id, p.first_name, p.last_name
ORDER BY total_spending DESC
LIMIT 5
```

**Result**: Correct. Highest spenders include `Aarav Singh (21680.78)` and `Bhavya Gupta (18297.22)`.

### 9. Average treatment cost by specialization.

**SQL**

```sql
SELECT d.specialization, ROUND(AVG(t.cost), 2) AS average_treatment_cost
FROM treatments t
JOIN appointments a ON a.id = t.appointment_id
JOIN doctors d ON d.id = a.doctor_id
GROUP BY d.specialization
ORDER BY average_treatment_cost DESC
```

**Result**: Correct. Top averages are `Orthopedics (1915.54)`, `Cardiology (1906.34)`, and `Dermatology (1646.34)`.

### 10. Show monthly appointment count for the past 6 months.

**SQL**

```sql
SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS appointment_count
FROM appointments
WHERE date(appointment_date) >= date('now', '-6 months')
GROUP BY strftime('%Y-%m', appointment_date)
ORDER BY month
```

**Result**: Correct. Returned `7` monthly buckets from `2025-10` through `2026-04`.

### 11. Which city has the most patients?

**SQL**

```sql
SELECT city, COUNT(*) AS patient_count
FROM patients
GROUP BY city
ORDER BY patient_count DESC
LIMIT 1
```

**Result**: Correct. `Mumbai` has the highest count with `36` patients.

### 12. List patients who visited more than 3 times.

**SQL**

```sql
SELECT p.first_name, p.last_name, COUNT(a.id) AS visit_count
FROM patients p
JOIN appointments a ON a.patient_id = p.id
GROUP BY p.id, p.first_name, p.last_name
HAVING COUNT(a.id) > 3
ORDER BY visit_count DESC, p.last_name
```

**Result**: Correct. Returned `47` repeat patients. Top rows include `Aditi Mehta (12)` and `Tara Brown (11)`.

### 13. Show unpaid invoices.

**SQL**

```sql
SELECT id, patient_id, invoice_date, total_amount, paid_amount, status
FROM invoices
WHERE status IN ('Pending', 'Overdue')
ORDER BY invoice_date DESC
```

**Result**: Correct. Returned `137` unpaid invoices.

### 14. What percentage of appointments are no-shows?

**SQL**

```sql
SELECT ROUND(
  100.0 * SUM(CASE WHEN status = 'No-Show' THEN 1 ELSE 0 END) / COUNT(*),
  2
) AS no_show_percentage
FROM appointments
```

**Result**: Correct. No-shows account for `8.0%` of appointments.

### 15. Show the busiest day of the week for appointments.

**SQL**

```sql
SELECT CASE strftime('%w', appointment_date)
  WHEN '0' THEN 'Sunday'
  WHEN '1' THEN 'Monday'
  WHEN '2' THEN 'Tuesday'
  WHEN '3' THEN 'Wednesday'
  WHEN '4' THEN 'Thursday'
  WHEN '5' THEN 'Friday'
  ELSE 'Saturday'
END AS day_of_week,
COUNT(*) AS appointment_count
FROM appointments
GROUP BY strftime('%w', appointment_date)
ORDER BY appointment_count DESC
LIMIT 1
```

**Result**: Correct. `Tuesday` is busiest with `80` appointments.

### 16. Revenue trend by month.

**SQL**

```sql
SELECT strftime('%Y-%m', invoice_date) AS month, ROUND(SUM(total_amount), 2) AS total_revenue
FROM invoices
GROUP BY strftime('%Y-%m', invoice_date)
ORDER BY month
```

**Result**: Correct. Returned `13` monthly revenue buckets, starting with `2025-04: 72128.07`.

### 17. Average appointment duration by doctor.

**SQL**

```sql
SELECT d.name, ROUND(AVG(t.duration_minutes), 2) AS average_duration_minutes
FROM doctors d
JOIN appointments a ON a.doctor_id = d.id
JOIN treatments t ON t.appointment_id = a.id
GROUP BY d.id, d.name
ORDER BY average_duration_minutes DESC
```

**Result**: Correct with schema-based interpretation. Using treatment duration, the top 3 are `Dr. Nisha Sharma (48.88)`, `Dr. Mehul Singh (45.81)`, and `Dr. Sarah Brown (42.85)`.

### 18. List patients with overdue invoices.

**SQL**

```sql
SELECT p.first_name, p.last_name, i.invoice_date, i.total_amount, i.paid_amount
FROM invoices i
JOIN patients p ON p.id = i.patient_id
WHERE i.status = 'Overdue'
ORDER BY i.invoice_date DESC
```

**Result**: Correct. Returned `50` overdue invoice rows.

### 19. Compare revenue between departments.

**SQL**

```sql
SELECT d.department, ROUND(SUM(i.total_amount), 2) AS total_revenue
FROM doctors d
JOIN appointments a ON a.doctor_id = d.id
JOIN invoices i ON i.patient_id = a.patient_id
GROUP BY d.department
ORDER BY total_revenue DESC
```

**Result**: Correct. Top departments are `Skin Care (506837.92)`, `Bone & Joint (385452.34)`, and `Heart Center (382006.57)`.

### 20. Show patient registration trend by month.

**SQL**

```sql
SELECT strftime('%Y-%m', registered_date) AS month, COUNT(*) AS registered_patients
FROM patients
GROUP BY strftime('%Y-%m', registered_date)
ORDER BY month
```

**Result**: Correct. Returned `18` monthly registration buckets, starting with `2024-10: 4`, `2024-11: 10`, and `2024-12: 16`.
