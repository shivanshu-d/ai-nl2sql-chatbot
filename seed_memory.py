from __future__ import annotations

from vanna_setup import VannaSetupError, build_vanna_components, save_seed_examples


SEED_EXAMPLES = [
    {
        "question": "How many patients do we have?",
        "sql": "SELECT COUNT(*) AS total_patients FROM patients",
    },
    {
        "question": "List all doctors and their specializations.",
        "sql": "SELECT name, specialization, department FROM doctors ORDER BY name",
    },
    {
        "question": "How many female patients are registered in Bengaluru?",
        "sql": "SELECT COUNT(*) AS female_patients_in_bengaluru FROM patients WHERE gender = 'F' AND city = 'Bengaluru'",
    },
    {
        "question": "Which city has the most patients?",
        "sql": "SELECT city, COUNT(*) AS patient_count FROM patients GROUP BY city ORDER BY patient_count DESC LIMIT 1",
    },
    {
        "question": "List patients who visited more than 3 times.",
        "sql": "SELECT p.first_name, p.last_name, COUNT(a.id) AS visit_count FROM patients p JOIN appointments a ON a.patient_id = p.id GROUP BY p.id, p.first_name, p.last_name HAVING COUNT(a.id) > 3 ORDER BY visit_count DESC, p.last_name",
    },
    {
        "question": "Show the number of appointments handled by each doctor.",
        "sql": "SELECT d.name, COUNT(a.id) AS appointment_count FROM doctors d LEFT JOIN appointments a ON a.doctor_id = d.id GROUP BY d.id, d.name ORDER BY appointment_count DESC, d.name",
    },
    {
        "question": "Which doctor has the most appointments?",
        "sql": "SELECT d.name, COUNT(a.id) AS appointment_count FROM doctors d JOIN appointments a ON a.doctor_id = d.id GROUP BY d.id, d.name ORDER BY appointment_count DESC LIMIT 1",
    },
    {
        "question": "Show appointments for the last month.",
        "sql": "SELECT a.id, a.appointment_date, a.status, p.first_name || ' ' || p.last_name AS patient_name, d.name AS doctor_name FROM appointments a JOIN patients p ON p.id = a.patient_id JOIN doctors d ON d.id = a.doctor_id WHERE date(a.appointment_date) >= date('now', '-1 month') ORDER BY a.appointment_date DESC",
    },
    {
        "question": "How many cancelled appointments were there last quarter?",
        "sql": "SELECT COUNT(*) AS cancelled_last_quarter FROM appointments WHERE status = 'Cancelled' AND date(appointment_date) >= date('now', '-3 months')",
    },
    {
        "question": "What percentage of appointments are no-shows?",
        "sql": "SELECT ROUND(100.0 * SUM(CASE WHEN status = 'No-Show' THEN 1 ELSE 0 END) / COUNT(*), 2) AS no_show_percentage FROM appointments",
    },
    {
        "question": "Show the monthly appointment count for the past 6 months.",
        "sql": "SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS appointment_count FROM appointments WHERE date(appointment_date) >= date('now', '-6 months') GROUP BY strftime('%Y-%m', appointment_date) ORDER BY month",
    },
    {
        "question": "What is the total revenue?",
        "sql": "SELECT ROUND(SUM(total_amount), 2) AS total_revenue FROM invoices",
    },
    {
        "question": "Show revenue by doctor.",
        "sql": "SELECT d.name, ROUND(SUM(i.total_amount), 2) AS total_revenue FROM doctors d JOIN appointments a ON a.doctor_id = d.id JOIN invoices i ON i.patient_id = a.patient_id GROUP BY d.id, d.name ORDER BY total_revenue DESC",
    },
    {
        "question": "Show unpaid invoices.",
        "sql": "SELECT id, patient_id, invoice_date, total_amount, paid_amount, status FROM invoices WHERE status IN ('Pending', 'Overdue') ORDER BY invoice_date DESC",
    },
    {
        "question": "Top 5 patients by spending.",
        "sql": "SELECT p.first_name, p.last_name, ROUND(SUM(i.total_amount), 2) AS total_spending FROM patients p JOIN invoices i ON i.patient_id = p.id GROUP BY p.id, p.first_name, p.last_name ORDER BY total_spending DESC LIMIT 5",
    },
    {
        "question": "Average treatment cost by specialization.",
        "sql": "SELECT d.specialization, ROUND(AVG(t.cost), 2) AS average_treatment_cost FROM treatments t JOIN appointments a ON a.id = t.appointment_id JOIN doctors d ON d.id = a.doctor_id GROUP BY d.specialization ORDER BY average_treatment_cost DESC",
    },
    {
        "question": "Show the busiest day of the week for appointments.",
        "sql": "SELECT CASE strftime('%w', appointment_date) WHEN '0' THEN 'Sunday' WHEN '1' THEN 'Monday' WHEN '2' THEN 'Tuesday' WHEN '3' THEN 'Wednesday' WHEN '4' THEN 'Thursday' WHEN '5' THEN 'Friday' ELSE 'Saturday' END AS day_of_week, COUNT(*) AS appointment_count FROM appointments GROUP BY strftime('%w', appointment_date) ORDER BY appointment_count DESC LIMIT 1",
    },
    {
        "question": "Revenue trend by month.",
        "sql": "SELECT strftime('%Y-%m', invoice_date) AS month, ROUND(SUM(total_amount), 2) AS total_revenue FROM invoices GROUP BY strftime('%Y-%m', invoice_date) ORDER BY month",
    },
    {
        "question": "Average appointment duration by doctor.",
        "sql": "SELECT d.name, ROUND(AVG(t.duration_minutes), 2) AS average_duration_minutes FROM doctors d JOIN appointments a ON a.doctor_id = d.id JOIN treatments t ON t.appointment_id = a.id GROUP BY d.id, d.name ORDER BY average_duration_minutes DESC",
    },
    {
        "question": "List patients with overdue invoices.",
        "sql": "SELECT p.first_name, p.last_name, i.invoice_date, i.total_amount, i.paid_amount FROM invoices i JOIN patients p ON p.id = i.patient_id WHERE i.status = 'Overdue' ORDER BY i.invoice_date DESC",
    },
    {
        "question": "Compare revenue between departments.",
        "sql": "SELECT d.department, ROUND(SUM(i.total_amount), 2) AS total_revenue FROM doctors d JOIN appointments a ON a.doctor_id = d.id JOIN invoices i ON i.patient_id = a.patient_id GROUP BY d.department ORDER BY total_revenue DESC",
    },
    {
        "question": "Show patient registration trend by month.",
        "sql": "SELECT strftime('%Y-%m', registered_date) AS month, COUNT(*) AS registered_patients FROM patients GROUP BY strftime('%Y-%m', registered_date) ORDER BY month",
    },
]


def main() -> None:
    save_seed_examples(SEED_EXAMPLES)
    print(f"Seeded {len(SEED_EXAMPLES)} question-SQL examples into local memory seed storage.")
    try:
        components = build_vanna_components()
        print(
            f"Vanna agent initialized successfully with {components.memory_examples.__len__()} examples."
        )
    except VannaSetupError as exc:
        print(f"Skipped live Vanna initialization: {exc}")


if __name__ == "__main__":
    main()
