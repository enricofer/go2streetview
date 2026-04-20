# -*- coding: utf-8 -*-
"""
/***************************************************************************
 go2streetview
                                 A QGIS plugin
 click to open Google Street View
                             -------------------
        begin                : 2014-02-17
        copyright            : (C) 2014 by Enrico Ferreguti
        email                : enricofer@me.com
 ***************************************************************************/

/***************************************************************************
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *                                                                         *
 ***************************************************************************/
 This script initializes the plugin, making it known to QGIS.
"""

import os 
import site
import sys

sys.path.append(os.path.dirname(__file__))

site.addsitedir(os.path.join(os.path.dirname(__file__),'res'))

def _ensure_qt6_dll_path():
    """Ensure QGIS Qt6 DLL directory is in the DLL search path."""
    if sys.platform == 'win32' and hasattr(os, 'add_dll_directory'):
        # QGIS bundles Qt6 WebEngine DLLs - make sure they're findable
        osgeo4w = os.environ.get('OSGEO4W_ROOT', '')
        qt6_dirs = [
            os.path.join(osgeo4w, 'apps', 'Qt6', 'bin'),
            os.path.join(osgeo4w, 'bin'),
        ]
        # Also try to derive from QGIS install path
        qgis_prefix = os.path.dirname(os.path.dirname(sys.executable))
        qt6_dirs.append(os.path.join(qgis_prefix, 'apps', 'Qt6', 'bin'))
        for d in qt6_dirs:
            if os.path.isdir(d):
                try:
                    os.add_dll_directory(d)
                except OSError:
                    pass


def _find_python():
    """Find the real Python executable (sys.executable in QGIS points to qgis-bin.exe)."""
    # 1. Try OSGEO4W Python directly
    osgeo4w = os.environ.get('OSGEO4W_ROOT', '')
    if osgeo4w:
        for pydir in sorted(
            (d for d in os.listdir(os.path.join(osgeo4w, 'apps'))
             if d.lower().startswith('python')),
            reverse=True
        ):
            candidate = os.path.join(osgeo4w, 'apps', pydir, 'python.exe')
            if os.path.isfile(candidate):
                return candidate
    # 2. Derive from sys.prefix (works inside embedded Python)
    candidate = os.path.join(sys.prefix, 'python.exe')
    if os.path.isfile(candidate):
        return candidate
    # 3. Fallback: sys.executable (may be qgis-bin.exe but worth trying)
    return sys.executable


def _check_webengine():
    """Check if QtWebEngine is available, auto-install if missing."""
    _ensure_qt6_dll_path()
    _errors = []
    try:
        from qgis.PyQt.QtWebEngineWidgets import QWebEngineView  # noqa: F401
        return True
    except (ImportError, OSError) as e:
        _errors.append(f"qgis.PyQt: {e}")
    try:
        from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401
        return True
    except (ImportError, OSError) as e:
        _errors.append(f"PyQt6: {e}")
    # Log the actual errors for diagnostics
    from qgis.core import QgsMessageLog, Qgis
    for err in _errors:
        QgsMessageLog.logMessage(f"WebEngine import failed: {err}", 'go2streetview', Qgis.Warning)
    # Try to auto-install PyQt6-WebEngine
    import subprocess
    from qgis.PyQt.QtWidgets import QMessageBox
    python_exe = _find_python()
    error_detail = "\n".join(_errors)
    reply = QMessageBox.question(
        None,
        "go2streetview - Missing dependency",
        "go2streetview requires PyQt6-WebEngine which is not installed.\n\n"
        f"Import errors:\n{error_detail}\n\n"
        "Do you want to install it automatically?\n"
        "(QGIS will need to be restarted after installation)",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        if hasattr(QMessageBox, 'StandardButton')
        else QMessageBox.Yes | QMessageBox.No
    )
    yes_val = (QMessageBox.StandardButton.Yes
               if hasattr(QMessageBox, 'StandardButton')
               else QMessageBox.Yes)
    if reply == yes_val:
        try:
            _cflags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            # Detect QGIS Qt6 version to install matching PyQt6-WebEngine
            _qt_ver = None
            try:
                from qgis.PyQt.QtCore import QT_VERSION_STR
                _qt_ver = '.'.join(QT_VERSION_STR.split('.')[:2])  # e.g. "6.8"
            except Exception:
                pass
            _pkg = f'PyQt6-WebEngine=={_qt_ver}.*' if _qt_ver else 'PyQt6-WebEngine'
            subprocess.check_call(
                [python_exe, '-m', 'pip', 'install', _pkg, '--no-deps'],
                creationflags=_cflags
            )
            # Remove PyQt6-WebEngine-Qt6 to avoid DLL conflicts with QGIS-bundled Qt6
            subprocess.call(
                [python_exe, '-m', 'pip', 'uninstall', '-y', 'PyQt6-WebEngine-Qt6'],
                creationflags=_cflags
            )
            QMessageBox.information(
                None,
                "go2streetview",
                "PyQt6-WebEngine installed successfully!\n\n"
                "Please restart QGIS to load the plugin."
            )
        except Exception as e:
            QMessageBox.critical(
                None,
                "go2streetview - Installation failed",
                f"Failed to install PyQt6-WebEngine:\n{e}\n\n"
                "Try manually:\n"
                f'  "{python_exe}" -m pip install PyQt6-WebEngine'
            )
    return False


def classFactory(iface):
    if not _check_webengine():
        raise ImportError(
            "go2streetview requires QtWebEngine (PyQt6-WebEngine). "
            "Restart QGIS after installation."
        )
    from .go2streetview import go2streetview
    return go2streetview(iface)
