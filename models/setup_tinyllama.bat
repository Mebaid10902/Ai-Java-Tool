@echo off
setlocal EnableDelayedExpansion

echo.
echo ============================================================
echo  TinyLlama 1.1B — Download + Test (Dev Mode / CPU)
echo ============================================================
echo.

:: ── Step 1: Install dependencies ─────────────────────────────
echo [Step 1/4] Installing required packages...
echo.

pip install llama-cpp-python --prefer-binary -q
if errorlevel 1 (
    echo [WARN] Standard install failed, trying CPU wheel...
    pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -q
    if errorlevel 1 (
        echo [ERROR] Could not install llama-cpp-python
        echo Try manually: pip install llama-cpp-python --prefer-binary
        pause & exit /b 1
    )
)
echo [OK] llama-cpp-python ready

pip install huggingface_hub -q
echo [OK] huggingface_hub ready

pip install python-dotenv -q
echo [OK] python-dotenv ready

:: ── Step 2: Create model directory ───────────────────────────
echo.
echo [Step 2/4] Preparing model directory...
if not exist "app\models" mkdir "app\models"
echo [OK] app\models\ ready

:: ── Step 3: Download TinyLlama ────────────────────────────────
echo.
echo [Step 3/4] Downloading TinyLlama 1.1B (~700MB)...
echo            One-time download, please wait...
echo.

set TARGET=clients\models\tinyllama-1.1b-chat-q4.gguf

if exist "%TARGET%" (
    echo [OK] Model already exists: %TARGET%
    goto :env_setup
)

python -c "
from huggingface_hub import hf_hub_download
import shutil, os

src = hf_hub_download(
    repo_id='TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF',
    filename='tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf',
    local_dir='app/models'
)
dst = 'app/models/tinyllama-1.1b-chat-q4.gguf'
if os.path.abspath(src) != os.path.abspath(dst):
    shutil.move(src, dst)
size = os.path.getsize(dst) / 1024 / 1024
print(f'[OK] Saved to {dst} ({size:.0f} MB)')
"

if errorlevel 1 (
    echo.
    echo [ERROR] Download failed.
    echo.
    echo Manual steps:
    echo   1. Visit: https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF
    echo   2. Download: tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf
    echo   3. Rename it to: tinyllama-1.1b-chat-q4.gguf
    echo   4. Place in: app\models\
    echo.
    pause & exit /b 1
)

:: ── Step 4: Write .env ────────────────────────────────────────
:env_setup
echo.
echo [Step 4/4] Writing .env...

if not exist ".env" (
    (
        echo APP_MODE=dev
        echo DEV_MODEL=tinyllama
        echo LLAMA_THREADS=4
        echo USE_CLAUDE_API=false
    ) > .env
    echo [OK] .env created
) else (
    :: Update DEV_MODEL line in existing .env
    python -c "
path = '.env'
lines = open(path).readlines()
updated = []
found = False
for l in lines:
    if l.startswith('DEV_MODEL='):
        updated.append('DEV_MODEL=tinyllama\n')
        found = True
    elif l.startswith('APP_MODE='):
        updated.append('APP_MODE=dev\n')
    else:
        updated.append(l)
if not found:
    updated.append('DEV_MODEL=tinyllama\n')
open(path, 'w').writelines(updated)
print('[OK] .env updated: DEV_MODEL=tinyllama')
"
)

:: ── Run test ──────────────────────────────────────────────────
echo.
echo ============================================================
echo  Running quick generation test...
echo ============================================================
echo.

python test_tinyllama.py

echo.
pause