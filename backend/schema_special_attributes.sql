-- Create special_attributes table for tracking attribute migrations in circular arrow relationships
create table if not exists special_attributes (
  id uuid default gen_random_uuid() primary key,
  created_at timestamp with time zone default timezone('utc'::text, now()) not null,
  original_attribute_id uuid references attributes(id) on delete cascade,
  original_attribute_name text not null,
  source_entity_id uuid references entities(id) on delete cascade not null,
  current_entity_id uuid references entities(id) on delete cascade not null,
  relation_link_id uuid not null
);

-- Create index for faster lookups by relation_link_id
create index if not exists idx_special_attributes_relation_link 
  on special_attributes(relation_link_id);
