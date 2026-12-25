# SDN Static IP Router (Ryu + OpenFlow 1.3 + Mininet)

Authors: Samra Imtiaz (SP26-RCS-009), Sana Safeer (SP26-RCS-010)

## Files
- `triangle_topology.py`: 3 Open vSwitch switches (`s1`, `s2`, `s3`) in a triangle with 6 hosts (`10.0.0.1`–`10.0.0.6/24`), 10 Mbit/s links, 2 ms delay.
- `static_ip_router.py`: Ryu OpenFlow 1.3 controller with BFS shortest-path forwarding and priority-100 IPv4 destination rules.
- `collect_metrics.sh`: Helper script to dump OpenFlow 1.3 flow tables and remind exact `pingall` / `ping` / `iperf` commands.

## Run
1. Terminal 1 (Ryu controller):
   `ryu-manager --observe-links static_ip_router.py`
2. Terminal 2 (Mininet topology):
   `sudo python3 triangle_topology.py`
3. Inside `mininet>`:
   `pingall`
   `h1 ping -c 20 10.0.0.6`
   `iperf h1 h6 -t 20`
4. Terminal 3 (Flow tables):
   `bash collect_metrics.sh results`

## Note on Results
Table 1 in the submitted PDF (`networking_project (4)_2.pdf`) currently holds theoretical baseline projections rather than committed 5-run logs from this repository.