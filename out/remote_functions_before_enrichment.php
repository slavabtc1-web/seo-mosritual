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
if (!function_exists('mos_cemeteries_dataset_load')) {
    function mos_cemeteries_dataset_load() {
        static $cache = null;
        static $source = 'none';
        if ($cache !== null) {
            return [$cache, $source];
        }

        $merged = ABSPATH . 'out/cemeteries_dataset_merged.json';
        $base = ABSPATH . 'out/cemeteries_dataset.json';
        $path = '';
        if (is_readable($merged)) {
            $path = $merged;
            $source = 'merged';
        } elseif (is_readable($base)) {
            $path = $base;
            $source = 'base';
        }

        if ($path === '') {
            $cache = [];
            $source = 'none';
            return [$cache, $source];
        }

        $raw = file_get_contents($path);
        $rows = json_decode((string) $raw, true);
        if (!is_array($rows)) {
            $cache = [];
            return [$cache, $source];
        }

        $map = [];
        foreach ($rows as $row) {
            if (!is_array($row) || !array_key_exists('id', $row)) {
                continue;
            }
            $map[(string) $row['id']] = $row;
        }
        $cache = $map;
        return [$cache, $source];
    }
}

if (!function_exists('mos_cemeteries_normalize_phone')) {
    function mos_cemeteries_normalize_phone($value) {
        if (!is_string($value) || trim($value) === '') {
            return '';
        }
        $digits = preg_replace('/\D+/', '', $value);
        if (strlen($digits) === 11 && ($digits[0] === '7' || $digits[0] === '8')) {
            return '+7 (' . substr($digits, 1, 3) . ') ' . substr($digits, 4, 3) . '-' . substr($digits, 7, 2) . '-' . substr($digits, 9, 2);
        }
        return trim($value);
    }
}

add_action('wp_head', function () {
    if (!is_singular('cemeteries')) {
        return;
    }

    $post_id = get_the_ID();
    $name = get_the_title($post_id);
    $url = get_permalink($post_id);
    $dataset_id = (string) get_post_meta($post_id, 'cemetery_dataset_id', true);
    list($dataset, $dataset_source) = mos_cemeteries_dataset_load();
    $dataset_found = false;
    $dataset_row = null;
    if ($dataset_id !== '' && isset($dataset[$dataset_id]) && is_array($dataset[$dataset_id])) {
        $dataset_found = true;
        $dataset_row = $dataset[$dataset_id];
    }

    $schema = [
        '@context' => 'https://schema.org',
        '@type' => 'Place',
        'additionalType' => 'https://schema.org/Cemetery',
        'name' => ($dataset_found && !empty($dataset_row['name']) && is_string($dataset_row['name'])) ? $dataset_row['name'] : $name,
        'url' => $url,
    ];

    if ($dataset_found) {
        $address = [];
        if (!empty($dataset_row['address']) && is_string($dataset_row['address'])) {
            $address['streetAddress'] = trim($dataset_row['address']);
        }
        if (!empty($dataset_row['city']) && is_string($dataset_row['city'])) {
            $address['addressLocality'] = trim($dataset_row['city']);
        }
        if (!empty($dataset_row['region']) && is_string($dataset_row['region'])) {
            $address['addressRegion'] = trim($dataset_row['region']);
        }
        if (!empty($address)) {
            $schema['address'] = array_merge(
                [
                    '@type' => 'PostalAddress',
                ],
                $address
            );
        }

        $dataset_contacts = isset($dataset_row['contacts']) ? (string) $dataset_row['contacts'] : '';
        $phone = mos_cemeteries_normalize_phone($dataset_contacts);
        if ($phone !== '') {
            $schema['telephone'] = $phone;
        }

        if (isset($dataset_row['lat'], $dataset_row['lon']) && is_numeric($dataset_row['lat']) && is_numeric($dataset_row['lon'])) {
            $schema['geo'] = [
                '@type' => 'GeoCoordinates',
                'latitude' => (float) $dataset_row['lat'],
                'longitude' => (float) $dataset_row['lon'],
            ];
        }

        if (!empty($dataset_row['workTime']) && is_string($dataset_row['workTime'])) {
            $schema['openingHours'] = trim($dataset_row['workTime']);
        }
    } elseif ($dataset_id !== '') {
        $schema['identifier'] = $dataset_id;
        $schema['description'] = 'dataset_id_not_found';
        if (isset($_GET['tdebug']) && $_GET['tdebug'] === '1') {
            $log_path = ABSPATH . 'wp-content/uploads/schema-cemetery.log';
            @file_put_contents(
                $log_path,
                '[' . date('c') . '] dataset_id_not_found post_id=' . $post_id . ' dataset_id=' . $dataset_id . PHP_EOL,
                FILE_APPEND
            );
        }
    } else {
        // Keep minimum schema-only fallback when meta is not assigned.
        $addr = get_post_meta($post_id, 'cemetery_address', true);
        if (is_string($addr) && $addr !== '') {
            $schema['address'] = [
                '@type' => 'PostalAddress',
                'streetAddress' => $addr,
                'addressCountry' => 'RU',
            ];
        }

        $phone = get_post_meta($post_id, 'cemetery_phone', true);
        if (is_string($phone) && $phone !== '') {
            $schema['telephone'] = $phone;
        }

        $lat = get_post_meta($post_id, 'cemetery_lat', true);
        $lng = get_post_meta($post_id, 'cemetery_lng', true);
        if ($lat !== '' && $lng !== '' && is_numeric($lat) && is_numeric($lng)) {
            $schema['geo'] = [
                '@type' => 'GeoCoordinates',
                'latitude' => (float) $lat,
                'longitude' => (float) $lng,
            ];
        }
    }

    if (isset($_GET['tdebug']) && $_GET['tdebug'] === '1') {
        echo "\n<!-- cemetery_dataset_id=" . esc_html($dataset_id !== '' ? $dataset_id : 'none') .
            "; dataset_found=" . ($dataset_found ? '1' : '0') .
            "; dataset_source=" . esc_html($dataset_source) .
            " -->\n";
    }

    echo "\n" . '<script type="application/ld+json">' .
        wp_json_encode($schema, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) .
        "\n</script>\n";
}, 30);
