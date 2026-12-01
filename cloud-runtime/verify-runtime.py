"""Verify the actual locked Node/Python dependency bundle, without credentials."""
import argparse
import subprocess
import sys
from importlib.metadata import version

from native_bootstrap import pinned_driver


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-service", action="store_true")
    options = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("CLOUD_PYTHON_VERSION_MISMATCH")
    node = subprocess.check_output(["node", "--version"], text=True).strip()
    if not node.startswith("v24."):
        raise SystemExit("CLOUD_NODE_VERSION_MISMATCH")
    pinned_driver()
    if version("jsonschema") != "4.26.0":
        raise SystemExit("CLOUD_SCHEMA_VALIDATOR_VERSION_MISMATCH")
    if options.require_service:
        raise SystemExit("CLOUD_MCP_ENTRYPOINT_NOT_QUALIFIED")
    print("CLOUD_DEPENDENCY_BUNDLE_VERIFIED")


if __name__ == "__main__":
    main()
