param(
    [string]$UsuarioBodega = "partner_bodega",
    [string]$ClaveBodega = "MusicPro2026!"
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RootDir

Write-Host "=== ORQUESTADOR DE INTEGRACION B2B: BEATPAY VIRTUAL ===" -ForegroundColor Cyan

# 1. Resolver interprete Python evitando el alias de Microsoft Store
$VenvPython = Join-Path $RootDir "venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creando entorno virtual..." -ForegroundColor Yellow
    $pyReal = where.exe python 2>$null | Where-Object { $_ -notlike "*WindowsApps*" } | Select-Object -First 1
    if (-not $pyReal) {
        Write-Host "ERROR: No se encontro Python instalado fuera de WindowsApps." -ForegroundColor Red
        exit 1
    }
    & $pyReal -m venv venv
}

# 2. Verificar dependencias minimas (Django y requests)
& $VenvPython -c "import django, requests" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Instalando dependencias desde requirements.txt..." -ForegroundColor Yellow
    & $VenvPython -m pip install -r requirements.txt
}

# 3. Verificar motor MySQL (WampServer) si no esta activo USE_SQLITE
$usaSqlite = $false
if (Test-Path ".env") {
    $usaSqlite = (Get-Content ".env") -match '^USE_SQLITE\s*=\s*(True|1|yes)'
}

if (-not $usaSqlite) {
    $mysqlOk = (Test-NetConnection -ComputerName 127.0.0.1 -Port 3306 -WarningAction SilentlyContinue).TcpTestSucceeded
    if (-not $mysqlOk) {
        Write-Host "ATENCION: MySQL no responde en 127.0.0.1:3306." -ForegroundColor Red
        Write-Host "Enciende WampServer (espera el icono en verde) y vuelve a ejecutar .\iniciar_conexion.ps1" -ForegroundColor Yellow
        exit 1
    }
}

# 4. Aplicar migraciones y ejecutar semilla idempotente (muestra IDs de cuenta para MusicPro)
Write-Host "`nSincronizando migraciones y datos de integracion..." -ForegroundColor Cyan
& $VenvPython manage.py migrate --noinput
& $VenvPython manage.py seed_integracion

# 5. Detectar IPv4 local (Hotspot / Wi-Fi) y pedir IP de MusicPro Bodega
$miIp = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.IPAddress -match '^(192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[0-1])\.)' -and $_.InterfaceAlias -notmatch 'vEthernet|WSL|Loopback'
} | Select-Object -First 1).IPAddress

Write-Host "`nIPv4 de este equipo (BeatPay): $miIp" -ForegroundColor Green
$ipBodega = Read-Host "Ingresa la IPv4 del equipo con MusicPro Bodega (o presiona Enter para 127.0.0.1)"
if ([string]::IsNullOrWhiteSpace($ipBodega)) { $ipBodega = "127.0.0.1" }

# 6. Habilitar puerto 8000 en Firewall de Windows (si tiene permisos)
try {
    New-NetFirewallRule -DisplayName "BeatPay Django 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -ErrorAction SilentlyContinue | Out-Null
} catch {}

# 7. Inyectar variables de entorno para Django y python-decouple
$env:ALLOWED_HOSTS = "*"
$env:BODEGA_API_BASE_URL = "http://${ipBodega}:8000"
$env:BODEGA_API_USER = $UsuarioBodega
$env:BODEGA_API_PASSWORD = $ClaveBodega

Write-Host "`nBeatPay escuchando en: http://${miIp}:8000" -ForegroundColor Green
Write-Host "Conectado hacia Bodega: http://${ipBodega}:8000" -ForegroundColor Green
Write-Host "Abriendo panel de integracion en el navegador..." -ForegroundColor Cyan

Start-Process "http://127.0.0.1:8000/panel/bodega/"
& $VenvPython manage.py runserver 0.0.0.0:8000
