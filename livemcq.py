#!/usr/bin/env python3
import os
import sys
from urllib.parse import unquote, urlsplit

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("WebKit2", "4.1")

from gi.repository import Gdk, GLib, Gtk, WebKit2

APP_URL = os.environ.get("LIVEMCQ_URL", "https://app.livemcq.com/app")
APP_ID = "com.livemcq.wrapper"
DATA_DIR = os.path.join(GLib.get_user_data_dir(), "livemcq-lite")
ICON_PATH = "/usr/share/icons/hicolor/128x128/apps/app.png"
ENABLE_DEVTOOLS = os.environ.get("LIVEMCQ_DEVTOOLS") == "1"

AUTH_HOSTS = (
    "accounts.google.com",
    "google.com",
    "googleapis.com",
    "gstatic.com",
    "googleusercontent.com",
    "firebaseapp.com",
    "firebase.com",
    "facebook.com",
    "fbcdn.net",
    "cloudflare.com",
    "challenges.cloudflare.com",
    "apple.com",
)


def is_allowed(uri):
    if uri in ("about:blank",) or uri.startswith(("blob:", "data:")):
        return True
    try:
        scheme, rest = uri.split("://", 1)
    except ValueError:
        return False
    if scheme.lower() != "https":
        return False
    host = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0].lower()
    host = host.split("@")[-1].split(":")[0]
    if not host:
        return False
    if host == "livemcq.com" or host.endswith(".livemcq.com"):
        return True
    for allowed in AUTH_HOSTS:
        if host == allowed or host.endswith("." + allowed):
            return True
    return False


