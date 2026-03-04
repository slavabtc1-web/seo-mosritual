<?php
$content_path = __DIR__ . '/post_8598_final_generated.html';
if (!file_exists($content_path)) {
    fwrite(STDERR, "Content file not found: {$content_path}\n");
    exit(1);
}

$content = file_get_contents($content_path);
$result = wp_update_post([
    'ID' => 8598,
    'post_content' => $content,
], true);

if (is_wp_error($result)) {
    fwrite(STDERR, "wp_update_post error: " . $result->get_error_message() . "\n");
    exit(1);
}

echo "updated_post_id={$result}\n";
