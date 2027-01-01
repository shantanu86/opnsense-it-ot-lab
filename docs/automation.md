# 02 · Automate the firewall

[Build](build.md) / [Alias catalog](aliases.md) / [Next · Validation](validation.md)

Use Windows PowerShell from the extracted repository root. Start with a disposable copy of the documented lab. If the two rules are already present, run the previews only. No package installation is required.

## API account

1. Under **System → Access → Users** create `svc_opnsense_api`. Use a scrambled password, no login shell and no administrator group membership.
2. Assign **Firewall: Aliases** for listing and **Firewall: Alias: Edit** for creation. For the inventory and policy steps add **Firewall: Rules [new]** (`page-filter-api`, covering `api/firewall/filter/*`). The latter grants write capability even when the script runs a preview. Remove unnecessary rights after the exercise.
3. Save. Use the API key action for that account and download the key once. Keep the original file with its key and secret lines outside the checkout, readable only by the intended user. Never paste the contents into a shell command, issue or screenshot.
4. Use the following example for a key stored at the indicated private location. Substitute the absolute path to your existing file if needed. Read both lines of the HTTPS SHA256 fingerprint directly from the VM console. Paste just the 64 hexadecimal digits as one line. Spaces and colons are accepted.

```powershell
py --version
$key = "$env:USERPROFILE\.opnsense\lab.key"
Test-Path -LiteralPath $key -PathType Leaf
$env:OPNSENSE_SHA256 = Read-Host "VM console HTTPS SHA256"
py .\opnsense_inventory.py $key
py .\opnsense_aliases.py $key
```

The client connects directly to 10.10.10.1 over HTTPS. For this self-signed lab it checks the exact leaf certificate fingerprint before sending HTTP credentials on each connection. This replaces normal CA and hostname validation for this single endpoint. Recheck the console after certificate renewal.

## Create missing aliases

Review the preview against the [catalog](aliases.md). The script compares the exact name, enabled state, type and content. Description differences are ignored. It refuses to overwrite conflicting objects. Ensure no one else is editing the firewall.

```powershell
py .\opnsense_aliases.py $key --create
```

Review **Firewall → Aliases** and click **Apply** if pending. Run the alias preview again. Expect `33 matching, 0 missing, 0 conflicts`. If a write fails, earlier saves may still be pending. Review and preview again. Use the GUI to resolve conflicts deliberately. There is no bulk alias deletion.

To reproduce the manual portion, use **Firewall → Aliases → +**. Enter each catalog row with the matching type, add each value as its own entry, enable and save. Use Network group for networkgroup and Port(s) for numeric groups. Create members before groups and apply changes. The same preview checks the result.

## Deploy the policy

The original inventory returned 30 rows including 28 automatic entries. Two new interface rules brought the total to 32. Counts vary by release and enabled services. Inspect the labels, interface, source, destination and order.

| LAN inbound priority | Action | Source | Destination | Match |
|---|---|---|---|---|
| Automatic anti-lockout | Pass | LAN ingress | Firewall | TCP 443 and separate TCP 80 rule |
| FW003 | Block and log | NET_IT | NET_OT | IPv4 any, quick |
| FW005 | Block and log | NET_IT | NET_DMZ | IPv4 any, quick |
| Existing LAN permit | Pass | LAN network | Any | IPv4 any |
| Existing LAN IPv6 permit | Pass | LAN network | Any | IPv6 any |

The automatic section contains other generated rules. The two blocks match disjoint subnets, so their relative order is immaterial. Both must precede the broad IPv4 quick permit. The automatic anti-lockout rule can allow other LAN hosts to manage the firewall too.

```powershell
py .\opnsense_policies.py $key
```

Check for ADD or EXISTS. The script expects the English default rule descriptions, the three exact subnet aliases, the LAN HTTPS safeguard and a simple LAN rule set. If it stops, compare with the GUI. Inspect floating and group rules separately. This check is scoped to the lab.

Only on a new build, take a backup, clear unrelated pending edits, keep VirtualBox console access and open a fresh private browser window. Then run the following command in an interactive terminal.

```powershell
py .\opnsense_policies.py $key --deploy
```

1. Type `DEPLOY` when ready. The script saves a local rule inventory, creates missing rules, records UUIDs, moves them above the IPv4 permit, verifies order and applies. Apply can activate other pending firewall changes.
2. When prompted, test a new login to https://10.10.10.1. Enter `KEEP` within 120 seconds to retain the change. Enter alone requests undo. Keep the terminal and network available. This timer runs on the PC and cannot guarantee recovery if connectivity fails.
3. Inspect **Firewall → Rules** and run the preview again. Preserve the private receipt folder for [undo](recovery.md). Existing states may persist. Use new connections for verification.

```mermaid
flowchart TD
    A[Read aliases and LAN rules] --> B{Expected baseline?}
    B -->|No| C[Stop and inspect GUI]
    B -->|Yes| D{Rules missing?}
    D -->|No| E[Verify traffic]
    D -->|Yes| F{Deploy confirmed?}
    F -->|No| G[End preview]
    F -->|Yes| H[Save UUIDs and order blocks]
    H --> I[Verify and apply]
    I --> J{Fresh login and KEEP?}
    J -->|Yes| E
    J -->|No| K[Attempt receipt undo]
    K --> L[Inspect active policy]
```

### GUI alternative

For each block use **Firewall → Rules → LAN → +**. Choose Block, LAN, in, quick, IPv4, any protocol, source NET_IT, destination NET_OT or NET_DMZ, any ports and logging enabled. Copy the full label from the [CSV](../evidence/live-view.csv). Save and move both above the default IPv4 allow before applying. Leave automatic rules untouched. Run the Python preview to compare. Manual rules have no script receipt.
