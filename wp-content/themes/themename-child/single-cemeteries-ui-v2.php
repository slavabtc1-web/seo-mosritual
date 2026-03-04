<?php
/**
 * Cemeteries UI v2 (flagged): stable layout independent of post_content.
 *
 * Enable with:
 * - ?cemui=1
 * - or define('CEMETERY_UI_V2', true) in wp-config.php (or similar bootstrap).
 */

get_header();

$post_id = get_the_ID();
$dataset_id = (string) get_post_meta($post_id, 'cemetery_dataset_id', true);
list($dataset, $dataset_source) = function_exists('mos_cemeteries_dataset_load') ? mos_cemeteries_dataset_load() : [[], 'none'];
$row = (is_array($dataset) && $dataset_id !== '' && isset($dataset[$dataset_id]) && is_array($dataset[$dataset_id])) ? $dataset[$dataset_id] : null;

$name = ($row && !empty($row['name']) && is_string($row['name'])) ? $row['name'] : get_the_title($post_id);
$address = ($row && !empty($row['address']) && is_string($row['address'])) ? trim($row['address']) : '';
$city = ($row && !empty($row['city']) && is_string($row['city'])) ? trim($row['city']) : '';
$region = ($row && !empty($row['region']) && is_string($row['region'])) ? trim($row['region']) : '';
$work_time = ($row && !empty($row['workTime']) && is_string($row['workTime'])) ? trim($row['workTime']) : '';
$contacts_raw = ($row && isset($row['contacts'])) ? (string) $row['contacts'] : '';
$phone = function_exists('mos_cemeteries_normalize_phone') ? mos_cemeteries_normalize_phone($contacts_raw) : $contacts_raw;
$lat = ($row && isset($row['lat']) && is_numeric($row['lat'])) ? (float) $row['lat'] : null;
$lon = ($row && isset($row['lon']) && is_numeric($row['lon'])) ? (float) $row['lon'] : null;
$metro = ($row && !empty($row['metro']) && is_string($row['metro'])) ? trim($row['metro']) : '';
$metro_times = ($row && !empty($row['metroTimes']) && is_string($row['metroTimes'])) ? trim($row['metroTimes']) : '';

$raw_content = (string) get_post_field('post_content', $post_id);

if (!function_exists('mos_ui2_extract_section_html')) {
    function mos_ui2_extract_section_html($html, $class) {
        if (!is_string($html) || $html === '') {
            return '';
        }
        $pattern = '#<section\\s+class=\"' . preg_quote($class, '#') . '\"[^>]*>.*?</section>#si';
        if (preg_match($pattern, $html, $m)) {
            return (string) $m[0];
        }
        return '';
    }
}

if (!function_exists('mos_ui2_extract_faq_html')) {
    function mos_ui2_extract_faq_html($html) {
        $out = mos_ui2_extract_section_html($html, 'seo-faq-bottom');
        if ($out !== '' && (strpos($out, 'Ð') !== false || strpos($out, 'Ñ') !== false)) {
            return '';
        }
        return $out;
    }
}

if (!function_exists('mos_ui2_extract_has_content')) {
    function mos_ui2_extract_has_content($html) {
        if (!is_string($html) || trim($html) === '') {
            return false;
        }
        $txt = trim(wp_strip_all_tags($html));
        return $txt !== '';
    }
}

$services_links_html = mos_ui2_extract_section_html($raw_content, 'seo-services-links');
$faq_html = mos_ui2_extract_faq_html($raw_content);
$products_html = (string) do_shortcode('[seo_random_products_dynamic count="20"]');

$has_geo = ($lat !== null && $lon !== null);
$has_unique_facts = ($address !== '' || $city !== '' || $region !== '' || $work_time !== '' || $has_geo || $metro !== '');
$faq_has_content = mos_ui2_extract_has_content($faq_html);

$info_cards = [];
if ($address !== '') {
    $info_cards[] = [
        'title' => 'Адрес',
        'value' => $address,
    ];
}
if ($work_time !== '') {
    $info_cards[] = [
        'title' => 'Часы работы',
        'value' => $work_time,
    ];
}
if ($has_geo) {
    $info_cards[] = [
        'title' => 'Координаты',
        'value' => $lat . ', ' . $lon,
    ];
}
if ($phone !== '') {
    $info_cards[] = [
        'title' => 'Телефон',
        'value' => '<a href="tel:' . esc_attr(preg_replace('/\\D+/', '', $phone)) . '">' . esc_html($phone) . '</a>',
        'is_html' => true,
    ];
}
if ($metro !== '') {
    $metro_value = $metro;
    if ($metro_times !== '') {
        $metro_value .= ' (' . $metro_times . ')';
    }
    $info_cards[] = [
        'title' => 'Метро',
        'value' => $metro_value,
    ];
}

/*
 * Commerce scope (explicit):
 * - seo-services-links (services CTA block from post_content)
 * - [seo_random_products_dynamic] shortcode products block
 */
$has_commerce = (mos_ui2_extract_has_content($services_links_html) || mos_ui2_extract_has_content($products_html));

