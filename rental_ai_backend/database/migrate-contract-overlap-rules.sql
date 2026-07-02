USE orange_rental;

UPDATE contracts duplicated
JOIN (
  SELECT later.id
  FROM contracts earlier
  JOIN contracts later
    ON later.room_id = earlier.room_id
   AND later.id > earlier.id
   AND earlier.status <> 'cancelled'
   AND later.status <> 'cancelled'
   AND earlier.start_date <= later.end_date
   AND earlier.end_date >= later.start_date
) overlaps ON overlaps.id = duplicated.id
SET duplicated.status = 'cancelled',
    duplicated.updated_at = CURRENT_TIMESTAMP;

