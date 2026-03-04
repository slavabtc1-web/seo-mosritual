<?php
/**
 * Dynamic SSR for /cemeteries/kladbishhe/ region/page landing URLs.
 */

if (!defined('ABSPATH')) {
    exit;
}

const CEM_SSR_POST_ID = 11059;
const CEM_SSR_PER_PAGE = 24;

function cem_ssr_normalize_text($value) {
    $text = is_string($value) ? trim($value) : '';
    $text = str_replace('ё', 'е', $text);
    $text = preg_replace('/\s+/u', ' ', $text);
    return function_exists('mb_strtolower') ? mb_strtolower($text, 'UTF-8') : strtolower($text);
}

function cem_ssr_valid_name($value) {
    if (!is_string($value)) {
        return false;
    }
    $name = trim($value);
    if (strlen($name) < 3) {
        return false;
    }
    $bad = array('true', 'false', 'null', 'none');
    return !in_array(cem_ssr_normalize_text($name), $bad, true);
}

function cem_ssr_route_url($lat, $lon) {
    return sprintf(
        'https://yandex.ru/maps/?rtext=~%s,%s&rtt=auto&z=15',
        rawurlencode((string) $lat),
        rawurlencode((string) $lon)
    );
}

function cem_ssr_render_card($item) {
    $name = esc_html((string) $item['name']);
    $region = esc_html((string) ($item['region'] ?: '—'));
    $type = esc_html((string) ($item['type'] ?: 'Кладбище'));
    $address = esc_html((string) ($item['address'] ?: '—'));
    $metro = esc_html((string) ($item['metro'] ?: '—'));
    $slug = sanitize_title((string) $item['slug']);
    $details = '<a class="cem-btn" href="/cemeteries/' . esc_attr($slug) . '/">Карточка кладбища</a>';
    $route = esc_url(cem_ssr_route_url($item['lat'], $item['lon']));

    return '<article class="cem-card">'
        . '<span class="cem-tag">' . $region . '</span>'
        . '<p><strong>Тип:</strong> ' . $type . '</p>'
        . '<h3 class="cem-card-title">' . $name . '</h3>'
        . '<p><strong>Адрес:</strong> ' . $address . '</p>'
        . '<p><strong>Метро/остановка:</strong> ' . $metro . '</p>'
        . '<div class="cem-actions">'
        . '<button type="button" data-focus-map="' . (int) $item['id'] . '" class="cem-primary">Показать на карте</button>'
        . $details
        . '<a class="cem-btn" target="_blank" rel="noopener noreferrer" href="' . $route . '">Маршрут в Яндекс Картах</a>'
        . '</div></article>';
}

function cem_ssr_extract_detail_map($html) {
    if (!preg_match('/const DETAIL_URLS = (\{.*?\});/su', $html, $m)) {
        return array();
    }
    $decoded = json_decode($m[1], true);
    return is_array($decoded) ? $decoded : array();
}

function cem_ssr_build_items($detail_map, $region_key, $page_num) {
    $dataset_path = ABSPATH . 'out/cemeteries_dataset.json';
    if (!is_readable($dataset_path)) {
        return array('items' => array(), 'total' => 0);
    }
    $raw = json_decode((string) file_get_contents($dataset_path), true);
    if (!is_array($raw)) {
        return array('items' => array(), 'total' => 0);
    }

    $region_map = array(
        'moskva' => 'Москва',
        'moskovskaya-oblast' => 'Московская область',
    );
    $region_label = isset($region_map[$region_key]) ? $region_map[$region_key] : '';
    $rows = array();

    foreach ($raw as $row) {
        if (!is_array($row) || !cem_ssr_valid_name($row['name'] ?? null)) {
            continue;
        }
        $lat = $row['lat'] ?? null;
        $lon = $row['lon'] ?? null;
        if (!is_numeric($lat) || !is_numeric($lon)) {
            continue;
        }
        $region = (string) ($row['region'] ?? '');
        if ($region_label !== '' && $region !== $region_label) {
            continue;
        }
        $normalized_name = cem_ssr_normalize_text((string) $row['name']);
        $slug = '';
        if (!empty($row['slug']) && is_string($row['slug'])) {
            $slug = sanitize_title($row['slug']);
        } elseif (isset($detail_map[$normalized_name]) && is_string($detail_map[$normalized_name])) {
            $slug = sanitize_title($detail_map[$normalized_name]);
        }
        if ($slug === '') {
            continue;
        }
        $rows[] = array(
            'id' => isset($row['id']) ? (int) $row['id'] : 0,
            'name' => (string) $row['name'],
            'region' => $region,
            'type' => (string) ($row['type'] ?? 'Кладбище'),
            'address' => (string) ($row['address'] ?? ''),
            'metro' => (string) ($row['metro'] ?? ''),
            'lat' => (float) $lat,
            'lon' => (float) $lon,
            'slug' => $slug,
            '_sort_name' => cem_ssr_normalize_text((string) $row['name']),
        );
    }

    usort($rows, static function ($a, $b) {
        return strcmp($a['_sort_name'], $b['_sort_name']);
    });

    $total = count($rows);
    $offset = max(0, ($page_num - 1) * CEM_SSR_PER_PAGE);
    $slice = array_slice($rows, $offset, CEM_SSR_PER_PAGE);
    return array('items' => $slice, 'total' => $total);
}

