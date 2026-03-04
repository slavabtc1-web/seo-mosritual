<?php
if ($argc < 3) {
    fwrite(STDERR, "Usage: php remote_wp_update_post_from_file.php <post_id> <content_file>\n");
    exit(1);
}

$post_id = (int)$argv[1];
$content_file = $argv[2];

if (!file_exists($content_file)) {
    fwrite(STDERR, "Content file not found: {$content_file}\n");
    exit(2);
}

require __DIR__ . '/mosritual.net/public_html/wp-load.php';

$content = file_get_contents($content_file);
if ($content === false) {
    fwrite(STDERR, "Cannot read content file: {$content_file}\n");
    exit(3);
}

$result = wp_update_post(array(
    'ID' => $post_id,
    'post_content' => $content,
), true);

if (is_wp_error($result)) {
    fwrite(STDERR, "wp_update_post error: " . $result->get_error_message() . "\n");
    exit(4);
}

echo "Updated post {$post_id}\n";
