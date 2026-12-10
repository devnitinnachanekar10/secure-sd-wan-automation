#!/usr/bin/env bash
IFACE="ens33"
case "$1" in
  degrade)
    sudo tc qdisc replace dev "$IFACE" root netem delay 180ms 25ms loss 4%
    echo "Injected 180ms delay + 4% loss on $IFACE"
    ;;
  clear)
    sudo tc qdisc del dev "$IFACE" root 2>/dev/null || true
    echo "Cleared netem rules on $IFACE"
    ;;
  status)
    tc qdisc show dev "$IFACE"
    ;;
  *)
    echo "Usage: $0 {degrade|clear|status}"
    ;;
esac