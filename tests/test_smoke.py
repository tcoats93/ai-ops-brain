"""Smoke tests — verify basic project health."""

# RATIONALE:
# What: Minimal smoke tests to verify project files are valid Python and configs exist
# Why: Catches broken syntax and missing configs before any real work begins
# Tradeoffs: These are shallow checks, not functional tests — they verify structure, not behavior


def test_setup_demo_compiles():
    """Verify setup-demo.py is valid Python."""
    import py_compile

    py_compile.compile("engine/setup-demo.py", doraise=True)


def test_upload_script_compiles():
    """Verify upload-new-files.py is valid Python."""
    import py_compile

    py_compile.compile("engine/upload-new-files.py", doraise=True)


def test_pii_filter_compiles():
    """Verify pii_filter.py is valid Python."""
    import py_compile

    py_compile.compile("engine/pii_filter.py", doraise=True)


def test_docker_compose_exists():
    """Verify docker-compose.yml exists."""
    from pathlib import Path

    assert Path("engine/docker-compose.yml").exists(), "docker-compose.yml missing"


def test_data_classification_exists():
    """Verify data-classification.yaml exists."""
    from pathlib import Path

    assert Path("engine/data-classification.yaml").exists(), "data-classification.yaml missing"


def test_gitignore_excludes_env():
    """Verify .gitignore blocks .env files."""
    from pathlib import Path

    gitignore = Path(".gitignore").read_text()
    assert ".env" in gitignore, ".gitignore must exclude .env files"
