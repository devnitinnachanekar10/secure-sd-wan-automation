import argparse
import json
import os
import sys
from pathlib import Path
import yaml

try:
    from jinja2 import Environment, FileSystemLoader
except ImportError:
    print("Missing dependency: pip install pyyaml jinja2 paramiko", file=sys.stderr)
    sys.exit(1)


def load_spec(spec_path: Path) -> dict:
    with spec_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def find_branch(spec: dict, branch_name: str) -> dict:
    for b in spec.get("branches", []):
        if b.get("name") == branch_name:
            return b
    raise ValueError(f"Branch '{branch_name}' not found in specification.")


def render_config(spec: dict, branch: dict, template_dir: Path, template_name: str) -> str:
    policy_name = branch["policy"]
    policies = spec.get("policies", {})
    if policy_name not in policies:
        raise ValueError(f"Policy '{policy_name}' not defined under 'policies'.")

    env = Environment(loader=FileSystemLoader(str(template_dir)), trim_blocks=True, lstrip_blocks=True)
    template = env.get_template(template_name)
    return template.render(
        controller=spec["controller"],
        hub=spec["hub"],
        policy=policies[policy_name],
        branch=branch,
    )


def apply_via_ssh(branch: dict, rendered_script: str, ssh_key: str | None, password: str | None) -> None:
    import paramiko

    host = branch["mgmt_ip"]
    user = branch.get("ssh_user", "ubuntu")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        hostname=host,
        username=user,
        key_filename=ssh_key,
        password=password,
        timeout=10,
    )

    try:
        remote_path = "/tmp/apply_sdwan_branch.sh"
        sftp = client.open_sftp()
        with sftp.file(remote_path, "w") as remote_file:
            remote_file.write(rendered_script)
        sftp.chmod(remote_path, 0o755)
        sftp.close()

        cmd = f"sudo bash {remote_path} && cat /etc/sdwan/assigned_policy.json"
        stdin, stdout, stderr = client.exec_command(cmd)
        exit_code = stdout.channel.recv_exit_status()
        out = stdout.read().decode("utf-8", errors="replace")
        err = stderr.read().decode("utf-8", errors="replace")

        if out:
            print(out)
        if err:
            print(err, file=sys.stderr)
        if exit_code != 0:
            raise RuntimeError(f"Remote provisioning failed with exit code {exit_code}")
    finally:
        client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Automate SD-WAN branch onboarding and policy assignment.")
    parser.add_argument("--spec", default="branches.yaml", help="Path to branches YAML file")
    parser.add_argument("--branch", required=True, help="Target branch name (e.g., br3-edge)")
    parser.add_argument("--out-dir", default="generated_configs", help="Directory to save rendered configs")
    parser.add_argument("--dry-run", action="store_true", help="Render and save config without connecting over SSH")
    parser.add_argument("--ssh-key", default=None, help="Path to SSH private key")
    parser.add_argument("--password", default=None, help="SSH password (or set SDWAN_SSH_PASS env var)")
    args = parser.parse_args()

    spec = load_spec(Path(args.spec))
    branch = find_branch(spec, args.branch)
    rendered = render_config(spec, branch, Path("."), "branch_config.j2")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{args.branch}.sh"
    out_file.write_text(rendered, encoding="utf-8")
    print(f"[OK] Rendered configuration written to {out_file}")

    if args.dry_run:
        print("[DRY-RUN] Skipping SSH push. Policy summary:")
        print(json.dumps({"branch": args.branch, "policy": branch["policy"]}, indent=2))
        return

    password = args.password or os.environ.get("SDWAN_SSH_PASS")
    print(f"[INFO] Onboarding {args.branch} ({branch['mgmt_ip']}) with policy '{branch['policy']}'...")
    apply_via_ssh(branch, rendered, args.ssh_key, password)
    print(f"[SUCCESS] {args.branch} provisioned and verified.")


if __name__ == "__main__":
    main()