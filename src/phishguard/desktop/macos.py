"""macOS shell around the local server: Dock icon, menu bar icon, and the default browser as the window."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

import objc
from AppKit import (
    NSAlert,
    NSApplication,
    NSApplicationActivationPolicyRegular,
    NSImage,
    NSMenu,
    NSMenuItem,
    NSStatusBar,
    NSVariableStatusItemLength,
    NSWorkspace,
)
from Foundation import NSURL, NSActivityUserInitiatedAllowingIdleSystemSleep, NSObject, NSProcessInfo
from PyObjCTools import AppHelper

from .server import HOST, PORT, LocalServer, PortInUseError, is_phishguard

log = logging.getLogger("phishguard.desktop")
SUPPORT_DIR = Path.home() / "Library" / "Application Support" / "PhishGuard"
LOG_FILE = Path.home() / "Library" / "Logs" / "PhishGuard" / "phishguard.log"


def configure_environment() -> None:
    """Point the settings to the bundled model and to a writable folder. Must run before phishguard.config."""
    bundle = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3]))
    os.environ.setdefault("PHISHGUARD_MODEL_DIR", str(bundle / "models"))
    os.environ.setdefault("PHISHGUARD_DATA_DIR", str(SUPPORT_DIR / "data"))
    os.environ.setdefault("PHISHGUARD_DB", str(SUPPORT_DIR / "phishguard.db"))


def open_url(url: str) -> None:
    NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(url))


def show_error(title: str, detail: str) -> None:
    NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
    alert = NSAlert.alloc().init()
    alert.setMessageText_(title)
    alert.setInformativeText_(detail)
    alert.addButtonWithTitle_("Tamam")
    alert.runModal()


class AppDelegate(NSObject):
    def initWithServer_(self, server):
        self = objc.super(AppDelegate, self).init()
        if self is not None:
            self.server = server
            self.ready = False
        return self

    def applicationDidFinishLaunching_(self, _notification):
        # Without this macOS may pause a windowless app, and the Chrome extension would get no answer.
        self.activity = NSProcessInfo.processInfo().beginActivityWithOptions_reason_(
            NSActivityUserInitiatedAllowingIdleSystemSleep, "Local analysis server"
        )
        self._build_menus()

        def create():
            from ..api.app import create_app

            return create_app()

        self.server.start(
            create,
            on_ready=lambda: AppHelper.callAfter(self.serverReady),
            on_error=lambda error: AppHelper.callAfter(self.serverFailed_, str(error)),
        )

    def applicationShouldHandleReopen_hasVisibleWindows_(self, _app, _visible):
        self.openDashboard_(None)  # Click on the Dock icon, or a second double-click on the app.
        return False

    def applicationWillTerminate_(self, _notification):
        self.server.stop()

    def openDashboard_(self, _sender):
        if self.ready:
            open_url(self.server.url)

    @objc.python_method
    def _build_menus(self):
        def fill(menu):
            item = menu.addItemWithTitle_action_keyEquivalent_("PhishGuard'ı Aç", "openDashboard:", "o")
            item.setTarget_(self)
            menu.addItem_(NSMenuItem.separatorItem())
            menu.addItemWithTitle_action_keyEquivalent_("PhishGuard'dan Çık", "terminate:", "q")
            return menu

        main_menu = NSMenu.alloc().init()
        holder = NSMenuItem.alloc().init()
        holder.setSubmenu_(fill(NSMenu.alloc().initWithTitle_("PhishGuard")))
        main_menu.addItem_(holder)
        NSApplication.sharedApplication().setMainMenu_(main_menu)

        self.status = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
        image = NSImage.imageWithSystemSymbolName_accessibilityDescription_(
            "shield.lefthalf.filled", "PhishGuard"
        )
        self.status.button().setImage_(image)
        self.status.button().setToolTip_("PhishGuard çalışıyor")
        self.status.setMenu_(fill(NSMenu.alloc().init()))

    def serverReady(self):
        self.ready = True
        log.info("Serving on %s", self.server.url)
        open_url(self.server.url)

    def serverFailed_(self, message):
        log.error("Server failed: %s", message)
        show_error("PhishGuard başlatılamadı", f"{message}\n\nAyrıntılar: {LOG_FILE}")
        NSApplication.sharedApplication().terminate_(None)


def main() -> int:
    configure_environment()
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG_FILE, filemode="w", level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
    try:
        server = LocalServer()
    except PortInUseError:
        if is_phishguard():
            log.info("PhishGuard is already running, opening it")
            open_url(f"http://{HOST}:{PORT}")
            return 0
        log.error("Port %s is used by another program", PORT)
        show_error(
            "PhishGuard başlatılamadı",
            f"Başka bir program {PORT} numaralı bağlantı noktasını kullanıyor. "
            "O programı kapatıp PhishGuard'ı yeniden açın.",
        )
        return 1
    delegate = AppDelegate.alloc().initWithServer_(server)
    app.setDelegate_(delegate)
    AppHelper.runEventLoop(installInterrupt=False)
    return 0
