-- Create entities table if it doesn't exist
create table if not exists entities (
  id uuid default gen_random_uuid() primary key,
  created_at timestamp with time zone default timezone('utc'::text, now()) not null,
  name text not null,
  x double precision not null,
  y double precision not null
);

-- Create attributes table
create table if not exists attributes (
  id uuid default gen_random_uuid() primary key,
  created_at timestamp with time zone default timezone('utc'::text, now()) not null,
  entity_id uuid references entities(id) on delete cascade not null,
  name text not null,
  is_key boolean default false,
  x double precision not null,
  y double precision not null
);
