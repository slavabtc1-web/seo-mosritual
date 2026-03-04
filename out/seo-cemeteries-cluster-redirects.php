<?php
/**
 * SEO Cemeteries Cluster Redirects
 *
 * Consolidates cemetery URLs into single SEO cluster:
 * - /cemeteries/<slug>/ is canonical
 * - legacy paths try exact /cemeteries/<slug>/ first, then fallback to hub
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!function_exists('mr_cemeteries_cluster_target_url')) {
    function mr_cemeteries_cluster_target_url($slug) {
        $slug = sanitize_title((string) $slug);
        if ($slug === '') {
            return home_url('/cemeteries/kladbishhe/');
        }

        $variants = [$slug];

        // Common historical slug variants.
        if (strpos($slug, 'kladbishhe-') === 0) {
            $variants[] = preg_replace('#^kladbishhe-#', '', $slug);
        } else {
            $variants[] = 'kladbishhe-' . $slug;
        }
        if (substr($slug, -11) === '-kladbishhe') {
            $variants[] = preg_replace('#-kladbishhe$#', '', $slug);
        } else {
            $variants[] = $slug . '-kladbishhe';
        }

        $seen = [];
        foreach ($variants as $candidate) {
            if (!is_string($candidate) || $candidate === '' || isset($seen[$candidate])) {
                continue;
            }
            $seen[$candidate] = true;
            $post = get_page_by_path($candidate, OBJECT, 'cemeteries');
            if (!$post || $post->post_status !== 'publish') {
                continue;
            }
            $url = get_permalink($post->ID);
            if (is_string($url) && $url !== '') {
                return $url;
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

        // /cemeteries-for-order/<slug>/ legacy path.
        if (preg_match('#^cemeteries-for-order(?:/([^/]+))?/?$#i', $path, $m)) {
            $slug = isset($m[1]) ? (string) $m[1] : '';
            $target = mr_cemeteries_cluster_target_url($slug);
            if ($target) {
                wp_safe_redirect($target, 301);
                exit;
            }
        }

        // /poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/<slug>/ legacy path.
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
