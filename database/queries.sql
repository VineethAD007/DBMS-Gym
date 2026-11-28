-- Run these examples after schema.sql and seed.sql in DBeaver.

-- 1. Display all members.
SELECT member_id, first_name, last_name, email, phone, joining_date, status
FROM members
ORDER BY last_name, first_name;

-- 2. Memberships that are currently in their date range and marked active.
SELECT mb.membership_id, m.member_id, m.first_name, m.last_name,
       p.plan_name, mb.start_date, mb.end_date, mb.status
FROM memberships AS mb
JOIN members AS m ON m.member_id = mb.member_id
JOIN membership_plans AS p ON p.plan_id = mb.plan_id
WHERE mb.status = 'active'
  AND CURRENT_DATE BETWEEN mb.start_date AND mb.end_date
ORDER BY mb.end_date;

-- 3. Memberships that have passed their end date, including stale active rows.
SELECT mb.membership_id, m.member_id, m.first_name, m.last_name,
       p.plan_name, mb.start_date, mb.end_date, mb.status
FROM memberships AS mb
JOIN members AS m ON m.member_id = mb.member_id
JOIN membership_plans AS p ON p.plan_id = mb.plan_id
WHERE mb.end_date < CURRENT_DATE
  AND mb.status <> 'cancelled'
ORDER BY mb.end_date;

-- 4. Members with their assigned trainers (a member may have multiple plans
--    or trainers; members without a workout plan remain visible).
SELECT m.member_id, m.first_name, m.last_name,
       COALESCE(
           string_agg(
               DISTINCT t.first_name || ' ' || t.last_name,
               ', ' ORDER BY t.first_name || ' ' || t.last_name
           ),
           'Not assigned'
       ) AS trainers
FROM members AS m
LEFT JOIN workout_plans AS w ON w.member_id = m.member_id
LEFT JOIN trainers AS t ON t.trainer_id = w.trainer_id
GROUP BY m.member_id, m.first_name, m.last_name
ORDER BY m.last_name, m.first_name;

-- 5. Members, their memberships, and the corresponding membership plans.
SELECT m.member_id, m.first_name, m.last_name, mb.membership_id,
       p.plan_name, p.duration_months, p.price,
       mb.start_date, mb.end_date, mb.status
FROM members AS m
JOIN memberships AS mb ON mb.member_id = m.member_id
JOIN membership_plans AS p ON p.plan_id = mb.plan_id
ORDER BY m.member_id, mb.start_date DESC;

-- 6. Net gym revenue: paid amounts less amounts marked refunded.
SELECT COALESCE(
           SUM(CASE
                   WHEN payment_status = 'paid' THEN amount
                   WHEN payment_status = 'refunded' THEN -amount
                   ELSE 0
               END),
           0
       ) AS net_revenue
FROM payments;

-- 7. Revenue by month, excluding pending and failed transactions.
SELECT date_trunc('month', payment_date)::date AS payment_month,
       SUM(CASE WHEN payment_status = 'refunded' THEN -amount ELSE amount END) AS net_revenue
FROM payments
WHERE payment_status IN ('paid', 'refunded')
GROUP BY date_trunc('month', payment_date)::date
ORDER BY payment_month DESC;

-- 8. Payment history for each member.
SELECT m.first_name, m.last_name, pay.amount, pay.payment_method,
       pay.payment_status, pay.payment_date, pay.transaction_reference
FROM payments AS pay
JOIN members AS m ON m.member_id = pay.member_id
ORDER BY pay.payment_date DESC;

-- 9. Attendance history for a member; replace 1 with another member_id.
SELECT attendance_id, check_in, check_out
FROM attendance
WHERE member_id = 1
ORDER BY check_in DESC;

-- 10. Workout plans, trainer assignments, and their exercises.
SELECT m.first_name || ' ' || m.last_name AS member,
       t.first_name || ' ' || t.last_name AS trainer,
       w.title, e.exercise_name, e.sets, e.repetitions,
       e.duration_minutes, e.notes
FROM workout_plans AS w
JOIN members AS m ON m.member_id = w.member_id
JOIN trainers AS t ON t.trainer_id = w.trainer_id
JOIN workout_exercises AS e ON e.workout_id = w.workout_id
ORDER BY w.workout_id, e.exercise_id;

-- 11. Members and their latest membership record, if they have one.
SELECT m.member_id, m.first_name, m.last_name,
       latest.membership_id, latest.status, latest.start_date, latest.end_date
FROM members AS m
LEFT JOIN LATERAL (
    SELECT mb.membership_id, mb.status, mb.start_date, mb.end_date
    FROM memberships AS mb
    WHERE mb.member_id = m.member_id
    ORDER BY mb.start_date DESC, mb.membership_id DESC
    LIMIT 1
) AS latest ON TRUE
ORDER BY m.member_id;
