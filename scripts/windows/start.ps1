# HelloAgents智能旅行助手 - 一键启动脚本
# 用法: 在项目根目录执行 .\scripts\windows\start.ps1 (或双击本目录下的 start.bat)
# 流程参考 README.md: 启动后端(FastAPI, 端口8000) + 前端(Vite, 端口5173)
# 暂不配置API: .\scripts\windows\start.ps1 -SkipApiCheck
# 仅检查环境: .\scripts\windows\start.ps1 -SkipApiCheck -CheckOnly
[CmdletBinding()]
param(
    [switch]$SkipApiCheck,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$Root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')).TrimEnd('\')
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
# 优先使用项目目录内的便携版Node.js和Python虚拟环境。
$env:Path = "$(Join-Path $Root 'nodejs');$(Join-Path $Root '.venv\Scripts');$env:Path"
$env:PYTHONUTF8 = '1'

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  HelloAgents 智能旅行助手 启动脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 普通PowerShell不会继承Codex会话的PATH，补充本机已有的Node.js路径。
$NodeCommand = Get-Command node.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $NodeCommand) {
    $nodeCandidates = @(
        (Join-Path $env:ProgramFiles 'nodejs\node.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\nodejs\node.exe'),
        (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe')
    )
    foreach ($candidate in $nodeCandidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            $env:Path = "$(Split-Path -Parent $candidate);$env:Path"
            $NodeCommand = Get-Command node.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1
            Write-Host "[提示] 本次会话使用 Node.js: $($NodeCommand.Source)" -ForegroundColor Yellow
            break
        }
    }
}
# 限制esbuild的并行度，避免本机启动编译时创建过多工作线程。
if (-not $env:GOMAXPROCS) { $env:GOMAXPROCS = '2' }

# ============ 环境检查 ============
Write-Host "[1/5] 环境检查..." -ForegroundColor Green

if (-not $NodeCommand) {
    Write-Host "[错误] 未找到 Node.js,请安装 Node.js 18+，或将已有安装目录加入PATH" -ForegroundColor Red
    exit 1
}
$nodeVersion = & $NodeCommand.Source --version
if ($LASTEXITCODE -ne 0 -or $nodeVersion -notmatch '^v(\d+)\.' -or [int]$Matches[1] -lt 18) {
    Write-Host "[错误] 当前项目需要 Node.js 18+，实际版本: $nodeVersion" -ForegroundColor Red
    exit 1
}
Write-Host "  Node.js: $nodeVersion"
Write-Host "  Node.js路径: $($NodeCommand.Source)"

$NpmCommand = Get-Command npm.cmd -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $NpmCommand) {
    Write-Host "[错误] 未找到 npm.cmd，请检查Node.js安装是否完整" -ForegroundColor Red
    exit 1
}
$npmVersion = & $NpmCommand.Source --version
if ($LASTEXITCODE -ne 0) { throw 'npm 无法运行，请检查其安装路径' }
Write-Host "  npm: $npmVersion"

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[错误] 未找到 Python,请先安装 Python 3.10+" -ForegroundColor Red
    exit 1
}
Write-Host "  Python: $(python --version)"

# 检查环境变量配置
if (-not $SkipApiCheck -and -not (Test-Path (Join-Path $BackendDir ".env"))) {
    Write-Host "[错误] 后端缺少 .env 文件,请参考 backend\.env.example 配置API密钥" -ForegroundColor Red
    exit 1
}
if (-not $SkipApiCheck -and -not (Test-Path (Join-Path $FrontendDir ".env"))) {
    Write-Host "[错误] 前端缺少 .env 文件,请参考 frontend\.env.example 配置高德地图Key" -ForegroundColor Red
    exit 1
}
if ($SkipApiCheck) {
    Write-Host "  已跳过API配置检查；旅行生成和地图功能需配置密钥后使用" -ForegroundColor Yellow
} else {
    Write-Host "  .env 配置文件: 已就绪"
}
if ($CheckOnly) {
    Write-Host "环境检查通过，未启动服务。" -ForegroundColor Green
    return
}

# ============ 后端准备 ============
Write-Host "[2/5] 准备后端环境..." -ForegroundColor Green

$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"

# 创建虚拟环境(如不存在)
if (-not (Test-Path $VenvPython)) {
    Write-Host "  创建虚拟环境..."
    Push-Location $Root
    python -m venv .venv
    Pop-Location
}

# 检查已有虚拟环境是否还需安装数据库和认证依赖。
$VenvPip = Join-Path $Root ".venv\Scripts\pip.exe"
& $VenvPython -c 'import fastapi, sqlalchemy, alembic, pymysql, argon2, jwt' *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  安装后端依赖(首次安装需几分钟)..."
    & $VenvPip install -r (Join-Path $BackendDir "requirements.txt") -q
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[错误] 后端依赖安装失败" -ForegroundColor Red
        exit 1
    }
}
Write-Host "  后端依赖: 已就绪"

# 与 backend/.env 的 PORT 保持一致，避免请求落到占用 8000 的其他服务。
$BackendPort = & $VenvPython -c "import sys; sys.path.insert(0, r'$BackendDir'); from app.config import settings; print(settings.port)"
if ($LASTEXITCODE -ne 0 -or "$BackendPort" -notmatch '^\d+$') {
    throw '无法读取后端端口配置，请检查 backend/.env'
}
if (Get-NetTCPConnection -State Listen -LocalPort $BackendPort -ErrorAction SilentlyContinue) {
    throw "端口 $BackendPort 已被占用，请先停止本项目旧实例或修改 backend/.env 中的 PORT 及 frontend/.env 中的 VITE_API_BASE_URL"
}

# ============ 前端准备 ============
Write-Host "[3/5] 准备前端环境..." -ForegroundColor Green

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "  安装前端依赖(首次安装需几分钟)..."
    Push-Location $FrontendDir
    npm install
    Pop-Location
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[错误] 前端依赖安装失败" -ForegroundColor Red
        exit 1
    }
}
Write-Host "  前端依赖: 已就绪"

# ============ 启动服务 ============
Write-Host "[4/5] 启动服务..." -ForegroundColor Green
$backendExtraArgs = ''
if ($SkipApiCheck) { $backendExtraArgs = '--lifespan off' }

# 启动后端: uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000
Write-Host "  启动后端 (http://localhost:$BackendPort, API文档: http://localhost:$BackendPort/docs)..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", `
    "Set-Location '$BackendDir'; & '$VenvPython' -m uvicorn app.api.main:app --reload --host 0.0.0.0 --port $BackendPort $backendExtraArgs" -WindowStyle Hidden

# 启动前端: npm run dev
Write-Host "  启动前端 (http://localhost:5173)..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", `
    "Set-Location '$FrontendDir'; npm.cmd run dev" -WindowStyle Hidden

# ============ 打开浏览器 ============
Write-Host "[5/5] 等待服务就绪后打开浏览器..." -ForegroundColor Green
Start-Sleep -Seconds 5
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  启动完成!" -ForegroundColor Cyan
Write-Host "  前端: http://localhost:5173" -ForegroundColor Cyan
Write-Host "  后端: http://localhost:$BackendPort/docs" -ForegroundColor Cyan
Write-Host "  关闭服务: 直接关闭弹出的两个后端/前端窗口" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
