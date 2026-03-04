<?php
/**
 * Plugin Name: AAA Page 10277 Styles (MU)
 * Description: Force heading sizes and block spacing for cemetery page (Gubtsevo).
 * Version: 1.0.0
 */

if (!defined('ABSPATH')) {
    exit;
}

function aaa_page_10277_css() {
    return implode("\n", array(
        '/* spacing */',
        'body.postid-8635 .block-infoV2,',
        'body.postid-8635 .block-onlyMap,',
        'body.postid-8635 .block-regions,',
        'body.postid-8635 .block-form,',
        'body.postid-8635 .block-packages,',
        'body.postid-8635 .block-gallery,',
        'body.postid-8635 .seo-random-products,',
        'body.postid-8635 .seo-services-links,',
        'body.postid-8635 .seo-cemetery-links,',
        'body.postid-8635 .seo-faq-bottom {',
        '  margin-top: 20px !important;',
        '  margin-bottom: 20px !important;',
        '}',
        '',
        '/* headings: match \"Nashi tovary\" size */',
        'body.postid-8635 .block-title,',
        'body.postid-8635 h1,',
        'body.postid-8635 h2,',
        'body.postid-8635 h3,',
        'body.postid-8635 .wp-block-heading,',
        'body.postid-8635 .block-onlyMap__text h3 {',
        '  font-size: 38px !important;',
        '  line-height: 1.15 !important;',
        '  font-weight: 700 !important;',
        '}',
        '',
        '/* keep small UI titles intact */',
        'body.postid-8635 h6 {',
        '  font-size: inherit !important;',
        '  line-height: inherit !important;',
        '  font-weight: inherit !important;',
        '}',
    ));
}

function aaa_page_10277_print_style($id) {
    echo "\n<style id=\"" . esc_attr($id) . "\">\n" . aaa_page_10277_css() . "\n</style>\n";
}

add_action('wp_head', function () {
    if (is_admin()) {
        return;
    }
    // This MU plugin is intended to affect only a single page.
    // Avoid injecting extra CSS (and accidental encoding artifacts) site-wide.
    if ((int) get_queried_object_id() !== 8635) {
        return;
    }
    aaa_page_10277_print_style('aaa-page-10277-style-head');
}, 9999);

// Print again at the very end to win the cascade.
add_action('wp_footer', function () {
    if (is_admin()) {
        return;
    }
    if ((int) get_queried_object_id() !== 8635) {
        return;
    }
    aaa_page_10277_print_style('aaa-page-10277-style-footer');
}, 9999);
