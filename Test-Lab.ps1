# Run from Windows PowerShell on the isolated management host.
[CmdletBinding()]
param([switch]$AddRoutes, [switch]$Probe)
$ErrorActionPreference = 'Stop'
$gateway = '10.10.10.1'
$local = '10.10.10.2'
$nic = @(Get-NetIPAddress -IPAddress $local -AddressFamily IPv4)
if ($nic.Count -ne 1 -or $nic[0].PrefixLength -ne 24) { throw 'Check the host-only adapter address.' }
$idx = $nic[0].InterfaceIndex
$control = Test-NetConnection $gateway -Port 443
if (!$control.TcpTestSucceeded -or "$($control.SourceAddress)" -ne $local) { throw 'Check GUI access and source IP first.' }
$nets = '10.10.20.0/24','10.10.30.0/24'
$missing = @()
foreach ($net in $nets) {
    $existing = @(Get-NetRoute -AddressFamily IPv4 -PolicyStore ActiveStore | Where-Object DestinationPrefix -eq $net)
    if (!$existing.Count) { $missing += $net }
    elseif ($existing.Count -ne 1 -or $existing[0].NextHop -ne $gateway -or $existing[0].InterfaceIndex -ne $idx) {
        throw "Conflicting route for $net. Inspect VPN and local routes."
    }
}
if ($missing.Count -and !$AddRoutes) { throw "Missing $missing. Review the lab plan before using -AddRoutes as administrator." }
foreach ($net in $missing) {
    New-NetRoute -DestinationPrefix $net -InterfaceIndex $idx -NextHop $gateway -RouteMetric 10 -PolicyStore ActiveStore
}
foreach ($ip in '10.10.20.101','10.10.20.20','10.10.30.10') {
    $route = Test-NetConnection $ip -DiagnoseRouting -InformationLevel Detailed
    if ("$($route.SelectedSourceAddress)" -ne $local -or $route.SelectedNetRoute.NextHop -ne $gateway -or $route.OutgoingInterfaceIndex -ne $idx) {
        throw "Unexpected path to $ip. Stopping."
    }
    Write-Output "Verified route to $ip via $gateway from $local"
}
if (!$Probe) { return }
Write-Output 'Match each attempt against the LAN label in Live View. A timeout alone is inconclusive.'
foreach ($address in '10.10.20.101','10.10.30.10') { ping.exe -n 2 -w 1000 $address }
foreach ($pair in '10.10.20.101:502','10.10.20.20:4840','10.10.30.10:3389','10.10.30.10:22') {
    $address,$port = $pair.Split(':')
    $result = Test-NetConnection $address -Port ([int]$port)
    $result | Select-Object SourceAddress,RemoteAddress,RemotePort,TcpTestSucceeded
    if ($result.TcpTestSucceeded) { throw "Unexpected connection to $pair. Review policy and states." }
}
