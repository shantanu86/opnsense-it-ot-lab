# IT and OT segmentation with OPNsense

**Lab 01** · VirtualBox · OPNsense 26.7 · Python 3.11 · Windows PowerShell

I built a three-zone lab to answer a practical question. Can a workstation manage the firewall over HTTPS while the firewall blocks its direct connections to industrial systems and the DMZ?

**Result** — The firewall logged both IPv4 block rules against traffic from `10.10.10.2`. The same workstation retained HTTPS access to `10.10.10.1`. The most important troubleshooting step was fixing the Windows routes. Initially the test traffic went to the home router, so a failed connection alone would have given a misleading result.

![Topology showing VirtualBox NAT, four firewall interfaces and three lab networks](diagrams/topology.svg)

## What I verified

| From the management PC | Destination | Test | Live View |
|---|---|---|---|
| Firewall management | 10.10.10.1 | TCP 443 | Pass · anti-lockout |
| PLC 01 address | 10.10.20.101 | ICMP and TCP 502 | Block · FW003 |
| SCADA address | 10.10.20.20 | TCP 4840 | Block · FW003 |
| Jump server address | 10.10.30.10 | ICMP, TCP 3389 and TCP 22 | Block · FW005 |

[View the eight selected log entries](evidence/live-view.csv) · [Read the verification procedure](docs/validation.md)

The destinations represent reserved lab addresses. The tests demonstrate filtering on LAN ingress. They do not establish that a PLC, SCADA service or jump server was running. Protocol names identify conventional port numbers. No industrial commands were sent.

![Three independent connections and their matching firewall rules](diagrams/decisions.svg)

## Reproduce the lab

1. [Create the VM, assign interfaces and back up the baseline](docs/build.md).
2. [Configure API access and preview the 33 aliases](docs/automation.md). The [alias reference](docs/aliases.md) lists every value.
3. [Inspect rule order, deploy the two blocks and confirm administration still works](docs/automation.md#deploy-the-policy).
4. [Check Windows routing, run the tests and compare firewall logs](docs/validation.md).
5. [Save the verified state or undo the change](docs/recovery.md).

The original build used the GUI for host and network aliases, followed by Python for ports and groups. This edition combines those steps into one alias script. Each Python command defaults to inspection. Writes require an explicit option. The scripts use only the Python standard library.

### Try it without a firewall

Run from the repository root with Python 3.11 or newer. These tests use a simulated API and temporary files.

```powershell
py -m unittest discover -s tests -v
```

On Linux or macOS use `python3` in place of `py`. GitHub Actions runs the same suite without credentials.

## Scope and next experiment

This is a routed IPv4 exercise with separate virtual adapters. The existing LAN permits remain below the blocks. IPv6, traffic originating in OT or DMZ, and traffic within one subnet require separate tests. The Windows host keeps its ordinary internet gateway. The lab firewall does not inspect that path.

The next experiment is a DMZ jump server. A future test would allow one management host to reach one approved service on that server and verify that other sources and direct IT-to-OT traffic remain blocked. No exception is deployed here.

[Build notes and references](docs/build.md#references) · [Security and publication](SECURITY.md) · [Publishing guide](PUBLISH.md)

**Shantanu Mukherjee** · [Portfolio](https://shantanu86.github.io/)
