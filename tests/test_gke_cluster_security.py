import ipaddress
import re
import shutil
import subprocess
from pathlib import Path

import hcl2
import pytest

GCP_DIR = Path(__file__).resolve().parent.parent / "terraform" / "gcp"
VAR_REF = re.compile(r"^\$\{var\.([A-Za-z0-9_-]+)\}$")


def _load(name):
    with open(GCP_DIR / name) as f:
        return hcl2.load(f)


def _cluster():
    for block in _load("gke.tf")["resource"]:
        cluster = block.get("google_container_cluster", {}).get("workload_cluster")
        if cluster:
            return cluster
    raise AssertionError("google_container_cluster.workload_cluster not found")


def _variable_default(name):
    for block in _load("variables.tf")["variable"]:
        if name in block:
            return block[name]["default"]
    raise AssertionError(f"variable {name} has no default")


def _resolve(value):
    match = VAR_REF.match(value)
    return _variable_default(match.group(1)) if match else value


def test_legacy_abac_disabled():
    assert _cluster().get("enable_legacy_abac", False) is False


def test_logging_and_monitoring_enabled():
    cluster = _cluster()
    assert cluster.get("logging_service", "none") == "logging.googleapis.com/kubernetes"
    assert cluster.get("monitoring_service", "none") == "monitoring.googleapis.com/kubernetes"


def test_control_plane_not_open_to_internet():
    configs = _cluster().get("master_authorized_networks_config")
    assert configs, "master_authorized_networks_config must be set"
    cidr_blocks = configs[0].get("cidr_blocks")
    assert cidr_blocks, "at least one trusted CIDR block is required"
    for block in cidr_blocks:
        network = ipaddress.ip_network(_resolve(block["cidr_block"]))
        assert network.prefixlen > 0, f"{network} exposes the control plane to the internet"
        assert network.is_private, f"{network} is not a private range"


def _plan_with_cidr(tmp_path, cidr):
    shutil.copy(GCP_DIR / "variables.tf", tmp_path)
    subprocess.run(["terraform", "init", "-input=false", "-no-color"], cwd=tmp_path, check=True, capture_output=True)
    return subprocess.run(
        [
            "terraform", "plan", "-input=false", "-no-color", "-lock=false",
            "-var", "credentials_path=unused", "-var", "project=unused",
            "-var", f"gke_master_authorized_cidr={cidr}",
        ],
        capture_output=True, text=True, cwd=tmp_path, timeout=120,
    )


@pytest.mark.skipif(shutil.which("terraform") is None, reason="terraform CLI not installed")
@pytest.mark.parametrize("cidr", ["0.0.0.0/0", "::/0", "not-a-cidr", "10.0.0.0", "10.0.0.5/24", "fd00::/64"])
def test_control_plane_cidr_override_rejects_world_and_invalid(tmp_path, cidr):
    result = _plan_with_cidr(tmp_path, cidr)
    assert result.returncode != 0
    assert "IPv4 network CIDR other than 0.0.0.0/0" in " ".join(result.stderr.split())


@pytest.mark.skipif(shutil.which("terraform") is None, reason="terraform CLI not installed")
def test_control_plane_cidr_override_accepts_trusted_range(tmp_path):
    result = _plan_with_cidr(tmp_path, "192.168.10.0/24")
    assert result.returncode == 0, result.stderr
