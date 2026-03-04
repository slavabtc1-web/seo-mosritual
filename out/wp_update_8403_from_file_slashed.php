<?php
$post_id = 8403;
$path = '/home/s/slavab1j/post_8403_after_cleanup.html';
$content = file_get_contents($path);
if ($content === false) {
    fwrite(STDERR, "READ_FAIL\n");
    exit(1);
}
$result = wp_update_post([
    'ID' => $post_id,
    'post_content' => wp_slash($content),
], true);
if (is_wp_error($result)) {
    fwrite(STDERR, "WP_ERROR: " . $result->get_error_message() . "\n");
    exit(1);
}
echo "UPDATED:$result\n";
