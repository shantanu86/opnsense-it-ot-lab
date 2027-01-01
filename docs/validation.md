# 03 · Verify the packet path

[Automation](automation.md) / [Evidence](../evidence/live-view.csv) / [Recovery](recovery.md)

## Why the first test was inconclusive

The first Windows routing diagnosis selected the physical interface and home default gateway. There was no route for either remote lab subnet. Before interpreting a timeout, determine which router actually received the packet.

```mermaid
flowchart TD
    A[Windows management PC] --> B{Route for destination}
    B -->|Only default route| C[Home router]
    C --> D[No lab evidence]
    B -->|Specific lab route| E[OPNsense LAN 10.10.10.1]
    E --> F{Destination subnet}
    F -->|10.10.20.0/24| G[FW003 block]
    F -->|10.10.30.0/24| H[FW005 block]
    G --> I[Correlate Live View]
    H --> I
```

A matching /24 wins over the default /0. A more specific VPN route may still win. The management address is on-link, so a successful GUI login alone says nothing about the path to OT or DMZ.

## Route check and correction

In a normal PowerShell window run the following from the repository root.

```powershell
route.exe print -4
Test-NetConnection 10.10.20.101 -DiagnoseRouting -InformationLevel Detailed
Test-NetConnection 10.10.30.10 -DiagnoseRouting -InformationLevel Detailed
.\Test-Lab.ps1
```

If the routes are missing and neither lab network overlaps another network, open **PowerShell as Administrator**, return to this folder and run `.\Test-Lab.ps1 -AddRoutes`. This adds only missing routes to ActiveStore. It leaves the default gateway unchanged. Run the read-only check again after a reboot.

If scripts are restricted, use these manual alternatives in an elevated terminal only for missing routes. Choose one method.

```powershell
route.exe add 10.10.20.0 mask 255.255.255.0 10.10.10.1
route.exe add 10.10.30.0 mask 255.255.255.0 10.10.10.1
route.exe print -4
```

Expect selected source `10.10.10.2`, next hop `10.10.10.1` and the host-only interface for both destinations. The original host called it Ethernet 3. The interface index can change.

## Correlate with Live View

Open **Firewall → Log Files → Live View**, enable auto-refresh and filter on source 10.10.10.2. Use a standard terminal. Run `.\Test-Lab.ps1 -Probe` or the individual checks below. These are isolated lab destinations only. No administrator rights are needed for the connection tests.

```powershell
Test-NetConnection 10.10.10.1 -Port 443
ping.exe -n 2 10.10.20.101
ping.exe -n 2 10.10.30.10
Test-NetConnection 10.10.20.101 -Port 502
Test-NetConnection 10.10.20.20 -Port 4840
Test-NetConnection 10.10.30.10 -Port 3389
Test-NetConnection 10.10.30.10 -Port 22
```

| Check | Expected client result | Required supporting observation |
|---|---|---|
| Management | TcpTestSucceeded True | Fresh dashboard login and LAN pass on 443 |
| OT | Ping timeout or TCP False | LAN in block matching FW003 and the tested destination |
| DMZ | Ping timeout or TCP False | LAN in block matching FW005 and the tested destination |

Match time, source, destination, protocol, destination port where applicable, action and rule label. If no corresponding block appears, record the result as inconclusive. Check routes, logging, interface selection, existing states and rule order. If a blocked connection succeeds, stop and inspect the active configuration.

## Evidence notes

The [CSV](../evidence/live-view.csv) is a manual transcription of selected screenshot rows from 1 January 2027. Times are as displayed without an assumed UTC offset. Repeated attempts were condensed. The TCP 4840 attempts appeared at 14:11:35, :36, :38, :42 and :50 with the same source port, consistent with retries. The UDP 137 entry was incidental. No UDP test was deliberately run. A TCP test checks connection establishment only.

## Common failures

| Symptom | Corrective action |
|---|---|
| HTTP 400 on search | Check version and request format. This client uses GET with query parameters and no JSON body for searches. |
| HTTP 403 only on add_item | Check Firewall: Alias: Edit on the API key owner. Listing rights alone were insufficient. |
| HTTP 403 on search_rule | Check Firewall: Rules [new] and the filter API path. |
| Fingerprint mismatch | Stop and compare with the VM console. Never accept a replacement from the network alone. |
| Windows error 5 | Elevate only the route change. Changing execution policy does not grant administrator rights. |
| Missing key file | Show extensions in Explorer and check for a duplicated .txt suffix. |
| No matching block label | Check the selected next hop, the alias content, pending changes and quick rule order. |
