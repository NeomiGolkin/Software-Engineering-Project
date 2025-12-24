-- Add role_name column to relation_links table
alter table relation_links
add column if not exists role_name text;
