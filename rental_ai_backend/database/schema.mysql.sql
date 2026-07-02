CREATE DATABASE IF NOT EXISTS orange_rental
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE orange_rental;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS price_suggestion_factors;
DROP TABLE IF EXISTS price_suggestions;
DROP TABLE IF EXISTS ai_price_models;
DROP TABLE IF EXISTS ai_price_training_samples;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS invoice_items;
DROP TABLE IF EXISTS invoices;
DROP TABLE IF EXISTS contracts;
DROP TABLE IF EXISTS room_amenities;
DROP TABLE IF EXISTS amenities;
DROP TABLE IF EXISTS tenants;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS user_permissions;
DROP TABLE IF EXISTS role_permissions;
DROP TABLE IF EXISTS permissions;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS roles;
DROP TABLE IF EXISTS system_settings;

SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE roles (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code VARCHAR(50) NOT NULL,
  name VARCHAR(100) NOT NULL,
  description VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_roles_code (code),
  UNIQUE KEY uq_roles_name (name)
) ENGINE=InnoDB;

CREATE TABLE permissions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code VARCHAR(80) NOT NULL,
  name VARCHAR(150) NOT NULL,
  module_name VARCHAR(80) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_permissions_code (code),
  KEY idx_permissions_module (module_name)
) ENGINE=InnoDB;

