@echo off
REM Enrich dataset_patch from WP post_content (override-wp-*). Dry-run by default; use --apply to write.
setlocal
cd /d "%~dp0..\.."
where python >nul 2>&1 && set PY=python
if not defined PY where python3 >nul 2>&1 && set PY=python3
if not defined PY where py >nul 2>&1 && set PY=py
if not defined PY (
  echo Error: python not found in PATH.
  exit /b 1
)
"%PY%" docs\_cemeteries_data\enrich_patch_from_wp_content.py %*
endlocal
