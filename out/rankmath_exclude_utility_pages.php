<?php
$slugs = ['cart', 'checkout', 'my-account', 'refund_returns', 'refund-returns'];
$ids = [];

foreach ($slugs as $slug) {
    $page = get_page_by_path($slug, OBJECT, 'page');
    if ($page && $page->post_status === 'publish') {
        $ids[] = (int) $page->ID;
    }
}

$ids = array_values(array_unique(array_filter($ids)));
sort($ids);

$opt = get_option('rank-math-options-sitemap', []);
if (!is_array($opt)) {
    $opt = [];
}

$existing = [];
if (!empty($opt['exclude_posts'])) {
    foreach (explode(',', (string) $opt['exclude_posts']) as $piece) {
        $pid = (int) trim($piece);
        if ($pid > 0) {
            $existing[] = $pid;
        }
    }
}

$merged = array_values(array_unique(array_merge($existing, $ids)));
sort($merged);
$opt['exclude_posts'] = implode(',', $merged);

update_option('rank-math-options-sitemap', $opt, false);

echo 'UTILITY_PAGE_IDS=' . implode(',', $ids) . PHP_EOL;
echo 'EXCLUDE_POSTS=' . $opt['exclude_posts'] . PHP_EOL;
