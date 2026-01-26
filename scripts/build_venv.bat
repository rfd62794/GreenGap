@echo off
REM ============================================================================
REM Build Virtual Environment for GreenGap
REM ============================================================================
REM Creates a fresh .venv with all dependencies and pre-commit hooks
REM ============================================================================

echo ============================================================
echo Building GreenGap Virtual Environment
echo ============================================================
echo.

REM Check Python 3.12+ is available
py -3.12 --version >nul 2>&1
if errorlevel 1 (
    py -3 --version >nul 2>&1
    if errorlevel 1 (
        echo X Python 3.12+ not found!
        echo.
        echo Please install Python 3.12+ from:
        echo https://www.python.org/downloads/
        echo.
        pause
        exit /b 1
    )
    set PYTHON=py -3
) else (
    set PYTHON=py -3.12
)

echo Python found:
%PYTHON% --version
echo.

REM Remove existing venv if present
if exist .venv (
    echo Removing existing .venv...
    rmdir /s /q .venv
    echo.
)

REM Create virtual environment
echo Creating virtual environment...
%PYTHON% -m venv .venv
if errorlevel 1 (
    echo X Failed to create virtual environment!
    pause
    exit /b 1
)
echo.

REM Activate and install dependencies
echo Activating venv and installing dependencies...
call .venv\Scripts\activate.bat

python -m pip install --upgrade pip
pip install -e ".[dev]"
if errorlevel 1 (
    echo.
    echo X Dependency installation failed!
    pause
    exit /b 1
)
echo.

REM Install pre-commit hooks
echo Installing pre-commit hooks...
pre-commit install
if errorlevel 1 (
    echo Warning: pre-commit install failed (non-critical)
)
echo.

echo ============================================================
echo Virtual Environment Ready!
echo ============================================================
echo.
echo To activate:
echo   .venv\Scripts\activate
echo.
echo To run the server:
echo   python -m uvicorn backend.main:app --reload
echo.
echo To run tests:
echo   pytest
echo.
pause
