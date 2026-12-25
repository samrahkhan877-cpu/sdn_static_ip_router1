from collections import deque

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.lib.packet import arp, ether_types, ethernet, ipv4
from ryu.ofproto import ofproto_v1_3


HOSTS = {
    "10.0.0.1": (1, 1),
    "10.0.0.2": (1, 2),
    "10.0.0.3": (2, 1),
    "10.0.0.4": (2, 2),
    "10.0.0.5": (3, 1),
    "10.0.0.6": (3, 2),
}

# Inter-switch egress ports matching the triangle topology:
# s1: 2->3, 3->4 | s2: 1->3, 3->4 | s3: 1->3, 2->4
GRAPH = {
    1: {2: 3, 3: 4},
    2: {1: 3, 3: 4},
    3: {1: 3, 2: 4},
}


class StaticIPRouter(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.datapaths = {}

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER])
    def _state_change_handler(self, ev):
        dp = ev.datapath
        if ev.state == ofproto_v1_3.OFP_VERSION:
            return
        if dp.id in self.datapaths:
            del self.datapaths[dp.id]
            self.logger.info("Removed stale datapath s%s", dp.id)

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        self.datapaths[datapath.id] = datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        match = parser.OFPMatch()
        actions = [
            parser.OFPActionOutput(
                ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER
            )
        ]
        self._add_flow(datapath, 0, match, actions)

    def _add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(
            datapath=datapath,
            priority=priority,
            match=match,
            instructions=inst,
        )
        datapath.send_msg(mod)

    def _bfs_next_hop(self, src_dpid, dst_dpid):
        if src_dpid == dst_dpid:
            return None
        queue = deque([(src_dpid, [src_dpid])])
        visited = {src_dpid}
        while queue:
            node, path = queue.popleft()
            for nbr in GRAPH.get(node, {}):
                if nbr == dst_dpid:
                    full_path = path + [nbr]
                    return full_path[1]
                if nbr not in visited:
                    visited.add(nbr)
                    queue.append((nbr, path + [nbr]))
        return None

    def _egress_port(self, dpid, dst_ip):
        if dst_ip not in HOSTS:
            return None
        dst_dpid, host_port = HOSTS[dst_ip]
        if dpid == dst_dpid:
            return host_port
        next_hop = self._bfs_next_hop(dpid, dst_dpid)
        if next_hop is None:
            return None
        return GRAPH[dpid][next_hop]

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        dpid = datapath.id
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match["in_port"]

        pkt = ethernet.ethernet(msg.data)
        if pkt.ethertype == ether_types.ETH_TYPE_IPV6:
            return

        dst_ip = None
        is_ipv4 = False
        if pkt.ethertype == ether_types.ETH_TYPE_ARP:
            arp_pkt = pkt.get_protocol(arp.arp)
            if arp_pkt:
                dst_ip = arp_pkt.dst_ip
        elif pkt.ethertype == ether_types.ETH_TYPE_IP:
            ip_pkt = pkt.get_protocol(ipv4.ipv4)
            if ip_pkt:
                dst_ip = ip_pkt.dst
                is_ipv4 = True

        out_port = self._egress_port(dpid, dst_ip) if dst_ip else None
        if out_port is None:
            return

        if is_ipv4:
            match = parser.OFPMatch(eth_type=ether_types.ETH_TYPE_IP, ipv4_dst=dst_ip)
            actions = [parser.OFPActionOutput(out_port)]
            self._add_flow(datapath, 100, match, actions)

        data = msg.data if msg.buffer_id == ofproto.OFP_NO_BUFFER else None
        out = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=msg.buffer_id,
            in_port=in_port,
            actions=[parser.OFPActionOutput(out_port)],
            data=data,
        )
        datapath.send_msg(out)