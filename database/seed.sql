-- Demonstration data for a fresh database after schema.sql has been run.
-- This script uses explicit IDs for readable joins; run it once in an empty
-- database to avoid colliding with existing identity values.
-- No admin account is seeded: create admins with a password hash from the
-- application (for example, Werkzeug's generate_password_hash), never a
-- plain-text password in this SQL file.

BEGIN;

INSERT INTO members
    (member_id, first_name, last_name, email, phone, date_of_birth, gender,
     address, emergency_contact, joining_date, status)
VALUES
    (1, 'Aarav', 'Sharma', 'aarav.sharma@example.com', '+91-9876501001', DATE '1995-03-14', 'male', '12 Lake View Road, Pune', 'Meera Sharma +91-9876502001', CURRENT_DATE - 180, 'active'),
    (2, 'Ananya', 'Patel', 'ananya.patel@example.com', '+91-9876501002', DATE '1998-07-22', 'female', '44 Green Park, Pune', 'Rohan Patel +91-9876502002', CURRENT_DATE - 160, 'active'),
    (3, 'Ishaan', 'Verma', 'ishaan.verma@example.com', '+91-9876501003', DATE '1992-11-09', 'male', '8 Hill Street, Pune', 'Kavita Verma +91-9876502003', CURRENT_DATE - 150, 'active'),
    (4, 'Diya', 'Nair', 'diya.nair@example.com', '+91-9876501004', DATE '2000-01-18', 'female', '21 Central Avenue, Pune', 'Arjun Nair +91-9876502004', CURRENT_DATE - 140, 'active'),
    (5, 'Kabir', 'Mehta', 'kabir.mehta@example.com', '+91-9876501005', DATE '1990-05-30', 'male', '17 Market Road, Pune', 'Nisha Mehta +91-9876502005', CURRENT_DATE - 130, 'active'),
    (6, 'Sara', 'Khan', 'sara.khan@example.com', '+91-9876501006', DATE '1997-09-11', 'female', '6 Riverside Lane, Pune', 'Amina Khan +91-9876502006', CURRENT_DATE - 120, 'active'),
    (7, 'Vivaan', 'Iyer', 'vivaan.iyer@example.com', '+91-9876501007', DATE '1994-02-26', 'male', '32 Sunrise Colony, Pune', 'Leela Iyer +91-9876502007', CURRENT_DATE - 110, 'active'),
    (8, 'Mira', 'Desai', 'mira.desai@example.com', '+91-9876501008', DATE '2001-06-05', 'female', '15 Garden Estate, Pune', 'Kunal Desai +91-9876502008', CURRENT_DATE - 100, 'active'),
    (9, 'Reyansh', 'Rao', 'reyansh.rao@example.com', '+91-9876501009', DATE '1989-12-17', 'male', '9 Station Road, Pune', 'Anita Rao +91-9876502009', CURRENT_DATE - 90, 'active'),
    (10, 'Aditi', 'Joshi', 'aditi.joshi@example.com', '+91-9876501010', DATE '1996-04-03', 'female', '27 Oak Street, Pune', 'Sameer Joshi +91-9876502010', CURRENT_DATE - 80, 'active'),
    (11, 'Arjun', 'Kapoor', 'arjun.kapoor@example.com', '+91-9876501011', DATE '1993-08-19', 'male', '53 West End, Pune', 'Riya Kapoor +91-9876502011', CURRENT_DATE - 70, 'active'),
    (12, 'Zoya', 'Fernandes', 'zoya.fernandes@example.com', '+91-9876501012', DATE '1999-10-28', 'prefer_not_to_say', '11 Palm Grove, Pune', 'Joel Fernandes +91-9876502012', CURRENT_DATE - 60, 'active'),
    (13, 'Neel', 'Kulkarni', 'neel.kulkarni@example.com', '+91-9876501013', DATE '1991-01-12', 'male', '4 College Road, Pune', 'Maya Kulkarni +91-9876502013', CURRENT_DATE - 50, 'inactive'),
    (14, 'Tara', 'Singh', 'tara.singh@example.com', '+91-9876501014', DATE '2002-03-07', 'female', '38 Rose Lane, Pune', 'Dev Singh +91-9876502014', CURRENT_DATE - 40, 'active'),
    (15, 'Rohan', 'Das', 'rohan.das@example.com', '+91-9876501015', DATE '1988-07-01', 'male', '20 Forest Avenue, Pune', 'Mita Das +91-9876502015', CURRENT_DATE - 30, 'suspended');

INSERT INTO trainers
    (trainer_id, first_name, last_name, email, phone, specialization, salary, joining_date, status)
VALUES
    (1, 'Karan', 'Malhotra', 'karan.malhotra@example.com', '+91-9876511001', 'Strength training', 42000.00, CURRENT_DATE - 900, 'active'),
    (2, 'Priya', 'Menon', 'priya.menon@example.com', '+91-9876511002', 'Yoga and mobility', 39000.00, CURRENT_DATE - 730, 'active'),
    (3, 'Dev', 'Chauhan', 'dev.chauhan@example.com', '+91-9876511003', 'Functional fitness', 41000.00, CURRENT_DATE - 600, 'active'),
    (4, 'Nisha', 'Bose', 'nisha.bose@example.com', '+91-9876511004', 'Nutrition and conditioning', 40000.00, CURRENT_DATE - 480, 'active'),
    (5, 'Omar', 'Qureshi', 'omar.qureshi@example.com', '+91-9876511005', 'Cardio and endurance', 38000.00, CURRENT_DATE - 360, 'on_leave');

INSERT INTO membership_plans (plan_id, plan_name, duration_months, price, description)
VALUES
    (1, 'Monthly', 1, 1800.00, 'Month-to-month gym access.'),
    (2, 'Quarterly', 3, 4800.00, 'Three-month gym access with a discounted rate.'),
    (3, 'Half-Yearly', 6, 9000.00, 'Six-month gym access with fitness-floor access.'),
    (4, 'Annual', 12, 16800.00, 'Twelve-month gym access with preferred pricing.');

INSERT INTO memberships
    (membership_id, member_id, plan_id, start_date, end_date, status)
VALUES
    (1, 1, 4, CURRENT_DATE - 20, CURRENT_DATE + 344, 'active'),
    (2, 2, 3, CURRENT_DATE - 45, CURRENT_DATE + 135, 'active'),
    (3, 3, 2, CURRENT_DATE - 30, CURRENT_DATE + 60, 'active'),
    (4, 4, 1, CURRENT_DATE - 5, CURRENT_DATE + 25, 'active'),
    (5, 5, 4, CURRENT_DATE - 100, CURRENT_DATE + 264, 'active'),
    (6, 6, 3, CURRENT_DATE - 60, CURRENT_DATE + 120, 'active'),
    (7, 7, 2, CURRENT_DATE - 15, CURRENT_DATE + 75, 'active'),
    (8, 8, 1, CURRENT_DATE - 12, CURRENT_DATE + 18, 'active'),
    (9, 9, 4, CURRENT_DATE - 200, CURRENT_DATE + 164, 'active'),
    (10, 10, 3, CURRENT_DATE - 20, CURRENT_DATE + 160, 'active'),
    (11, 11, 2, CURRENT_DATE - 120, CURRENT_DATE - 30, 'expired'),
    (12, 12, 1, CURRENT_DATE - 75, CURRENT_DATE - 45, 'expired'),
    (13, 13, 4, CURRENT_DATE - 500, CURRENT_DATE - 135, 'expired'),
    (14, 14, 3, CURRENT_DATE - 300, CURRENT_DATE - 120, 'expired'),
    (15, 15, 2, CURRENT_DATE - 150, CURRENT_DATE - 60, 'cancelled');

INSERT INTO payments
    (payment_id, member_id, membership_id, amount, payment_method, payment_date,
     payment_status, transaction_reference)
VALUES
    (1, 1, 1, 16800.00, 'upi', CURRENT_TIMESTAMP - INTERVAL '20 days', 'paid', 'DEMO-PAY-0001'),
    (2, 2, 2, 9000.00, 'card', CURRENT_TIMESTAMP - INTERVAL '45 days', 'paid', 'DEMO-PAY-0002'),
    (3, 3, 3, 4800.00, 'cash', CURRENT_TIMESTAMP - INTERVAL '30 days', 'paid', 'DEMO-PAY-0003'),
    (4, 4, 4, 1800.00, 'upi', CURRENT_TIMESTAMP - INTERVAL '5 days', 'paid', 'DEMO-PAY-0004'),
    (5, 5, 5, 16800.00, 'bank_transfer', CURRENT_TIMESTAMP - INTERVAL '100 days', 'paid', 'DEMO-PAY-0005'),
    (6, 6, 6, 9000.00, 'card', CURRENT_TIMESTAMP - INTERVAL '60 days', 'paid', 'DEMO-PAY-0006'),
    (7, 7, 7, 4800.00, 'cash', CURRENT_TIMESTAMP - INTERVAL '15 days', 'paid', 'DEMO-PAY-0007'),
    (8, 8, 8, 1800.00, 'upi', CURRENT_TIMESTAMP - INTERVAL '12 days', 'paid', 'DEMO-PAY-0008'),
    (9, 9, 9, 16800.00, 'card', CURRENT_TIMESTAMP - INTERVAL '200 days', 'paid', 'DEMO-PAY-0009'),
    (10, 10, 10, 9000.00, 'bank_transfer', CURRENT_TIMESTAMP - INTERVAL '20 days', 'paid', 'DEMO-PAY-0010'),
    (11, 11, 11, 4800.00, 'upi', CURRENT_TIMESTAMP - INTERVAL '120 days', 'paid', 'DEMO-PAY-0011'),
    (12, 12, 12, 1800.00, 'cash', CURRENT_TIMESTAMP - INTERVAL '75 days', 'paid', 'DEMO-PAY-0012'),
    (13, 13, 13, 16800.00, 'card', CURRENT_TIMESTAMP - INTERVAL '10 days', 'pending', 'DEMO-PAY-0013'),
    (14, 14, 14, 9000.00, 'card', CURRENT_TIMESTAMP - INTERVAL '8 days', 'failed', 'DEMO-PAY-0014'),
    (15, 15, 15, 4800.00, 'upi', CURRENT_TIMESTAMP - INTERVAL '150 days', 'paid', 'DEMO-PAY-0015');

INSERT INTO attendance (attendance_id, member_id, check_in, check_out)
VALUES
    (1, 1, CURRENT_TIMESTAMP - INTERVAL '1 day 2 hours', CURRENT_TIMESTAMP - INTERVAL '1 day 1 hour'),
    (2, 2, CURRENT_TIMESTAMP - INTERVAL '1 day 3 hours', CURRENT_TIMESTAMP - INTERVAL '1 day 2 hours'),
    (3, 3, CURRENT_TIMESTAMP - INTERVAL '2 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '2 days 1 hour'),
    (4, 4, CURRENT_TIMESTAMP - INTERVAL '2 days 4 hours', CURRENT_TIMESTAMP - INTERVAL '2 days 3 hours'),
    (5, 5, CURRENT_TIMESTAMP - INTERVAL '3 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '3 days 1 hour'),
    (6, 6, CURRENT_TIMESTAMP - INTERVAL '3 days 5 hours', CURRENT_TIMESTAMP - INTERVAL '3 days 4 hours'),
    (7, 7, CURRENT_TIMESTAMP - INTERVAL '4 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '4 days 1 hour'),
    (8, 8, CURRENT_TIMESTAMP - INTERVAL '4 days 3 hours', CURRENT_TIMESTAMP - INTERVAL '4 days 2 hours'),
    (9, 9, CURRENT_TIMESTAMP - INTERVAL '5 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '5 days 1 hour'),
    (10, 10, CURRENT_TIMESTAMP - INTERVAL '5 days 4 hours', CURRENT_TIMESTAMP - INTERVAL '5 days 3 hours'),
    (11, 11, CURRENT_TIMESTAMP - INTERVAL '6 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '6 days 1 hour'),
    (12, 12, CURRENT_TIMESTAMP - INTERVAL '6 days 3 hours', CURRENT_TIMESTAMP - INTERVAL '6 days 2 hours'),
    (13, 1, CURRENT_TIMESTAMP - INTERVAL '7 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '7 days 1 hour'),
    (14, 2, CURRENT_TIMESTAMP - INTERVAL '7 days 4 hours', CURRENT_TIMESTAMP - INTERVAL '7 days 3 hours'),
    (15, 3, CURRENT_TIMESTAMP - INTERVAL '8 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '8 days 1 hour'),
    (16, 4, CURRENT_TIMESTAMP - INTERVAL '8 days 3 hours', CURRENT_TIMESTAMP - INTERVAL '8 days 2 hours'),
    (17, 5, CURRENT_TIMESTAMP - INTERVAL '9 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '9 days 1 hour'),
    (18, 6, CURRENT_TIMESTAMP - INTERVAL '9 days 4 hours', CURRENT_TIMESTAMP - INTERVAL '9 days 3 hours'),
    (19, 7, CURRENT_TIMESTAMP - INTERVAL '10 days 2 hours', CURRENT_TIMESTAMP - INTERVAL '10 days 1 hour'),
    (20, 8, CURRENT_TIMESTAMP - INTERVAL '10 days 3 hours', CURRENT_TIMESTAMP - INTERVAL '10 days 2 hours');

INSERT INTO workout_plans
    (workout_id, member_id, trainer_id, title, description, created_at)
VALUES
    (1, 1, 1, 'Strength Foundation', 'Progressive compound lifts and basic movement practice.', CURRENT_TIMESTAMP - INTERVAL '30 days'),
    (2, 2, 2, 'Mobility and Balance', 'Mobility sequence with balance and controlled breathing.', CURRENT_TIMESTAMP - INTERVAL '24 days'),
    (3, 3, 3, 'Full-Body Conditioning', 'Moderate-intensity functional circuit for general conditioning.', CURRENT_TIMESTAMP - INTERVAL '18 days'),
    (4, 4, 4, 'Core and Conditioning', 'Core stability combined with low-impact conditioning.', CURRENT_TIMESTAMP - INTERVAL '12 days'),
    (5, 5, 5, 'Endurance Builder', 'Steady-state cardio and foundational strength work.', CURRENT_TIMESTAMP - INTERVAL '6 days');

INSERT INTO workout_exercises
    (exercise_id, workout_id, exercise_name, sets, repetitions, duration_minutes, notes)
VALUES
    (1, 1, 'Goblet squat', 3, 10, NULL, 'Use a comfortable range of motion.'),
    (2, 1, 'Dumbbell bench press', 3, 10, NULL, 'Keep wrists stacked over elbows.'),
    (3, 1, 'Stationary bike', NULL, NULL, 12, 'Easy warm-up pace.'),
    (4, 2, 'Cat-cow stretch', 2, 10, NULL, 'Move slowly with the breath.'),
    (5, 2, 'Warrior II hold', 2, NULL, 1, 'One-minute hold per side.'),
    (6, 2, 'Glute bridge', 3, 12, NULL, 'Pause briefly at the top.'),
    (7, 3, 'Bodyweight squat', 3, 12, NULL, 'Maintain a steady tempo.'),
    (8, 3, 'Incline push-up', 3, 10, NULL, 'Choose a height that allows good form.'),
    (9, 3, 'Rowing machine', NULL, NULL, 10, 'Comfortable conversational pace.'),
    (10, 4, 'Dead bug', 3, 10, NULL, 'Ten repetitions per side.'),
    (11, 4, 'Bird dog', 3, 8, NULL, 'Eight repetitions per side.'),
    (12, 4, 'Elliptical trainer', NULL, NULL, 15, 'Low-impact steady effort.'),
    (13, 5, 'Treadmill walk', NULL, NULL, 20, 'Keep the effort sustainable.'),
    (14, 5, 'Seated cable row', 3, 12, NULL, 'Avoid shrugging the shoulders.'),
    (15, 5, 'Step-up', 3, 10, NULL, 'Ten repetitions per side.');

-- Keep identity sequences ahead of the explicit demonstration IDs.
SELECT setval(pg_get_serial_sequence('members', 'member_id'), (SELECT MAX(member_id) FROM members));
SELECT setval(pg_get_serial_sequence('trainers', 'trainer_id'), (SELECT MAX(trainer_id) FROM trainers));
SELECT setval(pg_get_serial_sequence('membership_plans', 'plan_id'), (SELECT MAX(plan_id) FROM membership_plans));
SELECT setval(pg_get_serial_sequence('memberships', 'membership_id'), (SELECT MAX(membership_id) FROM memberships));
SELECT setval(pg_get_serial_sequence('payments', 'payment_id'), (SELECT MAX(payment_id) FROM payments));
SELECT setval(pg_get_serial_sequence('attendance', 'attendance_id'), (SELECT MAX(attendance_id) FROM attendance));
SELECT setval(pg_get_serial_sequence('workout_plans', 'workout_id'), (SELECT MAX(workout_id) FROM workout_plans));
SELECT setval(pg_get_serial_sequence('workout_exercises', 'exercise_id'), (SELECT MAX(exercise_id) FROM workout_exercises));

COMMIT;
