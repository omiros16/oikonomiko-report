# Οικονομικό Report - βοηθός (εφαρμογή, email και κοινή βάση)
# Τρέχει κρυφά σε κάθε υπολογιστή του γραφείου και ξεκινά μόνος του με τα Windows. Κάνει τρεις δουλειές:
#  1. ανοίγει την εφαρμογή στη διεύθυνση http://127.0.0.1:47321/ (από τον φάκελο όπου έτρεξε η εγκατάσταση),
#  2. στέλνει τις αναφορές από το Gmail του γραφείου,
#  3. διαβάζει και γράφει την κοινή βάση στον φάκελο του SERVER (ο browser δεν ανοίγει φακέλους δικτύου).
# Δέχεται συνδέσεις μόνο από αυτόν τον υπολογιστή (127.0.0.1) και μόνο από την εφαρμογή που ανοίγει ο ίδιος
# και συνδέθηκε με τον κωδικό σύνδεσης: όχι από αρχεία HTML που ανοίγουν στον browser, όχι από ιστοσελίδες.
# Ο κωδικός του Gmail φυλάγεται κρυπτογραφημένος από τα Windows (DPAPI) και ανοίγει μόνο από τον ίδιο χρήστη
# σε αυτόν τον υπολογιστή. Windows PowerShell 5.1 (Windows 10/11).
# Σφάλματα γράφονται στο %APPDATA%\OikonomikoReport\helper.log

$ErrorActionPreference = 'Stop'
# Windows PowerShell 5.1 can turn arrays into {"value":[...],"Count":n} in ConvertTo-Json; this prevents it.
Remove-TypeData System.Array -ErrorAction SilentlyContinue
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$Port = 47321
$Version = '9'
$SmtpHost = 'smtp.gmail.com'
$SmtpPort = 587
$Dir = Join-Path $env:APPDATA 'OikonomikoReport'
$File = Join-Path $Dir 'email-settings.json'
$LogFile = Join-Path $Dir 'helper.log'
$SentFile = Join-Path $Dir 'email-sent.jsonl'
$OutDir = Join-Path $Dir 'outbox'
$FailDir = Join-Path $OutDir 'failed'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$TailMax = 8MB
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
if (-not (Test-Path -LiteralPath $Dir)) { New-Item -ItemType Directory -Path $Dir | Out-Null }

function Log([string]$m) {
    try {
        if ([IO.File]::Exists($LogFile) -and (New-Object IO.FileInfo($LogFile)).Length -gt 1MB) {
            [IO.File]::Copy($LogFile, $LogFile + '.old', $true); [IO.File]::Delete($LogFile)
        }
        [IO.File]::AppendAllText($LogFile, ((Get-Date).ToString('yyyy-MM-dd HH:mm:ss') + ' ' + $m + "`r`n"), $Utf8)
    } catch {}
}

function New-Token {
    $b = New-Object byte[] 24
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    return (($b | ForEach-Object { $_.ToString('x2') }) -join '')
}
function New-Code {
    $b = New-Object byte[] 4
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    return ('{0:D6}' -f [int]([BitConverter]::ToUInt32($b, 0) % 1000000))
}

function Load-Settings {
    $s = @{ email = ''; name = ''; passwordEnc = ''; token = ''; dbRoot = ''; templates = @(); recipients = @{}; sent = @() }
    if (Test-Path -LiteralPath $File) {
        # a file damaged by a power cut while it was written would stop the helper at every start: it is kept
        # aside as email-settings.json.bad and the helper starts without it (the account is set again in «Email»)
        $j = $null
        try { $j = [IO.File]::ReadAllText($File, $Utf8) | ConvertFrom-Json }
        catch {
            try { Copy-Item -Force -LiteralPath $File -Destination ($File + '.bad') } catch {}
            Log "email-settings.json could not be read, kept as email-settings.json.bad: $($_.Exception.Message)"
        }
        foreach ($k in @('email', 'name', 'passwordEnc', 'token', 'dbRoot')) { if ($j.$k) { $s[$k] = [string]$j.$k } }
        if ($j.templates) { $s.templates = @($j.templates) }
        if ($j.recipients) { foreach ($p in $j.recipients.PSObject.Properties) { $s.recipients[$p.Name] = $p.Value } }
        if ($j.sent) { $s.sent = @($j.sent) }
    }
    if ([IO.File]::Exists($SentFile)) {
        $lines = @([IO.File]::ReadAllLines($SentFile, $Utf8) | Where-Object { $_.Trim() })
        $list = New-Object System.Collections.ArrayList
        try {
            # assigned first: Windows PowerShell 5.1 passes a JSON array down the pipeline as one object
            $arr = ('[' + ($lines -join ',') + ']') | ConvertFrom-Json
            foreach ($x in $arr) { [void]$list.Add($x) }
        } catch {
            # a damaged line (e.g. the PC switched off while writing): keep every line that can be read
            $list.Clear()
            foreach ($l in $lines) { try { [void]$list.Add(($l | ConvertFrom-Json)) } catch {} }
        }
        $s.sent = @(@($s.sent) + @($list) | Select-Object -Last 2000)
    }
    return $s
}
function Write-SentFile($entries) {
    $tmp = $SentFile + '.tmp'
    [IO.File]::WriteAllLines($tmp, [string[]]@($entries | ForEach-Object { ConvertTo-Json -InputObject $_ -Compress }), $Utf8)
    Move-Item -Force -LiteralPath $tmp -Destination $SentFile
}
# after the reply to «Αποστολή»: the sent email is added to the list without making the app wait
function Flush-Sent {
    foreach ($e in @($PendingSent)) {
        [IO.File]::AppendAllText($SentFile, (ConvertTo-Json -InputObject $e -Compress) + "`r`n", $Utf8)
        $S.sent = @(@($S.sent) + @($e))
    }
    $PendingSent.Clear()
    if ($S.sent.Count -gt 2500) { $S.sent = @($S.sent | Select-Object -Last 2000); Write-SentFile $S.sent }
}
function Save-Settings($s) {
    $o = @{}
    foreach ($k in $s.Keys) { if ($k -ne 'sent') { $o[$k] = $s[$k] } }
    $json = ConvertTo-Json -InputObject $o -Depth 8 -Compress
    $tmp = $File + '.tmp'
    [IO.File]::WriteAllText($tmp, $json, $Utf8)
    Move-Item -Force -LiteralPath $tmp -Destination $File
}

function Explain-SmtpError($ex) {
    $m = $ex.Message
    $inner = $ex.InnerException
    while ($inner) { $m += ' | ' + $inner.Message; $inner = $inner.InnerException }
    if ($m -match '\b5\.7\.[089]\b|Authentication|Username and Password|not authenticated|Application-specific password') {
        return "Η Google δεν δέχτηκε το email ή τον κωδικό. Χρειάζεται «Κωδικός εφαρμογής» (16 γράμματα) από τον λογαριασμό Google, όχι ο κανονικός κωδικός. ($m)"
    }
    if ($m -match 'could not be resolved|Unable to connect|timed out|actively refused|Failure sending') {
        return "Δεν έγινε σύνδεση με το Gmail. Έλεγξε τη σύνδεση στο internet. ($m)"
    }
    if ($m -match '5\.4\.5|sending limit|sending quota') {
        return "Το Gmail του γραφείου έφτασε το όριο αποστολών της ημέρας (για όλους τους υπολογιστές μαζί). ($m)"
    }
    if ($m -match 'not in the form required') { return "Μη έγκυρη διεύθυνση email. ($m)" }
    if ($m -match '4\.7\.0|Try again later|try again later|Too many') {
        return "Το Gmail ζήτησε να περιμένουμε λίγο (πολλές αποστολές μαζί). ($m)"
    }
    if ($m -match '5\.1\.|5\.5\.|recipient|mailbox') {
        return "Το Gmail δεν δέχτηκε τη διεύθυνση του παραλήπτη. ($m)"
    }
    return "Η αποστολή απέτυχε: $m"
}

