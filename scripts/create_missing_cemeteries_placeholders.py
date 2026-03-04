#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List


DEFAULT_INPUT_CSV = Path(r"c:\SEO\out\cemeteries_to_create_01032026.csv")
DEFAULT_SSH_KEY = Path(r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519")
DEFAULT_SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
DEFAULT_WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"

OUT_DIR = Path(r"c:\SEO\out")
PLAN_CSV = OUT_DIR / "cemeteries_creation_plan_01032026.csv"
RESULTS_TXT = OUT_DIR / "cemeteries_creation_results_01032026.txt"


RU_TO_LAT = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "е": "e",
    "ё": "e",
    "ж": "zh",
    "з": "z",
    "и": "i",
    "й": "j",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "kh",
    "ц": "c",
    "ч": "ch",
    "ш": "sh",
    "щ": "shh",
    "ъ": "",
    "ы": "y",
    "ь": "",
    "э": "e",
    "ю": "yu",
    "я": "ya",
}


def run_cmd(cmd: List[str]) -> str:
    proc = subprocess.run(
        cmd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return (proc.stdout or "").strip()


def run_ssh(ssh_key: Path, ssh_host: str, remote_cmd: str) -> str:
    return run_cmd(["ssh", "-i", str(ssh_key), ssh_host, remote_cmd])


def run_scp_upload(ssh_key: Path, local_path: Path, remote_spec: str) -> None:
    run_cmd(["scp", "-i", str(ssh_key), str(local_path), remote_spec])


def normalize_name(value: str) -> str:
    text = str(value or "").strip().lower().replace("ё", "е")
    text = re.sub(r"\s+", " ", text)
    return text


def slugify(title: str) -> str:
    text = normalize_name(title)
    out = []
    for ch in text:
        if ch in RU_TO_LAT:
            out.append(RU_TO_LAT[ch])
        elif ch.isascii() and ch.isalnum():
            out.append(ch)
        else:
            out.append("-")
    slug = "".join(out)
    slug = re.sub(r"[^a-z0-9-]+", "-", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    if not slug:
        slug = "kladbishhe"
    if "kladbishhe" not in slug:
        slug = f"{slug}-kladbishhe"
    return slug[:180].strip("-")


def read_titles_from_csv(path: Path) -> List[str]:
    titles: List[str] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = str(row.get("Название") or "").strip()
            if title:
                titles.append(title)
    return titles


def fetch_posts_by_type(
    ssh_key: Path,
    ssh_host: str,
    wp_root: str,
    post_type: str,
) -> List[Dict[str, str]]:
    raw = run_ssh(
        ssh_key,
        ssh_host,
        f"cd {wp_root} && wp post list --post_type={post_type} --post_status=any --fields=ID,post_title,post_name --format=json",
    )
    data = json.loads(raw or "[]")
    return data if isinstance(data, list) else []


def build_create_payload(input_titles: List[str], existing_posts: List[Dict[str, str]]) -> List[Dict[str, str]]:
    existing_slug_set = {str(p.get("post_name") or "").strip() for p in existing_posts}
    existing_name_norm_set = {normalize_name(str(p.get("post_title") or "")) for p in existing_posts}

    payload: List[Dict[str, str]] = []
    batch_name_seen = set()
    batch_slug_seen = set(existing_slug_set)

    for title in input_titles:
        n = normalize_name(title)
        if not n:
            continue
        if n in existing_name_norm_set:
            continue
        if n in batch_name_seen:
            continue
        batch_name_seen.add(n)

        base_slug = slugify(title)
        slug = base_slug
        idx = 2
        while slug in batch_slug_seen:
            slug = f"{base_slug}-{idx}"
            idx += 1
        batch_slug_seen.add(slug)
        payload.append({"title": title, "slug": slug})

    return payload


def build_create_payload_from_source(
    source_posts: List[Dict[str, str]],
    target_posts: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    target_slug_set = {str(p.get("post_name") or "").strip() for p in target_posts}
    target_name_norm_set = {normalize_name(str(p.get("post_title") or "")) for p in target_posts}

    payload: List[Dict[str, str]] = []
    seen_name = set()
    seen_slug = set(target_slug_set)

    for post in source_posts:
        title = str(post.get("post_title") or "").strip()
        slug = str(post.get("post_name") or "").strip()
        n = normalize_name(title)
        if not title or not slug or not n:
            continue
        if slug in target_slug_set:
            continue
        if n in target_name_norm_set:
            continue
        if n in seen_name:
            continue
        seen_name.add(n)

        final_slug = slug
        idx = 2
        while final_slug in seen_slug:
            final_slug = f"{slug}-{idx}"
            idx += 1
        seen_slug.add(final_slug)
        payload.append({"title": title, "slug": final_slug})
    return payload


def save_plan_csv(rows: List[Dict[str, str]]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with PLAN_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "slug"])
        writer.writeheader()
        writer.writerows(rows)


def build_remote_php_file(path: Path) -> None:
    php_code = r"""<?php
$jsonPath = '/home/s/slavab1j/cem_create_payload_01032026.json';
if (!file_exists($jsonPath)) {
    fwrite(STDERR, "Payload JSON not found\n");
    exit(1);
}
$payload = json_decode(file_get_contents($jsonPath), true);
if (!is_array($payload)) {
    fwrite(STDERR, "Invalid payload JSON\n");
    exit(1);
}

function cem_placeholder_content($title) {
    $desc = "Страница находится в подготовке. Актуальная информация по кладбищу будет добавлена в ближайшее время.";

    $infov2 = array(
        "name" => "acf/block-infov2",
        "data" => array(
            "block-title" => $title,
            "_block-title" => "field_64672495910e1",
            "image" => "",
            "_image" => "field_6466f837084d0",
            "desc" => $desc,
            "_desc" => "field_6466f846084d1"
        ),
        "align" => "wide",
        "mode" => "edit"
    );
    $layout = array(
        "name" => "acf/block-place-layout-2",
        "data" => array(),
        "align" => "wide",
        "mode" => "edit"
    );
    $form = array(
        "name" => "acf/block-form",
        "data" => array(
            "block-title" => "ДЛЯ ОСВОБОЖДЕНИЯ СЕМЬИ УМЕРШЕГО ОТ ТЯЖЕЛЫХ ЗАБОТ, ДОСТАТОЧНО ВЫЗВАТЬ РИТУАЛЬНОГО АГЕНТА НА ДОМ",
            "_block-title" => "field_646636bd05e90",
            "decsription" => "Мы не передаем контактную информацию третьим лицам",
            "_decsription" => "field_646636c505e91",
            "image" => "",
            "_image" => "field_646636d705e92",
            "switch" => "0",
            "_switch" => "field_64672c05d6dcf"
        ),
        "align" => "wide",
        "mode" => "edit"
    );
    $packages = array(
        "name" => "acf/block-packages",
        "data" => array(
            "link" => 29,
            "_link" => "field_6462050fb58b4"
        ),
        "align" => "wide",
        "mode" => "edit"
    );

    $services_html = '<section class="seo-services-links" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        . '<h3 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Сопутствующие ритуальные услуги</h3>'
        . '<p style="margin:0 0 12px; font-size:18px; line-height:1.5; color:#3f3f3f;">К этому кладбищу часто обращаются по сопутствующим услугам — собрали быстрые ссылки:</p>'
        . '<div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;">'
        . '<a href="https://mosritual.net/services/ritualnyjj-agent" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ритуальный агент</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        . '<a href="https://mosritual.net/services/ritual-transport" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ритуальный транспорт</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        . '<a href="https://mosritual.net/services/pakety-uslug" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Пакеты услуг</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        . '<a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Крематории Москвы</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        . '<a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Морги Москвы</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        . '<a href="https://mosritual.net/services/ustanovka-pamyatnika" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Установка памятника</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        . '</div><p style="margin:12px 0 0; font-size:16px; line-height:1.45; color:#6b6b6b;">Консультация по телефону: <a href="tel:+74952913351" style="color:#8f3f3a; font-weight:700; text-decoration:underline;">+7 495 291-33-51</a></p>'
        . '</section>';

    $cem_links_html = '<section class="seo-cemetery-links" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        . '<h3 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Полезные страницы по кладбищам</h3>'
        . '<p style="margin:0 0 12px; font-size:18px; line-height:1.5; color:#3f3f3f;">Смотрите также актуальную информацию по другим кладбищам Москвы и области:</p>'
        . '<div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;">'
        . '<a href="https://mosritual.net/cemeteries/khovanskoe-kladbishhe-zapadnoe/" style="display:block; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;">Хованское (Западное)</a>'
        . '<a href="https://mosritual.net/cemeteries/alabushevskoe-kladbishhe-5/" style="display:block; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;">Алабушевское кладбище</a>'
        . '<a href="https://mosritual.net/cemeteries/alekseevskoe-kladbishhe/" style="display:block; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;">Алексеевское кладбище</a>'
        . '<a href="https://mosritual.net/cemeteries/altufevskoe-kladbishhe/" style="display:block; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;">Алтуфьевское кладбище</a>'
        . '</div></section>';

    $content = '';
    $content .= '<!-- wp:acf/block-infov2 ' . wp_json_encode($infov2, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . ' /-->' . "\n\n";
    $content .= '<!-- wp:acf/block-place-layout-2 ' . wp_json_encode($layout, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . ' /-->' . "\n\n";
    $content .= '<!-- wp:acf/block-form ' . wp_json_encode($form, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . ' /-->' . "\n\n";
    $content .= '<!-- wp:acf/block-packages ' . wp_json_encode($packages, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . ' /-->' . "\n\n";
    $content .= "<!-- wp:html -->\n" . $services_html . "\n<!-- /wp:html -->\n\n";
    $content .= "<!-- wp:shortcode -->\n[seo_random_products_dynamic count=\"20\"]\n<!-- /wp:shortcode -->\n\n";
    $content .= "<!-- wp:html -->\n" . $cem_links_html . "\n<!-- /wp:html -->\n";
    return $content;
}

$created = 0;
$skipped = 0;
$errors = 0;

foreach ($payload as $row) {
    $title = trim((string)($row['title'] ?? ''));
    $slug = trim((string)($row['slug'] ?? ''));
    if ($title === '' || $slug === '') {
        continue;
    }

    $existing = get_page_by_path($slug, OBJECT, 'cemeteries');
    if ($existing) {
        $skipped++;
        echo "SKIP\t{$slug}\t{$existing->ID}\n";
        continue;
    }

    $postarr = array(
        'post_type' => 'cemeteries',
        'post_status' => 'publish',
        'post_title' => $title,
        'post_name' => $slug,
        'post_content' => cem_placeholder_content($title),
    );
    $post_id = wp_insert_post($postarr, true);
    if (is_wp_error($post_id)) {
        $errors++;
        echo "ERROR\t{$slug}\t" . $post_id->get_error_message() . "\n";
        continue;
    }

    $created++;
    echo "CREATED\t{$post_id}\t{$slug}\t{$title}\n";
}

echo "SUMMARY\tcreated={$created}\tskipped={$skipped}\terrors={$errors}\n";
"""
    path.write_text(php_code, encoding="utf-8")


def apply_payload(
    ssh_key: Path,
    ssh_host: str,
    wp_root: str,
    payload: List[Dict[str, str]],
) -> str:
    with tempfile.TemporaryDirectory() as td:
        temp_dir = Path(td)
        local_payload = temp_dir / "cem_create_payload.json"
        local_php = temp_dir / "create_cemeteries_placeholders.php"

        local_payload.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        build_remote_php_file(local_php)

        remote_payload = "/home/s/slavab1j/cem_create_payload_01032026.json"
        remote_php = "/home/s/slavab1j/create_cemeteries_placeholders_01032026.php"

        run_scp_upload(ssh_key, local_payload, f"{ssh_host}:{remote_payload}")
        run_scp_upload(ssh_key, local_php, f"{ssh_host}:{remote_php}")

        output = run_ssh(
            ssh_key,
            ssh_host,
            f"cd {wp_root} && wp eval-file {remote_php}",
        )
        return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-csv", default=str(DEFAULT_INPUT_CSV))
    parser.add_argument("--source-post-type", default="")
    parser.add_argument("--target-post-type", default="cemeteries")
    parser.add_argument("--ssh-key", default=str(DEFAULT_SSH_KEY))
    parser.add_argument("--ssh-host", default=DEFAULT_SSH_HOST)
    parser.add_argument("--wp-root", default=DEFAULT_WP_ROOT)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    input_csv = Path(args.input_csv)
    ssh_key = Path(args.ssh_key)

    target_posts = fetch_posts_by_type(ssh_key, args.ssh_host, args.wp_root, args.target_post_type)

    if args.source_post_type:
        source_posts = fetch_posts_by_type(ssh_key, args.ssh_host, args.wp_root, args.source_post_type)
        payload = build_create_payload_from_source(source_posts, target_posts)
        titles_count = len(source_posts)
    else:
        titles = read_titles_from_csv(input_csv)
        payload = build_create_payload(titles, target_posts)
        titles_count = len(titles)

    save_plan_csv(payload)

    print(f"INPUT_TITLES={titles_count}")
    print(f"EXISTING_POSTS={len(target_posts)}")
    print(f"TO_CREATE_PLAN={len(payload)}")
    print(f"PLAN_FILE={PLAN_CSV}")

    if not args.apply:
        return 0

    result = apply_payload(ssh_key, args.ssh_host, args.wp_root, payload)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_TXT.write_text(result + "\n", encoding="utf-8")
    print(f"RESULTS_FILE={RESULTS_TXT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
