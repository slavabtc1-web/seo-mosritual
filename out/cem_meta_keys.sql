SELECT DISTINCT pm.meta_key
FROM wp_postmeta pm
INNER JOIN wp_posts p ON p.ID = pm.post_id
WHERE p.post_type = 'cemeteries'
  AND (
    pm.meta_key LIKE '%address%'
    OR pm.meta_key LIKE '%phone%'
    OR pm.meta_key LIKE '%lat%'
    OR pm.meta_key LIKE '%lng%'
    OR pm.meta_key LIKE '%lon%'
    OR pm.meta_key LIKE '%geo%'
    OR pm.meta_key LIKE '%coord%'
  )
ORDER BY pm.meta_key;
