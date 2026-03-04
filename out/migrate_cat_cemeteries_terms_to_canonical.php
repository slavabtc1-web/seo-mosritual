<?php
/**
 * Migrate taxonomy terms cat-cemeteries
 * from post_type=cemeteries-for-order to post_type=cemeteries.
 *
 * Matching strategy:
 * 1) By identical post_name (slug) between post types.
 * 2) Terms are merged with existing target terms.
 */

$source_posts = get_posts([
    'post_type' => 'cemeteries-for-order',
    'post_status' => 'publish',
    'numberposts' => -1,
]);

$stats = [
    'source_total' => count($source_posts),
    'source_with_terms' => 0,
    'matched_by_slug' => 0,
    'updated_targets' => 0,
    'skipped_no_target' => 0,
    'skipped_no_terms' => 0,
];

$unmatched = [];

foreach ($source_posts as $source) {
    $source_terms = wp_get_post_terms($source->ID, 'cat-cemeteries', ['fields' => 'ids']);
    $source_terms = array_values(array_filter(array_map('intval', $source_terms)));

    if (empty($source_terms)) {
        $stats['skipped_no_terms']++;
        continue;
    }
    $stats['source_with_terms']++;

    $target = get_page_by_path($source->post_name, OBJECT, 'cemeteries');
    if (!$target || $target->post_status !== 'publish') {
        $stats['skipped_no_target']++;
        $unmatched[] = [
            'source_id' => (int) $source->ID,
            'source_slug' => (string) $source->post_name,
            'source_title' => (string) $source->post_title,
        ];
        continue;
    }

    $stats['matched_by_slug']++;
    $existing_terms = wp_get_post_terms($target->ID, 'cat-cemeteries', ['fields' => 'ids']);
    $existing_terms = array_values(array_filter(array_map('intval', $existing_terms)));

    $merged_terms = array_values(array_unique(array_merge($existing_terms, $source_terms)));
    sort($merged_terms);

    if ($merged_terms !== $existing_terms) {
        wp_set_post_terms($target->ID, $merged_terms, 'cat-cemeteries', false);
        $stats['updated_targets']++;
    }
}

$result = [
    'stats' => $stats,
    'unmatched_preview' => array_slice($unmatched, 0, 50),
    'unmatched_total' => count($unmatched),
];

echo json_encode($result, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT) . PHP_EOL;
