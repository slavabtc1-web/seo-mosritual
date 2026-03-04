<?php
$updates = [
  1804 => ['slug' => 'morg-goroda-chekhov', 'title' => 'Морг города Чехов: адрес и порядок действий'],
  1807 => ['slug' => 'nii-nejjrokhirurgii-imeni-n-n-burdenko-ramn', 'title' => 'Морг НИИ нейрохирургии имени Н. Н. Бурденко РАМН: адрес и порядок действий'],
  1811 => ['slug' => 'nauchnyjj-centr-serdechno-sosudistojj-khirurgii-im-a-n-bakuleva', 'title' => 'Морг НЦ сердечно-сосудистой хирургии им. А. Н. Бакулева: адрес и порядок действий'],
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
