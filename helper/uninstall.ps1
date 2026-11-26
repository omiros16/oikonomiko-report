# Οικονομικό Report - απεγκατάσταση του βοηθού από αυτόν τον υπολογιστή.
# Σταματά τον βοηθό, σβήνει τις συντομεύσεις (εκκίνηση, επιφάνεια εργασίας) και τον φάκελο %LOCALAPPDATA%\OikonomikoReport.
# Οι ρυθμίσεις του email (%APPDATA%\OikonomikoReport) και η κοινή βάση στον SERVER δεν αλλάζουν.

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
function Say([string]$text, [string]$icon) {
    [void][System.Windows.Forms.MessageBox]::Show($text, 'Οικονομικό Report', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]$icon)
}
try {
    try {
        Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" |
            Where-Object { $_.CommandLine -match 'Oikonomiko(Mail|Helper)\.ps1' -and $_.ProcessId -ne $PID } |
            ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }
    } catch {}
    Start-Sleep -Milliseconds 800
    $lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Oikonomiko Report.lnk'
    if (Test-Path -LiteralPath $lnk) { Remove-Item -LiteralPath $lnk -Force }
    foreach ($n in @('Οικονομικό Report.lnk', 'Οικονομικό Report.url')) {
        $d = Join-Path ([Environment]::GetFolderPath('Desktop')) $n
        if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Force }
    }
    $dest = Join-Path $env:LOCALAPPDATA 'OikonomikoReport'
    if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
    Say "Ο βοηθός αφαιρέθηκε από αυτόν τον υπολογιστή.`r`n`r`nΗ κοινή βάση στον SERVER δεν άλλαξε. Οι ρυθμίσεις του email έμειναν στον φάκελο $env:APPDATA\OikonomikoReport (σβήσε τον αν δεν τις χρειάζεσαι)." 'Information'
} catch {
    Say ("Η απεγκατάσταση δεν ολοκληρώθηκε:`r`n`r`n" + $_.Exception.Message) 'Error'
    exit 1
}
