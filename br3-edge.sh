# SD-WAN Branch Configuration for br3-edge (Site 3)
# Policy: corp-voice-sla | Controller: 10.10.0.10

# 1. VRF & Routing Table Setup (Corporate vs. Guest Segmentation)
ip link add vrf-corp type vrf table 10
ip link set vrf-corp up

ip link add vrf-guest type vrf table 20
ip link set vrf-guest up

ip link set eth3.10 master vrf-corp up
ip addr add 172.16.3.1/24 dev eth3.10

ip link set eth3.20 master vrf-guest up
ip addr add 192.168.3.1/24 dev eth3.20

# 2. Overlay Tunnel Interfaces (Mapped to WAN Transports)
ip addr add 10.10.1.4/24 dev eth1
ip link set eth1 up
ip tunnel add tun-mpls mode gre local 10.10.1.4 remote 10.10.1.1 ttl 255
ip addr add 10.255.1.4/30 dev tun-mpls
ip link set tun-mpls up
ip addr add 10.10.3.4/24 dev eth2
ip link set eth2 up
ip tunnel add tun-lte mode gre local 10.10.3.4 remote 10.10.3.1 ttl 255
ip addr add 10.255.3.4/30 dev tun-lte
ip link set tun-lte up

# 3. Stateful Firewall & Segmentation Enforcement (nftables)
nft flush ruleset
nft add table inet sdwan_fw
nft add chain inet sdwan_fw forward { type filter hook forward priority 0 \; policy drop \; }

# Allow established and related return traffic
nft add rule inet sdwan_fw forward ct state established,related accept

# Allow Corporate LAN traffic out to overlay tunnels
nft add rule inet sdwan_fw forward ip saddr 172.16.3.0/24 oifname "tun-*" accept

# Allow Guest LAN traffic out to non-MPLS/LTE WAN or tunnel, never into Corporate subnet
nft add rule inet sdwan_fw forward ip saddr 192.168.3.0/24 ip daddr 172.16.3.0/24 drop
nft add rule inet sdwan_fw forward ip saddr 172.16.3.0/24 ip daddr 192.168.3.0/24 drop
nft add rule inet sdwan_fw forward ip saddr 192.168.3.0/24 oifname != "eth3.10" accept

# 4. Persist Assigned Policy Metadata
mkdir -p /etc/sdwan
cat <<'EOF' > /etc/sdwan/assigned_policy.json
{
  "branch": "br3-edge",
  "site_id": "3",
  "policy_name": "corp-voice-sla",
  "policy_version": "2026.12-v1",
  "max_latency_ms": 80,
  "max_loss_pct": 2.0,
  "preferred_order": ["mpls", "broadband", "lte"]
}
EOF