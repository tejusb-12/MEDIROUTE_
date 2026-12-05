USE `mediroute_db`;

INSERT INTO `warehouse_config` (
  `warehouse_id`, `name`, `address`, `city`, `latitude`, `longitude`,
  `working_hour_start`, `working_hour_end`, `is_active`
) VALUES (
  'WH-HUB-01',
  'Hubballi Central Warehouse',
  'APMC Commercial Yard, Amargol, Hubballi, Karnataka 580025',
  'Hubballi',
  15.3920000,
  75.0980000,
  '09:00:00',
  '18:00:00',
  TRUE
) ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `address` = VALUES(`address`),
  `latitude` = VALUES(`latitude`),
  `longitude` = VALUES(`longitude`),
  `working_hour_start` = VALUES(`working_hour_start`),
  `working_hour_end` = VALUES(`working_hour_end`);

-- Demo login password for all accounts: MediRoute2026!
INSERT INTO `users` (
  `user_id`, `name`, `email`, `password_hash`, `role`, `account_status`
) VALUES
  ('USR-MGR-01', 'Logistics Director', 'manager@mediroute.io', '$pbkdf2-sha256$29000$N2U2MGNhOTY$e7cf500858fb3b1908efea2965768e82ef6b26ec1966ec4811ecbc40364d96a7', 'MANAGER', 'ACTIVE'),
  ('USR-DRV-01', 'Rajesh Kumar', 'rajesh@mediroute.io', '$pbkdf2-sha256$29000$N2U2MGNhOTY$e7cf500858fb3b1908efea2965768e82ef6b26ec1966ec4811ecbc40364d96a7', 'DRIVER', 'ACTIVE'),
  ('USR-DRV-02', 'Anand Patil', 'anand@mediroute.io', '$pbkdf2-sha256$29000$N2U2MGNhOTY$e7cf500858fb3b1908efea2965768e82ef6b26ec1966ec4811ecbc40364d96a7', 'DRIVER', 'ACTIVE'),
  ('USR-DRV-03', 'Suresh Shettar', 'suresh@mediroute.io', '$pbkdf2-sha256$29000$N2U2MGNhOTY$e7cf500858fb3b1908efea2965768e82ef6b26ec1966ec4811ecbc40364d96a7', 'DRIVER', 'ACTIVE')
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `password_hash` = VALUES(`password_hash`),
  `role` = VALUES(`role`),
  `account_status` = VALUES(`account_status`);

INSERT INTO `pharmacies` (
  `pharmacy_id`, `name`, `contact_phone`, `contact_email`, `address`, `area`, `city`,
  `latitude`, `longitude`, `delivery_window_start`, `delivery_window_end`,
  `service_time_mins`, `is_active`, `geocoding_verified`
) VALUES
  ('PHARM-01', 'KIMS LifeCare Pharmacy', '+91 836 222 5555', 'lifecare@kims-hubballi.org', 'KIMS Hospital Campus, Vidyanagar, Hubballi', 'Vidyanagar', 'Hubballi', 15.3534000, 75.1328000, '09:00:00', '12:30:00', 25, TRUE, TRUE),
  ('PHARM-02', 'Lifeline Medicos', '+91 836 237 1200', 'dispensary@lifelinemedicos.in', 'Court Circle, Lamington Road, Hubballi', 'Court Circle', 'Hubballi', 15.3647000, 75.1240000, '10:00:00', '13:30:00', 20, TRUE, TRUE),
  ('PHARM-03', 'City Health Pharma', '+91 836 244 8899', 'orders@cityhealthpharma.com', 'CBT Bus Terminal Road, Durgad Bail, Hubballi', 'CBT Road', 'Hubballi', 15.3480000, 75.1415000, '10:30:00', '14:30:00', 20, TRUE, TRUE),
  ('PHARM-04', 'Dharwad Central MedStore', '+91 836 244 1122', 'supply@dharwadmedstore.co.in', 'Subhas Road, Near CBT, Dharwad', 'Subhas Road', 'Dharwad', 15.4589000, 75.0078000, '11:30:00', '16:00:00', 35, TRUE, TRUE),
  ('PHARM-05', 'Jubilee Circle Pharma', '+91 836 244 3344', 'contact@jubileepharma.in', 'Jubilee Circle, Station Road, Dharwad', 'Jubilee Circle', 'Dharwad', 15.4542000, 75.0125000, '12:00:00', '17:00:00', 30, TRUE, TRUE)
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `contact_phone` = VALUES(`contact_phone`),
  `latitude` = VALUES(`latitude`),
  `longitude` = VALUES(`longitude`),
  `delivery_window_start` = VALUES(`delivery_window_start`),
  `delivery_window_end` = VALUES(`delivery_window_end`);

