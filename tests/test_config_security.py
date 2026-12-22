"""Security and configuration checks on the stack definition and demo data.

These run in CI without Docker. They test the files that control behaviour
(docker-compose.yml, litellm-config.yaml, test-data), not the docs about them.
"""

import ipaddress
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = yaml.safe_load((ROOT / "engine/docker-compose.yml").read_text(encoding="utf-8"))
LITELLM = yaml.safe_load((ROOT / "engine/litellm-config.yaml").read_text(encoding="utf-8"))
DATA = ROOT / "engine/test-data"

COMPROMISED_LITELLM = {"1.82.7", "1.82.8", "1.107.0"}
DOC_NETS = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]


def services():
    return COMPOSE["services"].items()


def test_every_published_port_binds_to_localhost():
    for name, svc in services():
        for port in svc.get("ports", []):
            assert str(port).startswith("127.0.0.1:"), f"{name} exposes {port} beyond localhost"


def test_no_rolling_image_tags():
    for name, svc in services():
        image = svc["image"]
        assert ":" in image.split("/")[-1] or "@sha256:" in image, f"{name} image has no tag: {image}"
        assert not re.search(r":(latest|main|main-latest)(@|$)", image), f"{name} uses a rolling tag: {image}"


def test_litellm_not_a_compromised_version():
    image = COMPOSE["services"]["litellm"]["image"]
    for bad in COMPROMISED_LITELLM:
        assert f"v{bad}" not in image and f":{bad}" not in image, f"LiteLLM {bad} is a known-compromised release"


def test_pii_callback_is_wired():
    assert "pii_filter.proxy_handler_instance" in LITELLM["litellm_settings"]["callbacks"]


def test_default_model_is_local():
    names = [m["model_name"] for m in LITELLM["model_list"]]
    assert names[0] == "local-llama"
    env = COMPOSE["services"]["open-webui"]["environment"]
    assert "AIOPS_BASE_MODEL=${AIOPS_BASE_MODEL:-local-llama}" in env


def test_no_secrets_in_example_env():
    text = (ROOT / "engine/.env.example").read_text(encoding="utf-8")
    assert not re.search(r"sk-ant-[A-Za-z0-9_-]{20,}", text)
    assert re.search(r"^ANTHROPIC_API_KEY=\s*$", text, re.M), "example must leave the API key blank"


def test_dataset_shape():
    counts = {d.name: len(list(d.glob("*.md"))) for d in DATA.iterdir() if d.is_dir()}
    assert counts == {"tickets": 20, "runbooks": 12, "knowledge": 8}, counts


def test_dataset_uses_documentation_ip_ranges_only():
    for f in DATA.rglob("*.md"):
        for ip in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", f.read_text(encoding="utf-8")):
            addr = ipaddress.ip_address(ip)
            assert any(addr in n for n in DOC_NETS), f"{f.name} uses non-documentation IP {ip}"


def test_dataset_uses_reserved_domain():
    for f in DATA.rglob("*.md"):
        for host in re.findall(r"[\w.-]+@([\w.-]+)|https?://([\w.-]+)", f.read_text(encoding="utf-8")):
            domain = next(h for h in host if h).rstrip(".")
            assert domain.endswith(".example"), f"{f.name} uses real-looking domain {domain}"


def test_only_the_pii_demo_ticket_holds_contact_details():
    phone = re.compile(r"\b555-\d{4}\b")
    holders = [f.name for f in DATA.rglob("*.md") if phone.search(f.read_text(encoding="utf-8"))]
    assert holders == ["TICK-2056.md"], holders
