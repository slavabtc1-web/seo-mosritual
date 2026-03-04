SELECT pm.meta_key, COUNT(*) AS cnt
FROM wp_postmeta pm
INNER JOIN wp_posts p ON p.ID = pm.post_id
WHERE p.post_type = 'cemeteries'
GROUP BY pm.meta_key
ORDER BY cnt DESC, pm.meta_key ASC
LIMIT 300;
