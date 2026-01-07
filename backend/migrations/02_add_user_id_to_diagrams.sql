-- Add user_id to diagram_metadata to track ownership
ALTER TABLE diagram_metadata 
ADD COLUMN IF NOT EXISTS user_id UUID REFERENCES users(id);

-- Optional: Enable RLS IF we want strict db-level security (skipping for now to stick to app-level logic first, or adding basic policy)
-- ALTER TABLE diagram_metadata ENABLE ROW LEVEL SECURITY;
-- CREATE POLICY "Users can see own diagrams" ON diagram_metadata FOR SELECT USING (auth.uid() = user_id);
-- Note: Our "auth.uid()" depends on how we authenticate. We are using custom JWT.
-- Supabase RLS works best with Supabase Auth. Since we do Custom Auth, RLS won't automatically know "auth.uid()".
-- We will rely on Backend Logic (FastAPI) to filter by user_id.