# Gmail: the connection (encryption + login) is kept open for the next emails of the next 45 seconds, so a batch
# does not repeat it for every email. A failed send closes it; the next email opens a new one.
function Get-Smtp([string]$from, [string]$pw) {
    $key = $from + "`n" + $pw
    if ($script:Smtp -and ($script:Smtp.key -ne $key -or $script:Smtp.n -ge 50)) { Drop-Smtp }
    if (-not $script:Smtp) { $script:Smtp = @{ c = (New-Smtp $from $pw); key = $key; t = [DateTime]::UtcNow; n = 0 } }
    return $script:Smtp.c
}
function New-Smtp([string]$from, [string]$pw) {
    $smtp = New-Object System.Net.Mail.SmtpClient($SmtpHost, $SmtpPort)
    $smtp.EnableSsl = $true
    $smtp.UseDefaultCredentials = $false
    $smtp.DeliveryMethod = [System.Net.Mail.SmtpDeliveryMethod]::Network
    $smtp.Credentials = New-Object System.Net.NetworkCredential($from, $pw)
    $smtp.Timeout = 60000
    return $smtp
}
function Is-Transport($ex) {
    while ($ex) {
        if ($ex -is [System.Net.Mail.SmtpException]) { return ($ex.StatusCode -eq [System.Net.Mail.SmtpStatusCode]::GeneralFailure) }
        $ex = $ex.InnerException
    }
    return $false
}
function Drop-Smtp {
    if ($script:Smtp) { try { $script:Smtp.c.Dispose() } catch {}; $script:Smtp = $null }
}
function New-Message($from, $name, $to, $cc, $subject, $body, $atts, [string]$html = '', $imgs = @()) {
    $msg = New-Object System.Net.Mail.MailMessage
    try {
        $msg.From = New-Object System.Net.Mail.MailAddress($from, $name, [Text.Encoding]::UTF8)
        foreach ($a in $to) { $msg.To.Add([string]$a) }
        foreach ($a in $cc) { $msg.CC.Add([string]$a) }
        $msg.Subject = $subject
        $msg.SubjectEncoding = [Text.Encoding]::UTF8
        $msg.Body = $body
        $msg.BodyEncoding = [Text.Encoding]::UTF8
        $msg.IsBodyHtml = $false
        # version 8: a template with fonts and pictures goes also as html (the text above stays as its plain
        # alternative); its pictures travel inside the email (Content-ID), so they appear without loading anything
        if ($html) {
            $hv = [System.Net.Mail.AlternateView]::CreateAlternateViewFromString($html, [Text.Encoding]::UTF8, 'text/html')
            $hv.TransferEncoding = [System.Net.Mime.TransferEncoding]::Base64
            foreach ($im in @($imgs)) {
                if (-not $im -or -not $im.cid -or -not $im.contentBase64) { continue }
                $type = [string]$im.type
                if ($type -notmatch '^image/(png|jpeg|gif)$') { $type = 'image/png' }
                $ib = [Convert]::FromBase64String([string]$im.contentBase64)
                $is = New-Object IO.MemoryStream(, $ib)
                $lr = New-Object System.Net.Mail.LinkedResource($is, $type)
                $lr.ContentId = [string]$im.cid
                $lr.TransferEncoding = [System.Net.Mime.TransferEncoding]::Base64
                $hv.LinkedResources.Add($lr)
            }
            $msg.AlternateViews.Add($hv)
        }
        foreach ($at in $atts) {
            $bytes = [Convert]::FromBase64String([string]$at.contentBase64)
            $ms = New-Object IO.MemoryStream(, $bytes)
            $att = New-Object System.Net.Mail.Attachment($ms, [string]$at.name, 'application/pdf')
            $att.NameEncoding = [Text.Encoding]::UTF8
            $msg.Attachments.Add($att)
        }
    } catch { $msg.Dispose(); throw }
    return $msg
}
function Send-Mail($smtp, $from, $name, $to, $cc, $subject, $body, $atts, [string]$html = '', $imgs = @()) {
    $msg = New-Message $from $name $to $cc $subject $body $atts $html $imgs
    try { $smtp.Send($msg) } finally { $msg.Dispose() }
}

