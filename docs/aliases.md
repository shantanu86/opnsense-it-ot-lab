# Alias reference

[Automation](automation.md) / [Overview](../README.md)

Four networks, seven hosts, fifteen individual ports and seven groups. Only NET_IT, NET_OT and NET_DMZ are required by the two block rules. Creating a host alias reserves a name in the configuration. It does not create a VM, assign an IP or start a service.

| Alias | Type | Content |
|---|---|---|
| `NET_IT` | network | 10.10.10.0/24 |
| `NET_OT` | network | 10.10.20.0/24 |
| `NET_DMZ` | network | 10.10.30.0/24 |
| `NET_RFC1918` | network | 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 |
| `HOST_PLC01` | host | 10.10.20.101 |
| `HOST_PLC02` | host | 10.10.20.102 |
| `HOST_SCADA` | host | 10.10.20.20 |
| `HOST_HMI` | host | 10.10.20.30 |
| `HOST_EWS` | host | 10.10.20.10 |
| `HOST_MGMT_PC` | host | 10.10.10.2 |
| `HOST_JUMP_SERVER` | host | 10.10.30.10 |
| `PORT_HTTPS` | port | 443 |
| `PORT_HTTP` | port | 80 |
| `PORT_DNS` | port | 53 |
| `PORT_NTP` | port | 123 |
| `PORT_SSH` | port | 22 |
| `PORT_RDP` | port | 3389 |
| `PORT_SYSLOG` | port | 514 |
| `PORT_LDAPS` | port | 636 |
| `PORT_SNMP` | port | 161 |
| `PORT_MODBUS` | port | 502 |
| `PORT_OPCUA` | port | 4840 |
| `PORT_MQTT` | port | 1883 |
| `PORT_MQTTS` | port | 8883 |
| `PORT_S7` | port | 102 |
| `PORT_ENIP` | port | 44818 |
| `GRP_OT_PLC` | networkgroup | HOST_PLC01, HOST_PLC02 |
| `GRP_OT_SYSTEMS` | networkgroup | HOST_SCADA, HOST_HMI, HOST_EWS |
| `GRP_INTERNAL_NETS` | networkgroup | NET_IT, NET_OT, NET_DMZ |
| `GRP_WEB_PORTS` | port | 80, 443 |
| `GRP_ADMIN_PORTS` | port | 22, 3389 |
| `GRP_OT_PORTS` | port | 502, 4840, 102, 44818 |
| `GRP_IOT_PORTS` | port | 1883, 8883 |

## Why three private ranges?

RFC 1918 defines all three private IPv4 blocks. The lab subnets and VirtualBox NAT address are all inside 10.0.0.0/8. GRP_INTERNAL_NETS represents just the three lab networks. NET_RFC1918 also matches unrelated private networks, including many home routers and VPNs. Inverting it would still include special-use addresses outside RFC 1918.

Network groups contain alias references. Port groups store numeric values derived from the port catalog. Changing an individual port in the GUI will not update these numbers automatically. Select TCP or UDP separately when using a port alias in a future rule.

