<?php
/**
 * SEO Cemeteries Cluster Redirects
 *
 * Consolidates cemetery URLs into single SEO cluster:
 * - /cemeteries/<slug>/ is canonical
 * - /poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/<slug>/ => 301 to /cemeteries/<slug>/ (or fallback hub)
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!function_exists('mr_cemeteries_cluster_target_url')) {
    function mr_cemeteries_cluster_target_url($slug) {
        $slug = sanitize_title((string) $slug);
        if ($slug !== '') {
            $post = get_page_by_path($slug, OBJECT, 'cemeteries');
            if ($post && $post->post_status === 'publish') {
                $url = get_permalink($post->ID);
                if (is_string($url) && $url !== '') {
                    return $url;
                }
            }
        }
        // Fallback to stable cemetery hub page.
        return home_url('/cemeteries/kladbishhe/');
    }
}

if (!function_exists('mr_cemeteries_cluster_redirect')) {
    function mr_cemeteries_cluster_redirect() {
        if (is_admin()) {
            return;
        }
        if ((defined('REST_REQUEST') && REST_REQUEST) || wp_doing_ajax()) {
            return;
        }

        $request_uri = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';
        if ($request_uri === '') {
            return;
        }
        $path = (string) parse_url($request_uri, PHP_URL_PATH);
        $path = trim($path, '/');
        if ($path === '') {
            return;
        }

        // /poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/<slug>/
        if (preg_match('#^poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe(?:/([^/]+))?/?$#i', $path, $m)) {
            $slug = isset($m[1]) ? (string) $m[1] : '';
            $target = mr_cemeteries_cluster_target_url($slug);
            if ($target) {
                wp_safe_redirect($target, 301);
                exit;
            }
        }
    }
}

add_action('template_redirect', 'mr_cemeteries_cluster_redirect', 1);
