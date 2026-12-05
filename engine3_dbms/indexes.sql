USE `mediroute_db`;

CREATE INDEX `idx_orders_pharmacy_status` ON `orders` (`pharmacy_id`, `status`);
CREATE INDEX `idx_orders_priority_status` ON `orders` (`priority`, `status`);
CREATE INDEX `idx_orders_date_status` ON `orders` (`order_date`, `status`);

CREATE INDEX `idx_vehicles_type_avail` ON `vehicles` (`vehicle_type`, `is_available`);
CREATE INDEX `idx_drivers_avail_hours` ON `drivers` (`is_available`, `max_daily_hours`);

CREATE INDEX `idx_route_stops_pharmacy_status` ON `route_stops` (`pharmacy_id`, `delivery_status`);
CREATE INDEX `idx_route_stops_order_id` ON `route_stops` (`order_id`);
CREATE INDEX `idx_routes_driver_date` ON `routes` (`driver_id`, `schedule_date`);
CREATE INDEX `idx_routes_vehicle_date` ON `routes` (`vehicle_id`, `schedule_date`);

CREATE INDEX `idx_delivery_history_driver_date` ON `delivery_history` (`driver_id`, `delivered_at`);
CREATE INDEX `idx_delivery_history_pharmacy_date` ON `delivery_history` (`pharmacy_id`, `delivered_at`);

CREATE INDEX `idx_notifications_unread_created` ON `notifications` (`recipient_user_id`, `is_read`, `created_at` DESC);
