# Secure SD-WAN Overlay — Automated Branch Onboarding, IPsec & Path Testing

An SD-WAN lab project demonstrating automated branch configuration generation with Python and Jinja2, branch policy enforcement, **strongSwan (`swanctl`) IPsec encryption** configuration, and **Linux `tc netem` link degradation testing** on Ubuntu Server (`br3-edge` / `vtep1`).

## Lab Architecture & Components

- **Topology:** 1 Hub and 3 Branches (`br1-edge`, `br2-edge`, `br3-edge`) across `mpls`, `broadband`, and `lte` underlays with `corporate` and `guest` traffic segmentation.
- **Declarative Branch Input (`branches.yaml`):** Defines branch parameters, underlay paths, segments, and SLA policies.
- **Template & Provisioning (`branch_config.j2`, `provision_branch.py`, `br3-edge.sh`):** Renders branch-specific configuration scripts and applies policies locally on `br3-edge` (`vtep1`, `192.168.190.134`) when direct SSH reachability is unavailable.
- **Branch Policy Assignment (`/etc/sdwan/assigned_policy.json`):** Stores applied branch metadata and `corp-voice-sla` policy details.
- **IPsec Encryption (`swanctl-br3.conf`):** Configures an IKEv2 PSK connection (`sdwan-hub-br3`) using `aes256gcm16-modp2048` between `br3-edge` and `hub-core`.
- **Dynamic Path Testing (`path_test.sh`):** Simulates and clears link latency (`180ms` ± `25ms`) and packet loss (`4%`) on `ens33` using `tc netem`.

## Repository Files

- `branches.yaml` — Declarative branch specifications
- `branch_config.j2` — Jinja2 configuration template
- `provision_branch.py` — Python rendering and provisioning script
- `br3-edge.sh` — Generated branch configuration script for `br3-edge`
- `swanctl-br3.conf` — `strongSwan` (`swanctl`) IKEv2 IPsec configuration for `br3-edge`
- `path_test.sh` — `tc netem` link degradation, status, and recovery script

## Branch Policy Applied (`br3-edge`)

```json
{
  "branch": "br3-edge",
  "role": "branch-edge",
  "mgmt_ip": "192.168.190.134",
  "policy": "corp-voice-sla",
  "segments": ["corporate", "guest"],
  "underlays": ["mpls", "broadband", "lte"]
}

## Dynamic Path Selection Testing

Simulates network link degradation (`180ms` delay with `25ms` jitter and `4%` packet loss) on `ens33` using Linux `tc netem` and verifies recovery back to normal queueing.

```bash
chmod +x path_test.sh
./path_test.sh degrade
./path_test.sh status
./path_test.sh clear
