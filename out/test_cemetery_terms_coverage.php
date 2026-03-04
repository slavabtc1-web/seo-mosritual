<?php
$terms = get_terms([
    'taxonomy' => 'cat-cemeteries',
    'hide_empty' => false,
]);

$rows = [];
foreach (array_slice($terms, 0, 12) as $t) {
    $cem = get_posts([
        'numberposts' => -1,
        'post_type' => 'cemeteries',
        'tax_query' => [[
            'taxonomy' => 'cat-cemeteries',
            'field' => 'slug',
            'terms' => $t->slug,
        ]],
    ]);
    $forOrder = get_posts([
        'numberposts' => -1,
        'post_type' => 'cemeteries-for-order',
        'tax_query' => [[
            'taxonomy' => 'cat-cemeteries',
            'field' => 'slug',
            'terms' => $t->slug,
        ]],
    ]);
    $rows[] = [
        'slug' => $t->slug,
        'cemeteries' => count($cem),
        'for_order' => count($forOrder),
    ];
}

echo json_encode($rows, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT) . PHP_EOL;
