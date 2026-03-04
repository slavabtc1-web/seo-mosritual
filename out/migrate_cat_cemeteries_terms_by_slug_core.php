<?php
/**
 * Third pass taxonomy migration:
 * map by "core slug" with strict unique matching.
 */

function mr_core_slug($slug) {
    $s = strtolower((string) $slug);
    $s = trim($s, " \t\n\r\0\x0B/");
    if ($s === '') {
        return '';
    }

    $patterns = [
        '/^kladbishhe-/',
        '/-kladbishhe$/',
        '/-kladbishha$/',
        '/-kladbishhe-\d+$/',
        '/-kladbishha-\d+$/',
        '/-municipalnoe$/',
        '/-gorodskoe$/',
    ];

    foreach ($patterns as $p) {
        $s = preg_replace($p, '', $s);
    }
    $s = trim($s, '-');
    return $s;
}

$targets = get_posts([
    'post_type' => 'cemeteries',
    'post_status' => 'publish',
    'numberposts' => -1,
]);

$target_index = [];
foreach ($targets as $t) {
    $core = mr_core_slug($t->post_name);
    if ($core === '') {
        continue;
    }
    if (!isset($target_index[$core])) {
        $target_index[$core] = [];
    }
    $target_index[$core][] = (int) $t->ID;
}

$sources = get_posts([
    'post_type' => 'cemeteries-for-order',
    'post_status' => 'publish',
    'numberposts' => -1,
]);

$stats = [
    'source_total' => count($sources),
    'eligible_sources' => 0,
    'matched_unique_core_slug' => 0,
    'updated_targets' => 0,
    'skipped_multi_target' => 0,
    'skipped_no_target' => 0,
    'skipped_exact_slug_exists' => 0,
];

$debug_multi = [];
$debug_unmatched = [];

foreach ($sources as $source) {
    $source_terms = wp_get_post_terms($source->ID, 'cat-cemeteries', ['fields' => 'ids']);
    $source_terms = array_values(array_filter(array_map('intval', $source_terms)));
    if (empty($source_terms)) {
        continue;
    }

    // Exact slug already has canonical pair.
    $exact = get_page_by_path($source->post_name, OBJECT, 'cemeteries');
    if ($exact && $exact->post_status === 'publish') {
        $stats['skipped_exact_slug_exists']++;
        continue;
    }

    $stats['eligible_sources']++;
    $core = mr_core_slug($source->post_name);
    if ($core === '' || !isset($target_index[$core])) {
        $stats['skipped_no_target']++;
        $debug_unmatched[] = [
            'source_id' => (int) $source->ID,
            'source_slug' => (string) $source->post_name,
            'core' => $core,
        ];
        continue;
    }

    $candidate_ids = $target_index[$core];
    if (count($candidate_ids) !== 1) {
        $stats['skipped_multi_target']++;
        $debug_multi[] = [
            'source_id' => (int) $source->ID,
            'source_slug' => (string) $source->post_name,
            'core' => $core,
            'candidate_ids' => $candidate_ids,
        ];
        continue;
    }

    $target_id = (int) $candidate_ids[0];
    $stats['matched_unique_core_slug']++;

    $existing_terms = wp_get_post_terms($target_id, 'cat-cemeteries', ['fields' => 'ids']);
    $existing_terms = array_values(array_filter(array_map('intval', $existing_terms)));
    $merged_terms = array_values(array_unique(array_merge($existing_terms, $source_terms)));
    sort($merged_terms);

    if ($merged_terms !== $existing_terms) {
        wp_set_post_terms($target_id, $merged_terms, 'cat-cemeteries', false);
        $stats['updated_targets']++;
    }
}

$result = [
    'stats' => $stats,
    'multi_target_preview' => array_slice($debug_multi, 0, 30),
    'unmatched_preview' => array_slice($debug_unmatched, 0, 30),
    'multi_target_total' => count($debug_multi),
    'unmatched_total' => count($debug_unmatched),
];

echo json_encode($result, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT) . PHP_EOL;
