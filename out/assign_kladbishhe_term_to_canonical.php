<?php
$ids = get_posts([
    'post_type' => 'cemeteries',
    'post_status' => 'publish',
    'numberposts' => -1,
    'fields' => 'ids',
]);

foreach ($ids as $id) {
    wp_set_post_terms((int) $id, [379], 'cat-cemeteries', true);
}

echo 'UPDATED=' . count($ids) . PHP_EOL;
