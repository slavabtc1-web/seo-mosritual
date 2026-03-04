<?php
/**
 * SEO Sitemap Hardening
 *
 * Excludes utility WooCommerce pages from Rank Math sitemap.
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!function_exists('mr_rank_math_exclude_utility_pages')) {
    function mr_rank_math_exclude_utility_pages($exclude, $post_id) {
        $slug = (string) get_post_field('post_name', (int) $post_id);
        if ($slug === '') {
            return $exclude;
        }
        $blocked = [
            'cart',
            'checkout',
            'my-account',
            'shop',
            'refund_returns',
            'refund-returns',
        ];
        if (in_array($slug, $blocked, true)) {
            return true;
        }
        return $exclude;
    }
}

add_filter('rank_math/sitemap/exclude_post', 'mr_rank_math_exclude_utility_pages', 10, 2);

if (!function_exists('mr_rank_math_disable_product_archive_link')) {
    function mr_rank_math_disable_product_archive_link($archive_url, $post_type) {
        if ($post_type === 'product') {
            return false;
        }
        return $archive_url;
    }
}

add_filter('rank_math/sitemap/post_type_archive_link', 'mr_rank_math_disable_product_archive_link', 10, 2);