INSERT INTO `vehicles` (
  `vehicle_id`, `name`, `vehicle_type`, `registration_number`, `capacity_kg`,
  `is_available`, `current_status`, `maintenance_notes`
) VALUES
  ('VEH-01', 'Cargo Auto', 'CARGO_AUTO', 'KA-25-EA-1001', 400.00, TRUE, 'OPERATIONAL', 'Pre-trip tire pressure & battery checked'),
  ('VEH-02', 'Mini Tempo', 'MINI_TEMPO', 'KA-25-TB-2002', 1000.00, TRUE, 'OPERATIONAL', 'Insulated refrigerated container certified at 4°C'),
  ('VEH-03', 'Delivery Truck', 'DELIVERY_TRUCK', 'KA-25-TC-3003', 2500.00, TRUE, 'OPERATIONAL', 'Highway fitness & FASTag verified active')
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `vehicle_type` = VALUES(`vehicle_type`),
  `capacity_kg` = VALUES(`capacity_kg`),
  `is_available` = VALUES(`is_available`),
  `current_status` = VALUES(`current_status`);

INSERT INTO `drivers` (
  `driver_id`, `user_id`, `name`, `contact_phone`, `license_number`,
  `is_available`, `shift_start`, `shift_end`, `max_daily_hours`, `account_status`
) VALUES
  ('DRV-01', 'USR-DRV-01', 'Rajesh Kumar', '+91 94481 12345', 'KA-25-2018-00452', TRUE, '09:00:00', '17:00:00', 8.00, 'ACTIVE'),
  ('DRV-02', 'USR-DRV-02', 'Anand Patil', '+91 94482 23456', 'KA-25-2016-00912', TRUE, '09:00:00', '17:00:00', 8.00, 'ACTIVE'),
  ('DRV-03', 'USR-DRV-03', 'Suresh Shettar', '+91 94483 34567', 'KA-25-2012-00188', TRUE, '09:00:00', '17:00:00', 8.00, 'ACTIVE')
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `contact_phone` = VALUES(`contact_phone`),
  `license_number` = VALUES(`license_number`),
  `is_available` = VALUES(`is_available`),
  `max_daily_hours` = VALUES(`max_daily_hours`);

INSERT INTO `orders` (
  `order_id`, `pharmacy_id`, `order_date`, `priority`, `status`,
  `delivery_window_start`, `delivery_window_end`, `total_weight_kg`, `notes`
) VALUES
  ('ORD-001', 'PHARM-01', CURDATE(), 'CRITICAL', 'PENDING', '09:00:00', '11:30:00', 35.00, 'Cold-chain insulated insulin consignment'),
  ('ORD-002', 'PHARM-01', CURDATE(), 'HIGH', 'PENDING', '09:30:00', '12:00:00', 18.00, 'ICU antibiotics supply'),
  ('ORD-003', 'PHARM-01', CURDATE(), 'STANDARD', 'PENDING', '10:00:00', '12:30:00', 48.00, 'Emergency IV fluids batch 1'),
  ('ORD-004', 'PHARM-01', CURDATE(), 'STANDARD', 'PENDING', '09:30:00', '12:30:00', 10.00, 'Cardiology oral medications'),
  ('ORD-005', 'PHARM-02', CURDATE(), 'CRITICAL', 'PENDING', '10:00:00', '13:00:00', 60.00, 'Rotavirus & MMR vaccines in ice box'),
  ('ORD-006', 'PHARM-02', CURDATE(), 'HIGH', 'PENDING', '10:30:00', '13:30:00', 20.00, 'Analgesics bulk pack'),
  ('ORD-007', 'PHARM-02', CURDATE(), 'STANDARD', 'PENDING', '11:00:00', '13:30:00', 20.00, 'Pediatric syrups batch'),
  ('ORD-008', 'PHARM-03', CURDATE(), 'HIGH', 'PENDING', '10:30:00', '14:00:00', 15.00, 'Hydration salts carton'),
  ('ORD-009', 'PHARM-03', CURDATE(), 'STANDARD', 'PENDING', '11:00:00', '14:30:00', 6.00, 'Antihistamine tablets'),
  ('ORD-010', 'PHARM-03', CURDATE(), 'STANDARD', 'PENDING', '11:00:00', '14:30:00', 14.00, 'Gastroenterology strips'),
  ('ORD-011', 'PHARM-04', CURDATE(), 'CRITICAL', 'PENDING', '12:00:00', '15:30:00', 220.00, 'Bulk cephalosporin injections for Dharwad civil hospital'),
  ('ORD-012', 'PHARM-04', CURDATE(), 'HIGH', 'PENDING', '12:00:00', '16:00:00', 80.00, 'Endocrine maintenance drugs'),
  ('ORD-013', 'PHARM-04', CURDATE(), 'STANDARD', 'PENDING', '12:30:00', '16:00:00', 30.00, 'Lipid regulator tablets'),
  ('ORD-014', 'PHARM-04', CURDATE(), 'HIGH', 'PENDING', '12:30:00', '16:00:00', 30.00, 'Surgical suturing kits'),
  ('ORD-015', 'PHARM-05', CURDATE(), 'HIGH', 'PENDING', '12:30:00', '16:30:00', 100.00, 'Sterile surgical gloves cases'),
  ('ORD-016', 'PHARM-05', CURDATE(), 'HIGH', 'PENDING', '13:00:00', '17:00:00', 60.00, 'Surface disinfectant canisters'),
  ('ORD-017', 'PHARM-05', CURDATE(), 'STANDARD', 'PENDING', '13:00:00', '17:00:00', 30.00, 'Wound care dressings'),
  ('ORD-018', 'PHARM-05', CURDATE(), 'STANDARD', 'PENDING', '13:30:00', '17:00:00', 10.00, 'Ophthalmic drops & ointments')
