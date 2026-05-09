"""壁纸切换模块 - 跨平台设置桌面壁纸"""

import sys
import os
import subprocess
import logging

logger = logging.getLogger(__name__)


def set_wallpaper(image_path: str) -> bool:
    """根据当前操作系统设置桌面壁纸"""
    if not os.path.isfile(image_path):
        logger.warning(f"壁纸文件不存在: {image_path}")
        return False

    platform = sys.platform
    try:
        if platform == "win32":
            return _set_wallpaper_windows(image_path)
        elif platform == "darwin":
            return _set_wallpaper_macos(image_path)
        else:
            return _set_wallpaper_linux(image_path)
    except Exception as e:
        logger.error(f"设置壁纸失败: {e}")
        return False


def restore_default_wallpaper() -> bool:
    """恢复系统默认壁纸"""
    platform = sys.platform
    try:
        if platform == "win32":
            return _restore_default_windows()
        elif platform == "darwin":
            return _restore_default_macos()
        else:
            return _restore_default_linux()
    except Exception as e:
        logger.error(f"恢复默认壁纸失败: {e}")
        return False


def _restore_default_windows() -> bool:
    import ctypes
    SPI_SETDESKWALLPAPER = 20
    SPIF_UPDATEINIFILE = 1
    SPIF_SENDCHANGE = 2

    # 优先用空字符串调用 API 恢复系统默认
    result = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, "",
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
    )
    if result:
        return True

    # 回退：设置为 Windows 默认壁纸文件
    default_paths = [
        os.path.expandvars(r"%SystemRoot%\Web\Wallpaper\Windows\img0.jpg"),
        os.path.expandvars(r"%SystemRoot%\Web\Wallpaper\Windows\img19.jpg"),
        os.path.expandvars(r"%SystemRoot%\Web\Wallpaper\Theme2\img0.jpg"),
    ]
    for path in default_paths:
        if os.path.isfile(path):
            result = ctypes.windll.user32.SystemParametersInfoW(
                SPI_SETDESKWALLPAPER, 0, path,
                SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
            )
            if result:
                return True
    return False


def _restore_default_macos() -> bool:
    """macOS 恢复默认壁纸"""
    script = '''
    tell application "Finder"
        set desktop picture to POSIX file "/System/Library/Desktop Pictures/Sonoma.jpg"
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True)
    return result.returncode == 0


def _restore_default_linux() -> bool:
    """Linux 恢复系统默认壁纸"""
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    try:
        if "gnome" in desktop or "unity" in desktop:
            gsettings_cmd = ["gsettings", "reset", "org.gnome.desktop.background", "picture-uri"]
            subprocess.run(gsettings_cmd, check=True, capture_output=True)
            return True
    except Exception:
        pass
    return False


def _set_wallpaper_windows(image_path: str) -> bool:
    import ctypes
    SPI_SETDESKWALLPAPER = 20
    SPIF_UPDATEINIFILE = 1
    SPIF_SENDCHANGE = 2
    result = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, image_path,
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
    )
    return bool(result)


def _set_wallpaper_macos(image_path: str) -> bool:
    script = f'''
    tell application "Finder"
        set desktop picture to POSIX file "{image_path}"
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True)
    return result.returncode == 0


def _set_wallpaper_linux(image_path: str) -> bool:
    """Linux 下尝试多种桌面环境"""
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    session = os.environ.get("DESKTOP_SESSION", "").lower()

    # GNOME / Unity
    if "gnome" in desktop or "unity" in desktop or "gnome" in session:
        try:
            subprocess.run([
                "gsettings", "set",
                "org.gnome.desktop.background",
                "picture-uri",
                f"file://{image_path}"
            ], check=True, capture_output=True)
            # GNOME 42+ 需要单独设置暗色模式
            subprocess.run([
                "gsettings", "set",
                "org.gnome.desktop.background",
                "picture-uri-dark",
                f"file://{image_path}"
            ], capture_output=True)
            return True
        except Exception:
            pass

    # KDE Plasma
    if "kde" in desktop or "plasma" in desktop:
        script = f"""
var allDesktops = desktops();
for (i=0;i<allDesktops.length;i++) {{
    d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General");
    d.writeConfig("Image", "file://{image_path}");
}}
"""
        try:
            subprocess.run(
                ["qdbus", "org.kde.plasmashell", "/PlasmaShell",
                 "org.kde.PlasmaShell.evaluateScript", script],
                check=True, capture_output=True
            )
            return True
        except Exception:
            pass

    # XFCE
    if "xfce" in desktop or "xfce" in session:
        try:
            result = subprocess.run(
                ["xfconf-query", "-c", "xfce4-desktop", "-l"],
                capture_output=True, text=True
            )
            props = [l for l in result.stdout.splitlines() if "last-image" in l]
            for prop in props:
                subprocess.run([
                    "xfconf-query", "-c", "xfce4-desktop",
                    "-p", prop.strip(), "-s", image_path
                ], capture_output=True)
            return bool(props)
        except Exception:
            pass

    # 通用 feh 回退（X11）
    try:
        subprocess.run(["feh", "--bg-scale", image_path], check=True, capture_output=True)
        return True
    except Exception:
        pass

    # gsettings 回退
    try:
        subprocess.run([
            "gsettings", "set",
            "org.gnome.desktop.background",
            "picture-uri", f"file://{image_path}"
        ], check=True, capture_output=True)
        return True
    except Exception:
        pass

    logger.warning("无法识别桌面环境，壁纸设置失败")
    return False
