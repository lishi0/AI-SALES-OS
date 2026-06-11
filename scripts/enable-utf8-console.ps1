# Switch the current PowerShell session to UTF-8 so Chinese text is displayed
# correctly when reading project files or Docker logs.
chcp 65001 | Out-Null

$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
[Console]::InputEncoding = $utf8NoBom
[Console]::OutputEncoding = $utf8NoBom
$global:OutputEncoding = $utf8NoBom

$global:PSDefaultParameterValues["*:Encoding"] = "utf8"

Write-Host "PowerShell UTF-8 console encoding enabled."
