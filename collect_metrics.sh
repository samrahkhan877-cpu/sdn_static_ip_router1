#!/usr/bin/env bash
set -euo pipefail

OUT_DIR="${1:-results}"
mkdir -p "$OUT_DIR"

echo "=== OpenFlow 1.3 Flows (s1, s2, s3) ===" | tee "$OUT_DIR/flows.txt"
for sw in s1 s2 s3; do
  echo "--- $sw ---" | tee -a "$OUT_DIR/flows.txt"
  sudo ovs-ofctl -O OpenFlow13 dump-flows "$sw" | tee -a "$OUT_DIR/flows.txt"
done

echo "Saved flow dumps to $OUT_DIR/flows.txt"
echo "Inside Mininet CLI, run:"
echo "  pingall"
echo "  h1 ping -c 20 10.0.0.6"
echo "  iperf h1 h6 -t 20"