class PopupWindow(Gtk.Window):
    def __init__(self, parent, webview):
        super().__init__(transient_for=parent)
        self.webview = webview
        self.set_default_size(600, 720)
        if os.path.exists(ICON_PATH):
            self.set_icon_from_file(ICON_PATH)
        self.add(webview)
        webview.connect("ready-to-show", self._on_ready)
        webview.connect("close", self._on_close)
        self.show_all()

    def _on_ready(self, webview):
        props = webview.get_window_properties()
        geom = props.get_geometry()
        try:
            width, height = geom.width, geom.height
        except AttributeError:
            width, height = geom[2], geom[3]
        if width > 0 and height > 0:
            self.resize(width, height)

    def _on_close(self, webview):
        self.destroy()


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="LiveMCQ")

        self.set_default_size(1280, 800)
        if os.path.exists(ICON_PATH):
            self.set_icon_from_file(ICON_PATH)

        manager = WebKit2.WebsiteDataManager(
            base_data_directory=os.path.join(DATA_DIR, "data"),
            base_cache_directory=os.path.join(DATA_DIR, "cache"),
        )
        context = WebKit2.WebContext.new_with_website_data_manager(manager)
        cookie_manager = manager.get_cookie_manager()
        cookie_manager.set_persistent_storage(
            os.path.join(DATA_DIR, "cookies.sqlite"),
            WebKit2.CookiePersistentStorage.SQLITE,
        )
        cookie_manager.set_accept_policy(WebKit2.CookieAcceptPolicy.ALWAYS)
        manager.set_itp_enabled(False)

        self.webview = WebKit2.WebView.new_with_context(context)
        settings = self.webview.get_settings()
        settings.set_enable_javascript(True)
        settings.set_enable_html5_local_storage(True)
        settings.set_enable_webgl(True)
        settings.set_enable_developer_extras(ENABLE_DEVTOOLS)
        settings.set_javascript_can_open_windows_automatically(False)
        bg = Gdk.RGBA()
        bg.parse("#1441CC")
        self.webview.set_background_color(bg)

        self._popups = set()
        self._crash_count = 0
        self.webview.connect("create", self._on_create)
        self.webview.connect("decide-policy", self._on_decide_policy)
        self.webview.connect("permission-request", self._on_permission_request)
        self.webview.connect("web-process-terminated", self._on_crash)
        self.webview.connect("load-changed", self._on_load_changed)

        context.connect("download-started", self._on_download_started)

        self.add(self.webview)
        self.webview.load_uri(APP_URL)

        self._install_shortcuts()

    def _install_shortcuts(self):
        group = Gtk.AccelGroup()
        self.add_accel_group(group)
        mods = Gdk.ModifierType.CONTROL_MASK
        group.connect(Gdk.KEY_r, mods, Gtk.AccelFlags.VISIBLE,
                      lambda *_: self.webview.reload())
        group.connect(Gdk.KEY_q, mods, Gtk.AccelFlags.VISIBLE,
                      lambda *_: self.destroy())
        if ENABLE_DEVTOOLS:
            group.connect(Gdk.KEY_F12, 0, Gtk.AccelFlags.VISIBLE,
                          lambda *_: self.webview.get_inspector().show())
        mask = Gdk.ModifierType.MOD1_MASK
        group.connect(Gdk.KEY_Left, mask, Gtk.AccelFlags.VISIBLE,
                      lambda *_: self.webview.go_back())
        group.connect(Gdk.KEY_Right, mask, Gtk.AccelFlags.VISIBLE,
                      lambda *_: self.webview.go_forward())

    def _on_create(self, webview, action):
        popup_view = WebKit2.WebView.new_with_related_view(webview)
        popup_view.connect("decide-policy", self._on_popup_decide_policy)
        popup_view.connect("permission-request", self._on_permission_request)
        window = PopupWindow(self, popup_view)
        self._popups.add(window)
        window.connect("destroy", lambda *_: self._popups.discard(window))
        return popup_view

    def _on_decide_policy(self, webview, decision, decision_type):
        return self._handle_policy(webview, decision, decision_type, False)

    def _on_popup_decide_policy(self, webview, decision, decision_type):
        return self._handle_policy(webview, decision, decision_type, True)

    def _handle_policy(self, webview, decision, decision_type, is_popup):
        if decision_type not in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION,
                                 WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
            return False
        action = decision.get_navigation_action()
        request = action.get_request() if action is not None else None
        uri = request.get_uri() if request is not None else ""
        if is_allowed(uri):
            return False
        if uri.startswith("livemcq://"):
            Gtk.show_uri_on_window(self, uri, Gtk.get_current_event_time())
        elif not is_popup and uri.startswith(
                ("http://", "https://", "mailto:", "tel:")):
            Gtk.show_uri_on_window(self, uri, Gtk.get_current_event_time())
        decision.ignore()
        return True

    def _on_permission_request(self, webview, request):
        allow_types = (
            WebKit2.NotificationPermissionRequest,
            WebKit2.PointerLockPermissionRequest,
            WebKit2.ClipboardPermissionRequest,
        )
        if isinstance(request, allow_types):
            request.allow()
        else:
            request.deny()
        return True

    def _on_load_changed(self, webview, event):
        if event == WebKit2.LoadEvent.FINISHED:
            self._crash_count = 0

    def _on_crash(self, webview, reason):
        if self._crash_count >= 3:
            return
        self._crash_count += 1
        GLib.timeout_add_seconds(2, self._reload_webview)

    def _reload_webview(self):
        self.webview.reload()
        return False

    def _on_download_started(self, context, download):
        suggested = ""
        webkit_response = download.get_response()
        if webkit_response is not None:
            suggested = webkit_response.get_suggested_filename() or ""
        if not suggested:
            path = urlsplit(download.get_request().get_uri()).path
            suggested = unquote(path.rsplit("/", 1)[-1])
        if not suggested:
            suggested = "download"
        chooser = Gtk.FileChooserNative.new(
            "Save file",
            self,
            Gtk.FileChooserAction.SAVE,
            "_Save",
            "_Cancel",
        )
        chooser.set_current_name(suggested)
        chooser.set_do_overwrite_confirmation(True)
        chooser_response = chooser.run()
        if chooser_response == Gtk.ResponseType.ACCEPT:
            download.connect("failed", self._on_download_failed)
            download.set_allow_overwrite(True)
            download.set_destination(chooser.get_filename())
        else:
            download.cancel()
        chooser.destroy()

    def _on_download_failed(self, download, error):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE,
            text="Download failed",
        )
        dialog.format_secondary_text(error.message)
        dialog.run()
        dialog.destroy()


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.window = None

    def do_activate(self):
        if self.window is not None:
            self.window.present()
            return
        if os.path.exists(ICON_PATH):
            Gtk.Window.set_default_icon_from_file(ICON_PATH)
        self.window = MainWindow(self)
        self.window.connect("destroy", self._on_window_destroy)
        self.window.show_all()

    def _on_window_destroy(self, window):
        self.window = None


def main():
    if os.geteuid() == 0:
        sys.stderr.write(
            "livemcq: do not run as root; it would create root-owned data in\n"
            "  %s\n"
            "Run it as your normal user instead.\n" % DATA_DIR
        )
        sys.exit(1)
    os.makedirs(os.path.join(DATA_DIR, "data"), exist_ok=True)
    os.makedirs(os.path.join(DATA_DIR, "cache"), exist_ok=True)
    GLib.set_prgname("livemcq")
    GLib.set_application_name("LiveMCQ")
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
