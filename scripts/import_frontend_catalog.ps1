# Import the exact reviewed Catalog V2 archive. Windows PowerShell 5.1+.
param([Parameter(Mandatory=$true)][string]$ZipPath)
$ErrorActionPreference = 'Stop'
function Invoke-Git {
    & git @args
    if ($LASTEXITCODE -ne 0) { throw "git failed ($LASTEXITCODE): $args" }
}
$zip = (Resolve-Path -LiteralPath $ZipPath).Path
$expected = '9bc627bd560343d7b40ae93852a3542646e48cf7df38db1bae05df24e8f3af34'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLowerInvariant() -ne $expected) {
    throw 'ZIP hash mismatch. Use the exact AURA_UI_Catalog_API.zip reviewed for this import.'
}
$root = (Invoke-Git rev-parse --show-toplevel | Select-Object -Last 1).Trim()
Push-Location $root
try {
    if ((Invoke-Git branch --show-current | Select-Object -Last 1).Trim() -ne 'chatgpt/frontend') {
        throw 'Run this script only on chatgpt/frontend.'
    }
    $origin = (Invoke-Git remote get-url origin | Select-Object -Last 1).Trim()
    if ($origin -notmatch '^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)Khangchumahe/NienLuanCHuyenNganh(?:\.git)?/?$') {
        throw 'Unexpected origin repository.'
    }
    if (@(Invoke-Git status --porcelain).Count -ne 0) { throw 'Worktree must be clean.' }
    Invoke-Git fetch origin chatgpt/frontend
    if ((Invoke-Git rev-parse HEAD | Select-Object -Last 1) -ne (Invoke-Git rev-parse FETCH_HEAD | Select-Object -Last 1)) {
        throw 'Local and remote frontend heads differ; inspect before importing.'
    }
    $target = Join-Path $root 'frontend-ecommerce'
    if (Test-Path -LiteralPath $target) { throw 'frontend-ecommerce already exists; no overwrite.' }
    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('aura-frontend-import-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        Expand-Archive -LiteralPath $zip -DestinationPath $tmp
        $source = Join-Path $tmp 'frontend-ecommerce'
        foreach ($file in @('package.json','package-lock.json','src/App.jsx','src/pages/LiveCatalog.jsx','tests/catalogApi.test.mjs')) {
            if (-not (Test-Path -LiteralPath (Join-Path $source $file) -PathType Leaf)) { throw "Missing file: $file" }
        }
        if (@(Get-ChildItem -LiteralPath $source -File -Force -Recurse).Count -ne 73) { throw 'Unexpected archive file count.' }
        Copy-Item -LiteralPath $source -Destination $target -Recurse
        if (@(Get-ChildItem -LiteralPath $target -File -Force -Recurse).Count -ne 73) { throw 'Copy incomplete.' }
    } finally {
        if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
    }
    $entry = [Environment]::NewLine + [Environment]::NewLine + '## Frontend baseline import - UI.2 (2026-12-07)' + [Environment]::NewLine + '- Import exact reviewed AURA_UI_Catalog_API.zip (73 files; SHA-256 ' + $expected + '). UI checklist 5/8 confirmed, 3 pending. No backend patch applied; U3.5 unchanged.' + [Environment]::NewLine
    [System.IO.File]::AppendAllText((Join-Path $root 'Changelog.md'), $entry, (New-Object System.Text.UTF8Encoding($false)))
    Invoke-Git add -- frontend-ecommerce Changelog.md
    $staged = @(Invoke-Git -c core.quotepath=false diff --cached --name-only)
    if ($staged.Count -ne 74 -or @($staged | Where-Object { $_ -ne 'Changelog.md' -and $_ -notlike 'frontend-ecommerce/*' }).Count -ne 0) {
        throw 'Unexpected staged paths; inspect git diff --cached before committing.'
    }
    Invoke-Git diff --cached --stat
    Invoke-Git commit -m 'feat(frontend): import reviewed live catalog and Stylist UI baseline'
    Invoke-Git push origin HEAD:refs/heads/chatgpt/frontend
    Invoke-Git log -1 --oneline
} finally {
    Pop-Location
}