ON DUPLICATE KEY UPDATE
  `priority` = VALUES(`priority`),
  `status` = VALUES(`status`),
  `total_weight_kg` = VALUES(`total_weight_kg`),
  `notes` = VALUES(`notes`);

INSERT INTO `order_items` (
  `item_id`, `order_id`, `medicine_name`, `quantity`, `unit_weight_kg`, `total_item_weight_kg`
) VALUES
  ('ITM-001-A', 'ORD-001', 'Insulin Glargine 100IU/ml Cartridges', 50, 0.700, 35.00),
  ('ITM-002-A', 'ORD-002', 'Amoxicillin 500mg Capsules (Box of 100)', 60, 0.300, 18.00),
  ('ITM-003-A', 'ORD-003', 'IV Normal Saline 500ml Bottles', 80, 0.600, 48.00),
  ('ITM-004-A', 'ORD-004', 'Metoprolol Succinate 50mg Tablets', 40, 0.250, 10.00),
  ('ITM-005-A', 'ORD-005', 'Rotavirus & MMR Vaccine Vials', 30, 2.000, 60.00),
  ('ITM-006-A', 'ORD-006', 'Paracetamol 650mg Blister Strips', 100, 0.200, 20.00),
  ('ITM-007-A', 'ORD-007', 'Pediatric Cough Syrups 100ml', 50, 0.400, 20.00),
  ('ITM-008-A', 'ORD-008', 'ORS Sachet Packs (Carton of 500)', 5, 3.000, 15.00),
  ('ITM-009-A', 'ORD-009', 'Cetirizine 10mg Tablets (Box of 100)', 30, 0.200, 6.00),
  ('ITM-010-A', 'ORD-010', 'Pantoprazole 40mg Tablets', 40, 0.350, 14.00),
  ('ITM-011-A', 'ORD-011', 'Ceftriaxone 1g Injections (Crate)', 200, 1.100, 220.00),
  ('ITM-012-A', 'ORD-012', 'Metformin 500mg (Bulk Dispensary Box)', 80, 1.000, 80.00),
  ('ITM-013-A', 'ORD-013', 'Atorvastatin 20mg Tablets', 50, 0.600, 30.00),
  ('ITM-014-A', 'ORD-014', 'Surgical Sutures & Scalpels Pack', 40, 0.750, 30.00),
  ('ITM-015-A', 'ORD-015', 'Sterile Surgical Gloves (Cases)', 50, 2.000, 100.00),
  ('ITM-016-A', 'ORD-016', 'Hospital Disinfectant 5L Cans', 10, 6.000, 60.00),
  ('ITM-017-A', 'ORD-017', 'Absorbent Cotton & Bandages Box', 30, 1.000, 30.00),
  ('ITM-018-A', 'ORD-018', 'Ciprofloxacin Eye Drops 5ml', 20, 0.500, 10.00)
ON DUPLICATE KEY UPDATE
  `quantity` = VALUES(`quantity`),
  `unit_weight_kg` = VALUES(`unit_weight_kg`),
  `total_item_weight_kg` = VALUES(`total_item_weight_kg`);

INSERT INTO `notifications` (
  `notification_id`, `recipient_user_id`, `notification_type`, `title`, `message`, `is_read`
) VALUES
  ('NOTIF-001', 'USR-MGR-01', 'INFO', 'Warehouse Ready', 'Hubballi Central Warehouse (APMC Amargol) initialized with 18 pending orders.', FALSE),
  ('NOTIF-002', 'USR-MGR-01', 'SUCCESS', 'Fleet Certified', '3 delivery vehicles (Auto, Tempo, Truck) operational and inspected.', FALSE),
  ('NOTIF-003', 'USR-DRV-01', 'INFO', 'Roster Assigned', 'Welcome Rajesh Kumar. Assigned vehicle: Cargo Auto (KA-25-EA-1001).', FALSE)
ON DUPLICATE KEY UPDATE
  `title` = VALUES(`title`),
  `message` = VALUES(`message`);
