<?php
$updates = [
  1756 => ['slug' => 'morg-goroda-roshal', 'title' => 'Морг города Рошаль: адрес и порядок действий'],
  1760 => ['slug' => 'morg-goroda-ruza', 'title' => 'Морг города Руза: адрес и порядок действий'],
  1762 => ['slug' => 'morg-goroda-solnechnogorsk', 'title' => 'Морг города Солнечногорск: адрес и порядок действий'],
  1767 => ['slug' => 'morg-goroda-stupino', 'title' => 'Морг города Ступино: адрес и порядок действий'],
  1770 => ['slug' => 'morg-goroda-chernogolovka', 'title' => 'Морг города Черноголовка: адрес и порядок действий'],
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
