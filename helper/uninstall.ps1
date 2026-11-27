# Οικονομικό Report - απεγκατάσταση του βοηθού από αυτόν τον υπολογιστή.
# Σταματά κάθε έκδοση του βοηθού που τρέχει (και τον παλιό βοηθό email της V7/V8, OikonomikoMail.ps1), σβήνει ό,τι τον
# ξεκινά με τα Windows (συντομεύσεις και «Εκκίνηση email.cmd» στον φάκελο «Εκκίνηση») και τον φάκελο
# %LOCALAPPDATA%\OikonomikoReport. Οι ρυθμίσεις του email (%APPDATA%\OikonomikoReport) και η κοινή βάση στον SERVER
# δεν αλλάζουν. Αρχεία έξω από αυτούς τους φακέλους δεν σβήνονται (π.χ. ένας παλιός φάκελος του βοηθού στον SERVER).

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
function Say([string]$text, [string]$icon) {
    [void][System.Windows.Forms.MessageBox]::Show($text, 'Οικονομικό Report', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]$icon)
}
# a script of any version of the helper
$HelperPs1 = 'Oikonomiko(Mail|Helper)\.ps1'
# something answers on the port of the helper
function Helper-Answers {
    $c = New-Object System.Net.Sockets.TcpClient
    try { $c.Connect('127.0.0.1', 47321); return $true } catch { return $false } finally { $c.Close() }
}
try {
    $done = New-Object System.Collections.ArrayList
    $left = New-Object System.Collections.ArrayList

    # 1) every helper that runs now, of any version (one that cannot be stopped is found again at 4)
    $n = 0
    $procs = @()
    try { $procs = @(Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe' OR Name = 'pwsh.exe'") } catch {}
    foreach ($p in $procs) {
        if ($p.ProcessId -eq $PID -or [string]$p.CommandLine -notmatch $HelperPs1) { continue }
        try { if ((Invoke-CimMethod -InputObject $p -MethodName Terminate).ReturnValue -eq 0) { $n++ } } catch {}
    }
    if ($n) { [void]$done.Add("βοηθός που έτρεχε: $n") }
    Start-Sleep -Milliseconds 800

    # 2) what starts a helper with Windows: in «Εκκίνηση» of this user and of all users. Only what is surely a helper:
    #    our shortcut «Oikonomiko Report.lnk», the old «Εκκίνηση email.cmd», or a shortcut / .cmd / .bat / .vbs that runs
    #    OikonomikoHelper.ps1 or OikonomikoMail.ps1 (a shortcut to the application itself stays)
    $ws = New-Object -ComObject WScript.Shell
    foreach ($dir in @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('CommonStartup'))) {
        if (-not $dir -or -not (Test-Path -LiteralPath $dir)) { continue }
        foreach ($f in @(Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue)) {
            $runs = ''
            try {
                if ($f.Extension -eq '.lnk') { $l = $ws.CreateShortcut($f.FullName); $runs = $l.TargetPath + ' ' + $l.Arguments }
                elseif ($f.Extension -match '^\.(cmd|bat|vbs)$' -and $f.Length -lt 65536) { $runs = [IO.File]::ReadAllText($f.FullName) }
            } catch {}
            if ($f.Name -eq 'Oikonomiko Report.lnk' -or $f.Name -match 'Εκκίνηση email' -or $runs -match $HelperPs1) {
                try { Remove-Item -LiteralPath $f.FullName -Force; [void]$done.Add("εκκίνηση με τα Windows: $($f.Name)") }
                catch { [void]$left.Add("$($f.FullName) (θέλει δικαιώματα διαχειριστή)") }
            }
        }
    }

    # 3) the folder of the helper
    $dest = Join-Path $env:LOCALAPPDATA 'OikonomikoReport'
    if (Test-Path -LiteralPath $dest) {
        try { Remove-Item -LiteralPath $dest -Recurse -Force; [void]$done.Add("φάκελος: $dest") }
        catch { [void]$left.Add("$dest ($($_.Exception.Message))") }
    }

    # 4) nothing must answer any more (a helper of another Windows user, or one that did not stop)
    if (Helper-Answers) { [void]$left.Add('Κάποιος βοηθός απαντά ακόμα σε αυτόν τον υπολογιστή (ίσως άλλου χρήστη των Windows). Κάνε επανεκκίνηση και τρέξε ξανά την «Απεγκατάσταση.cmd».') }

    if ($left.Count) { $text = 'Η απεγκατάσταση έγινε, αλλά κάτι δεν αφαιρέθηκε (δες παρακάτω).' }
    elseif ($done.Count) { $text = 'Ο βοηθός αφαιρέθηκε από αυτόν τον υπολογιστή.' }
    else { $text = 'Δεν βρέθηκε βοηθός σε αυτόν τον υπολογιστή.' }
    if ($done.Count) { $text += "`r`n`r`nΑφαιρέθηκαν:`r`n- " + ($done -join "`r`n- ") }
    if ($left.Count) { $text += "`r`n`r`nΔΕΝ αφαιρέθηκαν:`r`n- " + ($left -join "`r`n- ") }
    $text += "`r`n`r`nΗ κοινή βάση στον SERVER δεν άλλαξε. Οι ρυθμίσεις του email έμειναν στον φάκελο $env:APPDATA\OikonomikoReport (σβήσε τον αν δεν τις χρειάζεσαι)."
    Say $text $(if ($left.Count) { 'Warning' } else { 'Information' })
} catch {
    Say ("Η απεγκατάσταση δεν ολοκληρώθηκε:`r`n`r`n" + $_.Exception.Message) 'Error'
    exit 1
}
