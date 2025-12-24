-- Add unique constraint to special_attributes to prevent duplicates
-- This ensures that a specific attribute (original_attribute_id) can only be migrated to a specific entity (current_entity_id) 
-- via a specific link (relation_link_id) once.

ALTER TABLE special_attributes
ADD CONSTRAINT unique_migration 
UNIQUE (original_attribute_id, current_entity_id, relation_link_id);
