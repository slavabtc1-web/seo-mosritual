<?php
if (!isset($args[0]) || !isset($args[1])) {
    WP_CLI::error('Usage: wp eval-file remote_wp_eval_update_post_from_file.php <post_id> <content_file>');
}

$post_id = (int) $args[0];
$content_file = $args[1];

if (!file_exists($content_file)) {
    WP_CLI::error("Content file not found: {$content_file}");
}

$content = file_get_contents($content_file);
if ($content === false) {
    WP_CLI::error("Cannot read content file: {$content_file}");
}

$result = wp_update_post(array(
    'ID' => $post_id,
    // wp_update_post unslashes input; pre-slash to preserve JSON escapes like \u003c in block comments.
    'post_content' => wp_slash($content),
), true);

if (is_wp_error($result)) {
    WP_CLI::error($result->get_error_message());
}

WP_CLI::success("Updated post {$post_id}");
