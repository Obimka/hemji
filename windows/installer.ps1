# Installe Hemji sous Windows : Git, Python, Claude Code, le jeu, et un raccourci sur le bureau.
# À lancer dans PowerShell :
#   powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/Obimka/hemji/main/windows/installer.ps1 | iex"
# On peut le relancer sans risque : il saute ce qui est déjà installé et met le jeu à jour.

$ErrorActionPreference = "Stop"
$depot = "https://github.com/Obimka/hemji.git"
$dossier = Join-Path $env:USERPROFILE "Hemji"

function Etape($texte) { Write-Host "`n== $texte" -ForegroundColor Cyan }
function Present($commande) { [bool](Get-Command $commande -ErrorAction SilentlyContinue) }
function Recharger-Path {
    # Utilisateur d'abord : le Python installé pour lui passe avant un éventuel Python du système.
    $env:Path = (Join-Path $env:USERPROFILE ".local\bin") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "Machine")
}
# Le vrai python.exe, pas le raccourci de Windows qui ouvre le Microsoft Store.
function Trouver-Python {
    foreach ($c in @(Get-Command python -All -ErrorAction SilentlyContinue)) {
        if ($c.Source -notlike "*WindowsApps*") { return $c.Source }
    }
    return $null
}
function Installer-Paquet($id, $options) {
    $arguments = @("install", "-e", "--id", $id, "--source", "winget",
                   "--accept-package-agreements", "--accept-source-agreements") + $options
    & winget.exe @arguments | Out-Host   # sinon la sortie de winget se mêle au code renvoyé
    $code = $LASTEXITCODE
    Recharger-Path
    return $code
}
function Exiger($code, $message) { if ($code -ne 0) { throw "$message (code $code)." } }

try {
    Recharger-Path
    if (-not (Present winget.exe)) {
        throw "winget est introuvable. Installez ou mettez à jour « Programme d'installation d'application » (App Installer) depuis le Microsoft Store, puis relancez."
    }

    Etape "Git"
    if (Present git) { Write-Host "Déjà installé." }
    else { Exiger (Installer-Paquet "Git.Git" @("--silent")) "L'installation de Git a échoué" }

    Etape "Python"
    if (Trouver-Python) { Write-Host "Déjà installé." }
    else {
        $code = Installer-Paquet "Python.Python.3.12" @("--scope", "user", "--override", "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0")
        if ($code -ne 0) {
            Write-Host "Nouvel essai, pour tous les utilisateurs de l'ordinateur..."
            Exiger (Installer-Paquet "Python.Python.3.12" @("--override", "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0")) "L'installation de Python a échoué"
        }
    }
    $python = Trouver-Python
    if (-not $python) { throw "Python est installé mais introuvable : fermez cette fenêtre, ouvrez-en une nouvelle et relancez l'installation." }
    # Hemji écrit « python3 » : on ajoute ce nom à côté de python.exe.
    $python3 = Join-Path (Split-Path $python) "python3.exe"
    if (-not (Test-Path $python3)) {
        try { Copy-Item $python $python3 } catch { Write-Host "(python3 non créé : Hemji utilisera « python ».)" }
    }

    Etape "Claude Code"
    if (Present claude) { Write-Host "Déjà installé." }
    else {
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://claude.ai/install.ps1 | iex"
        Recharger-Path
        if (-not (Present claude)) { throw "Claude Code ne s'est pas installé correctement." }
    }

    Etape "Hemji"
    if (Test-Path (Join-Path $dossier ".git")) {
        git -C $dossier pull --ff-only
        Exiger $LASTEXITCODE "La mise à jour de Hemji a échoué"
        Write-Host "Mis à jour dans $dossier"
    } else {
        git clone $depot $dossier
        Exiger $LASTEXITCODE "Le téléchargement de Hemji a échoué"
        Write-Host "Installé dans $dossier"
    }

    Etape "Raccourci sur le bureau"
    $bureau = [Environment]::GetFolderPath("Desktop")
    $raccourci = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $bureau "Hemji.lnk"))
    $raccourci.TargetPath = Join-Path $dossier "windows\Hemji.bat"
    $raccourci.WorkingDirectory = $dossier
    $raccourci.IconLocation = Join-Path $dossier "windows\hemji.ico"
    $raccourci.Description = "Jouer avec Hemji"
    $raccourci.Save()

    Write-Host "`nC'est prêt ! Double-cliquez sur « Hemji » sur le bureau pour jouer." -ForegroundColor Green
}
catch {
    Write-Host "`nProblème : $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Envoyez une capture de cette fenêtre à la personne qui vous a conseillé Hemji."
}
