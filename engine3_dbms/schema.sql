DROP TABLE IF EXISTS `active_order_assignments`;
CREATE TABLE `active_order_assignments` (
  `order_id` varchar(32) NOT NULL,
  `route_id` varchar(32) NOT NULL,
  `assigned_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`order_id`),
  KEY `fk_active_assign_route` (`route_id`),
  CONSTRAINT `fk_active_assign_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`order_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_active_assign_route` FOREIGN KEY (`route_id`) REFERENCES `routes` (`route_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `delivery_history`;
CREATE TABLE `delivery_history` (
  `history_id` varchar(32) NOT NULL,
  `order_id` varchar(32) NOT NULL,
  `route_id` varchar(32) NOT NULL,
  `driver_id` varchar(32) NOT NULL,
  `vehicle_id` varchar(32) NOT NULL,
  `pharmacy_id` varchar(32) NOT NULL,
  `delivered_at` datetime NOT NULL DEFAULT current_timestamp(),
  `recipient_name` varchar(128) NOT NULL,
  `delivery_notes` text DEFAULT NULL,
  `consignment_weight_kg` decimal(8,2) NOT NULL,
  PRIMARY KEY (`history_id`),
  KEY `fk_history_order` (`order_id`),
  KEY `fk_history_route` (`route_id`),
  KEY `fk_history_vehicle` (`vehicle_id`),
  KEY `idx_history_delivered_at` (`delivered_at`),
  KEY `idx_delivery_history_driver_date` (`driver_id`,`delivered_at`),
  KEY `idx_delivery_history_pharmacy_date` (`pharmacy_id`,`delivered_at`),
  CONSTRAINT `fk_history_driver` FOREIGN KEY (`driver_id`) REFERENCES `drivers` (`driver_id`),
  CONSTRAINT `fk_history_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`order_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_history_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`pharmacy_id`),
  CONSTRAINT `fk_history_route` FOREIGN KEY (`route_id`) REFERENCES `routes` (`route_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_history_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`vehicle_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `drivers`;
CREATE TABLE `drivers` (
  `driver_id` varchar(32) NOT NULL,
  `user_id` varchar(32) NOT NULL,
  `name` varchar(128) NOT NULL,
  `contact_phone` varchar(32) NOT NULL,
  `license_number` varchar(64) NOT NULL,
  `is_available` tinyint(1) NOT NULL DEFAULT 1,
  `shift_start` time NOT NULL DEFAULT '09:00:00',
  `shift_end` time NOT NULL DEFAULT '17:00:00',
  `max_daily_hours` decimal(4,2) NOT NULL DEFAULT 8.00,
  `account_status` enum('ACTIVE','ON_LEAVE','SUSPENDED') NOT NULL DEFAULT 'ACTIVE',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`driver_id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `license_number` (`license_number`),
  KEY `idx_drivers_available` (`is_available`),
  KEY `idx_drivers_avail_hours` (`is_available`,`max_daily_hours`),
  CONSTRAINT `fk_drivers_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `notifications`;
CREATE TABLE `notifications` (
  `notification_id` varchar(32) NOT NULL,
  `recipient_user_id` varchar(32) NOT NULL,
  `notification_type` enum('INFO','SUCCESS','WARNING','ERROR') NOT NULL DEFAULT 'INFO',
  `title` varchar(128) NOT NULL,
  `message` text NOT NULL,
  `related_route_id` varchar(32) DEFAULT NULL,
  `related_order_id` varchar(32) DEFAULT NULL,
  `is_read` tinyint(1) NOT NULL DEFAULT 0,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`notification_id`),
  KEY `fk_notifications_route` (`related_route_id`),
  KEY `fk_notifications_order` (`related_order_id`),
  KEY `idx_notifications_user_unread` (`recipient_user_id`,`is_read`),
  KEY `idx_notifications_unread_created` (`recipient_user_id`,`is_read`,`created_at`),
  CONSTRAINT `fk_notifications_order` FOREIGN KEY (`related_order_id`) REFERENCES `orders` (`order_id`) ON DELETE SET NULL,
  CONSTRAINT `fk_notifications_route` FOREIGN KEY (`related_route_id`) REFERENCES `routes` (`route_id`) ON DELETE SET NULL,
  CONSTRAINT `fk_notifications_user` FOREIGN KEY (`recipient_user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `order_items`;
CREATE TABLE `order_items` (
  `item_id` varchar(32) NOT NULL,
  `order_id` varchar(32) NOT NULL,
  `medicine_name` varchar(128) NOT NULL,
  `quantity` int(11) NOT NULL,
  `unit_weight_kg` decimal(8,3) NOT NULL,
  `total_item_weight_kg` decimal(8,2) NOT NULL,
  PRIMARY KEY (`item_id`),
  KEY `idx_order_items_order_id` (`order_id`),
  CONSTRAINT `fk_order_items_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`order_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `orders`;
CREATE TABLE `orders` (
  `order_id` varchar(32) NOT NULL,
  `pharmacy_id` varchar(32) NOT NULL,
  `order_date` date NOT NULL,
  `priority` enum('CRITICAL','HIGH','STANDARD') NOT NULL DEFAULT 'STANDARD',
  `status` enum('PENDING','SCHEDULED','IN_TRANSIT','DELIVERED','CANCELLED') NOT NULL DEFAULT 'PENDING',
  `delivery_window_start` time NOT NULL DEFAULT '09:00:00',
  `delivery_window_end` time NOT NULL DEFAULT '17:00:00',
  `total_weight_kg` decimal(8,2) NOT NULL DEFAULT 0.00,
  `notes` text DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`order_id`),
  KEY `idx_orders_status` (`status`),
  KEY `idx_orders_priority` (`priority`),
  KEY `idx_orders_date` (`order_date`),
  KEY `idx_orders_pharmacy_status` (`pharmacy_id`,`status`),
  KEY `idx_orders_priority_status` (`priority`,`status`),
  KEY `idx_orders_date_status` (`order_date`,`status`),
  CONSTRAINT `fk_orders_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`pharmacy_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `pharmacies`;
CREATE TABLE `pharmacies` (
  `pharmacy_id` varchar(32) NOT NULL,
  `name` varchar(128) NOT NULL,
  `contact_phone` varchar(32) NOT NULL,
  `contact_email` varchar(128) DEFAULT NULL,
  `address` varchar(255) NOT NULL,
  `area` varchar(64) NOT NULL,
  `city` varchar(64) NOT NULL,
  `latitude` decimal(10,7) NOT NULL,
  `longitude` decimal(10,7) NOT NULL,
  `delivery_window_start` time NOT NULL DEFAULT '09:00:00',
  `delivery_window_end` time NOT NULL DEFAULT '17:00:00',
  `service_time_mins` int(11) NOT NULL DEFAULT 20,
  `is_active` tinyint(1) NOT NULL DEFAULT 1,
  `geocoding_verified` tinyint(1) NOT NULL DEFAULT 1,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`pharmacy_id`),
  KEY `idx_pharmacies_city` (`city`),
  KEY `idx_pharmacies_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `route_stops`;
CREATE TABLE `route_stops` (
  `stop_id` varchar(32) NOT NULL,
  `route_id` varchar(32) NOT NULL,
  `stop_sequence` int(11) NOT NULL,
  `pharmacy_id` varchar(32) NOT NULL,
  `order_id` varchar(32) DEFAULT NULL,
  `expected_arrival` time NOT NULL,
  `expected_departure` time NOT NULL,
  `actual_arrival` time DEFAULT NULL,
  `delivery_status` enum('SCHEDULED','IN_TRANSIT','DELIVERED','SKIPPED') NOT NULL DEFAULT 'SCHEDULED',
  `completion_timestamp` datetime DEFAULT NULL,
  `recipient_name` varchar(128) DEFAULT NULL,
  `delivery_notes` text DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`stop_id`),
  UNIQUE KEY `uk_route_stop_sequence` (`route_id`,`stop_sequence`),
  KEY `idx_route_stops_status` (`delivery_status`),
  KEY `idx_route_stops_pharmacy_status` (`pharmacy_id`,`delivery_status`),
  KEY `idx_route_stops_order_id` (`order_id`),
  CONSTRAINT `fk_route_stops_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`order_id`) ON DELETE SET NULL,
  CONSTRAINT `fk_route_stops_pharmacy` FOREIGN KEY (`pharmacy_id`) REFERENCES `pharmacies` (`pharmacy_id`),
  CONSTRAINT `fk_route_stops_route` FOREIGN KEY (`route_id`) REFERENCES `routes` (`route_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `routes`;
CREATE TABLE `routes` (
  `route_id` varchar(32) NOT NULL,
  `driver_id` varchar(32) NOT NULL,
  `vehicle_id` varchar(32) NOT NULL,
  `schedule_date` date NOT NULL,
  `route_status` enum('PLANNED','IN_TRANSIT','COMPLETED','CANCELLED') NOT NULL DEFAULT 'PLANNED',
  `total_distance_km` decimal(8,2) NOT NULL DEFAULT 0.00,
  `total_duration_mins` decimal(8,2) NOT NULL DEFAULT 0.00,
  `warehouse_departure` time NOT NULL DEFAULT '09:00:00',
  `expected_warehouse_return` time NOT NULL DEFAULT '17:00:00',
  `actual_warehouse_return` time DEFAULT NULL,
  `generation_timestamp` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`route_id`),
  KEY `idx_routes_status` (`route_status`),
  KEY `idx_routes_date` (`schedule_date`),
  KEY `idx_routes_driver_date` (`driver_id`,`schedule_date`),
  KEY `idx_routes_vehicle_date` (`vehicle_id`,`schedule_date`),
  CONSTRAINT `fk_routes_driver` FOREIGN KEY (`driver_id`) REFERENCES `drivers` (`driver_id`),
  CONSTRAINT `fk_routes_vehicle` FOREIGN KEY (`vehicle_id`) REFERENCES `vehicles` (`vehicle_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `schedule_history`;
CREATE TABLE `schedule_history` (
  `schedule_id` varchar(64) NOT NULL,
  `schedule_version` int(11) NOT NULL,
  `generation_time` datetime NOT NULL DEFAULT current_timestamp(),
  `schedule_date` date NOT NULL,
  `generation_status` enum('FEASIBLE','INFEASIBLE','FAILED','APPLIED') NOT NULL,
  `assigned_orders_count` int(11) NOT NULL DEFAULT 0,
  `routes_count` int(11) NOT NULL DEFAULT 0,
  `total_distance_km` decimal(8,2) NOT NULL DEFAULT 0.00,
  `total_duration_mins` decimal(8,2) NOT NULL DEFAULT 0.00,
  `replan_trigger` varchar(64) DEFAULT NULL,
  `replan_reason` text DEFAULT NULL,
  `previous_schedule_id` varchar(64) DEFAULT NULL,
  `solver_wall_time_ms` int(11) NOT NULL DEFAULT 0,
  `routes_snapshot` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`routes_snapshot`)),
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`schedule_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
  `user_id` varchar(32) NOT NULL,
  `name` varchar(128) NOT NULL,
  `email` varchar(128) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` enum('MANAGER','DRIVER') NOT NULL,
  `account_status` enum('ACTIVE','SUSPENDED','INACTIVE') NOT NULL DEFAULT 'ACTIVE',
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `email` (`email`),
  KEY `idx_users_role` (`role`),
  KEY `idx_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `vehicles`;
CREATE TABLE `vehicles` (
  `vehicle_id` varchar(32) NOT NULL,
  `name` varchar(64) NOT NULL,
  `vehicle_type` enum('CARGO_AUTO','MINI_TEMPO','DELIVERY_TRUCK') NOT NULL,
  `registration_number` varchar(32) NOT NULL,
  `capacity_kg` decimal(8,2) NOT NULL,
  `is_available` tinyint(1) NOT NULL DEFAULT 1,
  `current_status` enum('OPERATIONAL','IN_TRANSIT','MAINTENANCE','INSPECTION') NOT NULL DEFAULT 'OPERATIONAL',
  `maintenance_notes` text DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`vehicle_id`),
  UNIQUE KEY `registration_number` (`registration_number`),
  KEY `idx_vehicles_type` (`vehicle_type`),
  KEY `idx_vehicles_available` (`is_available`),
  KEY `idx_vehicles_type_avail` (`vehicle_type`,`is_available`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `warehouse_config`;
CREATE TABLE `warehouse_config` (
  `warehouse_id` varchar(32) NOT NULL,
  `name` varchar(128) NOT NULL,
  `address` varchar(255) NOT NULL,
  `city` varchar(64) NOT NULL DEFAULT 'Hubballi',
  `latitude` decimal(10,7) NOT NULL,
  `longitude` decimal(10,7) NOT NULL,
  `working_hour_start` time NOT NULL DEFAULT '09:00:00',
  `working_hour_end` time NOT NULL DEFAULT '18:00:00',
  `is_active` tinyint(1) NOT NULL DEFAULT 1,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`warehouse_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
