<?php
// Load parent theme stylesheet (fallback)
add_action('wp_enqueue_scripts', function () {
    wp_enqueue_style('themename-parent', get_template_directory_uri() . '/style.css');
}, 20);

// Ensure WP title-tag support (critical for <title> output)
add_action('after_setup_theme', function () {
    add_theme_support('title-tag');
}, 20);

// Remove malformed legacy FAQ fragments (mojibake) injected in cemetery pages.
add_action('template_redirect', function () {
    if (!is_singular('cemeteries')) {
        return;
    }

    ob_start(function ($html) {
        $pattern = '#(?:\xEF\xBB\xBF)?<section class="seo-faq-bottom">.*?</section>#si';
        return preg_replace_callback($pattern, function ($m) {
            $section = $m[0];
            // Remove only broken mojibake FAQ sections, keep valid Russian FAQ blocks.
            if (strpos($section, 'Ð') !== false || strpos($section, 'Ñ') !== false) {
                return '';
            }
            return $section;
        }, $html);
    });
}, 1);
