<?php
$updates = [
  1774 => ['slug' => 'morg-goroda-shatura', 'title' => 'Морг города Шатура: адрес и порядок действий'],
  1782 => ['slug' => 'morg-goroda-kolomna', 'title' => 'Морг города Коломна: адрес и порядок действий'],
  1785 => ['slug' => 'morg-goroda-naro-fominsk', 'title' => 'Морг города Наро-Фоминск: адрес и порядок действий'],
];

foreach ($updates as $id => $row) {
  $title = $row['title'];
  $desc = $title . ': адрес, телефоны, порядок действий для родственников, документы и FAQ.';
  wp_update_post(['ID' => $id, 'post_title' => $title]);
  update_post_meta($id, 'rank_math_title', $title);
  update_post_meta($id, 'rank_math_description', $desc);
  update_post_meta($id, '_yoast_wpseo_title', $title);
  update_post_meta($id, '_yoast_wpseo_metadesc', $desc);
  update_post_meta($id, 'rank_math_canonical_url', 'https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/' . $row['slug'] . '/');
  echo "fixed {$row['slug']}\n";
}