if (!$has_commerce) {
    // Keep empty anchor only (no visual gap).
    $services_links_html = '';
}

if (!$faq_has_content) {
    $faq_html = '';
}

if (!$has_unique_facts) {
    $unique_facts_placeholder = true;
} else {
    $unique_facts_placeholder = false;
}

if ($city !== '' || $region !== '') {
    $geo_text = trim($city . ($city !== '' && $region !== '' ? ', ' : '') . $region);
    if ($geo_text !== '') {
        $info_cards[] = [
            'title' => 'Регион',
            'value' => $geo_text,
        ];
    }
}

?>

<main class="cemetery-ui-v2">
  <div class="cemetery-container">
    <header class="cemetery-hero">
      <h1 class="cemetery-h1"><?php echo esc_html($name); ?></h1>
      <?php if (isset($_GET['tdebug']) && (string) $_GET['tdebug'] === '1') : ?>
        <div class="cemetery-debug">
          <?php echo esc_html('cemetery_dataset_id=' . ($dataset_id !== '' ? $dataset_id : 'none') . '; dataset_source=' . $dataset_source); ?>
        </div>
      <?php endif; ?>
    </header>

    <?php if (!empty($info_cards)) : ?>
    <section class="cemetery-section">
      <h2 class="cemetery-section-title">Справка</h2>
      <div class="cemetery-grid">
        <?php foreach ($info_cards as $card) : ?>
        <div class="cemetery-card cemetery-card-compact">
          <h3 class="cemetery-card-title"><?php echo esc_html($card['title']); ?></h3>
          <?php if (!empty($card['is_html'])) : ?>
            <p class="cemetery-card-value"><?php echo $card['value']; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?></p>
          <?php else : ?>
            <p class="cemetery-card-value"><?php echo esc_html($card['value']); ?></p>
          <?php endif; ?>
        </div>
        <?php endforeach; ?>
      </div>
    </section>
    <?php endif; ?>

    <section class="cemetery-section">
      <div class="cemetery-card">
        <h2 class="cemetery-h2">Как добраться</h2>
        <p class="cemetery-muted">Маршруты и время в пути будут добавлены после заполнения координат.</p>
      </div>
    </section>

    <?php if ($has_geo) : ?>
    <section class="cemetery-section">
      <div class="cemetery-card">
        <h2 class="cemetery-h2">Карта и координаты</h2>
        <p class="cemetery-muted">Координаты: <?php echo esc_html($lat . ', ' . $lon); ?></p>
        <p class="cemetery-map-cta">
          <a class="cemetery-link cemetery-map-link" target="_blank" rel="noopener" href="<?php echo esc_url('https://yandex.ru/maps/?pt=' . $lon . ',' . $lat . '&z=16&l=map'); ?>">Открыть на карте</a>
        </p>
      </div>
    </section>
    <?php endif; ?>

    <div id="cemetery-unique-facts" class="cemetery-anchor"></div>
    <?php if ($has_unique_facts) : ?>
      <section class="cemetery-section">
        <div class="cemetery-card">
          <h2 class="cemetery-h2">Уникальные факты</h2>
          <ul class="cemetery-kv">
            <?php if ($address !== '') : ?><li>Объект привязан к адресу в dataset.</li><?php endif; ?>
            <?php if ($has_geo) : ?><li>Координаты добавлены и готовы для маршрутов.</li><?php endif; ?>
            <?php if ($work_time !== '') : ?><li>Режим работы указан в данных страницы.</li><?php endif; ?>
            <?php if ($metro !== '') : ?><li>Указана информация по доступности от метро.</li><?php endif; ?>
          </ul>
        </div>
      </section>
    <?php elseif ($unique_facts_placeholder) : ?>
      <section class="cemetery-section cemetery-section-compact">
        <div class="cemetery-card cemetery-card-compact">
          <p class="cemetery-muted">Раздел фактов в подготовке.</p>
        </div>
      </section>
    <?php endif; ?>

    <div id="cemetery-faq" class="cemetery-anchor"></div>
    <?php if ($faq_html !== '') : ?>
      <section class="cemetery-section">
        <div class="cemetery-card">
          <h2 class="cemetery-h2">FAQ</h2>
          <?php echo $faq_html; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>
        </div>
      </section>
    <?php endif; ?>

    <div id="cemetery-commerce" class="cemetery-anchor"></div>
    <?php if ($has_commerce) : ?>
    <section class="cemetery-section">
      <details class="commerce-collapsible">
        <summary class="commerce-summary">
          <span class="commerce-title">Сопутствующие услуги и товары</span>
          <span class="commerce-cta">Открыть</span>
        </summary>
        <div class="commerce-body">
          <?php if ($services_links_html !== '') : ?>
            <?php echo $services_links_html; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>
          <?php endif; ?>

          <?php if (mos_ui2_extract_has_content($products_html)) : ?>
          <div class="cemetery-products">
            <?php echo $products_html; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>
          </div>
          <?php endif; ?>
        </div>
      </details>
    </section>
    <?php endif; ?>
  </div>
</main>

<?php
get_footer();
?>
