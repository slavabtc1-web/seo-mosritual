<?php
$parent = get_page_by_path('poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe');
if (!$parent) {
    echo "PARENT_NOT_FOUND\n";
    return;
}

$ids = get_posts([
    'post_type' => 'page',
    'post_status' => 'publish',
    'posts_per_page' => -1,
    'post_parent' => $parent->ID,
    'fields' => 'ids',
]);

foreach ($ids as $id) {
    wp_update_post([
        'ID' => $id,
        'post_status' => 'draft',
    ]);
}

wp_update_post([
    'ID' => $parent->ID,
    'post_status' => 'draft',
]);

echo 'DRAFTED_CHILDREN=' . count($ids) . "\n";
echo 'DRAFTED_PARENT_ID=' . $parent->ID . "\n";
