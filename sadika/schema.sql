-- ============================================================
-- schema.sql : creates the database, the 3 tables and the hotel data.
-- Run it once on a MySQL server.
--   hotels         : every hotel with its capacity (rooms and seats)
--   bookings       : one row per booking (customer + trip + price)
--   booking_rooms  : which room types (and how many) a booking has
-- ============================================================

-- Create the database only if it does not exist yet, then select it
CREATE DATABASE IF NOT EXISTS travel_agency;
USE travel_agency;

-- ---------- Table 1: hotels ----------
CREATE TABLE IF NOT EXISTS hotels (
  id INT AUTO_INCREMENT PRIMARY KEY,         -- unique number, MySQL counts 1,2,3...
  destination VARCHAR(50) NOT NULL,
  hotel VARCHAR(100) NOT NULL,
  single_rooms INT NOT NULL DEFAULT 0,
  double_rooms INT NOT NULL DEFAULT 0,
  family_rooms INT NOT NULL DEFAULT 0,
  bus_seats INT NOT NULL DEFAULT 0,
  train_seats INT NOT NULL DEFAULT 0,
  plane_seats INT NOT NULL DEFAULT 0,
  -- the same hotel name cannot be added twice in one destination
  UNIQUE KEY uq_dest_hotel (destination, hotel)
);

-- ---------- Table 2: bookings ----------
CREATE TABLE IF NOT EXISTS bookings (
  booking_id VARCHAR(20) PRIMARY KEY,        -- e.g. BK12345 (unique)
  booking_date DATE NOT NULL,                -- the TRAVEL date (not the day of booking)
  name VARCHAR(100) NOT NULL,
  mobile CHAR(11) NOT NULL,
  email VARCHAR(100) NOT NULL,
  address VARCHAR(255) NOT NULL,
  destination VARCHAR(50) NOT NULL,
  vehicle ENUM('Bus','Train','Plane') NOT NULL,   -- only these 3 values are allowed
  seats INT NOT NULL,
  hotel_id INT NOT NULL,
  total_price INT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- filled automatically = "Booked on"
  -- FOREIGN KEY: hotel_id must be a real id from the hotels table
  FOREIGN KEY (hotel_id) REFERENCES hotels(id)
);

-- An index makes searching by created_at faster
CREATE INDEX idx_created_at ON bookings(created_at);

-- ---------- Table 3: booking_rooms ----------
CREATE TABLE IF NOT EXISTS booking_rooms (
  booking_id VARCHAR(20) NOT NULL,
  room_type ENUM('Single','Double','Family') NOT NULL,
  qty INT NOT NULL,
  PRIMARY KEY (booking_id, room_type),        -- one row per room type per booking
  -- ON DELETE CASCADE: if a booking is deleted, its room rows are deleted too
  FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
);

-- ---------- Hotel data: 5 hotels x 5 destinations ----------
-- Columns after the name = single, double, family rooms, bus, train, plane seats.
-- INSERT IGNORE: skip rows that already exist (safe to import twice).
INSERT IGNORE INTO hotels (destination,hotel,single_rooms,double_rooms,family_rooms,bus_seats,train_seats,plane_seats) VALUES
('Cox Bazar','Sea Pearl Beach Resort & Spa',50,50,30,50,50,30),
('Cox Bazar','Sayeman Beach Resort',50,50,30,50,50,30),
('Cox Bazar','Long Beach Hotel',50,50,30,50,50,30),
('Cox Bazar','Best Western Heritage Hotel',50,50,30,50,50,30),
('Cox Bazar','Praasad Paradise Hotel & Resort',50,50,30,50,50,30),
('Sundarban','Sundarban Royal Eco Resort',50,50,30,50,50,30),
('Sundarban','Sundarban Jungle Mahal',50,50,30,50,50,30),
('Sundarban','Hotel Sonar Bangla Sundarban',50,50,30,50,50,30),
('Sundarban','Sunderban Tiger Camp',50,50,30,50,50,30),
('Sundarban','Sundarban Tiger Roar Resort',50,50,30,50,50,30),
('Saint Martin','Dwipantar Beach Resort',50,50,30,50,50,30),
('Saint Martin','The Beach Camp',50,50,30,50,50,30),
('Saint Martin','Neel Digante Resort',50,50,30,50,50,30),
('Saint Martin','Blue Marine Resort',50,50,30,50,50,30),
('Saint Martin','Coral View Resort',50,50,30,50,50,30),
('Sajek','Shoilo Kuthir Resort',50,50,30,50,50,30),
('Sajek','Toruchaya Eco Resort',50,50,30,50,50,30),
('Sajek','Meghbari Eco Cottage',50,50,30,50,50,30),
('Sajek','Sajek Valley Guest House',50,50,30,50,50,30),
('Sajek','Meghpunji Resort',50,50,30,50,50,30),
('Sylhet','Nazimgarh Tea Garden Resort',50,50,30,50,50,30),
('Sylhet','Nurjahan Grand Hotel',50,50,30,50,50,30),
('Sylhet','Grand Sultan Tea Resort',50,50,30,50,50,30),
('Sylhet','Rose View Hotel',50,50,30,50,50,30),
('Sylhet','Dreamland Resort',50,50,30,50,50,30);