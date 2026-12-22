# Local-only, read-only smoke test for LSC IPC202KS3 v0.9.0. PowerShell 5.1+.
# No credentials on command line, no cloud, no HTTP redirects/proxy.
param([Parameter(Mandatory=$true)][string]$Camera)
$ErrorActionPreference = 'Stop'
if ($Camera -notmatch '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)([0-9]+\.)*[0-9]+$') { throw 'Use the private IPv4 address of your own camera.' }
$ip = [System.Net.IPAddress]::Parse($Camera)
if ($ip.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or $ip.ToString() -ne $Camera) { throw 'Invalid IPv4 address.' }
Add-Type -AssemblyName System.Net.Http
$handler = New-Object System.Net.Http.HttpClientHandler
$handler.AllowAutoRedirect = $false
$handler.UseProxy = $false
$client = [System.Net.Http.HttpClient]::new($handler)
$client.Timeout = [TimeSpan]::FromSeconds(10)
$base = 'http://' + $Camera + ':8080/onvif/'
$ns = 'http://www.onvif.org/ver10/media/wsdl'
$utf8 = [System.Text.UTF8Encoding]::new($false)

function Invoke-Media([string]$Operation, [string]$Body, [string]$User, [string]$Secret, [bool]$UseAuth) {
    $security = ''
    if ($UseAuth) {
        $nonce = New-Object byte[] 20
        $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($nonce) } finally { $rng.Dispose() }
        $created = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ', [Globalization.CultureInfo]::InvariantCulture)
        $bytes = [byte[]]($nonce + $utf8.GetBytes($created) + $utf8.GetBytes($Secret))
        $sha = [System.Security.Cryptography.SHA1]::Create()
        try { $digest = [Convert]::ToBase64String($sha.ComputeHash($bytes)) } finally { $sha.Dispose(); [Array]::Clear($bytes, 0, $bytes.Length) }
        $name = [Security.SecurityElement]::Escape($User)
        $nonceText = [Convert]::ToBase64String($nonce)
        $security = @"
<wsse:Security s:mustUnderstand="1"><wsse:UsernameToken><wsse:Username>$name</wsse:Username><wsse:Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordDigest">$digest</wsse:Password><wsse:Nonce EncodingType="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0#Base64Binary">$nonceText</wsse:Nonce><wsu:Created>$created</wsu:Created></wsse:UsernameToken></wsse:Security>
"@
    }
    $soap = @"
<?xml version="1.0" encoding="UTF-8"?>
<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:trt="$ns" xmlns:tt="http://www.onvif.org/ver10/schema" xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd" xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd"><s:Header>$security</s:Header><s:Body>$Body</s:Body></s:Envelope>
"@
    $content = [System.Net.Http.StringContent]::new($soap, $utf8, 'application/soap+xml')
    $content.Headers.ContentType.Parameters.Add(([System.Net.Http.Headers.NameValueHeaderValue]::new('action', ('"' + $ns + '/' + $Operation + '"'))))
    $response = $null
    try {
        $response = $client.PostAsync(($base+'media_service'), $content).GetAwaiter().GetResult()
        $raw = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        $doc = New-Object System.Xml.XmlDocument
        $doc.XmlResolver = $null
        $settings = New-Object System.Xml.XmlReaderSettings
        $settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
        $settings.XmlResolver = $null
        $settings.MaxCharactersInDocument = 1048576
        $reader = [System.Xml.XmlReader]::Create(([System.IO.StringReader]::new($raw)), $settings)
        try { $doc.Load($reader) } catch { $doc = $null } finally { $reader.Dispose() }
        $status = [int]$response.StatusCode
        $fault = $false; $success = $false
        if ($doc) {
            $success = $null -ne $doc.SelectSingleNode("//*[local-name()='${Operation}Response']")
            $fault = ($null -ne $doc.SelectSingleNode("//*[local-name()='Fault']")) -and ($raw -match 'NotAuthorized|AuthenticationError|not authorized')
        }
        [pscustomobject]@{Http=$status; Success=$success; Rejected=((-not $success) -and ($fault -or $status -eq 401 -or $status -eq 403)); Xml=$doc}
    } finally { if ($response) { $response.Dispose() }; $content.Dispose() }
}
try {
    Write-Host 'Read-only ONVIF Media1 authentication check (no password sent in plaintext).'
    $cred = Get-Credential -Message 'Enter the ONVIF username and password from camera.conf, NOT your Wi-Fi credentials.'
    if (-not $cred) { throw 'Cancelled.' }
    $user = $cred.UserName
    $secret = $cred.GetNetworkCredential().Password
    $body = '<trt:GetProfiles/>'
    $negative = Invoke-Media 'GetProfiles' $body '' '' $false
    Write-Host ('No credentials rejected: {0} (HTTP {1})' -f $negative.Rejected, $negative.Http)
    $wrong = Invoke-Media 'GetProfiles' $body $user ([Guid]::NewGuid().ToString('N')) $true
    Write-Host ('Wrong password rejected: {0} (HTTP {1})' -f $wrong.Rejected, $wrong.Http)
    $good = Invoke-Media 'GetProfiles' $body $user $secret $true
    Write-Host ('Correct password accepted: {0} (HTTP {1})' -f $good.Success, $good.Http)
    if (-not ($negative.Rejected -and $wrong.Rejected -and $good.Success)) {
        Write-Warning 'Authentication is not proven. Set ONVIF enabled=0 and reboot if a negative test was accepted; report results only, never your credentials.'
        return
    }
    $profiles = $good.Xml.SelectNodes("//*[local-name()='GetProfilesResponse']/*[local-name()='Profiles']")
    Write-Host ('Profiles returned: {0}' -f $profiles.Count)
    foreach ($profile in $profiles) {
        $token = $profile.GetAttribute('token')
        $safe = [Security.SecurityElement]::Escape($token)
        $b = '<trt:GetStreamUri><trt:StreamSetup><tt:Stream>RTP-Unicast</tt:Stream><tt:Transport><tt:Protocol>RTSP</tt:Protocol></tt:Transport></trt:StreamSetup><trt:ProfileToken>' + $safe + '</trt:ProfileToken></trt:GetStreamUri>'
        $got = Invoke-Media 'GetStreamUri' $b $user $secret $true
        if ($got.Success) {
            $uriNode = $got.Xml.SelectSingleNode("//*[local-name()='GetStreamUriResponse']//*[local-name()='Uri']")
            if ($uriNode -and ($uriNode.InnerText -eq "rtsp://${Camera}:88/videoMain" -or $uriNode.InnerText -eq "rtsp://${Camera}:89/videoSub")) { Write-Host ('{0}: {1}' -f $token, $uriNode.InnerText) }
            else { Write-Warning ('{0}: unexpected URI; not printed' -f $token) }
        } else { Write-Warning ('{0}: GetStreamUri failed' -f $token) }
    }
    Write-Host 'RTSP remains unauthenticated separately. Verify actual playback in VLC/Frigate.'
} finally { $secret = $null; $cred = $null; $client.Dispose(); $handler.Dispose() }
