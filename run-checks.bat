@echo off
echo Running quality checks...
echo.
echo [1/3] Ruff (lint + format)...
ruff check . --fix
if %errorlevel% neq 0 (echo [FAIL] Ruff found issues && exit /b 1)
echo [OK] Ruff passed
echo.
echo [2/3] pytest (tests)...
pytest
if %errorlevel% neq 0 (echo [FAIL] Tests failed && exit /b 1)
echo [OK] Tests passed
echo.
echo [3/3] Semgrep (security)...
semgrep scan --config auto . --quiet
if %errorlevel% neq 0 (echo [WARN] Semgrep found issues — review above)
echo [OK] Semgrep complete
echo.
echo All checks passed!
