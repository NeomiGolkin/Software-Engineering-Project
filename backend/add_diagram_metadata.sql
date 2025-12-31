-- Create diagram_metadata table
create table if not exists diagram_metadata (
  id uuid default gen_random_uuid() primary key,
  description text default ''
);

-- Insert default row if not exists (we only support one diagram for now)
insert into diagram_metadata (id, description)
select '00000000-0000-0000-0000-000000000000', ''
where not exists (select 1 from diagram_metadata);
