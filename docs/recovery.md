# 04 · Backup and recovery

[Overview](../README.md) / [Validation](validation.md)

The original run captured the VirtualBox snapshot `OPNsense_Lab1_IT_OT_Segmentation_v1` and completed an appliance export. A restore test and an encrypted XML download were not evidenced. The following is the recommended procedure.

## Save a checkpoint

1. Before changing rules and again after verification, open **System → Configuration → Backups**. Exclude RRD data if historical charts are unnecessary. Select encryption, set a unique password and download the configuration. Store the password separately. Label each file with the stage and date.
2. In VirtualBox select the firewall, open **Snapshots → Take**, and record the policy and test status. A snapshot depends on the local VM files.
3. For an independent appliance copy shut down gracefully through OPNsense. In VirtualBox select **File → Export Appliance**, choose the firewall, choose OVA and finish. Keep the OVA on protected storage. Treat it as sensitive even if the XML export was encrypted.
4. Record a checksum with `Get-FileHash -Algorithm SHA256 -LiteralPath .\lab.ova` using the real file path. Compare after copying. Test import on an isolated network with the original powered off. Recheck adapter mapping, MAC assignment, interface addresses, dashboard, rule order and the verification matrix. Recreate host-only networks and Windows routes as needed. A checksum alone cannot verify recovery.

## Undo only this deployment

The policy command creates a private directory named lab1-YYYYMMDD-HHMMSS under the current directory. The inventory before.json is diagnostic only. The created.json receipt identifies newly saved rules. Use the specific path printed during deployment, in a session with the same key and verified certificate.

```powershell
$receipt = Read-Host "Path to this deployment's created.json"
py .\opnsense_policies.py $key --undo $receipt
py .\opnsense_inventory.py $key
```

Undo checks the recorded UUID and selected rule fields before deletion. It cannot detect every possible GUI edit. Inspect any manually changed rule first. Removing both blocks restores the broad LAN permit for those destinations. Keep the lab isolated. Alias definitions remain.

If an API call fails after a save, check both pending and active policy. An interrupted request may leave a rule without a receipt. If possible remove only the intended entries in the GUI and apply. If locked out, use the VirtualBox console restore option for a known configuration or restore a tested snapshot with the VM off. Restoring a snapshot can discard newer changes. Secure a copy first.

## Remove temporary host routes

ActiveStore routes expire on reboot. To clean up earlier, remove only routes you added for this exercise from an elevated terminal.

```powershell
route.exe delete 10.10.20.0 mask 255.255.255.0 10.10.10.1
route.exe delete 10.10.30.0 mask 255.255.255.0 10.10.10.1
route.exe print -4
```
