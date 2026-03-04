from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "out"
REPORTS_DIR = ROOT_DIR / "reports"
BACKUPS_DIR = ROOT_DIR / "backups"
TEMPLATES_DIR = ROOT_DIR / "templates"

CEMETERIES_URLS_CSV = OUT_DIR / "cemeteries_urls.csv"
CEMETERIES_CREATION_PLAN_CSV = OUT_DIR / "cemeteries_creation_plan_01032026.csv"
PAGES_WITH_CONTENT_JSON = OUT_DIR / "pages_with_content.json"
PAGES_WITHOUT_CONTENT_JSON = OUT_DIR / "pages_without_content.json"
CHECKLIST_JSON = TEMPLATES_DIR / "cemeteries_checklist.json"

PASS2_JSON_DIR = OUT_DIR / "pass2_cemeteries_json"
PASS2_HTML_DIR = OUT_DIR / "pass2_cemeteries_html"
PASS2_FAQ_DIR = OUT_DIR / "pass2_cemeteries_faq"


@dataclass(frozen=True)
class RuntimeConfig:
    model: str
    api_key: str
    base_url: str
    max_remediation_attempts: int
    min_accept_score: int
    target_score: int
    site_base_url: str
    apply_cmd_template: str
    clear_cache_cmd_template: str


def load_runtime_config() -> RuntimeConfig:
    load_dotenv(ROOT_DIR / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("NEUROAPI_BASE_URL", "https://api.openai.com/v1").strip()
    model = "openai/gpt-4o"
    site_base_url = os.getenv("SITE_BASE_URL", "https://mosritual.net").strip().rstrip("/")
    max_remediation_attempts = int(os.getenv("MAX_REMEDIATION_ATTEMPTS", "3"))
    min_accept_score = int(os.getenv("MIN_ACCEPT_SCORE", "96"))
    target_score = int(os.getenv("TARGET_SCORE", "97"))
    apply_cmd_template = os.getenv(
        "CEMETERIES_APPLY_CMD",
        "py run_wp_apply_cemetery_generated.py --apply --slug {slug} --force",
    ).strip()
    clear_cache_cmd_template = os.getenv("CEMETERIES_CLEAR_CACHE_CMD", "").strip()
    return RuntimeConfig(
        model=model,
        api_key=api_key,
        base_url=base_url,
        max_remediation_attempts=max_remediation_attempts,
        min_accept_score=min_accept_score,
        target_score=target_score,
        site_base_url=site_base_url,
        apply_cmd_template=apply_cmd_template,
        clear_cache_cmd_template=clear_cache_cmd_template,
    )