function cem_ssr_normalize_request_query() {
    $raw_query = array();
    $query_string = isset($_SERVER['QUERY_STRING']) ? (string) $_SERVER['QUERY_STRING'] : '';
    if ($query_string !== '') {
        parse_str($query_string, $raw_query);
    }
    if (!is_array($raw_query)) {
        $raw_query = array();
    }

    $allowed_keys = array('region', 'page');
    $keys = array_keys($raw_query);
    $unknown = array_values(array_diff($keys, $allowed_keys));

    $region_raw = isset($raw_query['region']) ? sanitize_text_field((string) $raw_query['region']) : '';
    $region = in_array($region_raw, array('moskva', 'moskovskaya-oblast'), true) ? $region_raw : '';
    if ($region_raw !== '' && $region === '') {
        $unknown[] = 'region_invalid';
    }

    $page = isset($raw_query['page']) ? max(1, (int) $raw_query['page']) : 1;
    $is_indexable = empty($unknown);

    $base = home_url('/cemeteries/kladbishhe/');
    $query = array();
    if ($region !== '') {
        $query['region'] = $region;
    }
    if ($page > 1) {
        $query['page'] = $page;
    }
    $canonical = $base . (!empty($query) ? ('?' . http_build_query($query)) : '');
    if (!$is_indexable) {
        $canonical = $base;
    }

    return array(
        'region' => $region,
        'page' => $page,
        'is_indexable' => $is_indexable,
        'canonical' => $canonical,
        'robots' => $is_indexable ? 'index, follow, max-snippet:-1, max-video-preview:-1, max-image-preview:large' : 'noindex,follow',
    );
}

function cem_ssr_set_active_filter_links($html, $region_key) {
    $active_region = $region_key !== '' ? $region_key : 'all';
    return preg_replace_callback(
        '/<a[^>]*data-region="([^"]+)"[^>]*>/iu',
        static function ($m) use ($active_region) {
            $tag = $m[0];
            $region = $m[1];
            $is_active = ($region === $active_region);
            if (preg_match('/class="([^"]*)"/i', $tag, $class_m)) {
                $classes = preg_split('/\s+/', trim($class_m[1]));
                $classes = array_values(array_filter($classes));
                $has_active = in_array('active', $classes, true);
                if ($is_active && !$has_active) {
                    $classes[] = 'active';
                }
                if (!$is_active && $has_active) {
                    $classes = array_values(array_diff($classes, array('active')));
                }
                $new_class = 'class="' . esc_attr(implode(' ', $classes)) . '"';
                return preg_replace('/class="[^"]*"/i', $new_class, $tag, 1);
            }
            return $is_active ? str_replace('<a ', '<a class="active" ', $tag) : $tag;
        },
        $html
    );
}

