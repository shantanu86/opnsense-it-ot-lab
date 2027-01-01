# 01 · Build the lab

[Overview](../README.md) / [Next · Automation](automation.md)

Use a separate VirtualBox VM and private networks. The reference host ran Windows with 16 GB of RAM. Before changing routes, check `route print -4` for overlapping VPN, home or work networks. If the prefixes overlap, stop and choose an isolated host. The scripts assume the addresses below.

## VirtualBox

1. Download the amd64 DVD image from [OPNsense](https://opnsense.org/download/). Verify the release against the publisher's checksums and signature. Extract the ISO from the bz2 archive. The captured build used 26.7 amd64. Other versions may expose different API fields.
2. In VirtualBox Manager open **Tools → Network → Host-only Networks**. Create a dedicated adapter. In the lab this was adapter #2. Set its Windows IPv4 address to `10.10.10.2` and mask to `255.255.255.0`. Disable the VirtualBox DHCP server on this adapter. Leave the host-only default gateway empty. Click **Apply**.
3. Create a FreeBSD 64-bit VM named `OPNSense`. A reproducible starting point is 2 vCPUs, 4096 MB RAM and a 40 GB dynamically allocated virtual disk. Attach the ISO to the optical drive. Use the graphical console.
4. With the VM off, enable four Intel PRO/1000 MT Desktop adapters. Check **Virtual Cable Connected** on each. Record the adapter MACs privately and match them during assignment. The names below are reproducible examples. Use exactly the same internal network names on future guests.

| Slot | VirtualBox attachment | Device | Assignment | IPv4 |
|---|---|---|---|---|
| 1 | NAT | em0 | WAN | DHCP, observed 10.0.2.15/24 |
| 2 | Host-only adapter #2 | em1 | LAN / IT | 10.10.10.1/24 |
| 3 | Internal Network OT-NET | em2 | OPT1 / OT | 10.10.20.1/24 |
| 4 | Internal Network dmz | em3 | OPT2 / DMZ | 10.10.30.1/24 |

Do not bridge the OT or DMZ adapters to a physical network. The host needs only one lab attachment, on LAN. These are separate Ethernet segments without VLAN tags.

## Install and assign

1. Boot the DVD. In the fresh live environment use the installer account (`installer`, initial password `opnsense`). Choose the keyboard layout, for example German for QWERTZ. Choose an installer-supported filesystem such as ZFS with a single-disk stripe. Select only the blank VM disk. Confirming the installer erases that disk.
2. Set a unique root password. Eject the ISO and reboot from disk. Verify the console shows the installed system.
3. Console option **1** assigns interfaces. Skip LAGG and VLAN creation. Match devices by MAC and assign WAN, LAN, OPT1 and OPT2 in the table order.
4. Console option **2** sets each interface address. Use DHCP on WAN. Use static IPv4 and prefix length 24 on the three inside interfaces. Leave their upstream gateways empty. For this IPv4 exercise leave internal IPv6 configuration off. Keep the web GUI on HTTPS. Enable LAN DHCP only if needed, using 10.10.10.100 through 10.10.10.200. Leave OT and DMZ DHCP off.
5. On the console use **7** to ping `8.8.8.8` and then `google.com`. Each returned three replies in the original run. These checks cover firewall connectivity and name resolution. They do not test forwarded client traffic.

## First management session

```powershell
Get-NetIPAddress -IPAddress 10.10.10.2
ping.exe 10.10.10.1
Test-NetConnection 10.10.10.1 -Port 443
```

Confirm the source is 10.10.10.2 and TCP succeeds. Open [the local dashboard](https://10.10.10.1). For a self-signed certificate compare its SHA-256 fingerprint with the trusted VirtualBox console before entering credentials. Stop on mismatch.

1. Open **System → Configuration → Wizard**. Set hostname `fw-ber-01`, domain `lab.home.arpa`, language English and timezone Europe/Berlin. The wizard showed DNS servers 1.1.1.1 and 8.8.8.8 with Override DNS checked. Clear override if you want to exclude WAN-supplied DNS. Enable Unbound. Check the resulting resolver settings separately.
2. Keep WAN on DHCP. The NAT gateway was 10.0.2.2. For this private upstream, clear **Block RFC1918 Private Networks** on WAN if private upstream communication is required. Keep bogon blocking enabled. Do not copy this WAN exception to a public uplink.
3. Keep LAN at 10.10.10.1/24. Verify the DHCP scope and that .2 is outside it. Automatic DHCP/DNS registration is optional. No second WAN or IPsec tunnel is required. Finish the wizard and reconnect.
4. Under **Interfaces**, enable OPT1 and OPT2, set descriptions OT and DMZ and verify their static addresses. Check **Interfaces → Assignments** and **Lobby → Dashboard** against the table.
5. Open **Firewall → Rules**. Expand automatic rules. Check the LAN HTTPS anti-lockout and default IPv4 and IPv6 LAN permits. Save an encrypted [baseline backup](recovery.md) before automation.

## References

[OPNsense installation](https://docs.opnsense.org/manual/install.html) · [VirtualBox networking](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html) · [Users](https://docs.opnsense.org/manual/users.html) · [API guide](https://docs.opnsense.org/development/how-tos/api.html) · [Firewall API](https://docs.opnsense.org/development/api/core/firewall.html) · [Aliases](https://docs.opnsense.org/manual/aliases.html) · [Rule processing](https://docs.opnsense.org/manual/firewall.html) · [Live View](https://docs.opnsense.org/manual/logging_firewall.html) · [Backups](https://docs.opnsense.org/manual/backups.html) · [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918)
