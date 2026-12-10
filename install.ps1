# Instalador de PlayFerry para Windows (PowerShell o cmd).
# Crea un entorno de Python propio y deja el comando `playferry` disponible en cualquier terminal.
$ErrorActionPreference = 'Stop'

$repo = 'https://github.com/jcasadomolina/playferry'
$destino = if ($env:PLAYFERRY_HOME) { $env:PLAYFERRY_HOME } else { Join-Path $env:LOCALAPPDATA 'playferry' }

function Paso($t)  { Write-Host '==> ' -ForegroundColor Blue -NoNewline; Write-Host $t -ForegroundColor White }
function Ok($t)    { Write-Host '✔ ' -ForegroundColor Green -NoNewline; Write-Host $t }
function Falla($t) { Write-Host "Error: $t" -ForegroundColor Red; exit 1 }

# 1. El código: la carpeta de este script si es el repo clonado; si no, se clona
$codigo = $PSScriptRoot
if (-not $codigo -or -not (Test-Path (Join-Path $codigo 'pyproject.toml'))) {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Falla 'necesitas git: https://git-scm.com/download/win' }
    $codigo = Join-Path $destino 'codigo'
    Paso 'Descargando PlayFerry'
    if (Test-Path (Join-Path $codigo '.git')) { git -C $codigo pull -q } else { git clone -q --depth 1 $repo $codigo }
}

# 2. Python 3.10 o superior ("python" puede ser el acceso directo de la Microsoft Store, que no sirve)
Paso 'Buscando Python 3.10 o superior'
$py = $null
foreach ($candidato in 'py', 'python', 'python3') {
    if (Get-Command $candidato -ErrorAction SilentlyContinue) {
        & $candidato -c 'import sys; sys.exit(sys.version_info < (3, 10))'
        if ($LASTEXITCODE -eq 0) { $py = $candidato; break }
    }
}
if (-not $py) { Falla 'no encuentro Python 3.10+. Instálalo desde https://www.python.org/downloads/' }
Ok (& $py --version)

# 3. Entorno propio
Paso "Instalando en $destino"
& $py -m venv (Join-Path $destino 'venv')
$scripts = Join-Path $destino 'venv\Scripts'
& "$scripts\python.exe" -m pip install -q --disable-pip-version-check $codigo
if ($LASTEXITCODE -ne 0) { Falla 'pip no pudo instalar playferry' }
Ok "$(& "$scripts\playferry.exe" --version) instalado"

# 4. Un lanzador playferry.cmd en su propia carpeta (añadir venv\Scripts al PATH taparía tu python)
$bin = Join-Path $destino 'bin'
New-Item -ItemType Directory -Force $bin | Out-Null
Set-Content -Path (Join-Path $bin 'playferry.cmd') -Value "@`"$scripts\playferry.exe`" %*" -Encoding ascii
Set-Content -Path (Join-Path $bin 'playferry-gui.cmd') -Value "@start `"`" `"$scripts\playferry-gui.exe`" %*" -Encoding ascii

# 5. Acceso directo en el menú Inicio para abrir la ventana
$acceso = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'PlayFerry.lnk'))
$acceso.TargetPath = "$scripts\playferry-gui.exe"
$acceso.Description = 'Pasa tus listas de Spotify a YouTube Music'
$acceso.IconLocation = Join-Path $destino 'venv\Lib\site-packages\playferry\logo.ico'
$acceso.Save()
Ok 'PlayFerry añadido al menú Inicio'

$ruta = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($ruta -split ';') -notcontains $bin) {
    $r = Read-Host '? ¿Añado playferry a tu PATH para usarlo desde cualquier terminal? [s/n]'
    if ($r -match '^[sSyY]') {
        [Environment]::SetEnvironmentVariable('Path', "$ruta;$bin", 'User')
        Ok 'Añadido. Abre una terminal nueva para que surta efecto.'
    } else {
        Write-Host "Puedes ejecutarlo con: $bin\playferry.cmd"
    }
}

Paso 'Listo'
Write-Host 'Escribe ' -NoNewline; Write-Host 'playferry' -ForegroundColor White -NoNewline; Write-Host ' para empezar, o abre PlayFerry desde el menú Inicio.'
