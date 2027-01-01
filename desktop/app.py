# -*- coding: utf-8 -*-
"""برنامج سطح المكتب (EXE) — يفتح صفحة المساعد في نافذة تطبيق مستقلة.

- يخدم ملفات app/ محليًا على 127.0.0.1 (يشتغل من غير إنترنت، والمساعد السحابي لو النت متاح).
- يفتح النافذة بـ Edge أو Chrome بوضع التطبيق (--app) عشان تبان كبرنامج مش صفحة متصفح.
- لو مفيش Edge ولا Chrome يفتح المتصفح الافتراضي.
"""
import functools
import http.server
import os
import subprocess
import sys
import threading
import webbrowser


def resource_dir():
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, "app")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")


def find_browser():
    candidates = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def main():
    app_dir = resource_dir()
    if not os.path.isdir(app_dir):
        print("app folder not found:", app_dir)
        return 1

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=app_dir)

    class QuietServer(http.server.ThreadingHTTPServer):
        daemon_threads = True

        def log_message(self, *args):
            pass

    QuietServer.log_message = lambda *a, **k: None
    server = QuietServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:{}/".format(port)

    # وضع الفحص: يختبر السيرفر المحلي من غير ما يفتح نافذة
    if "--check" in sys.argv:
        import urllib.request
        with urllib.request.urlopen(url, timeout=10) as r:
            data = r.read(200)
            print("check ok:", r.status, len(data), "bytes")
            server.shutdown()
            return 0

    browser = find_browser()
    if browser:
        args = [browser, "--app=" + url, "--window-size=520,940", "--disable-features=Translate"]
        proc = subprocess.Popen(args)
        proc.wait()
    else:
        webbrowser.open(url)
        print("Opened in default browser:", url)
        try:
            input("Press Enter to close...")
        except EOFError:
            pass
    server.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
