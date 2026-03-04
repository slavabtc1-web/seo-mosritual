<?php
/**
 * Plugin Name: ZZZ SEO Canonical Fallback
 * Description: Outputs canonical tag when SEO plugin/theme does not provide one.
 * Version: 1.0.0
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('wp_head', function () {
    if (is_admin() || is_feed() || is_robots() || is_trackback() || is_search() || is_404()) {
        return;
    }

    $canonical = '';

    // Prefer WordPress canonical for singular content.
    if (is_singular() && function_exists('wp_get_canonical_url')) {
        $canonical = wp_get_canonical_url();
    }

    // Fallback for singular when canonical URL is empty.
    if (!$canonical && is_singular()) {
        $canonical = get_permalink();
    }

    // Fallback for archives/home.
    if (!$canonical) {
        if (is_front_page() || is_home()) {
            $canonical = home_url('/');
        } else {
            global $wp;
            $request_path = isset($wp->request) ? trim((string) $wp->request, '/') : '';
            $canonical = home_url($request_path ? '/' . $request_path . '/' : '/');
        }
    }

    if (!$canonical) {
        return;
    }

    echo "\n" . '<link rel="canonical" href="' . esc_url($canonical) . '" />' . "\n";
}, 1);

