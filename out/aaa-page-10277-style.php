<?php
/**
 * Plugin Name: AAA Page 10277 Styles (MU)
 * Description: Force heading sizes and block spacing for draft page_id=10277.
 * Version: 1.0.0
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('wp_head', function () {
    if (!is_page(10277)) {
        return;
    }

    echo "\n<style id=\"aaa-page-10277-style\">\n";
    echo "body.page-id-10277 .block-infoV2,\n";
    echo "body.page-id-10277 .block-onlyMap,\n";
    echo "body.page-id-10277 .block-regions,\n";
    echo "body.page-id-10277 .block-form,\n";
    echo "body.page-id-10277 .block-packages,\n";
    echo "body.page-id-10277 .block-gallery,\n";
    echo "body.page-id-10277 .seo-random-products,\n";
    echo "body.page-id-10277 .seo-services-links,\n";
    echo "body.page-id-10277 .seo-cemetery-links,\n";
    echo "body.page-id-10277 .seo-faq-bottom{margin-top:20px!important;margin-bottom:20px!important;}\n";

    echo "body.page-id-10277 .block-title,\n";
    echo "body.page-id-10277 h1,\n";
    echo "body.page-id-10277 h2,\n";
    echo "body.page-id-10277 h3,\n";
    echo "body.page-id-10277 .wp-block-heading,\n";
    echo "body.page-id-10277 .block-onlyMap__text h3{font-size:38px!important;line-height:1.15!important;font-weight:700!important;}\n";

    echo "body.page-id-10277 h6{font-size:inherit!important;line-height:inherit!important;font-weight:inherit!important;}\n";
    echo "</style>\n";
}, 9999);
