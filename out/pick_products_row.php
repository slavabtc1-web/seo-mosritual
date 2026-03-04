<?php
$cats = ['pamyatniki','venki','groby','odezhda-dlya-usopshikh','kresty','ritualnyjj-tekstil'];
$out = [];
foreach ($cats as $slug) {
    $term = get_term_by('slug', $slug, 'product_cat');
    if (!$term || is_wp_error($term)) { continue; }
    $q = new WP_Query([
        'post_type' => 'product',
        'post_status' => 'publish',
        'posts_per_page' => 1,
        'orderby' => 'rand',
        'tax_query' => [[
            'taxonomy' => 'product_cat',
            'field' => 'slug',
            'terms' => [$slug],
        ]],
    ]);
    if (!$q->have_posts()) { wp_reset_postdata(); continue; }
    $q->the_post();
    $id = get_the_ID();
    $thumb_id = get_post_thumbnail_id($id);
    $img = $thumb_id ? wp_get_attachment_image_url($thumb_id, 'medium') : '';
    $price = get_post_meta($id, '_price', true);
    $out[] = [
        'category_slug' => $slug,
        'category_name' => $term->name,
        'id' => $id,
        'title' => get_the_title($id),
        'url' => get_permalink($id),
        'image' => $img,
        'price' => $price,
    ];
    wp_reset_postdata();
}
echo json_encode($out, JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES);
