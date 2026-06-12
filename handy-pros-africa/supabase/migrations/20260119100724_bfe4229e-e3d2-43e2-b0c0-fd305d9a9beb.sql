-- Add 'admin' to user_type enum first
ALTER TYPE user_type ADD VALUE IF NOT EXISTS 'admin';