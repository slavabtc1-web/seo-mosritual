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

// === SEO: Cemeteries schema-only rollout (Place/Cemetery) ===
add_action('wp_head', function () {
    if (!is_singular('cemeteries')) {
        return;
    }

    $name = get_the_title();
    $url = get_permalink();
    $schema = [
        '@context' => 'https://schema.org',
        '@type' => 'Place',
        'additionalType' => 'https://schema.org/Cemetery',
        'name' => $name,
        'url' => $url,
    ];

    // OPTIONAL: enrich only when meta exists (no generated/fake facts)
    $addr = get_post_meta(get_the_ID(), 'cemetery_address', true);
    if (is_string($addr) && $addr !== '') {
        $schema['address'] = [
            '@type' => 'PostalAddress',
            'streetAddress' => $addr,
            'addressCountry' => 'RU',
        ];
    }

    $phone = get_post_meta(get_the_ID(), 'cemetery_phone', true);
    if (is_string($phone) && $phone !== '') {
        $schema['telephone'] = $phone;
    }

    $lat = get_post_meta(get_the_ID(), 'cemetery_lat', true);
    $lng = get_post_meta(get_the_ID(), 'cemetery_lng', true);
    if ($lat !== '' && $lng !== '' && is_numeric($lat) && is_numeric($lng)) {
        $schema['geo'] = [
            '@type' => 'GeoCoordinates',
            'latitude' => (float) $lat,
            'longitude' => (float) $lng,
        ];
    }

    echo "\n" . '<script type="application/ld+json">' .
        wp_json_encode($schema, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) .
        "\n</script>\n";
}, 30);
