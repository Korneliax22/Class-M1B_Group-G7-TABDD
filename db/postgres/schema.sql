-- Dropping tables during re-initialization (order accounts for foreign keys)
DROP TABLE IF EXISTS favorites CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS pois_core CASCADE;

-- Table 1: Users and their preferred tourism category
CREATE TABLE users (
    user_id VARCHAR(30) PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    preferred_category VARCHAR(100) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Table 2: Basic metadata for points of interest (POI)
CREATE TABLE pois_core (
    business_id VARCHAR(30) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(10) NOT NULL,
    stars NUMERIC(2, 1) NOT NULL CHECK (stars >= 0.0 AND stars <= 5.0),
    review_count INTEGER NOT NULL DEFAULT 0 CHECK (review_count >= 0),
    is_open BOOLEAN NOT NULL DEFAULT TRUE
);

-- Table 3: Linking table (M:N) for users' favorite places
CREATE TABLE favorites (
    user_id VARCHAR(30) NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    business_id VARCHAR(30) NOT NULL REFERENCES pois_core(business_id) ON DELETE CASCADE,
    saved_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, business_id)
);