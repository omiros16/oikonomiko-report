# Οικονομικό Report - εγκατάσταση του βοηθού σε αυτόν τον υπολογιστή (μία φορά).
# Αντιγράφει τον βοηθό στο %LOCALAPPDATA%\OikonomikoReport, τον βάζει να ξεκινά κρυφά με τα Windows
# (συντόμευση στον φάκελο «Εκκίνηση» του χρήστη) και τον ξεκινά τώρα. Δεν χρειάζεται δικαιώματα διαχειριστή.
# Ο βοηθός ανοίγει την εφαρμογή από τον φάκελο απ' όπου τρέχει αυτή η εγκατάσταση (π.χ. ο φάκελος
# «Οικονομικό Report» στον SERVER) και στην επιφάνεια εργασίας μπαίνει η συντόμευση «Οικονομικό Report».
# Αν ξανατρέξει (π.χ. με νέα έκδοση), σταματά τον παλιό βοηθό και βάζει τον νέο.

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
function Say([string]$text, [string]$icon) {
    [void][System.Windows.Forms.MessageBox]::Show($text, 'Οικονομικό Report', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]$icon)
}
function Stop-Helpers {
    try {
        Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" |
            Where-Object { $_.CommandLine -match 'Oikonomiko(Mail|Helper)\.ps1' -and $_.ProcessId -ne $PID } |
            ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }
    } catch {}
}
# the version of the helper that answers on 127.0.0.1:47321 ('' = none); plain TCP, so no proxy setting can interfere.
# Host with the port, as a browser sends it: the helper 9 refuses any other Host (tests/install_probe_test.py)
function Helper-Version {
    $c = New-Object System.Net.Sockets.TcpClient
    try {
        $c.Connect('127.0.0.1', 47321)
        $st = $c.GetStream()
        $st.ReadTimeout = 3000
        $q = [Text.Encoding]::ASCII.GetBytes("GET /status HTTP/1.1`r`nHost: 127.0.0.1:47321`r`nConnection: close`r`n`r`n")
        $st.Write($q, 0, $q.Length)
        $ms = New-Object IO.MemoryStream
        $buf = New-Object byte[] 4096
        while (($n = $st.Read($buf, 0, $buf.Length)) -gt 0) { $ms.Write($buf, 0, $n) }
        $t = [Text.Encoding]::UTF8.GetString($ms.ToArray())
        if ($t -match '"version"\s*:\s*"(\d+)"') { return $Matches[1] }
        return '?'
    } catch { return '' } finally { $c.Close() }
}
function Wait-Helper([int]$seconds) {
    for ($i = 0; $i -lt $seconds * 2; $i++) {
        Start-Sleep -Milliseconds 500
        $v = Helper-Version
        if ($v) { return $v }
    }
    return ''
}
try {
    $src = Join-Path $PSScriptRoot 'OikonomikoHelper.ps1'
    if (-not (Test-Path -LiteralPath $src)) { throw 'Δεν βρέθηκε το OikonomikoHelper.ps1 δίπλα στην «Εγκατάσταση.cmd». Αποσυμπίεσε πρώτα όλο το ZIP σε έναν φάκελο και τρέξε την εγκατάσταση από εκεί.' }
    $dest = Join-Path $env:LOCALAPPDATA 'OikonomikoReport'
    $ps1 = Join-Path $dest 'OikonomikoHelper.ps1'
    $startup = [Environment]::GetFolderPath('Startup')
    $ws = New-Object -ComObject WScript.Shell

    # the helper that is running now (this or an older version, also the email helper of V7/V8)
    Stop-Helpers
    Start-Sleep -Milliseconds 800
    # an old «Εκκίνηση email.cmd» placed in the Startup folder would start the old helper first
    Get-ChildItem -LiteralPath $startup -File -ErrorAction SilentlyContinue | ForEach-Object {
        $t = $_.Name
        if ($_.Extension -eq '.lnk') { try { $l = $ws.CreateShortcut($_.FullName); $t += ' ' + $l.TargetPath + ' ' + $l.Arguments } catch {} }
        if ($t -match 'OikonomikoMail|Εκκίνηση email') { Remove-Item -LiteralPath $_.FullName -Force }
    }

    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Copy-Item -LiteralPath $src -Destination $ps1 -Force
    Unblock-File -LiteralPath $ps1 -ErrorAction SilentlyContinue
    # the application is opened from this folder: the newest «Oikonomiko_Report V<n>.html» found here
    $appDir = $PSScriptRoot
    [IO.File]::WriteAllText((Join-Path $dest 'app-folder.txt'), $appDir, (New-Object System.Text.UTF8Encoding($false)))
    $apps = @(Get-ChildItem -LiteralPath $appDir -Filter 'Oikonomiko_Report*.html' -File -ErrorAction SilentlyContinue)

    $psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $conhost = Join-Path $env:SystemRoot 'System32\conhost.exe'
    $hargs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ps1`""
    # through conhost the window is the classic console, which PowerShell can hide even when
    # Windows Terminal is the default terminal of Windows 11
    if (Test-Path -LiteralPath $conhost) { $target = $conhost; $targs = "`"$psExe`" $hargs" } else { $target = $psExe; $targs = $hargs }
    if (Helper-Version) { Stop-Helpers; Start-Sleep -Milliseconds 1500 }
    if (Helper-Version) { throw 'Τρέχει ακόμα ένας παλιός βοηθός και δεν σταμάτησε. Κάνε επανεκκίνηση του υπολογιστή και τρέξε ξανά την εγκατάσταση.' }
    Start-Process -FilePath $target -ArgumentList $targs -WorkingDirectory $dest -WindowStyle Hidden
    $v = Wait-Helper 10
    if (-not $v -and $target -ne $psExe) {
        # this Windows did not start it through conhost: start PowerShell directly
        $target = $psExe; $targs = $hargs
        Start-Process -FilePath $target -ArgumentList $targs -WorkingDirectory $dest -WindowStyle Hidden
        $v = Wait-Helper 15
    }
    if (-not $v) { throw "Ο βοηθός δεν ξεκίνησε. Δες το αρχείο $env:APPDATA\OikonomikoReport\helper.log." }
    if ($v -ne '9') { throw "Απαντά άλλη έκδοση του βοηθού ($v). Κάνε επανεκκίνηση του υπολογιστή και τρέξε ξανά την εγκατάσταση." }
    $lnk = Join-Path $startup 'Oikonomiko Report.lnk'
    $s = $ws.CreateShortcut($lnk)
    $s.TargetPath = $target
    $s.Arguments = $targs
    $s.WorkingDirectory = $dest
    $s.WindowStyle = 7
    $s.Description = 'Οικονομικό Report - βοηθός (εφαρμογή, email και κοινή βάση)'
    $s.Save()
    # the shortcut of the application on the desktop: in Chrome when it is installed, else in the default browser
    $url = 'http://127.0.0.1:47321/'
    $desk = [Environment]::GetFolderPath('Desktop')
    $chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") |
        Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
    $old = Join-Path $desk 'Οικονομικό Report.url'
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force }
    if ($chrome) {
        $d = $ws.CreateShortcut((Join-Path $desk 'Οικονομικό Report.lnk'))
        $d.TargetPath = $chrome
        $d.Arguments = $url
        $d.Description = 'Οικονομικό Report'
        $d.Save()
    } else {
        [IO.File]::WriteAllText($old, "[InternetShortcut]`r`nURL=$url`r`n", [Text.Encoding]::ASCII)
    }
    $appNote = "Η εφαρμογή ανοίγει από τη συντόμευση «Οικονομικό Report» στην επιφάνεια εργασίας ($url).`r`nΟ βοηθός τη διαβάζει από τον φάκελο:`r`n$appDir"
    if (-not $apps.Count) { $appNote += "`r`n`r`nΠΡΟΣΟΧΗ: σε αυτόν τον φάκελο δεν υπάρχει ακόμα «Oikonomiko_Report V….html». Βάλε εκεί την εφαρμογή." }
    Say "Ο βοηθός εγκαταστάθηκε και τρέχει.`r`n`r`nΘα ξεκινά μόνος του, χωρίς παράθυρο, κάθε φορά που ανοίγει ο υπολογιστής.`r`n`r`n$appNote`r`n`r`nΤην πρώτη φορά εμφανίζεται ένα μικρό παράθυρο των Windows με έναν κωδικό σύνδεσης: γράψ' τον στην εφαρμογή." 'Information'
} catch {
    Say ("Η εγκατάσταση δεν ολοκληρώθηκε:`r`n`r`n" + $_.Exception.Message) 'Error'
    exit 1
}
