-- Create Extensions if not exist
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Drop tables if they exist to prevent initialization conflict (ordered by dependency)
DROP TABLE IF EXISTS food_items;
DROP TABLE IF EXISTS diet_logs;
DROP TABLE IF EXISTS users;

-- 1. Create USERS Table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    daily_calorie_target INTEGER NOT NULL DEFAULT 2000,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Index on email for rapid user lookup
CREATE INDEX idx_users_email ON users(email);

-- 2. Create DIET_LOGS Table
CREATE TABLE diet_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    raw_text TEXT NOT NULL,
    log_date DATE NOT NULL DEFAULT CURRENT_DATE,
    total_calories DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    total_protein DOUBLE PRECISION NOT NULL DEFAULT 0.0, -- in grams
    total_carbs DOUBLE PRECISION NOT NULL DEFAULT 0.0,   -- in grams
    total_fat DOUBLE PRECISION NOT NULL DEFAULT 0.0,     -- in grams
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes for querying by user and date ranges
CREATE INDEX idx_diet_logs_user_id ON diet_logs(user_id);
CREATE INDEX idx_diet_logs_user_date ON diet_logs(user_id, log_date);

-- 3. Create FOOD_ITEMS Table
CREATE TABLE food_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    diet_log_id UUID NOT NULL REFERENCES diet_logs(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    quantity DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    unit VARCHAR(50) NOT NULL, -- cup, gram, piece, oz, etc.
    calories DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    protein DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    carbs DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    fat DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Index for mapping food items back to their parent diet logs
CREATE INDEX idx_food_items_log_id ON food_items(diet_log_id);

-- 4. Create FOODS Table (USDA Seed/Fuzzy Search Catalog)
CREATE TABLE foods (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    food_name VARCHAR(255) UNIQUE NOT NULL,
    serving_size VARCHAR(100) NOT NULL,
    calories DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    protein DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    carbs DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    fat DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    fiber DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    sugar DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    sodium DOUBLE PRECISION NOT NULL DEFAULT 0.0, -- in mg
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Trigram index for rapid fuzzy search on food name
CREATE INDEX idx_foods_name_trgm ON foods USING gin (food_name gin_trgm_ops);
