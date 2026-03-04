@echo off
REM Enrich dataset_patch with Yandex routing. Set YANDEX_ROUTING_API_KEY before run.
setlocal
cd /d "%~dp0..\.."
if not defined YANDEX_ROUTING_API_KEY (
  echo Warning: YANDEX_ROUTING_API_KEY not set. Set it for real API calls.
)
where python >nul 2>&1 && set PY=python
if not defined PY where py >nul 2>&1 && set PY=py
if not defined PY (
  echo Error: python or py not found in PATH.
  exit /b 1
)
"%PY%" docs\_cemeteries_data\enrich_patch_with_routes.py %*
endlocal
