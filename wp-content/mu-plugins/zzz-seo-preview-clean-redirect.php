<?php
/**
 * Redirect preview URLs to clean canonical URLs for public visitors.
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('template_redirect', function () {
    if (is_admin() || is_user_logged_in()) {
        return;
    }

    if (!isset($_GET['preview'])) {
        return;
    }

    $preview = strtolower((string) $_GET['preview']);
    if ($preview !== 'true' && $preview !== '1') {
        return;
    }

    $target = remove_query_arg(array('preview', 'preview_id', 'preview_nonce', 'preview_key'));
    if (empty($target)) {
        return;
    }

    wp_safe_redirect($target, 301);
    exit;
}, 1);

