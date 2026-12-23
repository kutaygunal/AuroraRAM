"""Memory sampling via Windows API + psutil."""

import ctypes
import psutil


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _global_memory():
    st = _MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
        return None
    return st


def _proc_private_bytes(proc):
    try:
        mi = proc.memory_info()
        for attr in ("private", "rss", "wset"):
            v = getattr(mi, attr, None)
            if v is not None:
                return int(v)
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        pass
    except Exception:
        pass
    return 0


def sample() -> dict:
    st = _global_memory()
    if st is not None:
        total = int(st.ullTotalPhys)
        avail = int(st.ullAvailPhys)
        used = max(0, total - avail)
        commit_limit = int(st.ullTotalPageFile)
        commit_avail = int(st.ullAvailPageFile)
        commit_used = max(0, commit_limit - commit_avail)
    else:  # fallback
        vm = psutil.virtual_memory()
        total, used, avail = vm.total, vm.used, vm.available
        commit_limit = commit_used = 0

    percent = (used / total * 100.0) if total else 0.0
    commit_pct = (commit_used / commit_limit * 100.0) if commit_limit else 0.0

    # Pagefile / swap
    pf_total = pf_used = 0
    try:
        sw = psutil.swap_memory()
        pf_total, pf_used = int(sw.total), int(sw.used)
    except Exception:
        pass
    pf_pct = (pf_used / pf_total * 100.0) if pf_total else 0.0

    # Top process groups by private memory
    groups = {}
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info.get("name") or "unknown"
            groups[name] = groups.get(name, 0) + _proc_private_bytes(proc)
        except Exception:
            continue
    top = sorted(groups.items(), key=lambda kv: kv[1], reverse=True)[:5]

    return {
        "total": total,
        "used": used,
        "avail": avail,
        "percent": percent,
        "commit_used": commit_used,
        "commit_limit": commit_limit,
        "commit_pct": commit_pct,
        "pf_total": pf_total,
        "pf_used": pf_used,
        "pf_pct": pf_pct,
        "top": top,
    }


def fmt_gb(nbytes: int) -> str:
    return f"{nbytes / (1024 ** 3):.1f} GB"


def fmt_gb2(nbytes: int) -> str:
    return f"{nbytes / (1024 ** 3):.2f} GB"
