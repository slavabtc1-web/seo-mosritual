#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


SSH_KEY = Path(r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519")
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_PLUGIN = f"{WP_ROOT}/wp-content/mu-plugins/seo-cemeteries-cluster-redirects.php"


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(
        cmd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return (proc.stdout or "").strip()


def run_ssh(command: str) -> str:
    return run_cmd(["ssh", "-i", str(SSH_KEY), SSH_HOST, command])


def run_scp_upload(local_path: Path, remote_path: str) -> None:
    run_cmd(["scp", "-i", str(SSH_KEY), str(local_path), f"{SSH_HOST}:{remote_path}"])


def build_plugin_php(path: Path) -> None:
    php = r"""<?php
/**
 * SEO Cemeteries Cluster Redirects
 *
 * Consolidates cemetery URLs into single SEO cluster:
 * - /cemeteries/<slug>/ is canonical
 * - legacy paths try exact /cemeteries/<slug>/ first, then fallback to hub
 */

if (!defined('ABSPATH')) {
    exit;
}

if (!function_exists('mr_cemeteries_cluster_target_url')) {
    function mr_cemeteries_cluster_target_url($slug) {
        $slug = sanitize_title((string) $slug);
        if ($slug === '') {
            return home_url('/cemeteries/kladbishhe/');
        }

        $variants = [$slug];

        // Common historical slug variants.
        if (strpos($slug, 'kladbishhe-') === 0) {
            $variants[] = preg_replace('#^kladbishhe-#', '', $slug);
        } else {
            $variants[] = 'kladbishhe-' . $slug;
        }
        if (substr($slug, -11) === '-kladbishhe') {
            $variants[] = preg_replace('#-kladbishhe$#', '', $slug);
        } else {
            $variants[] = $slug . '-kladbishhe';
        }

        $seen = [];
        foreach ($variants as $candidate) {
            if (!is_string($candidate) || $candidate === '' || isset($seen[$candidate])) {
                continue;
            }
            $seen[$candidate] = true;
            $post = get_page_by_path($candidate, OBJECT, 'cemeteries');
            if (!$post || $post->post_status !== 'publish') {
                continue;
            }
            $url = get_permalink($post->ID);
            if (is_string($url) && $url !== '') {
                return $url;
            }
        }

        // Fallback to stable cemetery hub page.
        return home_url('/cemeteries/kladbishhe/');
    }
}

if (!function_exists('mr_cemeteries_cluster_redirect')) {
    function mr_cemeteries_cluster_redirect() {
        if (is_admin()) {
            return;
        }
        if ((defined('REST_REQUEST') && REST_REQUEST) || wp_doing_ajax()) {
            return;
        }

        $request_uri = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';
        if ($request_uri === '') {
            return;
        }
        $path = (string) parse_url($request_uri, PHP_URL_PATH);
        $path = trim($path, '/');
        if ($path === '') {
            return;
        }

        // /cemeteries-for-order/<slug>/ legacy path.
        if (preg_match('#^cemeteries-for-order(?:/([^/]+))?/?$#i', $path, $m)) {
            $slug = isset($m[1]) ? (string) $m[1] : '';
            $target = mr_cemeteries_cluster_target_url($slug);
            if ($target) {
                wp_safe_redirect($target, 301);
                exit;
            }
        }

        // /poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/<slug>/ legacy path.
        if (preg_match('#^poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe(?:/([^/]+))?/?$#i', $path, $m)) {
            $slug = isset($m[1]) ? (string) $m[1] : '';
            $target = mr_cemeteries_cluster_target_url($slug);
            if ($target) {
                wp_safe_redirect($target, 301);
                exit;
            }
        }
    }
}

add_action('template_redirect', 'mr_cemeteries_cluster_redirect', 1);
"""
    path.write_text(php, encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        temp_dir = Path(td)
        local_plugin = temp_dir / "seo-cemeteries-cluster-redirects.php"
        build_plugin_php(local_plugin)
        run_scp_upload(local_plugin, REMOTE_PLUGIN)

    # Verify file exists and lint remotely.
    run_ssh(f"php -l {REMOTE_PLUGIN}")
    print(f"DEPLOYED_PLUGIN={REMOTE_PLUGIN}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
