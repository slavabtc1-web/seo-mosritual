<?php
/**
 * Finalize single cemetery post type setup in CPT UI:
 * - remove cemeteries-for-order post type registration
 * - rebind cat-cemeteries taxonomy to cemeteries post type
 */

$post_types = get_option('cptui_post_types', []);
$taxonomies = get_option('cptui_taxonomies', []);

$removed_post_type = false;
$updated_taxonomy = false;

if (is_array($post_types) && isset($post_types['cemeteries-for-order'])) {
    unset($post_types['cemeteries-for-order']);
    update_option('cptui_post_types', $post_types, false);
    $removed_post_type = true;
}

if (is_array($taxonomies) && isset($taxonomies['cat-cemeteries']) && is_array($taxonomies['cat-cemeteries'])) {
    $taxonomies['cat-cemeteries']['object_types'] = ['cemeteries'];
    update_option('cptui_taxonomies', $taxonomies, false);
    $updated_taxonomy = true;
}

echo 'REMOVED_POST_TYPE=' . ($removed_post_type ? '1' : '0') . PHP_EOL;
echo 'UPDATED_TAXONOMY=' . ($updated_taxonomy ? '1' : '0') . PHP_EOL;
