<?php
/**
 * Plugin Name: AAA Title Debug (MU)
 * Description: Deep title debug logger for ?tdebug=1
 * Version: 4.2.0
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!function_exists('aaa_tdebug_enabled')) {
    function aaa_tdebug_enabled() {
        return isset($_GET['tdebug']) && (string) $_GET['tdebug'] === '1';
    }
}

if (!function_exists('aaa_tdebug_log_path')) {
    function aaa_tdebug_log_path() {
        return WP_CONTENT_DIR . '/uploads/debug-title.log';
    }
}

if (!function_exists('aaa_tdebug_state')) {
    function aaa_tdebug_state() {
        if (!isset($GLOBALS['aaa_tdebug_state']) || !is_array($GLOBALS['aaa_tdebug_state'])) {
            $GLOBALS['aaa_tdebug_state'] = array(
                'ok' => false,
                'bytes' => 0,
                'err' => '',
            );
        }
        return $GLOBALS['aaa_tdebug_state'];
    }
}

if (!function_exists('aaa_tdebug_write_line')) {
    function aaa_tdebug_write_line($line) {
        if (!aaa_tdebug_enabled()) {
            return false;
        }

        $path = aaa_tdebug_log_path();
        $dir = dirname($path);
        if (!is_dir($dir)) {
            @wp_mkdir_p($dir);
        }

        $state = aaa_tdebug_state();
        $written = @file_put_contents($path, $line . "\n", FILE_APPEND | LOCK_EX);
        if ($written === false) {
            $state['ok'] = false;
            $state['bytes'] = 0;
            $state['err'] = 'write_failed';
        } else {
            $state['ok'] = true;
            $state['bytes'] = (int) $written;
            $state['err'] = '';
        }
        $GLOBALS['aaa_tdebug_state'] = $state;
        return $written !== false;
    }
}

if (!function_exists('aaa_tdebug_callback_meta')) {
    function aaa_tdebug_callback_meta($callback) {
        $type = gettype($callback);
        $name = 'unknown';
        $origin = 'n/a';

        try {
            if ($callback instanceof Closure) {
                $type = 'closure';
                $name = 'Closure';
                $ref = new ReflectionFunction($callback);
                $origin = $ref->getFileName() . ':' . $ref->getStartLine();
            } elseif (is_string($callback)) {
                if (strpos($callback, '::') !== false) {
                    $type = 'static_method';
                    $name = $callback;
                    $parts = explode('::', $callback, 2);
                    $ref = new ReflectionMethod($parts[0], $parts[1]);
                    $origin = $ref->getFileName() . ':' . $ref->getStartLine();
                } else {
                    $type = 'function';
                    $name = $callback;
                    $ref = new ReflectionFunction($callback);
                    $origin = $ref->getFileName() . ':' . $ref->getStartLine();
                }
            } elseif (is_array($callback) && count($callback) === 2) {
                $target = $callback[0];
                $method = $callback[1];
                if (is_object($target)) {
                    $type = 'object_method';
                    $name = get_class($target) . '->' . $method;
                } else {
                    $type = 'class_method';
                    $name = (string) $target . '::' . $method;
                }
                $ref = new ReflectionMethod($target, $method);
                $origin = $ref->getFileName() . ':' . $ref->getStartLine();
            } elseif (is_object($callback) && method_exists($callback, '__invoke')) {
                $type = 'invokable_object';
                $name = get_class($callback) . '::__invoke';
                $ref = new ReflectionMethod($callback, '__invoke');
                $origin = $ref->getFileName() . ':' . $ref->getStartLine();
            }
        } catch (Throwable $e) {
            $origin = 'reflection_error:' . $e->getMessage();
        }

        return array(
            'type' => $type,
            'name' => $name,
            'origin' => $origin,
        );
    }
}

if (!function_exists('aaa_tdebug_dump_hook')) {
    function aaa_tdebug_dump_hook($hook_name) {
        if (!aaa_tdebug_enabled()) {
            return;
        }

        global $wp_filter;
        aaa_tdebug_write_line('--- HOOK DUMP START: ' . $hook_name . ' ---');

        $hook_obj = isset($wp_filter[$hook_name]) ? $wp_filter[$hook_name] : null;
        if ($hook_obj instanceof WP_Hook) {
            $callbacks = $hook_obj->callbacks;
        } elseif (is_array($hook_obj)) {
            $callbacks = $hook_obj;
        } else {
            $callbacks = array();
        }

        if (!is_array($callbacks) || empty($callbacks)) {
            aaa_tdebug_write_line('no_callbacks');
            aaa_tdebug_write_line('--- HOOK DUMP END: ' . $hook_name . ' ---');
            return;
        }

        foreach ($callbacks as $priority => $items) {
            if (!is_array($items)) {
                continue;
            }
            foreach ($items as $id => $entry) {
                $cb = isset($entry['function']) ? $entry['function'] : null;
                $meta = aaa_tdebug_callback_meta($cb);
                aaa_tdebug_write_line(
                    sprintf(
                        'hook=%s | prio=%s | id=%s | type=%s | name=%s | origin=%s',
                        $hook_name,
                        (string) $priority,
                        (string) $id,
                        $meta['type'],
                        $meta['name'],
                        $meta['origin']
                    )
                );
            }
        }

        aaa_tdebug_write_line('--- HOOK DUMP END: ' . $hook_name . ' ---');
    }
}

if (!function_exists('aaa_tdebug_dump_target_hooks')) {
    function aaa_tdebug_dump_target_hooks() {
        if (!aaa_tdebug_enabled()) {
            return;
        }
        aaa_tdebug_dump_hook('pre_get_document_title');
        aaa_tdebug_dump_hook('document_title_parts');
        aaa_tdebug_dump_hook('rank_math/frontend/title');
    }
}

if (!function_exists('aaa_tdebug_maybe_remove_rank_math_title_filter')) {
    function aaa_tdebug_maybe_remove_rank_math_title_filter() {
        if (!aaa_tdebug_enabled()) {
            return;
        }

        global $wp_filter;
        $hook_name = 'pre_get_document_title';
        $hook_obj = isset($wp_filter[$hook_name]) ? $wp_filter[$hook_name] : null;
        if ($hook_obj instanceof WP_Hook) {
            $callbacks = $hook_obj->callbacks;
        } elseif (is_array($hook_obj)) {
            $callbacks = $hook_obj;
        } else {
            $callbacks = array();
        }

        $removed = 0;
        $details = array();
        foreach ($callbacks as $priority => $group) {
            if (!is_array($group)) {
                continue;
            }
            foreach ($group as $id => $data) {
                if (!isset($data['function']) || !is_array($data['function']) || count($data['function']) !== 2) {
                    continue;
                }

                $target = $data['function'][0];
                $method = $data['function'][1];
                if (!is_object($target) || !is_string($method) || $method !== 'title') {
                    continue;
                }
                if (!is_a($target, 'RankMath\\Frontend\\Head')) {
                    continue;
                }

                $meta = aaa_tdebug_callback_meta($data['function']);
                if (remove_filter($hook_name, array($target, 'title'), (int) $priority)) {
                    $removed++;
                    $details[] = sprintf(
                        '%s:%s:%s',
                        (string) $priority,
                        (string) $id,
                        $meta['origin']
                    );
                }
            }
        }

        aaa_tdebug_write_line(
            sprintf(
                '[RM_REMOVE] removed=%d details=%s',
                $removed,
                $details ? implode(',', $details) : 'none'
            )
        );
    }
}

if (!function_exists('aaa_tdebug_log_page_context')) {
    function aaa_tdebug_log_page_context() {
        if (!aaa_tdebug_enabled()) {
            return;
        }

        $q_obj = function_exists('get_queried_object_id') ? (int) get_queried_object_id() : 0;
        $the_id = function_exists('get_the_ID') ? (int) get_the_ID() : 0;
        $is_singular = function_exists('is_singular') ? (is_singular() ? 1 : 0) : 0;
        $post_type = function_exists('get_post_type') ? (string) get_post_type($q_obj) : '';
        $uri = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';

        aaa_tdebug_write_line(
            sprintf(
                '[CTX] uri=%s | is_singular=%d | post_type=%s | queried_object_id=%d | get_the_ID=%d',
                $uri,
                $is_singular,
                $post_type,
                $q_obj,
                $the_id
            )
        );
    }
}

if (!function_exists('aaa_tdebug_pre_get_title_early')) {
    function aaa_tdebug_pre_get_title_early($title) {
        if (aaa_tdebug_enabled()) {
            aaa_tdebug_write_line('[pre_get_document_title][early] ' . wp_json_encode($title));
        }
        return $title;
    }
}

if (!function_exists('aaa_tdebug_pre_get_title_late')) {
    function aaa_tdebug_pre_get_title_late($title) {
        if (aaa_tdebug_enabled()) {
            aaa_tdebug_write_line('[pre_get_document_title][late] ' . wp_json_encode($title));
        }
        return $title;
    }
}

if (!function_exists('aaa_tdebug_parts_early')) {
    function aaa_tdebug_parts_early($parts) {
        if (aaa_tdebug_enabled()) {
            aaa_tdebug_write_line('[document_title_parts][early] ' . wp_json_encode($parts));
        }
        return $parts;
    }
}

if (!function_exists('aaa_tdebug_parts_late')) {
    function aaa_tdebug_parts_late($parts) {
        if (aaa_tdebug_enabled()) {
            aaa_tdebug_write_line('[document_title_parts][late] ' . wp_json_encode($parts));
        }
        return $parts;
    }
}

if (!function_exists('aaa_tdebug_rank_math_title_early')) {
    function aaa_tdebug_rank_math_title_early($title) {
        if (aaa_tdebug_enabled()) {
            aaa_tdebug_write_line('[rank_math/frontend/title][early] ' . wp_json_encode($title));
        }
        return $title;
    }
}

if (!function_exists('aaa_tdebug_rank_math_title_late')) {
    function aaa_tdebug_rank_math_title_late($title) {
        if (aaa_tdebug_enabled()) {
            aaa_tdebug_write_line('[rank_math/frontend/title][late] ' . wp_json_encode($title));
        }
        return $title;
    }
}

if (!function_exists('aaa_tdebug_bootstrap')) {
    function aaa_tdebug_bootstrap() {
        if (!aaa_tdebug_enabled()) {
            return;
        }

        aaa_tdebug_write_line('');
        aaa_tdebug_write_line('===== TDEBUG START ' . gmdate('c') . ' =====');
        aaa_tdebug_write_line('[PATH] ' . aaa_tdebug_log_path());
        aaa_tdebug_log_page_context();
    }
}

if (!function_exists('aaa_tdebug_log_final_title')) {
    function aaa_tdebug_log_final_title() {
        if (!aaa_tdebug_enabled()) {
            return;
        }
        if (function_exists('wp_get_document_title')) {
            aaa_tdebug_write_line('[final] wp_get_document_title=' . wp_json_encode(wp_get_document_title()));
        }
    }
}

if (!function_exists('aaa_tdebug_send_headers')) {
    function aaa_tdebug_send_headers() {
        if (!aaa_tdebug_enabled()) {
            return;
        }
        $state = aaa_tdebug_state();
        header('X-Tdebug: 1');
        header('X-Tdebug-Path: ' . aaa_tdebug_log_path());
        header('X-Tdebug-Write: ' . ($state['ok'] ? 'ok' : 'fail'));
        header('X-Tdebug-Bytes: ' . (int) $state['bytes']);
    }
}

add_action('init', 'aaa_tdebug_bootstrap', 1);
add_action('wp', 'aaa_tdebug_log_page_context', 1);
add_action('wp', 'aaa_tdebug_maybe_remove_rank_math_title_filter', 900);
add_action('wp', 'aaa_tdebug_dump_target_hooks', 999);
add_action('wp_head', 'aaa_tdebug_log_final_title', 1);
add_action('send_headers', 'aaa_tdebug_send_headers', 1);

add_filter('pre_get_document_title', 'aaa_tdebug_pre_get_title_early', -999);
add_filter('pre_get_document_title', 'aaa_tdebug_pre_get_title_late', 999);
add_filter('document_title_parts', 'aaa_tdebug_parts_early', -999);
add_filter('document_title_parts', 'aaa_tdebug_parts_late', 999);
add_filter('rank_math/frontend/title', 'aaa_tdebug_rank_math_title_early', -999);
add_filter('rank_math/frontend/title', 'aaa_tdebug_rank_math_title_late', 999);
