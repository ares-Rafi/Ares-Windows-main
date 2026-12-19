param(
    [Parameter(Mandatory = $true)][string]$Ziel,
    [string]$Argumente = "",
    [Parameter(Mandatory = $true)][string]$Ordner,
    [Parameter(Mandatory = $true)][string]$Icon
)

# Legt die Verknuepfung "Ares" auf dem Desktop und im Startmenue an.
$ErrorActionPreference = "Stop"
$shell = New-Object -ComObject WScript.Shell

$orte = @(
    [Environment]::GetFolderPath("Desktop"),
    [Environment]::GetFolderPath("Programs")
)

foreach ($ort in $orte) {
    if (-not $ort) { continue }
    $pfad = Join-Path $ort "Ares.lnk"
    $lnk = $shell.CreateShortcut($pfad)
    $lnk.TargetPath = $Ziel
    $lnk.Arguments = $Argumente
    $lnk.WorkingDirectory = $Ordner
    $lnk.IconLocation = $Icon
    $lnk.Description = "Ares - der digitale Butler"
    $lnk.Save()
    Write-Host "     Verknuepfung: $pfad"
}