# ---------------------------------------------------------------- «Προσθήκη στο πρόχειρο» (Gmail drafts)
# The email is built exactly as for sending and is put in the Drafts folder of the Gmail account over IMAP
# (APPEND), so it appears in Gmail's «Πρόχειρα» on every computer and phone, ready to be checked and sent from there.
# It goes through the same queue as «Αποστολή»; the IMAP talk runs in a background runspace ($ImapCode), so the
# main loop keeps answering the app meanwhile (.NET has no asynchronous IMAP like SendMailAsync for SMTP).
$ImapHost = 'imap.gmail.com'
$ImapPort = 993
function Mime-Bytes($msg) {
    # SmtpClient writes the message to a folder instead of sending it: the same bytes Gmail would receive
    $dir = Join-Path ([IO.Path]::GetTempPath()) ('oikonomiko-draft-' + [guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($dir)
    $c = New-Object System.Net.Mail.SmtpClient
    try {
        $c.DeliveryMethod = [System.Net.Mail.SmtpDeliveryMethod]::SpecifiedPickupDirectory
        $c.PickupDirectoryLocation = $dir
        $c.Send($msg)
        $f = @([IO.Directory]::GetFiles($dir, '*.eml'))
        if ($f.Count -ne 1) { throw 'Το μήνυμα δεν δημιουργήθηκε.' }
        $b = [IO.File]::ReadAllBytes($f[0])
    } finally {
        $c.Dispose()
        try { [IO.Directory]::Delete($dir, $true) } catch {}
    }
    # the folder copy starts with X-Sender / X-Receiver lines, which are not part of the email
    $latin = [Text.Encoding]::GetEncoding(28591)
    $t = $latin.GetString($b) -replace '^(?:X-(?:Sender|Receiver):[^\r\n]*\r\n(?:[ \t][^\r\n]*\r\n)*)+', ''
    return , $latin.GetBytes($t)
}
$ImapCode = @'
param($user, $pw, [byte[]]$mime, $ImapHost, $ImapPort)
$ErrorActionPreference = 'Stop'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
function Imap-Quote([string]$s) { return '"' + ($s -replace '(["\\])', '\$1') + '"' }
function Imap-Fill($c) {
    $c.pos = 0
    $c.len = $c.ssl.Read($c.buf, 0, $c.buf.Length)
    if ($c.len -le 0) { throw 'Το Gmail έκλεισε τη σύνδεση.' }
}
function Imap-Line($c) {
    $ms = New-Object IO.MemoryStream
    while ($true) {
        if ($c.pos -ge $c.len) { Imap-Fill $c }
        $i = [Array]::IndexOf($c.buf, [byte]10, $c.pos, $c.len - $c.pos)
        if ($i -lt 0) { $ms.Write($c.buf, $c.pos, $c.len - $c.pos); $c.pos = $c.len }
        else { $ms.Write($c.buf, $c.pos, $i - $c.pos); $c.pos = $i + 1; break }
        if ($ms.Length -gt 4MB) { throw 'Μη αναμενόμενη απάντηση από το Gmail.' }
    }
    return $Utf8.GetString($ms.ToArray()).TrimEnd([char]13)
}
function Imap-Read($c) {
    # one response line; a {n} literal inside it (e.g. a folder name) is read and written as a quoted string
    $t = ''
    while ($true) {
        $l = Imap-Line $c
        if (-not ($l -match '\{(\d+)\}$')) { return $t + $l }
        $n = [int]$Matches[1]
        $t += $l.Substring(0, $l.Length - $Matches[0].Length)
        $out = New-Object byte[] $n
        $got = 0
        while ($got -lt $n) {
            if ($c.pos -ge $c.len) { Imap-Fill $c }
            $k = [Math]::Min($n - $got, $c.len - $c.pos)
            [Array]::Copy($c.buf, $c.pos, $out, $got, $k)
            $c.pos = $c.pos + $k
            $got += $k
        }
        $t += (Imap-Quote ($Utf8.GetString($out)))
    }
}
function Imap-Send($c, [string]$text) {
    $b = $Utf8.GetBytes($text)
    $c.ssl.Write($b, 0, $b.Length)
}
function Imap-Done($c, [string]$tag) {
    # the lines up to the tagged answer; NO / BAD -> exception with Gmail's text
    $lines = New-Object System.Collections.ArrayList
    while ($true) {
        $l = Imap-Read $c
        if ($l.StartsWith($tag + ' ')) {
            if ($l.StartsWith($tag + ' OK')) { return @{ lines = $lines; ok = $l } }
            throw (New-Object Exception ('IMAP: ' + $l.Substring($tag.Length + 1)))
        }
        [void]$lines.Add($l)
    }
}
function Imap-Cmd($c, [string]$cmd) {
    $c.n = $c.n + 1
    $tag = 'A' + $c.n
    Imap-Send $c ($tag + ' ' + $cmd + "`r`n")
    return Imap-Done $c $tag
}
function Imap-Unquote([string]$s) {
    $s = $s.Trim()
    if ($s.Length -ge 2 -and $s.StartsWith('"') -and $s.EndsWith('"')) { return ($s.Substring(1, $s.Length - 2) -replace '\\(.)', '$1') }
    return $s
}
function Find-Drafts($lines) {
    # the folder marked \Drafts (its name depends on the language of the account, e.g. "[Gmail]/Πρόχειρα")
    $named = ''
    foreach ($l in $lines) {
        if (-not ($l -match '^\* LIST \(([^)]*)\) (?:"(?:[^"\\]|\\.)*"|NIL) (.+)$')) { continue }
        $flags = $Matches[1]
        $name = Imap-Unquote $Matches[2]
        if ($flags -match '(?i)\\Drafts(?![a-z])') { return $name }
        if ($name -match '^\[(?:Gmail|Google Mail)\]/Drafts$') { $named = $name }
    }
    if ($named) { return $named }
    throw (New-Object Exception 'IMAP: δεν βρέθηκε ο φάκελος Πρόχειρα του λογαριασμού.')
}
function Save-Draft([string]$user, [string]$pw, [byte[]]$mime) {
    $tcp = New-Object System.Net.Sockets.TcpClient
    $ssl = $null
    try {
        $tcp.ReceiveTimeout = 30000
        $tcp.SendTimeout = 60000
        $ar = $tcp.BeginConnect($ImapHost, $ImapPort, $null, $null)
        if (-not $ar.AsyncWaitHandle.WaitOne(15000)) { throw (New-Object TimeoutException 'Unable to connect: timed out') }
        $tcp.EndConnect($ar)
        $ssl = New-Object System.Net.Security.SslStream($tcp.GetStream(), $false)
        $ssl.AuthenticateAsClient($ImapHost, $null, [System.Security.Authentication.SslProtocols]::Tls12, $false)
        $c = @{ ssl = $ssl; buf = (New-Object byte[] 65536); pos = 0; len = 0; n = 0 }
        $hello = Imap-Read $c
        if (-not $hello.StartsWith('* OK')) { throw (New-Object Exception ('IMAP: ' + $hello)) }
        [void](Imap-Cmd $c ('LOGIN ' + (Imap-Quote $user) + ' ' + (Imap-Quote $pw)))
        $box = Find-Drafts (Imap-Cmd $c 'LIST "" "*"').lines
        $c.n = $c.n + 1
        $tag = 'A' + $c.n
        Imap-Send $c ($tag + ' APPEND ' + (Imap-Quote $box) + ' (\Seen \Draft) {' + $mime.Length + "}`r`n")
        while ($true) {
            $l = Imap-Read $c
            if ($l.StartsWith('+')) { break }
            if ($l.StartsWith($tag + ' ')) { throw (New-Object Exception ('IMAP: ' + $l.Substring($tag.Length + 1))) }
        }
        $c.ssl.Write($mime, 0, $mime.Length)
        Imap-Send $c "`r`n"
        [void](Imap-Done $c $tag)
        try { [void](Imap-Cmd $c 'LOGOUT') } catch {}
        return $box
    } finally {
        if ($ssl) { try { $ssl.Dispose() } catch {} }
        $tcp.Close()
    }
}
# one line back to the helper: OK<tab>folder, or ERR<tab>Gmail's / Windows' text
try { "OK`t" + (Save-Draft $user $pw $mime) }
catch {
    $m = $_.Exception.Message
    $i = $_.Exception.InnerException
    while ($i) { $m += ' | ' + $i.Message; $i = $i.InnerException }
    "ERR`t" + $m
}
'@
function Classify-ImapError([string]$m) {
    if ($m -match 'AUTHENTICATIONFAILED|Invalid credentials|Application-specific password|Web login required') { return 'auth' }
    if ($m -match '(?i)could not be resolved|No such host|Unable to|timed out|actively refused|connection attempt failed|forcibly closed|έκλεισε τη σύνδεση|UNAVAILABLE|THROTTLED|Too many|Try again') { return 'transient' }
    return 'permanent'
}
function Explain-ImapError($ex) {
    $m = $ex.Message
    $inner = $ex.InnerException
    while ($inner) { $m += ' | ' + $inner.Message; $inner = $inner.InnerException }
    if ($m -match 'AUTHENTICATIONFAILED|Invalid credentials|Application-specific password|Web login required') {
        return "Η Google δεν δέχτηκε το email ή τον κωδικό για τα Πρόχειρα. Χρειάζεται «Κωδικός εφαρμογής» (16 γράμματα): πάτησε «Email» → «Αλλαγή λογαριασμού» και όρισέ τον ξανά. ($m)"
    }
    if ($m -match '(?i)not enabled for IMAP|IMAP access|IMAP is disabled') {
        return "Ο λογαριασμός Gmail δεν επιτρέπει IMAP, που χρειάζεται για τα Πρόχειρα. Σε Google Workspace το ενεργοποιεί ο διαχειριστής του λογαριασμού. ($m)"
    }
    if ($m -match '(?i)OVERQUOTA|quota') { return "Ο χώρος του λογαριασμού Google γέμισε· το email δεν χωράει στα Πρόχειρα. ($m)" }
    if ($m -match '(?i)could not be resolved|No such host|Unable to connect|timed out|actively refused|connection attempt failed|forcibly closed|έκλεισε τη σύνδεση') {
        return "Δεν έγινε σύνδεση με το Gmail (imap.gmail.com). Έλεγξε τη σύνδεση στο internet. ($m)"
    }
    return "Η αποθήκευση στα Πρόχειρα του Gmail απέτυχε: $m"
}

# ---------------------------------------------------------------- pairing code in a Windows popup
$Popups = New-Object System.Collections.ArrayList
function Show-Popup([string]$text) {
    $rs = [runspacefactory]::CreateRunspace()
    $rs.ApartmentState = 'STA'
    $rs.Open()
    $ps = [powershell]::Create()
    $ps.Runspace = $rs
    [void]$ps.AddScript('param($t) Add-Type -AssemblyName System.Windows.Forms; [void][System.Windows.Forms.MessageBox]::Show($t, "Οικονομικό Report", [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Information, [System.Windows.Forms.MessageBoxDefaultButton]::Button1, [System.Windows.Forms.MessageBoxOptions]::DefaultDesktopOnly)')
    [void]$ps.AddArgument($text)
    [void]$Popups.Add(@{ ps = $ps; rs = $rs; h = $ps.BeginInvoke() })
}
function Clean-Popups {
    foreach ($p in @($Popups)) {
        if ($p.h.IsCompleted) {
            try { [void]$p.ps.EndInvoke($p.h) } catch {}
            try { $p.ps.Dispose(); $p.rs.Dispose() } catch {}
            [void]$Popups.Remove($p)
        }
    }
}

# ---------------------------------------------------------------- shared database: plain files in one folder
# Only names like r/abc.1.json are accepted, inside the folder that was set with /db/config.
function Db-Path([string]$rel) {
    if ($rel -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]{0,150}(/[A-Za-z0-9][A-Za-z0-9._-]{0,150})?$' -or $rel.Contains('..')) { return $null }
    return [IO.Path]::Combine($S.dbRoot, $rel.Replace('/', '\'))
}
function Check-Root {
    if (-not $S.dbRoot) { return (Fail 400 'Δεν έχει οριστεί ο φάκελος της κοινής βάσης σε αυτόν τον υπολογιστή.' 'root') }
    if (-not [IO.Directory]::Exists($S.dbRoot)) { return (Fail 503 "Ο φάκελος της κοινής βάσης δεν είναι προσβάσιμος: $($S.dbRoot). Έλεγξε ότι ο υπολογιστής βλέπει τον SERVER." 'root') }
    return $null
}
function Log-Path { return [IO.Path]::Combine($S.dbRoot, 'changes.log') }
function Log-Size {
    $lp = Log-Path
    if (-not [IO.File]::Exists($lp)) { return [int64]0 }
    # through an open handle: the size cached by the network client can be a few seconds old
    $fs = [IO.File]::Open($lp, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
    try { return [int64]$fs.Length } finally { $fs.Close() }
}
# .NET errors arrive wrapped by PowerShell ("Exception calling ..."); look through the inner exceptions
function Is-Sharing($ex) {
    while ($ex) {
        $h = $ex.HResult -band 0xFFFF
        if ($ex -is [IO.IOException] -and ($h -eq 32 -or $h -eq 33)) { return $true }
        $ex = $ex.InnerException
    }
    return $false
}
function Is-NotFound($ex) {
    while ($ex) {
        if ($ex -is [IO.FileNotFoundException] -or $ex -is [IO.DirectoryNotFoundException]) { return $true }
        $ex = $ex.InnerException
    }
    return $false
}
function Release-Lock {
    if ($script:Lock) { try { $script:Lock.fs.Close() } catch {}; $script:Lock = $null }
}
function Expire-Lock {
    if ($script:Lock -and ([DateTime]::UtcNow - $script:Lock.t).TotalSeconds -gt 60) { Release-Lock; Log 'lock expired' }
}
function Test-DbLock([string]$root) {
    $p = [IO.Path]::Combine($root, 'db.lock')
    $a = $null
    try { $a = [IO.File]::Open($p, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None) }
    catch { if (Is-Sharing $_.Exception) { return $true }; throw }
    try {
        try { $b = [IO.File]::Open($p, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None); $b.Close(); return $false }
        catch { return $true }
    } finally { $a.Close() }
}
function Write-New([string]$full, [byte[]]$b, [int]$pos, [int]$n) {
    $dir = [IO.Path]::GetDirectoryName($full)
    if (-not [IO.Directory]::Exists($dir)) { [void][IO.Directory]::CreateDirectory($dir) }
    $tmp = $full + '.' + (New-Token).Substring(0, 8) + '.tmp'
    $fs = [IO.File]::Open($tmp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $fs.Write($b, $pos, $n); $fs.Flush($true) } finally { $fs.Close() }
    try { [IO.File]::Move($tmp, $full) } catch { try { [IO.File]::Delete($tmp) } catch {}; throw }
}
# the log may end with an unfinished line (a PC that stopped while writing); anything after it that is
# a complete line means this window is behind
function Log-Behind([int64]$expect) {
    $lp = Log-Path
    if (-not [IO.File]::Exists($lp)) { return ($expect -ne 0) }
    $fs = [IO.File]::Open($lp, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
    try {
        $len = $fs.Length
        if ($len -lt $expect) { return $true }
        if ($len -eq $expect) { return $false }
        $n = [int]($len - $expect)
        $buf = New-Object byte[] $n
        $fs.Position = $expect
        $got = 0
        while ($got -lt $n) { $r = $fs.Read($buf, $got, $n - $got); if ($r -le 0) { break }; $got += $r }
        return ([Array]::IndexOf($buf, [byte]10) -ge 0)
    } finally { $fs.Close() }
}
function Append-Log([byte[]]$b, [int]$pos, [int]$n) {
    $fs = [IO.File]::Open((Log-Path), [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::Read)
    try {
        $len = $fs.Length
        if ($len -gt 0) {
            $fs.Position = $len - 1
            if ($fs.ReadByte() -ne 10) { $fs.Position = $len; $fs.WriteByte(10) }
        }
        $fs.Position = $fs.Length
        $fs.Write($b, $pos, $n)
        $fs.Flush($true)
        return [int64]$fs.Length
    } finally { $fs.Close() }
}

# ---------------------------------------------------------------- outbox: «Αποστολή» puts the email in a queue and returns at once
# Every email is a file in %APPDATA%\OikonomikoReport\outbox, so the queue survives closing the app or a restart.
# They go one at a time, in order. Gmail is used without waiting (SendMailAsync): the main loop keeps answering
# the app and checks when the email has gone. A temporary refusal of Gmail (many emails from the same account,
# no internet) makes the queue wait and try again; the daily limit of the account or a wrong password pauses it.
$Queue = New-Object System.Collections.ArrayList
$SharedMarks = New-Object System.Collections.ArrayList
$Cur = $null
$Paused = ''
$PausedKind = ''
$WaitUntil = [DateTime]::MinValue
$MarksTry = [DateTime]::MinValue
$Backoff = @(0, 30, 60, 120, 300)
function New-QItem($d, [string]$file, [string]$status) {
    $kind = 'send'
    if ([string]$d.kind -eq 'draft') { $kind = 'draft' }
    return @{ id = [string]$d.id; kind = $kind; file = $file; status = $status; error = ''; attempts = 0
        client = [string]$d.meta.client; taxId = [string]$d.meta.taxId; dates = [string]$d.meta.dates
        to = (@(@($d.to) | Where-Object { $_ }) -join ', '); at = [IO.File]::GetLastWriteTime($file).ToString('o'); sentAt = '' }
}
function Find-QItem([string]$id) {
    foreach ($q in $Queue) { if ($q.id -eq $id) { return $q } }
    return $null
}
function Load-Queue {
    foreach ($d0 in @($OutDir, $FailDir)) { if (-not [IO.Directory]::Exists($d0)) { [void][IO.Directory]::CreateDirectory($d0) } }
    foreach ($d0 in @($OutDir, $FailDir)) {
        $st = 'queued'
        if ($d0 -eq $FailDir) { $st = 'failed' }
        foreach ($f in @([IO.Directory]::GetFiles($d0, '*.json') | Sort-Object)) {
            try {
                $q = New-QItem ([IO.File]::ReadAllText($f, $Utf8) | ConvertFrom-Json) $f $st
                if ($st -eq 'failed' -and [IO.File]::Exists($f + '.err')) { $q.error = [IO.File]::ReadAllText($f + '.err', $Utf8) }
                [void]$Queue.Add($q)
            } catch { Log "outbox: cannot read $f : $($_.Exception.Message)" }
        }
    }
    if ($Queue.Count) { Log "outbox: $($Queue.Count) emails from before" }
}
function Add-Queue($req, $data) {
    if (-not ($S.email -and $S.passwordEnc)) { return Fail 400 'Δεν έχει οριστεί το email του γραφείου.' }
    $id = [string]$data.id
    if ($id -notmatch '^[A-Za-z0-9-]{8,64}$') { return Fail 400 'Μη έγκυρο αίτημα.' }
    if (@(@($data.to) | Where-Object { $_ }).Count -eq 0) { return Fail 400 'Λείπει ο παραλήπτης.' }
    if ([string]$data.kind -and [string]$data.kind -ne 'draft') { return Fail 400 'Μη έγκυρο αίτημα.' }
    if (-not (Find-QItem $id)) {
        $file = Join-Path $OutDir (('{0:yyyyMMdd-HHmmss-fff}-' -f (Get-Date)) + $id + '.json')
        [IO.File]::WriteAllBytes($file + '.tmp', $req.bytes)
        Move-Item -Force -LiteralPath ($file + '.tmp') -Destination $file
        $q = New-QItem $data $file 'queued'
        [void]$Queue.Add($q)
        Log "queue: added $($q.kind) $($q.client) -> $($q.to)"
    }
    $ahead = @($Queue | Where-Object { $_.status -eq 'queued' -or $_.status -eq 'sending' -or $_.status -eq 'waiting' }).Count - 1
    return Reply 200 @{ ok = $true; id = $id; ahead = [Math]::Max(0, $ahead) }
}
function Pause-Queue([string]$kind, [string]$text) {
    $script:Paused = $text
    $script:PausedKind = $kind
    Log "queue paused: $text"
}
function Classify-SmtpError($ex) {
    $m = ''
    $code = $null
    $recipient = $false
    $e = $ex
    while ($e) {
        $m += ' ' + $e.Message
        if ($e -is [System.Net.Mail.SmtpFailedRecipientException]) { $recipient = $true }
        if ($e -is [System.Net.Mail.SmtpException] -and $null -eq $code) { $code = [int]$e.StatusCode }
        $e = $e.InnerException
    }
    if ($m -match '5\.4\.5|sending limit|sending quota') { return 'quota' }
    if ($m -match '\b5\.7\.[089]\b|Authentication|Username and Password|not authenticated|Application-specific password') { return 'auth' }
    if ($recipient -or $m -match '5\.1\.\d|not in the form required') { return 'recipient' }
    if ($ex -is [TimeoutException] -or $null -eq $code -or $code -eq -1 -or ($code -ge 400 -and $code -lt 500)) { return 'transient' }
    return 'permanent'
}
function Fail-Item($q, [string]$text) {
    $q.status = 'failed'
    $q.error = $text
    try {
        if (-not $q.file.StartsWith($FailDir)) {
            $dest = Join-Path $FailDir ([IO.Path]::GetFileName($q.file))
            if ([IO.File]::Exists($q.file)) { Move-Item -Force -LiteralPath $q.file -Destination $dest }
            $q.file = $dest
        }
        [IO.File]::WriteAllText($q.file + '.err', $text, $Utf8)
    } catch { Log "outbox: $($_.Exception.Message)" }
    Log "queue: failed $($q.client): $text"
}
function Start-Send($q) {
    if (-not ($S.email -and $S.passwordEnc)) { Pause-Queue 'auth' 'Δεν έχει οριστεί το email του γραφείου. Όρισέ το από το κουμπί «Email» και πάτησε «Συνέχεια».'; return }
    try { $pw = (New-Object System.Management.Automation.PSCredential('x', (ConvertTo-SecureString $S.passwordEnc))).GetNetworkCredential().Password }
    catch { Pause-Queue 'auth' 'Ο αποθηκευμένος κωδικός δεν ανοίγει σε αυτόν τον χρήστη των Windows. Πάτησε «Email» → «Αλλαγή λογαριασμού», όρισέ τον ξανά και πάτησε «Συνέχεια».'; return }
    try { $d = [IO.File]::ReadAllText($q.file, $Utf8) | ConvertFrom-Json }
    catch { Fail-Item $q "Το email της ουράς δεν διαβάζεται: $($_.Exception.Message)"; return }
    $msg = $null
    try {
        $msg = New-Message $S.email $S.name @($d.to) @($d.cc) ([string]$d.subject) ([string]$d.body) @($d.attachments) ([string]$d.html) @($d.images)
        $smtp = Get-Smtp $S.email $pw
        $reused = $script:Smtp.n -gt 0
        $task = $smtp.SendMailAsync($msg)
    } catch {
        if ($msg) { $msg.Dispose() }
        Drop-Smtp
        Fail-Item $q (Explain-SmtpError $_.Exception)
        return
    }
    $q.status = 'sending'
    $q.error = ''
    $q.attempts++
    $script:Cur = @{ q = $q; msg = $msg; smtp = $smtp; task = $task; started = [DateTime]::UtcNow; reused = $reused; cancelled = $false }
}
function Finish-Send {
    $c = $script:Cur
    $script:Cur = $null
    $q = $c.q
    $t = $c.task
    if ($t.IsCompleted -and -not $t.IsFaulted -and -not $t.IsCanceled) {
        try { $c.msg.Dispose() } catch {}
        if ($script:Smtp) { $script:Smtp.t = [DateTime]::UtcNow; $script:Smtp.n++ }
        $q.status = 'sent'
        $q.sentAt = (Get-Date).ToString('o')
        $q.error = ''
        try { [IO.File]::Delete($q.file) } catch { Log "outbox: cannot delete $($q.file)" }
        [void]$PendingSent.Add(@{ at = $q.sentAt; taxId = $q.taxId; client = $q.client; dates = $q.dates; to = $q.to })
        [void]$SharedMarks.Add(@{ at = $q.sentAt; taxId = $q.taxId; client = $q.client; dates = $q.dates; to = $q.to; pc = $env:COMPUTERNAME })
        Log ("queue: sent {0} -> {1} in {2} ms ({3} connection)" -f $q.client, $q.to, [int]([DateTime]::UtcNow - $c.started).TotalMilliseconds, $(if ($c.reused) { 'same' } else { 'new' }))
        $sent = @($Queue | Where-Object { $_.status -eq 'sent' })
        if ($sent.Count -gt 100) { foreach ($x in $sent[0..($sent.Count - 101)]) { [void]$Queue.Remove($x) } }
        return
    }
    $ex = $null
    if ($t.IsFaulted -and $t.Exception) { $ex = $t.Exception.InnerException }
    if (-not $ex) { $ex = New-Object System.TimeoutException('Το Gmail δεν απάντησε για 3 λεπτά.') }
    if ($t.IsCompleted) { try { $c.msg.Dispose() } catch {} }
    Drop-Smtp
    $kind = Classify-SmtpError $ex
    $text = Explain-SmtpError $ex
    Log "queue: $kind error for $($q.client): $($ex.Message)"
    if ($kind -eq 'auth' -or $kind -eq 'quota') {
        $q.status = 'queued'
        $q.attempts = 0
        if ($kind -eq 'quota') { $text = "Το Gmail του γραφείου έφτασε το όριο αποστολών της ημέρας (για όλους τους υπολογιστές μαζί). Τα email που απομένουν περιμένουν στην ουρά: πάτησε «Συνέχεια» αργότερα ή αύριο. ($($ex.Message))" }
        else { $text += ' Η ουρά σταμάτησε: διόρθωσε τον λογαριασμό από το «Email» και πάτησε «Συνέχεια».' }
        Pause-Queue $kind $text
        return
    }
    if ($kind -eq 'transient') {
        # the kept connection had been closed by Gmail: at once with a new one
        if ($c.reused -and $q.attempts -eq 1) { $q.status = 'queued'; $q.attempts = 0; return }
        if ($q.attempts -lt 5) {
            $q.status = 'waiting'
            $q.error = $text
            $script:WaitUntil = [DateTime]::UtcNow.AddSeconds($Backoff[$q.attempts])
            return
        }
    }
    Fail-Item $q $text
}
function Start-Draft($q) {
    if (-not ($S.email -and $S.passwordEnc)) { Pause-Queue 'auth' 'Δεν έχει οριστεί το email του γραφείου. Όρισέ το από το κουμπί «Email» και πάτησε «Συνέχεια».'; return }
    try { $pw = (New-Object System.Management.Automation.PSCredential('x', (ConvertTo-SecureString $S.passwordEnc))).GetNetworkCredential().Password }
    catch { Pause-Queue 'auth' 'Ο αποθηκευμένος κωδικός δεν ανοίγει σε αυτόν τον χρήστη των Windows. Πάτησε «Email» → «Αλλαγή λογαριασμού», όρισέ τον ξανά και πάτησε «Συνέχεια».'; return }
    try { $d = [IO.File]::ReadAllText($q.file, $Utf8) | ConvertFrom-Json }
    catch { Fail-Item $q "Το email της ουράς δεν διαβάζεται: $($_.Exception.Message)"; return }
    $msg = $null
    $rs = $null
    $ps = $null
    try {
        $msg = New-Message $S.email $S.name @($d.to) @($d.cc) ([string]$d.subject) ([string]$d.body) @($d.attachments) ([string]$d.html) @($d.images)
        $mime = Mime-Bytes $msg
        $rs = [runspacefactory]::CreateRunspace()
        $rs.Open()
        $ps = [powershell]::Create()
        $ps.Runspace = $rs
        [void]$ps.AddScript($ImapCode)
        [void]$ps.AddArgument($S.email)
        [void]$ps.AddArgument($pw)
        [void]$ps.AddArgument($mime)
        [void]$ps.AddArgument($ImapHost)
        [void]$ps.AddArgument($ImapPort)
        $ar = $ps.BeginInvoke()
    } catch {
        if ($ps) { try { $ps.Dispose() } catch {} }
        if ($rs) { try { $rs.Dispose() } catch {} }
        Fail-Item $q ('Το πρόχειρο δεν ετοιμάστηκε: ' + $_.Exception.Message)
        return
    } finally { if ($msg) { $msg.Dispose() } }
    $q.status = 'sending'
    $q.error = ''
    $q.attempts++
    $script:Cur = @{ q = $q; kind = 'draft'; ps = $ps; rs = $rs; ar = $ar; started = [DateTime]::UtcNow; size = $mime.Length }
}
function Finish-Draft {
    $c = $script:Cur
    $script:Cur = $null
    $q = $c.q
    $r = ''
    try { $r = [string](@($c.ps.EndInvoke($c.ar)) | Select-Object -Last 1) } catch { $r = "ERR`t" + $_.Exception.Message }
    try { $c.ps.Dispose() } catch {}
    try { $c.rs.Dispose() } catch {}
    $ms = [int]([DateTime]::UtcNow - $c.started).TotalMilliseconds
    if ($r.StartsWith("OK`t")) {
        # done: not marked as sent anywhere, a draft is not an email that left
        $q.status = 'sent'
        $q.sentAt = (Get-Date).ToString('o')
        $q.error = ''
        try { [IO.File]::Delete($q.file) } catch { Log "outbox: cannot delete $($q.file)" }
        Log ("queue: draft {0} -> {1} saved in {2} ({3} bytes) in {4} ms" -f $q.client, $q.to, $r.Substring(3), $c.size, $ms)
        $sent = @($Queue | Where-Object { $_.status -eq 'sent' })
        if ($sent.Count -gt 100) { foreach ($x in $sent[0..($sent.Count - 101)]) { [void]$Queue.Remove($x) } }
        return
    }
    $m = $r -replace "^ERR`t", ''
    if (-not $m) { $m = 'Χωρίς απάντηση από το Gmail.' }
    $kind = Classify-ImapError $m
    $text = Explain-ImapError (New-Object Exception $m)
    Log "queue: draft $kind error for $($q.client) after $ms ms: $m"
    if ($kind -eq 'auth') {
        $q.status = 'queued'
        $q.attempts = 0
        Pause-Queue 'auth' ($text + ' Η ουρά σταμάτησε: διόρθωσε τον λογαριασμό από το «Email» και πάτησε «Συνέχεια».')
        return
    }
    if ($kind -eq 'transient' -and $q.attempts -lt 5) {
        $q.status = 'waiting'
        $q.error = $text
        $script:WaitUntil = [DateTime]::UtcNow.AddSeconds($Backoff[$q.attempts])
        return
    }
    Fail-Item $q $text
}
function Pump-Queue {
    if ($script:Cur) {
        $c = $script:Cur
        if ($c.kind -eq 'draft') {
            if ($c.ar.IsCompleted) { Finish-Draft }
            elseif (([DateTime]::UtcNow - $c.started).TotalMinutes -gt 10) {
                # every network step has its own time limit, so this should never happen
                try { [void]$c.ps.BeginStop($null, $null) } catch {}
                $script:Cur = $null
                Fail-Item $c.q 'Το Gmail δεν απάντησε για 10 λεπτά. Δες στα Πρόχειρα του Gmail αν αποθηκεύτηκε πριν πατήσεις «Ξανά».'
            }
            return
        }
        if ($c.task.IsCompleted) { Finish-Send; return }
        $age = ([DateTime]::UtcNow - $c.started).TotalSeconds
        if ($age -gt 180 -and -not $c.cancelled) { $c.cancelled = $true; try { $c.smtp.SendAsyncCancel() } catch {}; Log 'queue: no answer from Gmail for 3 minutes' }
        elseif ($age -gt 240) { Finish-Send }
        return
    }
    if ($script:Paused -or [DateTime]::UtcNow -lt $script:WaitUntil) { return }
    foreach ($q in $Queue) {
        if ($q.status -eq 'queued' -or $q.status -eq 'waiting') {
            if ($q.kind -eq 'draft') { Start-Draft $q } else { Start-Send $q }
            return
        }
    }
}
# a sent email is marked in the shared database by the helper itself, so the other PCs see «έχει ήδη σταλεί»
# even when the app was closed before the email went
function Flush-Marks {
    if (-not $S.dbRoot) { $SharedMarks.Clear(); return }
    if (([DateTime]::UtcNow - $script:MarksTry).TotalSeconds -lt 5) { return }
    $script:MarksTry = [DateTime]::UtcNow
    if ($SharedMarks.Count -gt 500) { $SharedMarks.RemoveRange(0, $SharedMarks.Count - 500) }
    try {
        if (-not [IO.File]::Exists([IO.Path]::Combine($S.dbRoot, 'oikonomiko-report-db.json'))) { return }
        $fs = [IO.File]::Open([IO.Path]::Combine($S.dbRoot, 'db.lock'), [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
        try {
            $ops = @(foreach ($m in $SharedMarks) { @{ t = 's'; e = $m } })
            $line = @{ v = 1; at = [DateTime]::UtcNow.ToString('o'); pc = $env:COMPUTERNAME; k = ('helper-' + $env:COMPUTERNAME); ops = $ops }
            $b = $Utf8.GetBytes((ConvertTo-Json -InputObject $line -Depth 6 -Compress) + "`n")
            [void](Append-Log $b 0 $b.Length)
            $SharedMarks.Clear()
        } finally { $fs.Close() }
    } catch { if (-not (Is-Sharing $_.Exception)) { Log "shared sent mark: $($_.Exception.Message)" } }
}
function Handle-Queue($req, $data) {
    $path = $req.path
    if ($path -eq '/queue/add') { return Add-Queue $req $data }
    if ($path -eq '/queue/resume') {
        $script:Paused = ''; $script:PausedKind = ''; $script:WaitUntil = [DateTime]::MinValue
        return Reply 200 @{ ok = $true }
    }
    if ($path -eq '/queue/clear') {
        foreach ($q in @($Queue | Where-Object { $_.status -eq 'sent' })) { [void]$Queue.Remove($q) }
        return Reply 200 @{ ok = $true }
    }
    $q = Find-QItem ([string]$data.id)
    if (-not $q) { return Fail 404 'Το email δεν υπάρχει πια στην ουρά.' }
    if ($path -eq '/queue/retry') {
        if ($q.status -ne 'failed') { return Reply 200 @{ ok = $true } }
        $dest = Join-Path $OutDir ([IO.Path]::GetFileName($q.file))
        if ([IO.File]::Exists($q.file)) { Move-Item -Force -LiteralPath $q.file -Destination $dest }
        if ([IO.File]::Exists($q.file + '.err')) { [IO.File]::Delete($q.file + '.err') }
        $q.file = $dest; $q.status = 'queued'; $q.attempts = 0; $q.error = ''
        [void]$Queue.Remove($q); [void]$Queue.Add($q)
        return Reply 200 @{ ok = $true }
    }
    if ($path -eq '/queue/cancel') {
        if ($q.status -eq 'sending') { return Fail 409 'Το email στέλνεται αυτή τη στιγμή.' }
        if ($q.status -ne 'sent') {
            foreach ($f in @($q.file, ($q.file + '.err'))) { if ([IO.File]::Exists($f)) { [IO.File]::Delete($f) } }
            Log "queue: removed $($q.client) -> $($q.to)"
        }
        [void]$Queue.Remove($q)
        return Reply 200 @{ ok = $true }
    }
    return Fail 404 'Άγνωστο αίτημα.'
}

# ---------------------------------------------------------------- the application, opened from here (version 9)
# Opened as a file, the application shared the storage of every HTML file opened in the browser: any such file
# could read the token and use this helper. Now the helper gives the application at http://127.0.0.1:47321/ and
# answers only that page. The application is read from the folder where «Εγκατάσταση.cmd» ran (app-folder.txt):
# the newest «Oikonomiko_Report V<n>.html» there, so a new version in that folder on the SERVER is seen by every
# PC. A copy is kept here for the times the SERVER is not reachable.
$AppDir = ''
try { $AppDir = ([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'app-folder.txt'), $Utf8)).Trim() } catch {}
$AppCache = Join-Path $Dir 'app.html'
$Hosts = @("127.0.0.1:$Port", "localhost:$Port")
$Origins = @("http://127.0.0.1:$Port", "http://localhost:$Port")
function Find-App {
    if (-not $AppDir) { return $null }
    $best = $null
    $bv = -1
    try {
        foreach ($f in @([IO.Directory]::GetFiles($AppDir, 'Oikonomiko_Report*.html'))) {
            $v = 0
            if ([IO.Path]::GetFileName($f) -match 'V(\d+)') { $v = [int]$Matches[1] }
            if ($v -gt $bv) { $bv = $v; $best = $f }
        }
    } catch { Log "app folder: $($_.Exception.Message)" }
    return $best
}
function App-Page {
    $f = Find-App
    $b = $null
    if ($f) {
        try {
            $b = [IO.File]::ReadAllBytes($f)
            try { [IO.File]::WriteAllBytes($AppCache + '.tmp', $b); Move-Item -Force -LiteralPath ($AppCache + '.tmp') -Destination $AppCache } catch {}
        } catch { Log "app: $($_.Exception.Message)"; $b = $null }
    }
    if ($null -eq $b -and [IO.File]::Exists($AppCache)) { $b = [IO.File]::ReadAllBytes($AppCache) }
    if ($null -ne $b) { return @{ code = 200; raw = $b; type = 'text/html; charset=utf-8'; page = $true } }
    $where = [Net.WebUtility]::HtmlEncode($(if ($AppDir) { $AppDir } else { '(δεν έχει οριστεί)' }))
    $t = '<!DOCTYPE html><html lang="el"><head><meta charset="utf-8"><title>Οικονομικό Report</title></head><body style="font:16px Arial,sans-serif;margin:40px;color:#22303e">' +
        '<h2>Δεν βρέθηκε η εφαρμογή</h2><p>Ο βοηθός ψάχνει το αρχείο «Oikonomiko_Report V….html» στον φάκελο:</p><p><b>' + $where + '</b></p>' +
        '<p>Έλεγξε ότι ο υπολογιστής βλέπει τον SERVER, ή τρέξε την «Εγκατάσταση.cmd» από τον φάκελο όπου βρίσκεται η εφαρμογή.</p></body></html>'
    return @{ code = 404; raw = $Utf8.GetBytes($t); type = 'text/html; charset=utf-8'; page = $true }
}

function Reply([int]$code, $obj) { return @{ code = $code; body = $obj } }
function Raw([byte[]]$bytes) { return @{ code = 200; raw = $bytes } }
function Fail([int]$code, [string]$text, [string]$kind = 'error') { return @{ code = $code; body = @{ ok = $false; code = $kind; error = $text } } }

function Handle-Db($req, $data) {
    $path = $req.path
    if ($path -eq '/db/config') {
        $root = ([string]$data.root).Trim().TrimEnd('\', '/')
        if ($root -notmatch '^(\\\\[^\\/]+\\[^\\/]+|[A-Za-z]:\\[^\\/])') { return Fail 400 'Γράψε ολόκληρη τη διαδρομή του φακέλου, π.χ. \\SERVER\d2\Οικονομικό Report - κοινή βάση' }
        try {
            if (-not [IO.Directory]::Exists($root)) {
                $parent = [IO.Path]::GetDirectoryName($root)
                if (-not $parent -or -not [IO.Directory]::Exists($parent)) { return Fail 400 "Δεν βρέθηκε ο φάκελος $parent. Έλεγξε τη διαδρομή και ότι ο υπολογιστής βλέπει τον SERVER." }
                [void][IO.Directory]::CreateDirectory($root)
            }
            $probe = [IO.Path]::Combine($root, ('write-test-' + (New-Token).Substring(0, 8) + '.tmp'))
            $bytes = $Utf8.GetBytes('Οικονομικό Report ' + $env:COMPUTERNAME)
            [IO.File]::WriteAllBytes($probe, $bytes)
            $back = [IO.File]::ReadAllBytes($probe)
            [IO.File]::Delete($probe)
            if ([Convert]::ToBase64String($back) -ne [Convert]::ToBase64String($bytes)) { return Fail 400 'Ο φάκελος δεν επέστρεψε σωστά το δοκιμαστικό αρχείο.' }
            Release-Lock
            $lockOk = Test-DbLock $root
        } catch { return Fail 400 "Ο φάκελος δεν είναι προσβάσιμος για γράψιμο: $($_.Exception.Message)" }
        $S.dbRoot = $root
        Save-Settings $S
        Log "shared database folder: $root (lock test: $lockOk)"
        return Reply 200 @{ ok = $true; root = $root; lockOk = $lockOk; pc = $env:COMPUTERNAME }
    }
    # letting go of the lock needs nothing from the SERVER: when it stops answering in the middle of a save, the lock
    # must not stay here and make every next save of this PC wait
    if ($path -eq '/db/unlock') {
        if ($script:Lock -and ([string]$data.lockId) -eq $script:Lock.id) { Release-Lock }
        return Reply 200 @{ ok = $true }
    }
    $e = Check-Root
    if ($e) { return $e }
    if ($path -eq '/db/tail') {
        $off = [int64]$data.offset
        $lp = Log-Path
        if (-not [IO.File]::Exists($lp)) {
            if ($off -eq 0) { return Raw (New-Object byte[] 0) }
            return Fail 409 'Το changes.log της κοινής βάσης λείπει.' 'reset'
        }
        $fs = [IO.File]::Open($lp, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
        try {
            $len = $fs.Length
            if ($off -lt 0 -or $off -gt $len) { return Fail 409 'Το changes.log της κοινής βάσης άλλαξε.' 'reset' }
            $n = [int][Math]::Min($len - $off, $TailMax)
            $buf = New-Object byte[] $n
            $fs.Position = $off
            $got = 0
            while ($got -lt $n) { $r = $fs.Read($buf, $got, $n - $got); if ($r -le 0) { break }; $got += $r }
            if ($got -lt $n) { [Array]::Resize([ref]$buf, $got) }
            return Raw $buf
        } finally { $fs.Close() }
    }
    if ($path -eq '/db/readmany') {
        $ms = New-Object IO.MemoryStream
        foreach ($rel in @($data.paths)) {
            $full = Db-Path ([string]$rel)
            $bytes = $null
            if ($full -and [IO.File]::Exists($full)) {
                try { $bytes = [IO.File]::ReadAllBytes($full) } catch { if (-not (Is-NotFound $_.Exception)) { throw }; $bytes = $null }
            }
            $len = '-1'
            if ($null -ne $bytes) { $len = [string]$bytes.Length }
            $hd = [Text.Encoding]::ASCII.GetBytes($len + "`n")
            $ms.Write($hd, 0, $hd.Length)
            if ($null -ne $bytes -and $bytes.Length -gt 0) { $ms.Write($bytes, 0, $bytes.Length) }
        }
        return Raw $ms.ToArray()
    }
    if ($path -eq '/db/lock') {
        Expire-Lock
        if ($script:Lock) { return Fail 409 'Αποθήκευση σε εξέλιξη από άλλο παράθυρο αυτού του υπολογιστή.' 'busy' }
        $p = [IO.Path]::Combine($S.dbRoot, 'db.lock')
        $fs = $null
        for ($i = 0; $i -lt 3 -and -not $fs; $i++) {
            try { $fs = [IO.File]::Open($p, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None) }
            catch { if (-not (Is-Sharing $_.Exception)) { throw }; Start-Sleep -Milliseconds 60 }
        }
        if (-not $fs) { return Fail 409 'Άλλος υπολογιστής αποθηκεύει στην κοινή βάση.' 'busy' }
        $script:Lock = @{ fs = $fs; id = (New-Token); t = [DateTime]::UtcNow }
        try { $size = Log-Size } catch { Release-Lock; throw }
        return Reply 200 @{ ok = $true; lockId = $script:Lock.id; size = $size }
    }
    if ($path -eq '/db/commit') {
        # body: one JSON line {lock, expect, files:[{p, n}], append}, then the bytes of each file, then the log line
        $b = $req.bytes
        $nl = [Array]::IndexOf($b, [byte]10)
        if ($nl -lt 0) { return Fail 400 'Μη έγκυρο αίτημα.' }
        $h = $Utf8.GetString($b, 0, $nl) | ConvertFrom-Json
        Expire-Lock
        if (-not $script:Lock -or ([string]$h.lock) -ne $script:Lock.id) { return Fail 409 'Το κλείδωμα της κοινής βάσης έληξε. Δοκίμασε ξανά.' 'lock' }
        $script:Lock.t = [DateTime]::UtcNow
        $pos = [int64]($nl + 1)
        $parts = New-Object System.Collections.ArrayList
        foreach ($f in @($h.files)) {
            $n = [int64]$f.n
            $full = Db-Path ([string]$f.p)
            if (-not $full -or $n -lt 0 -or $pos + $n -gt $b.Length) { return Fail 400 'Μη έγκυρο αίτημα.' }
            [void]$parts.Add(@{ full = $full; pos = $pos; n = $n })
            $pos += $n
        }
        $an = [int64]$h.append
        if ($an -lt 0 -or $pos + $an -ne $b.Length) { return Fail 400 'Μη έγκυρο αίτημα.' }
        if ($an -gt 0 -and (Log-Behind ([int64]$h.expect))) { return Fail 409 'Η κοινή βάση άλλαξε τη στιγμή της αποθήκευσης.' 'stale' }
        foreach ($x in $parts) { Write-New $x.full $b ([int]$x.pos) ([int]$x.n) }
        if ($an -gt 0) { $size = Append-Log $b ([int]$pos) ([int]$an) } else { $size = Log-Size }
        return Reply 200 @{ ok = $true; size = $size }
    }
    return Fail 404 'Άγνωστο αίτημα.'
}

function Handle($req) {
    # only by the names of this PC: a web page whose name points to 127.0.0.1 is refused
    if ($Hosts -notcontains ([string]$req.headers['host'])) { return Fail 403 'Ο βοηθός δέχεται αιτήματα μόνο από την εφαρμογή.' 'origin' }
    if ($req.method -eq 'GET' -and ($req.path -eq '/' -or $req.path -eq '/index.html')) { return App-Page }
    if ($req.path -eq '/favicon.ico') { return Fail 404 'Άγνωστο αίτημα.' }
    # everything else only from the application opened here: not from an HTML file opened in the browser (its
    # Origin is "null"), not from another page; the browser says it in Origin and Sec-Fetch-Site
    $origin = [string]$req.headers['origin']
    $site = [string]$req.headers['sec-fetch-site']
    if (($origin -and $Origins -notcontains $origin) -or ($site -and $site -ne 'same-origin')) {
        return Fail 403 'Ο βοηθός δέχεται αιτήματα μόνο από την εφαρμογή, όπως ανοίγει από τη συντόμευση «Οικονομικό Report» (http://127.0.0.1:47321).' 'origin'
    }
    $authed = ($S.token -ne '' -and $req.headers['x-token'] -eq $S.token)
    $data = $null
    if ($req.bytes.Length -gt 0 -and ([string]$req.headers['content-type']) -match 'json') {
        try { $data = $Utf8.GetString($req.bytes) | ConvertFrom-Json } catch { return Fail 400 'Μη έγκυρο αίτημα.' }
    }
    if ($null -eq $data) { $data = New-Object psobject }
    $path = $req.path
    if ($path -eq '/status' -and $req.method -eq 'GET') {
        $st = @{ ok = $true; version = $Version; configured = [bool]($S.email -and $S.passwordEnc); authorized = $authed; db = $true; queue = $true; drafts = $true }
        if ($authed) { $st.dbRoot = $S.dbRoot; $st.pc = $env:COMPUTERNAME }
        return Reply 200 $st
    }
    if ($path -eq '/pair/start' -and $req.method -eq 'POST') {
        if ([DateTime]::UtcNow -lt $script:LockedUntil) { return Fail 429 'Πολλές λάθος προσπάθειες. Δοκίμασε ξανά σε 10 λεπτά.' }
        if ($script:Code -and ([DateTime]::UtcNow - $script:CodeAt).TotalSeconds -lt 15) { return Reply 200 @{ ok = $true; shown = $false } }
        $script:Code = New-Code
        $script:CodeAt = [DateTime]::UtcNow
        $script:Fails = 0
        Show-Popup ("Κωδικός σύνδεσης για το Οικονομικό Report:`r`n`r`n            " + $script:Code + "`r`n`r`nΓράψε τον στην εφαρμογή. Ισχύει για 10 λεπτά. Αν δεν τον ζήτησες εσύ, πάτησε OK και αγνόησέ τον.")
        Log 'pairing code shown'
        return Reply 200 @{ ok = $true; shown = $true }
    }
    if ($path -eq '/pair' -and $req.method -eq 'POST') {
        if ([DateTime]::UtcNow -lt $script:LockedUntil) { return Fail 429 'Πολλές λάθος προσπάθειες. Δοκίμασε ξανά σε 10 λεπτά.' }
        $valid = [bool]$script:Code -and ([DateTime]::UtcNow - $script:CodeAt).TotalMinutes -lt 10
        if ($valid -and ([string]$data.code) -eq $script:Code) {
            if (-not $S.token) { $S.token = New-Token; Save-Settings $S }
            $script:Code = ''
            $script:Fails = 0
            Log 'browser paired'
            return Reply 200 @{ ok = $true; token = $S.token }
        }
        $script:Fails++
        if ($script:Fails -ge 5) {
            $script:Code = ''; $script:Fails = 0; $script:LockedUntil = [DateTime]::UtcNow.AddMinutes(10)
            Log 'pairing locked for 10 minutes'
            return Fail 429 'Πολλές λάθος προσπάθειες. Δοκίμασε ξανά σε 10 λεπτά.'
        }
        if (-not $valid) { return Fail 403 'Ο κωδικός έληξε ή δεν έχει ζητηθεί. Πάτησε «Εμφάνιση κωδικού ξανά».' }
        return Fail 403 'Λάθος κωδικός σύνδεσης. Δες τον κωδικό στο παράθυρο των Windows «Οικονομικό Report».'
    }
    if (-not $authed) { return Fail 401 'Η εφαρμογή δεν είναι συνδεδεμένη με τον βοηθό.' 'auth' }

    if ($path -eq '/queue' -and $req.method -eq 'GET') {
        $items = @(foreach ($q in $Queue) { @{ id = $q.id; kind = $q.kind; client = $q.client; taxId = $q.taxId; dates = $q.dates; to = $q.to; status = $q.status; error = $q.error; attempts = $q.attempts; at = $q.at; sentAt = $q.sentAt } })
        $wait = 0
        if ([DateTime]::UtcNow -lt $script:WaitUntil) { $wait = [int][Math]::Ceiling(($script:WaitUntil - [DateTime]::UtcNow).TotalSeconds) }
        return Reply 200 @{ ok = $true; paused = $script:Paused; pausedKind = $script:PausedKind; wait = $wait; items = $items }
    }
    if ($path.StartsWith('/queue/') -and $req.method -eq 'POST') { return Handle-Queue $req $data }
    if ($path.StartsWith('/db/') -and $req.method -eq 'POST') {
        if ($script:Lock) { $script:Lock.t = [DateTime]::UtcNow }
        return Handle-Db $req $data
    }
    if ($path -eq '/config' -and $req.method -eq 'POST') {
        $email = ([string]$data.email).Trim()
        $pw = ([string]$data.password) -replace '\s', ''
        $name = ([string]$data.name).Trim()
        if ($email -notmatch '^[^@\s]+@[^@\s]+\.[^@\s.]{2,}$' -or $pw.Length -lt 8) { return Fail 400 'Συμπλήρωσε σωστά το email και τον κωδικό εφαρμογής.' }
        if ($script:Cur) { return Fail 409 'Ένα email της ουράς στέλνεται αυτή τη στιγμή. Ξαναδοκίμασε σε λίγα δευτερόλεπτα.' }
        Drop-Smtp
        $test = New-Smtp $email $pw
        try {
            Send-Mail $test $email $name @($email) @() 'Οικονομικό Report: δοκιμαστικό μήνυμα' "Το Οικονομικό Report μπορεί πλέον να στέλνει αναφορές από αυτόν τον λογαριασμό.`r`n`r`nΑυτό είναι αυτόματο δοκιμαστικό μήνυμα." @()
        } catch { return Fail 400 (Explain-SmtpError $_.Exception) } finally { try { $test.Dispose() } catch {} }
        $S.email = $email
        $S.name = $name
        $S.passwordEnc = (ConvertTo-SecureString $pw -AsPlainText -Force | ConvertFrom-SecureString)
        Save-Settings $S
        if ($script:PausedKind -eq 'auth') { $script:Paused = ''; $script:PausedKind = '' }
        Log "email account set: $email"
        return Reply 200 @{ ok = $true }
    }
    if ($path -eq '/settings' -and $req.method -eq 'GET') {
        return Reply 200 @{ ok = $true; email = $S.email; name = $S.name; templates = @($S.templates); recipients = $S.recipients; sent = @($S.sent | Select-Object -Last 2000) }
    }
    if ($path -eq '/settings' -and $req.method -eq 'POST') {
        if ($data.PSObject.Properties['templates']) {
            # version 8: a template with fonts and pictures keeps its html too
            $S.templates = @(@($data.templates) | Where-Object { $_ } | ForEach-Object {
                $t = @{ id = [string]$_.id; name = [string]$_.name; subject = [string]$_.subject; body = [string]$_.body }
                if ($_.html) { $t.html = [string]$_.html }
                $t
            })
        }
        if ($data.PSObject.Properties['recipients'] -and $data.recipients) {
            foreach ($p in $data.recipients.PSObject.Properties) {
                if ($null -eq $p.Value) { $S.recipients.Remove($p.Name) }
                else { $S.recipients[$p.Name] = @{ to = [string]$p.Value.to; cc = [string]$p.Value.cc; templateId = [string]$p.Value.templateId } }
            }
        }
        Save-Settings $S
        return Reply 200 @{ ok = $true }
    }
    if ($path -eq '/forget' -and $req.method -eq 'POST') {
        if ($script:Cur) { return Fail 409 'Ένα email της ουράς στέλνεται αυτή τη στιγμή. Ξαναδοκίμασε σε λίγα δευτερόλεπτα.' }
        Drop-Smtp
        $S.email = ''; $S.name = ''; $S.passwordEnc = ''
        Save-Settings $S
        Log 'email account removed'
        return Reply 200 @{ ok = $true }
    }
    return Fail 404 'Άγνωστο αίτημα.'
}

function Find-HeaderEnd([byte[]]$a) {
    $max = [Math]::Min($a.Length, 32768) - 4
    for ($i = 0; $i -le $max; $i++) {
        if ($a[$i] -eq 13 -and $a[$i + 1] -eq 10 -and $a[$i + 2] -eq 13 -and $a[$i + 3] -eq 10) { return $i }
    }
    return -1
}
function Read-Request($stream) {
    $stream.ReadTimeout = 10000
    $buf = New-Object byte[] 65536
    $ms = New-Object IO.MemoryStream
    $headerEnd = -1
    while ($headerEnd -lt 0) {
        $n = $stream.Read($buf, 0, $buf.Length)
        if ($n -le 0) { return $null }
        $ms.Write($buf, 0, $n)
        $headerEnd = Find-HeaderEnd $ms.ToArray()
        if ($headerEnd -lt 0 -and $ms.Length -gt 32768) { return $null }
    }
    $all = $ms.ToArray()
    $lines = [Text.Encoding]::ASCII.GetString($all, 0, $headerEnd) -split "`r`n"
    $first = $lines[0] -split ' '
    $headers = @{}
    foreach ($l in ($lines | Select-Object -Skip 1)) {
        $i = $l.IndexOf(':')
        if ($i -gt 0) { $headers[$l.Substring(0, $i).Trim().ToLower()] = $l.Substring($i + 1).Trim() }
    }
    $len = 0
    if ($headers['content-length']) { $len = [int]$headers['content-length'] }
    if ($len -lt 0 -or $len -gt 64MB) { return $null }
    $body = New-Object byte[] $len
    $start = $headerEnd + 4
    $got = [Math]::Min($all.Length - $start, $len)
    if ($got -gt 0) { [Array]::Copy($all, $start, $body, 0, $got) } else { $got = 0 }
    while ($got -lt $len) {
        $n = $stream.Read($body, $got, $len - $got)
        if ($n -le 0) { break }
        $got += $n
    }
    if ($got -lt $len) { return $null }
    return @{ method = $first[0].ToUpper(); path = ($first[1] -split '\?')[0]; headers = $headers; bytes = $body }
}
function Send-Response($stream, [int]$code, $res) {
    $reasons = @{ 200 = 'OK'; 204 = 'No Content'; 400 = 'Bad Request'; 401 = 'Unauthorized'; 403 = 'Forbidden'; 404 = 'Not Found'; 409 = 'Conflict'; 429 = 'Too Many Requests'; 500 = 'Internal Server Error'; 502 = 'Bad Gateway'; 503 = 'Service Unavailable' }
    $type = 'application/json; charset=utf-8'
    $bytes = New-Object byte[] 0
    if ($null -ne $res.raw) { $bytes = [byte[]]$res.raw; $type = 'application/octet-stream' }
    elseif ($null -ne $res.body) { $bytes = $Utf8.GetBytes((ConvertTo-Json -InputObject $res.body -Depth 8 -Compress)) }
    if ($res.type) { $type = $res.type }
    # no CORS headers: the application is the same page as the helper; the page itself cannot go in a frame
    $page = ''
    if ($res.page) { $page = "X-Frame-Options: DENY`r`nContent-Security-Policy: frame-ancestors 'none'`r`n" }
    $head = "HTTP/1.1 $code $($reasons[$code])`r`n" +
        "Content-Type: $type`r`n" +
        "X-Content-Type-Options: nosniff`r`n" + $page +
        "Cache-Control: no-store`r`n" +
        "Content-Length: $($bytes.Length)`r`n" +
        "Connection: close`r`n`r`n"
    $hb = [Text.Encoding]::ASCII.GetBytes($head)
    $stream.Write($hb, 0, $hb.Length)
    if ($bytes.Length -gt 0) { $stream.Write($bytes, 0, $bytes.Length) }
    $stream.Flush()
}
function Serve($client) {
    $stream = $null
    try {
        $stream = $client.GetStream()
        $req = Read-Request $stream
        if ($null -ne $req) {
            $res = $null
            try { $res = Handle $req }
            catch {
                Log "error in $($req.path): $($_.Exception.Message)"
                $res = Fail 500 "Σφάλμα βοηθού: $($_.Exception.Message)"
            }
            Send-Response $stream $res.code $res
        }
    } catch {
        Log "connection error: $($_.Exception.Message)"
    } finally {
        $client.Close()
    }
    if ($PendingSent.Count) { try { Flush-Sent } catch { Log "sent list: $($_.Exception.Message)" } }
}

# ---------------------------------------------------------------- start
$S = Load-Settings
$Code = ''
$CodeAt = [DateTime]::MinValue
$Fails = 0
$LockedUntil = [DateTime]::MinValue
$Lock = $null
$Smtp = $null
$PendingSent = New-Object System.Collections.ArrayList
try { Load-Queue } catch { Log "outbox: $($_.Exception.Message)" }
# older versions kept the sent emails inside email-settings.json: move them to email-sent.jsonl once
try { if (@($S.sent).Count -and -not [IO.File]::Exists($SentFile)) { Write-SentFile @($S.sent); Save-Settings $S } } catch { Log "sent list: $($_.Exception.Message)" }
$Listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $Port)
try { $Listener.Start() } catch {
    # the helper is already running (it starts with Windows); nothing to do
    Log "port $Port in use, another copy is running"
    exit 0
}
Log "started, version $Version"
# load the mail classes and look up Gmail once, so the first email does not wait for it
try { $null = New-Object System.Net.Mail.MailMessage; [void][Net.Dns]::GetHostAddresses($SmtpHost) } catch {}

# Between two rounds the helper sleeps until a connection or data arrives: at most a quarter of a second,
# 15 ms while an email is going (version 6 woke up every 15 ms all day). A spare connection that the browser
# closed is readable with nothing to read: it is dropped, or it would wake the loop again at once.
function Wait-Activity($conns) {
    $us = 250000
    if ($script:Cur -or $Popups.Count -or $PendingSent.Count -or $SharedMarks.Count) { $us = 15000 }
    try {
        $socks = New-Object System.Collections.ArrayList
        [void]$socks.Add($Listener.Server)
        foreach ($x in $conns) { [void]$socks.Add($x.c.Client) }
        [System.Net.Sockets.Socket]::Select($socks, $null, $null, $us)
        foreach ($x in @($conns)) {
            $a = -1
            try { $a = $x.c.Available } catch {}
            if ($a -lt 0 -or ($a -eq 0 -and $socks.Contains($x.c.Client))) { [void]$conns.Remove($x); try { $x.c.Close() } catch {} }
        }
    } catch { Start-Sleep -Milliseconds 15 }
}
# Connections are served one at a time, as soon as they send data; idle ones are dropped after 20 s,
# so a browser's spare connection can never block the next request. An unexpected error is written to
# helper.log and the helper goes on (before, it stopped until the next start of Windows).
$conns = New-Object System.Collections.ArrayList
while ($true) {
    try {
        while ($Listener.Pending()) { [void]$conns.Add(@{ c = $Listener.AcceptTcpClient(); t = [DateTime]::UtcNow }) }
        foreach ($x in @($conns)) {
            # a connection that cannot even say how much it has to read is dropped
            $a = -1
            try { $a = $x.c.Available } catch {}
            if ($a -gt 0) { [void]$conns.Remove($x); Serve $x.c }
            elseif ($a -lt 0 -or ([DateTime]::UtcNow - $x.t).TotalSeconds -gt 20) { [void]$conns.Remove($x); try { $x.c.Close() } catch {} }
        }
        Expire-Lock
        if ($Popups.Count) { Clean-Popups }
        try { Pump-Queue } catch { Log "queue: $($_.Exception.Message)"; $WaitUntil = [DateTime]::UtcNow.AddSeconds(30) }
        if ($PendingSent.Count) { try { Flush-Sent } catch { Log "sent list: $($_.Exception.Message)" } }
        if ($SharedMarks.Count -and -not $Lock) { Flush-Marks }
        if ($Smtp -and -not $Cur -and ([DateTime]::UtcNow - $Smtp.t).TotalSeconds -gt 45) { Drop-Smtp }
        Wait-Activity $conns
    } catch {
        Log "main loop: $($_.Exception.Message)"
        Start-Sleep -Milliseconds 500
    }
}
