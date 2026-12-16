"""Resolve installed fonts only; no network fetch or embedded PDF-font extraction."""
import os
from pathlib import Path
import shutil
import subprocess
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def registered_windows_font(entries, roots, family, bold=False):
    """Match an exact installed static face, not a similarly named font family."""
    aliases = [family + " Bold"] if bold else [family + " Regular", family]
    for alias in aliases:
        for display, filename in entries:
            face = display.removesuffix(" (TrueType)").removesuffix(" (OpenType)")
            if face.casefold() != alias.casefold() or not isinstance(filename, str):
                continue
            path = Path(filename)
            if path.suffix.casefold() != ".ttf":
                continue
            candidates = [path] if path.is_absolute() else [root / path for root in roots]
            for candidate in candidates:
                if candidate.is_file():
                    return candidate
    return None


def windows_font(family, bold, system_root):
    # Per-user installed fonts (e.g. Inter) are registered in HKCU rather than
    # necessarily appearing in the Windows Fonts directory. Read only the
    # installed font registry; no font downloading, extraction or installation.
    if os.name != "nt":
        return None
    import winreg
    key_name = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
    local = os.environ.get("LOCALAPPDATA")
    user_root = Path(local) / "Microsoft/Windows/Fonts" if local else system_root
    for hive, roots in ((winreg.HKEY_CURRENT_USER, [user_root, system_root]),
                        (winreg.HKEY_LOCAL_MACHINE, [system_root])):
        entries = []
        try:
            with winreg.OpenKey(hive, key_name) as key:
                count = winreg.QueryInfoKey(key)[1]
                for i in range(count):
                    name, value, kind = winreg.EnumValue(key, i)
                    if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                        entries.append((name, os.path.expandvars(value)))
        except OSError:
            continue
        path = registered_windows_font(entries, roots, family, bold)
        if path:
            return path
    return None


def find_font(family, bold=False):
    if shutil.which("fc-match"):
        try:
            result = subprocess.run(["fc-match","-f","%{family}|%{file}",family+(":style=Bold" if bold else "")],
                                    capture_output=True,text=True,check=True,timeout=10).stdout
            names, path = result.split("|",1)
            if family.casefold() in [n.strip().casefold() for n in names.split(",")] and Path(path).suffix.lower()==".ttf":
                return Path(path)
        except (OSError,ValueError,subprocess.SubprocessError):
            pass
    # Installed Windows fonts: portable fallback for standard Microsoft families.
    root = Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    registered = windows_font(family, bold, root)
    if registered:
        return registered
    names = {"arial":("arial.ttf","arialbd.ttf"),"times new roman":("times.ttf","timesbd.ttf"),
             "calibri":("calibri.ttf","calibrib.ttf")}
    pair = names.get(family.casefold())
    if pair and (root/pair[int(bold)]).is_file():
        return root/pair[int(bold)]
    return None


def resolve_fonts(style):
    fonts, warnings = {}, []
    for role, fallback in (("heading","Times"),("body","Helvetica")):
        families = style["typography"][role+"Fonts"]
        for family in families+["Arial","Times New Roman","DejaVu Sans"]:
            normal, bold = find_font(family), find_font(family,True)
            if normal and bold:
                try:
                    names = ("DG-"+role,"DG-"+role+"-bold")
                    pdfmetrics.registerFont(TTFont(names[0],str(normal)))
                    pdfmetrics.registerFont(TTFont(names[1],str(bold)))
                    fonts[role] = (family,*names)
                    if family != families[0]: warnings.append(f"{role}: {families[0]} -> {family}")
                    break
                except (OSError, ValueError):
                    continue
        else:
            regular = fallback+"-Roman" if fallback=="Times" else fallback
            fonts[role] = ("Times New Roman" if fallback=="Times" else "Arial",regular,fallback+"-Bold")
            warnings.append(f"{role}: {families[0]} -> {fallback} (PDF built-in font)")
    return fonts,warnings
