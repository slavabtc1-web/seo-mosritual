<?php
$ids = get_posts([
    'post_type' => 'cemeteries-for-order',
    'post_status' => 'any',
    'numberposts' => -1,
    'fields' => 'ids',
]);

$deleted = 0;
foreach ($ids as $id) {
    $res = wp_delete_post((int) $id, true);
    if ($res) {
        $deleted++;
    }
}

echo 'FOUND=' . count($ids) . PHP_EOL;
echo 'DELETED=' . $deleted . PHP_EOL;
