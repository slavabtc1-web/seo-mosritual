param(
    [Parameter(Mandatory = $true)]
    [string]$Slug,
    [switch]$VerboseOutput
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Log {
    param(
        [string]$Message,
        [string]$Level = "INFO"
    )
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$ts] [$Level] $Message"
}

function Read-DotEnv {
    param(
        [string]$Path
    )
    $config = @{}
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Env file not found: $Path"
    }

    $dq = [char]34
    $sq = [char]39

    Get-Content -LiteralPath $Path -Encoding UTF8 | ForEach-Object {
        $line = $_.Trim()
        if (-not $line) { return }
        if ($line.StartsWith("#")) { return }
        $idx = $line.IndexOf("=")
        if ($idx -lt 1) { return }
        $key = $line.Substring(0, $idx).Trim()
        $val = $line.Substring($idx + 1).Trim()
        if ($val.StartsWith($dq) -and $val.EndsWith($dq)) {
            $val = $val.Trim($dq)
        } elseif ($val.StartsWith($sq) -and $val.EndsWith($sq)) {
            $val = $val.Trim($sq)
        }
        $config[$key] = $val
    }
    return $config
}

function Get-EnvValue {
    param(
        [hashtable]$Config,
        [string]$Key,
        [string]$Default = $null
    )
    if ($Config.ContainsKey($Key) -and $Config[$Key]) {
        return $Config[$Key]
    }
    return $Default
}

