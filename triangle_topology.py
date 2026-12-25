from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSKernelSwitch, RemoteController


def build_topology():
    net = Mininet(
        controller=None,
        switch=OVSKernelSwitch,
        link=TCLink,
        autoSetMacs=True,
    )

    controller = net.addController(
        "c0",
        controller=RemoteController,
        ip="127.0.0.1",
        port=6653,
    )

    s1 = net.addSwitch("s1", dpid="0000000000000001", protocols="OpenFlow13")
    s2 = net.addSwitch("s2", dpid="0000000000000002", protocols="OpenFlow13")
    s3 = net.addSwitch("s3", dpid="0000000000000003", protocols="OpenFlow13")

    h1 = net.addHost("h1", ip="10.0.0.1/24")
    h2 = net.addHost("h2", ip="10.0.0.2/24")
    h3 = net.addHost("h3", ip="10.0.0.3/24")
    h4 = net.addHost("h4", ip="10.0.0.4/24")
    h5 = net.addHost("h5", ip="10.0.0.5/24")
    h6 = net.addHost("h6", ip="10.0.0.6/24")

    link_opts = {"bw": 10, "delay": "2ms"}

    # Host-facing links (ports 1 and 2 on each switch)
    net.addLink(h1, s1, port1=1, port2=1, **link_opts)
    net.addLink(h2, s1, port1=1, port2=2, **link_opts)
    net.addLink(h3, s2, port1=1, port2=1, **link_opts)
    net.addLink(h4, s2, port1=1, port2=2, **link_opts)
    net.addLink(h5, s3, port1=1, port2=1, **link_opts)
    net.addLink(h6, s3, port1=1, port2=2, **link_opts)

    # Triangle inter-switch links (ports 3 and 4)
    net.addLink(s1, s2, port1=3, port2=3, **link_opts)
    net.addLink(s1, s3, port1=4, port2=3, **link_opts)
    net.addLink(s2, s3, port1=4, port2=4, **link_opts)

    net.start()
    controller.start()
    CLI(net)
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    build_topology()