function cem_ssr_transform_catalog_output($html) {
    $q = cem_ssr_normalize_request_query();
    $region_titles = array(
        '' => 'Кладбища Москвы и Московской области',
        'moskva' => 'Кладбища Москвы',
        'moskovskaya-oblast' => 'Кладбища Московской области',
    );
    $h1 = $region_titles[$q['region']] ?? $region_titles[''];
    $detail_map = cem_ssr_extract_detail_map($html);
    $pack = cem_ssr_build_items($detail_map, $q['region'], $q['page']);
    $cards_html = '';
    foreach ($pack['items'] as $item) {
        $cards_html .= cem_ssr_render_card($item) . "\n";
    }
    $shown = count($pack['items']);
    $total = (int) $pack['total'];
    $result_meta = 'Показано: ' . $shown . ' из ' . $total;

    $region_note = 'Выбраны кладбища Москвы и Московской области без регионального ограничения.';
    if ($q['region'] === 'moskva') {
        $region_note = 'Показаны только кладбища Москвы. Для расширения выдачи вернитесь к общему каталогу.';
    } elseif ($q['region'] === 'moskovskaya-oblast') {
        $region_note = 'Показаны только кладбища Московской области. Для сравнения с Москвой откройте общий каталог.';
    }

    $html = preg_replace(
        '/(<div class="title-page">\s*<h1[^>]*>).*?(<\/h1>)/su',
        '$1' . esc_html($h1) . '$2',
        $html,
        1
    );
    $html = preg_replace(
        '/(<p[^>]*id="cemResultMeta"[^>]*>).*?(<\/p>)/su',
        '$1' . esc_html($result_meta) . '$2',
        $html,
        1
    );
    $html = preg_replace(
        '/(<section[^>]*id="cemCards"[^>]*>).*?(<\/section>)/su',
        "$1\n" . $cards_html . "$2",
        $html,
        1
    );
    $html = preg_replace(
        '/(<p[^>]*id="cemRegionNote"[^>]*>).*?(<\/p>)/su',
        '$1' . esc_html($region_note) . '$2',
        $html,
        1
    );
    $html = cem_ssr_set_active_filter_links($html, $q['region']);

    $canonical_tag = '<link rel="canonical" href="' . esc_url($q['canonical']) . '" />';
    if (preg_match('/<link\s+rel="canonical"[^>]*>/iu', $html)) {
        $html = preg_replace('/<link\s+rel="canonical"[^>]*>/iu', $canonical_tag, $html, 1);
    } else {
        $html = str_replace('</head>', $canonical_tag . "\n</head>", $html);
    }

    $robots_tag = '<meta name="robots" content="' . esc_attr($q['robots']) . '"/>';
    if (preg_match('/<meta\s+name="robots"[^>]*>/iu', $html)) {
        $html = preg_replace('/<meta\s+name="robots"[^>]*>/iu', $robots_tag, $html, 1);
    } else {
        $html = str_replace('</head>', $robots_tag . "\n</head>", $html);
    }

    // Preserve JavaScript syntax in inline scripts after WP content filters.
    $html = preg_replace_callback(
        '/<script\b[^>]*>(.*?)<\/script>/isu',
        static function ($m) {
            $body = html_entity_decode($m[1], ENT_QUOTES | ENT_HTML5, 'UTF-8');
            return str_replace($m[1], $body, $m[0]);
        },
        $html
    );

    return $html;
}

add_action('template_redirect', static function () {
    if (is_admin() || wp_doing_ajax()) {
        return;
    }
    if (!is_singular('cemeteries')) {
        return;
    }
    $post_id = get_queried_object_id();
    if ((int) $post_id !== CEM_SSR_POST_ID) {
        return;
    }
    ob_start('cem_ssr_transform_catalog_output');
}, 1);

add_filter('redirect_canonical', static function ($redirect_url, $requested_url) {
    if (is_admin()) {
        return $redirect_url;
    }
    $path = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';
    if (strpos($path, '/cemeteries/kladbishhe/') !== false && isset($_SERVER['QUERY_STRING']) && $_SERVER['QUERY_STRING'] !== '') {
        return false;
    }
    return $redirect_url;
}, 1, 2);

add_filter('request', static function ($query_vars) {
    $path = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';
    if (strpos($path, '/cemeteries/kladbishhe/') !== false && isset($_GET['page'])) {
        unset($query_vars['page']);
    }
    return $query_vars;
}, 1);