function Invoke-WinScpUpload {
    param(
        [string]$Protocol,
        [string]$RemoteHost,
        [int]$Port,
        [string]$User,
        [string]$Password,
        [string]$KeyPath,
        [string]$LocalFile,
        [string]$RemoteFile,
        [string]$HostKey,
        [int]$MaxRetries = 3
    )

    $lowerProtocol = $Protocol.ToLower()
    switch ($lowerProtocol) {
        "sftp" {
            if ($KeyPath) {
                $sessionUrl = ("sftp://{0}@{1}:{2}/ -privatekey=""{3}""" -f $User, $RemoteHost, $Port, $KeyPath)
            } else {
                $sessionUrl = ("sftp://{0}:{1}@{2}:{3}/" -f $User, $Password, $RemoteHost, $Port)
            }
            if ($HostKey) {
                $sessionUrl += (" -hostkey=""{0}""" -f $HostKey)
            }
        }
        "ssh" {
            # treat 'ssh' as 'sftp' transport
            if ($KeyPath) {
                $sessionUrl = ("sftp://{0}@{1}:{2}/ -privatekey=""{3}""" -f $User, $RemoteHost, $Port, $KeyPath)
            } else {
                $sessionUrl = ("sftp://{0}:{1}@{2}:{3}/" -f $User, $Password, $RemoteHost, $Port)
            }
            if ($HostKey) {
                $sessionUrl += (" -hostkey=""{0}""" -f $HostKey)
            }
        }
        "ftps" {
            $sessionUrl = ("ftps://{0}:{1}@{2}:{3}/ -explicit" -f $User, $Password, $RemoteHost, $Port)
        }
        "ftp" {
            $sessionUrl = ("ftp://{0}:{1}@{2}:{3}/" -f $User, $Password, $RemoteHost, $Port)
        }
        default {
            throw "Unsupported DEPLOY_PROTOCOL: $Protocol"
        }
    }

    $remoteDir  = [System.IO.Path]::GetDirectoryName($RemoteFile).Replace("\", "/")
    $remoteName = [System.IO.Path]::GetFileName($RemoteFile)

    # Allow overriding WinSCP path via env or .env:
    # - ENV: WINSCP_EXE
    # - .env key: WINSCP_EXE
    $winscpEnv  = [Environment]::GetEnvironmentVariable("WINSCP_EXE", "Process")
    $winscpConf = $null
    if ($script:cfg -and $script:cfg.ContainsKey("WINSCP_EXE")) {
        $winscpConf = $script:cfg["WINSCP_EXE"]
    }
    $winscp = if ($winscpConf) {
        $winscpConf
    } elseif ($winscpEnv) {
        $winscpEnv
    } else {
        "winscp.com"
    }

    for ($attempt = 1; $attempt -le $MaxRetries; $attempt++) {
        try {
            $endpoint = ("{0}://{1}:{2}" -f $lowerProtocol, $RemoteHost, $Port)
            Write-Log ("Upload attempt {0} to {1} -> {2}" -f $attempt, $endpoint, $RemoteFile)

            $scriptLines = @(
                "option batch abort",
                "option confirm off",
                "open $sessionUrl",
                "mkdir `"$remoteDir`"",
                "cd `"$remoteDir`"",
                "put `"$LocalFile`" `"$remoteName`"",
                "exit"
            )

            $tempScript = New-TemporaryFile
            Set-Content -LiteralPath $tempScript -Value ($scriptLines -join "`r`n") -Encoding ASCII

            $psi = New-Object System.Diagnostics.ProcessStartInfo
            $psi.FileName = $winscp
            $psi.Arguments = "/ini=nul /script=""$tempScript"""
            $psi.RedirectStandardOutput = $true
            $psi.RedirectStandardError  = $true
            $psi.UseShellExecute = $false

            $proc = [System.Diagnostics.Process]::Start($psi)
            $stdout = $proc.StandardOutput.ReadToEnd()
            $stderr = $proc.StandardError.ReadToEnd()
            $proc.WaitForExit()

            Remove-Item -LiteralPath $tempScript -ErrorAction SilentlyContinue

            if ($VerboseOutput) {
                Write-Host $stdout
                if ($stderr) { Write-Host $stderr }
            }

            if ($proc.ExitCode -ne 0) {
                throw "WinSCP exit code $($proc.ExitCode). STDERR: $stderr"
            }

            Write-Log "Upload succeeded on attempt $attempt"
            return @{
                success = $true
                attempts = $attempt
                stdout = $stdout
                stderr = $stderr
            }
        } catch {
            $errMsg = $_.Exception.Message
            Write-Log ("Upload failed on attempt {0}: {1}" -f $attempt, $errMsg) "ERROR"
            if ($attempt -lt $MaxRetries) {
                Start-Sleep -Seconds 5
            } else {
                return @{
                    success = $false
                    attempts = $attempt
                    error = $_.Exception.Message
                }
            }
        }
    }
}

function Invoke-CachePurge {
    param(
        [string]$PurgeUrl,
        [string]$PageUrl
    )
    if (-not $PurgeUrl) {
        return @{
            enabled = $false
            success = $false
            statusCode = $null
            error = "WP_CACHE_PURGE_URL not set"
        }
    }

    $url = $PurgeUrl.Replace("{url}", [Uri]::EscapeDataString($PageUrl))
    Write-Log "Purging cache via $url"
    try {
        $resp = Invoke-WebRequest -Uri $url -Method Get -TimeoutSec 30
        Write-Log "Cache purge status: $($resp.StatusCode)"
        return @{
            enabled = $true
            success = $resp.StatusCode -ge 200 -and $resp.StatusCode -lt 300
            statusCode = $resp.StatusCode
            error = $null
        }
    } catch {
        Write-Log "Cache purge failed: $($_.Exception.Message)" "ERROR"
        return @{
            enabled = $true
            success = $false
            statusCode = $null
            error = $_.Exception.Message
        }
    }
}

function Test-LivePage {
    param(
        [string]$Url
    )
    Write-Log "Checking live URL $Url"
    try {
        $resp = Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 30
    } catch {
        return @{
            success = $false
            statusCode = $null
            mojibake = $null
            seoBlocks = $null
            error = $_.Exception.Message
        }
    }

    $body = $resp.Content
    $hasMojibake = [regex]::IsMatch($body, "[ÐÑ�]")

    $counts = @{
        seo_services_links   = ([regex]::Matches($body, "seo-services-links")).Count
        seo_products_block   = ([regex]::Matches($body, "seo_random_products_dynamic")).Count
        seo_cemetery_links   = ([regex]::Matches($body, "seo-cemetery-links")).Count
        seo_faq_bottom       = ([regex]::Matches($body, "seo-faq-bottom")).Count
        seo_description      = ([regex]::Matches($body, "seo-description")).Count
    }

    $seoOk =
        $counts.seo_services_links -eq 1 -and
        $counts.seo_cemetery_links -eq 1 -and
        $counts.seo_faq_bottom -eq 1

    return @{
        success = $resp.StatusCode -eq 200 -and -not $hasMojibake -and $seoOk
        statusCode = $resp.StatusCode
        mojibake = $hasMojibake
        seoBlocks = $counts
        error = $null
    }
}

#
# Main
#

$projectRoot = "D:\SEO"
$outDir      = Join-Path $projectRoot "out"
$envPath     = Join-Path $projectRoot ".env"

Write-Log "Starting deploy for slug '$Slug'"

$sourceFile = Join-Path $outDir "$Slug.html"
if (-not (Test-Path -LiteralPath $sourceFile)) {
    throw "Source file not found: $sourceFile"
}

Write-Log "Using source file $sourceFile"

$cfg = Read-DotEnv -Path $envPath

$protocol   = (Get-EnvValue -Config $cfg -Key "DEPLOY_PROTOCOL" -Default "ftps")
$deployHost = Get-EnvValue -Config $cfg -Key "DEPLOY_HOST"
$portString = Get-EnvValue -Config $cfg -Key "DEPLOY_PORT"
$deployUser = Get-EnvValue -Config $cfg -Key "DEPLOY_USER"
$pass       = Get-EnvValue -Config $cfg -Key "DEPLOY_PASS"
$keyPath    = Get-EnvValue -Config $cfg -Key "DEPLOY_KEY_PATH"
$remoteBase = Get-EnvValue -Config $cfg -Key "REMOTE_BASE_PATH"
$wpBaseUrl  = Get-EnvValue -Config $cfg -Key "WP_BASE_URL" -Default "https://mosritual.net"
$purgeUrl   = Get-EnvValue -Config $cfg -Key "WP_CACHE_PURGE_URL"
$sshHostKey = Get-EnvValue -Config $cfg -Key "SSH_HOSTKEY"

if (-not $deployHost -or -not $deployUser -or (-not $pass -and -not $keyPath)) {
    throw "Incomplete deployment credentials in .env (require DEPLOY_HOST, DEPLOY_USER and DEPLOY_PASS or DEPLOY_KEY_PATH)"
}

if (-not $remoteBase) {
    throw "REMOTE_BASE_PATH must be set in .env (e.g. /home/user/mosritual.net/public_html/cemeteries)"
}

if (-not [int]::TryParse($portString, [ref]$null)) {
    $protoLower = $protocol.ToLower()
    if ($protoLower -eq "sftp" -or $protoLower -eq "ssh") {
        $port = 22
    } else {
        $port = 21
    }
} else {
    $port = [int]$portString
}

$remoteBase = $remoteBase.TrimEnd("/")
$remoteFile = "$remoteBase/$Slug/index.html"

Write-Log "Resolved remote path: $remoteFile"

$uploadResult = Invoke-WinScpUpload `
    -Protocol $protocol `
    -RemoteHost $deployHost `
    -Port $port `
    -User $deployUser `
    -Password $pass `
    -KeyPath $keyPath `
    -LocalFile $sourceFile `
    -RemoteFile $remoteFile `
    -HostKey $sshHostKey `
    -MaxRetries 3

$pageUrl = ($wpBaseUrl.TrimEnd("/") + "/cemeteries/$Slug/")

$cacheResult = Invoke-CachePurge -PurgeUrl $purgeUrl -PageUrl $pageUrl
$liveResult  = Test-LivePage -Url $pageUrl

$overallSuccess = ($uploadResult.success -eq $true) -and ($liveResult.success -eq $true)

$report = [PSCustomObject]@{
    slug          = $Slug
    protocol      = $protocol
    host          = $host
    remotePath    = $remoteFile
    upload        = $uploadResult
    cachePurge    = $cacheResult
    httpCheck     = $liveResult
    result        = (if ($overallSuccess) { "PASS" } else { "FAIL" })
}

Write-Host ""
Write-Host "=== DEPLOY REPORT ==="
$report | ConvertTo-Json -Depth 5

if (-not $overallSuccess) {
    exit 1
}

exit 0

