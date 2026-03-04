<?php
/**
 * Second pass taxonomy migration:
 * map cemeteries-for-order -> cemeteries by normalized title key.
 * Uses only unique normalized-key matches to avoid false positives.
 */

function mr_norm_title_key($title) {
    $s = mb_strtolower((string) $title, 'UTF-8');
    $s = str_replace('ё', 'е', $s);
    $s = preg_replace('/\([^)]*\)/u', ' ', $s);
    $s = preg_replace('/[^а-яa-z0-9 ]/u', ' ', $s);
    $s = preg_replace('/\s+/u', ' ', trim($s));
    if ($s === '') {
        return '';
    }

    $stop = [
        'кладбище', 'кладбища', 'муниципальное', 'муниципальный', 'муниципальная',
        'городское', 'городской', 'городская', 'центральное', 'центральная',
        'тинао', 'мо', 'москвы', 'московское', 'московский', 'московская',
    ];
    $stop_map = array_fill_keys($stop, true);

    $tokens = explode(' ', $s);
    $clean = [];
    foreach ($tokens as $t) {
        if ($t === '' || isset($stop_map[$t])) {
            continue;
        }
        $clean[] = $t;
    }
    if (empty($clean)) {
        return '';
    }
    sort($clean, SORT_STRING);
    return implode(' ', $clean);
}

$targets = get_posts([
    'post_type' => 'cemeteries',
    'post_status' => 'publish',
    'numberposts' => -1,
]);

$target_index = [];
foreach ($targets as $t) {
    $key = mr_norm_title_key($t->post_title);
    if ($key === '') {
        continue;
    }
    if (!isset($target_index[$key])) {
        $target_index[$key] = [];
    }
    $target_index[$key][] = (int) $t->ID;
}

$sources = get_posts([
    'post_type' => 'cemeteries-for-order',
    'post_status' => 'publish',
    'numberposts' => -1,
]);

$stats = [
    'source_total' => count($sources),
    'eligible_sources' => 0,
    'matched_unique_title_key' => 0,
    'updated_targets' => 0,
    'skipped_multi_target' => 0,
    'skipped_no_target' => 0,
    'skipped_slug_already_exists' => 0,
];

$debug_multi = [];
$debug_unmatched = [];

foreach ($sources as $source) {
    $source_terms = wp_get_post_terms($source->ID, 'cat-cemeteries', ['fields' => 'ids']);
    $source_terms = array_values(array_filter(array_map('intval', $source_terms)));
    if (empty($source_terms)) {
        continue;
    }

    // Skip if exact slug already has canonical target; handled by pass-1.
    $slug_target = get_page_by_path($source->post_name, OBJECT, 'cemeteries');
    if ($slug_target && $slug_target->post_status === 'publish') {
        $stats['skipped_slug_already_exists']++;
        continue;
    }

    $stats['eligible_sources']++;
    $key = mr_norm_title_key($source->post_title);
    if ($key === '' || !isset($target_index[$key])) {
        $stats['skipped_no_target']++;
        $debug_unmatched[] = [
            'source_id' => (int) $source->ID,
            'source_slug' => (string) $source->post_name,
            'source_title' => (string) $source->post_title,
            'key' => $key,
        ];
        continue;
    }

    $candidate_ids = $target_index[$key];
    if (count($candidate_ids) !== 1) {
        $stats['skipped_multi_target']++;
        $debug_multi[] = [
            'source_id' => (int) $source->ID,
            'source_slug' => (string) $source->post_name,
            'source_title' => (string) $source->post_title,
            'key' => $key,
            'candidate_ids' => $candidate_ids,
        ];
        continue;
    }

    $target_id = (int) $candidate_ids[0];
    $stats['matched_unique_title_key']++;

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