CREATE TABLE role_permissions (
  role_id BIGINT UNSIGNED NOT NULL,
  permission_id BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (role_id, permission_id),
  CONSTRAINT fk_role_permissions_role
    FOREIGN KEY (role_id) REFERENCES roles(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_role_permissions_permission
    FOREIGN KEY (permission_id) REFERENCES permissions(id)
    ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE users (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_code VARCHAR(20) NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  citizen_id VARCHAR(20) NULL,
  phone VARCHAR(20) NULL,
  username VARCHAR(80) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role_id BIGINT UNSIGNED NOT NULL,
  permission_source ENUM('role', 'custom') NOT NULL DEFAULT 'role',
  status ENUM('active', 'locked') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_code (user_code),
  UNIQUE KEY uq_users_username (username),
  UNIQUE KEY uq_users_citizen_id (citizen_id),
  KEY idx_users_role (role_id),
  KEY idx_users_phone (phone),
  CONSTRAINT fk_users_role
    FOREIGN KEY (role_id) REFERENCES roles(id)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE user_permissions (
  user_id BIGINT UNSIGNED NOT NULL,
  permission_id BIGINT UNSIGNED NOT NULL,
  granted BOOLEAN NOT NULL DEFAULT TRUE,
  PRIMARY KEY (user_id, permission_id),
  CONSTRAINT fk_user_permissions_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_user_permissions_permission
    FOREIGN KEY (permission_id) REFERENCES permissions(id)
    ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE rooms (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  room_code VARCHAR(30) NOT NULL,
  area_m2 DECIMAL(8,2) NOT NULL,
  rent_price DECIMAL(12,2) NOT NULL DEFAULT 0,
  electric_price DECIMAL(12,2) NOT NULL DEFAULT 0,
  water_price DECIMAL(12,2) NOT NULL DEFAULT 0,
  contract_term_months TINYINT UNSIGNED NOT NULL DEFAULT 12,
  owner_user_id BIGINT UNSIGNED NULL,
  manager_user_id BIGINT UNSIGNED NULL,
  tenant_name VARCHAR(150) NULL,
  status ENUM('empty', 'occupied', 'maintenance') NOT NULL DEFAULT 'empty',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_rooms_code (room_code),
  KEY idx_rooms_status (status),
  KEY idx_rooms_owner (owner_user_id),
  KEY idx_rooms_manager (manager_user_id),
  CONSTRAINT fk_rooms_owner
    FOREIGN KEY (owner_user_id) REFERENCES users(id)
    ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT fk_rooms_manager
    FOREIGN KEY (manager_user_id) REFERENCES users(id)
    ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT chk_rooms_contract_term
    CHECK (contract_term_months BETWEEN 3 AND 12)
) ENGINE=InnoDB;

CREATE TABLE amenities (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  default_price DECIMAL(12,2) NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_amenities_name (name)
) ENGINE=InnoDB;

CREATE TABLE room_amenities (
  room_id BIGINT UNSIGNED NOT NULL,
  amenity_id BIGINT UNSIGNED NOT NULL,
  price DECIMAL(12,2) NOT NULL DEFAULT 0,
  PRIMARY KEY (room_id, amenity_id),
  CONSTRAINT fk_room_amenities_room
    FOREIGN KEY (room_id) REFERENCES rooms(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_room_amenities_amenity
    FOREIGN KEY (amenity_id) REFERENCES amenities(id)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE tenants (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  tenant_code VARCHAR(20) NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  citizen_id VARCHAR(20) NULL,
  phone VARCHAR(20) NULL,
  emergency_contact VARCHAR(150) NULL,
  current_room_id BIGINT UNSIGNED NULL,
  user_id BIGINT UNSIGNED NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_tenants_code (tenant_code),
  UNIQUE KEY uq_tenants_citizen_id (citizen_id),
  KEY idx_tenants_room (current_room_id),
  KEY idx_tenants_user (user_id),
  CONSTRAINT fk_tenants_room
    FOREIGN KEY (current_room_id) REFERENCES rooms(id)
    ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT fk_tenants_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE contracts (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  contract_code VARCHAR(30) NOT NULL,
  room_id BIGINT UNSIGNED NOT NULL,
  tenant_id BIGINT UNSIGNED NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  deposit_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  rent_price DECIMAL(12,2) NOT NULL DEFAULT 0,
  status ENUM('active', 'renewed', 'completed', 'cancelled') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_contracts_code (contract_code),
  KEY idx_contracts_room_status (room_id, status),
  KEY idx_contracts_tenant (tenant_id),
  CONSTRAINT fk_contracts_room
    FOREIGN KEY (room_id) REFERENCES rooms(id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_contracts_tenant
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_contract_dates
    CHECK (end_date > start_date)
) ENGINE=InnoDB;

CREATE TABLE invoices (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  invoice_code VARCHAR(30) NOT NULL,
  contract_id BIGINT UNSIGNED NOT NULL,
  room_id BIGINT UNSIGNED NOT NULL,
  tenant_id BIGINT UNSIGNED NOT NULL,
  billing_period CHAR(7) NOT NULL,
  rent_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  utility_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  total_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  status ENUM('pending', 'partial', 'paid', 'overdue', 'cancelled') NOT NULL DEFAULT 'pending',
  due_date DATE NULL,
  payment_date DATE NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_invoices_code (invoice_code),
  UNIQUE KEY uq_invoices_contract_period (contract_id, billing_period),
  KEY idx_invoices_room_period (room_id, billing_period),
  KEY idx_invoices_tenant (tenant_id),
  KEY idx_invoices_status (status),
  CONSTRAINT fk_invoices_contract
    FOREIGN KEY (contract_id) REFERENCES contracts(id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_invoices_room
    FOREIGN KEY (room_id) REFERENCES rooms(id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_invoices_tenant
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE invoice_items (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  invoice_id BIGINT UNSIGNED NOT NULL,
  item_name VARCHAR(120) NOT NULL,
  quantity DECIMAL(12,2) NOT NULL DEFAULT 1,
  unit_price DECIMAL(12,2) NOT NULL DEFAULT 0,
  amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_invoice_items_invoice (invoice_id),
  CONSTRAINT fk_invoice_items_invoice
    FOREIGN KEY (invoice_id) REFERENCES invoices(id)
    ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE payments (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  payment_code VARCHAR(30) NOT NULL,
  invoice_id BIGINT UNSIGNED NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  payment_date DATE NOT NULL,
  method ENUM('cash', 'bank_transfer', 'other') NOT NULL DEFAULT 'cash',
  note VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_payments_code (payment_code),
  KEY idx_payments_invoice (invoice_id),
  KEY idx_payments_date (payment_date),
  CONSTRAINT fk_payments_invoice
    FOREIGN KEY (invoice_id) REFERENCES invoices(id)
    ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE price_suggestions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  suggestion_code VARCHAR(30) NOT NULL,
  room_id BIGINT UNSIGNED NULL,
  area_m2 DECIMAL(8,2) NOT NULL,
  floor_number TINYINT UNSIGNED NULL,
  max_occupants TINYINT UNSIGNED NOT NULL DEFAULT 1,
  furniture_level ENUM('basic', 'full', 'premium') NOT NULL DEFAULT 'basic',
  suggested_price DECIMAL(12,2) NOT NULL,
  low_price DECIMAL(12,2) NOT NULL,
  high_price DECIMAL(12,2) NOT NULL,
  confidence_percent TINYINT UNSIGNED NOT NULL DEFAULT 0,
  accepted_price DECIMAL(12,2) NULL,
  status ENUM('draft', 'accepted', 'adjusted', 'rejected') NOT NULL DEFAULT 'draft',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_price_suggestions_code (suggestion_code),
  KEY idx_price_suggestions_room (room_id),
  CONSTRAINT fk_price_suggestions_room
    FOREIGN KEY (room_id) REFERENCES rooms(id)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE price_suggestion_factors (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  suggestion_id BIGINT UNSIGNED NOT NULL,
  factor_name VARCHAR(120) NOT NULL,
  factor_value VARCHAR(50) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_price_factors_suggestion (suggestion_id),
  CONSTRAINT fk_price_factors_suggestion
    FOREIGN KEY (suggestion_id) REFERENCES price_suggestions(id)
    ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE ai_price_training_samples (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  sample_code VARCHAR(30) NOT NULL,
  area_m2 DECIMAL(8,2) NOT NULL,
  floor_number TINYINT UNSIGNED NOT NULL DEFAULT 1,
  max_occupants TINYINT UNSIGNED NOT NULL DEFAULT 1,
  market_area VARCHAR(40) NOT NULL DEFAULT 'hanoi_student',
  furniture_level ENUM('basic', 'full', 'premium') NOT NULL DEFAULT 'basic',
  has_air_conditioner BOOLEAN NOT NULL DEFAULT FALSE,
  has_balcony BOOLEAN NOT NULL DEFAULT FALSE,
  has_water_heater BOOLEAN NOT NULL DEFAULT FALSE,
  amenity_count TINYINT UNSIGNED NOT NULL DEFAULT 0,
  observed_price DECIMAL(12,2) NOT NULL,
  source VARCHAR(80) NOT NULL DEFAULT 'seed',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_ai_price_training_samples_code (sample_code),
  KEY idx_ai_price_training_samples_area (market_area),
  KEY idx_ai_price_training_samples_price (observed_price)
) ENGINE=InnoDB;

CREATE TABLE ai_price_models (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  model_code VARCHAR(30) NOT NULL,
  algorithm VARCHAR(80) NOT NULL,
  feature_names_json TEXT NOT NULL,
  weights_json TEXT NOT NULL,
  feature_means_json TEXT NOT NULL,
  feature_scales_json TEXT NOT NULL,
  training_rows INT UNSIGNED NOT NULL DEFAULT 0,
  mae DECIMAL(12,2) NOT NULL DEFAULT 0,
  rmse DECIMAL(12,2) NOT NULL DEFAULT 0,
  r2 DECIMAL(8,4) NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_ai_price_models_code (model_code),
  KEY idx_ai_price_models_active (is_active, created_at)
) ENGINE=InnoDB;

CREATE TABLE system_settings (
  setting_key VARCHAR(80) NOT NULL,
  setting_value VARCHAR(255) NOT NULL,
  description VARCHAR(255) NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (setting_key)
) ENGINE=InnoDB;
