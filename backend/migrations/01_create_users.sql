-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    pending_two_fa_code VARCHAR(6),
    pending_two_fa_expiry TIMESTAMP WITH TIME ZONE
);

-- RLS Policies (Security)
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Allow users to read their own data
CREATE POLICY "Users can read own data" ON users
    FOR SELECT
    USING (auth.uid() = id);

-- Allow anyone to insert (register) - *Note: In a production app, you might want to wrap this in a function or be careful*
-- Since we are building a custom auth system, the backend (service role) will likely handle the insertion, bypassing RLS.
-- But if we want to allow client-side checks, we might need policy adjustments.
-- For now, we assume the Backend Service Role will do the heavy lifting.
