"""
Game detection — checks if a fullscreen game is running.

Uses win32gui to enumerate top-level windows and compare their rect
to screen dimensions. Matches process name against known game substrings.
Returns False gracefully if pywin32 is unavailable.
"""
import logging
import time as _time

logger = logging.getLogger(__name__)

try:
    import win32gui
    import win32api
    import win32process
    import psutil
    _WIN32_AVAILABLE = True
except ImportError:
    _WIN32_AVAILABLE = False

_GAME_SUBSTRINGS = [
    "game", "games", "steam", "epic", "battle.net",
    "leagueoflegends", "valorant", "minecraft", "roblox",
    "genshin", "elden", "cyberpunk", "fortnite",
]

_CACHE_TTL = 15.0  # seconds
_cache_value: bool = False
_cache_time: float = 0.0


def is_fullscreen_game_running() -> bool:
    """
    Return True if a game process has a fullscreen window.

    Uses win32gui.EnumWindows + win32gui.GetWindowRect + win32api.GetSystemMetrics.
    Returns False gracefully if pywin32 is unavailable.
    Results are cached for 15 seconds to avoid blocking the event loop on every call.
    """
    global _cache_value, _cache_time

    if not _WIN32_AVAILABLE:
        return False

    now = _time.monotonic()
    if now - _cache_time < _CACHE_TTL:
        return _cache_value

    try:
        screen_w = win32api.GetSystemMetrics(0)  # SM_CXSCREEN
        screen_h = win32api.GetSystemMetrics(1)  # SM_CYSCREEN

        found = [False]

        def _check_window(hwnd, _):
            if found[0]:  # already found, stop enumeration
                raise StopIteration
            if not win32gui.IsWindowVisible(hwnd):
                return
            rect = win32gui.GetWindowRect(hwnd)
            left, top, right, bottom = rect
            w = right - left
            h = bottom - top
            if w != screen_w or h != screen_h:
                return
            # Window fills the screen — check if process name matches game substrings
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                proc = psutil.Process(pid)
                name = proc.name().lower()
                exe = (proc.exe() or "").lower()
                combined = name + " " + exe
                for sub in _GAME_SUBSTRINGS:
                    if sub in combined:
                        found[0] = True
                        return
            except Exception:
                pass

        try:
            win32gui.EnumWindows(_check_window, None)
        except StopIteration:
            pass  # early abort, game was found

        _cache_value = found[0]
        _cache_time = now
        return _cache_value
    except Exception as exc:
        logger.debug("game_detector: error during detection: %s", exc)
        return False
