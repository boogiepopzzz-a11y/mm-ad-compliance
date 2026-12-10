@echo off
chcp 65001 >nul
setlocal

set "SRC_DIR=%~dp0"
set "DST_DIR=%USERPROFILE%\.gemini\config\plugins\mm-ad-compliance"

echo ============================================================
echo   MiraiMind 买量素材风控自检插件 (mm-ad-compliance v3.0 精准渠道版)
echo   正在安装全局监控插件，并联动升级本机 xmp-upload...
echo ============================================================
echo.

if not exist "%USERPROFILE%\.gemini\config\plugins" (
    mkdir "%USERPROFILE%\.gemini\config\plugins"
)

if exist "%DST_DIR%" (
    echo [1/3] 检测到旧版本，正在清理并更新...
    rmdir /s /q "%DST_DIR%"
)

mkdir "%DST_DIR%"
echo [2/3] 正在复制插件文件到: %DST_DIR%
xcopy "%SRC_DIR%plugin.json" "%DST_DIR%\" /Y /Q >nul
xcopy "%SRC_DIR%README.md" "%DST_DIR%\" /Y /Q >nul
xcopy "%SRC_DIR%patch_xmp_upload.py" "%DST_DIR%\" /Y /Q >nul
xcopy "%SRC_DIR%rules" "%DST_DIR%\rules\" /E /I /Y /Q >nul
xcopy "%SRC_DIR%skills" "%DST_DIR%\skills\" /E /I /Y /Q >nul

echo [3/3] 正在检测并联动升级本机 xmp-upload（套版/重命名自动风控检查）...
set "PYTHONIOENCODING=utf-8"
where python >nul 2>nul
if %errorlevel%==0 (
    python "%DST_DIR%\patch_xmp_upload.py"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        py -3 "%DST_DIR%\patch_xmp_upload.py"
    ) else (
        echo   [提示] 未检测到系统 python 命令，跳过 xmp-upload 脚本注入；
        echo          全局风控规则（AGENTS.md）仍会在所有对话中自动生效。
    )
)

if exist "%DST_DIR%\plugin.json" if exist "%DST_DIR%\rules\AGENTS.md" (
    echo.
    echo ============================================================
    echo   安装成功！已自动启用全地区风控监控（TC/JP/KR/EN）
    echo   如本机装有 xmp-upload，已同步开启套版/改名前自动风控拦截！
    echo   无需重启 Antigravity，在下一轮对话中即刻生效。
    echo ============================================================
) else (
    echo.
    echo [错误] 安装未完成，请检查目录权限或手动复制本文件夹至:
    echo %DST_DIR%
)

echo.
pause
