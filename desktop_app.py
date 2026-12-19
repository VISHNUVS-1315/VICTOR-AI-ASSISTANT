"""VICTOR desktop shell. Qt embeds the existing local animated UI; no external browser."""
import os
import sys
import threading
import traceback
from pathlib import Path

APP_NAME='VICTOR'
ROOT=Path(__file__).resolve().parent

def main():
    # QApplication must be created on the main thread.
    from PySide6.QtCore import QUrl, Qt, QTimer
    from PySide6.QtGui import QIcon, QDesktopServices
    from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QFileDialog
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings, QWebEngineProfile, QWebEnginePermission, QWebEngineDownloadRequest
    from PySide6.QtWebEngineWidgets import QWebEngineView
    import agent

    if sys.platform=='win32':
        import ctypes
        try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Victor.Desktop.Agent')
        except Exception:pass
    app=QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName('Victor')
    app.setStyle('Fusion')
    icon=QIcon(str(ROOT/'victor-icon.svg'))
    app.setWindowIcon(icon)
    try:
        agent.initialize()
        server=agent.make_server(0)
    except (Exception,SystemExit) as exc:
        QMessageBox.critical(None,APP_NAME,'Could not start the local agent. Run as a normal Windows user.\n'+str(exc))
        return 1
    url=QUrl(f'http://127.0.0.1:{server.server_port}/')
    server_thread=threading.Thread(target=server.serve_forever,daemon=True,name='VictorLocalServer')
    server_thread.start()
    agent.start_scheduler()

    class LocalPage(QWebEnginePage):
        def acceptNavigationRequest(self,target,kind,is_main_frame):
            if target.scheme()=='http' and target.host()=='127.0.0.1' and target.port()==server.server_port:
                return True
            if target.scheme()=='about' and target.toString()=='about:blank':return True
            return False
        def createWindow(self,kind):
            return None

    class Window(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle('VICTOR')
            self.setWindowIcon(icon)
            self.resize(1280,800)
            self.setMinimumSize(720,450)
            self.setStyleSheet('QMainWindow { background: #030906; }')
            self.view=QWebEngineView(self)
            # Off-the-record profile: no persistent browsing cookies/cache.
            self.profile=QWebEngineProfile(self)
            self.profile.downloadRequested.connect(self.download)
            self.page=LocalPage(self.profile,self.view)
            self.view.setPage(self.page)
            settings=self.page.settings()
            settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture,False)
            settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows,False)
            settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,False)
            self.page.permissionRequested.connect(self.permission)
            self.view.loadFinished.connect(self.loaded)
            self.setCentralWidget(self.view)
            self.greeted=False
            self.view.setUrl(url)
        def permission(self,permission):
            origin=permission.origin()
            same=(origin.scheme()=='http' and origin.host()=='127.0.0.1' and origin.port()==server.server_port)
            if same and permission.permissionType()==QWebEnginePermission.PermissionType.MediaAudioCapture:
                answer=QMessageBox.question(self,'VICTOR microphone','Allow VICTOR to record your voice for local speech recognition?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
                if answer==QMessageBox.StandardButton.Yes:permission.grant();return
            permission.deny()
        def loaded(self,ok):
            if not ok:
                QMessageBox.warning(self,'VICTOR','Unable to load the local interface.')
                return
            if not self.greeted:
                self.greeted=True
                QTimer.singleShot(500,lambda:self.page.runJavaScript('window.VictorUI && window.VictorUI.greet && window.VictorUI.greet()'))
        def download(self,request):
            # Only the local app's explicit report downloads are handled.
            name=Path(request.downloadFileName()).name
            if not name.lower().endswith('.json'):
                request.cancel();return
            path,_=QFileDialog.getSaveFileName(self,'Save VICTOR report',str(Path.home()/'Downloads'/name),'JSON report (*.json)')
            if not path:request.cancel();return
            dest=Path(path)
            request.setDownloadDirectory(str(dest.parent))
            request.setDownloadFileName(dest.name)
            request.accept()
        def closeEvent(self,event):
            agent.STOP_REQUEST.set()
            agent.SCHEDULE_STOP.set()
            super().closeEvent(event)

    window=None
    try:
        window=Window()
        window.showMaximized()
        return app.exec()
    finally:
        agent.STOP_REQUEST.set()
        agent.SCHEDULE_STOP.set()
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    try:sys.exit(main())
    except Exception:
        # pythonw has no console. Save startup errors for troubleshooting.
        folder=Path.home()/'.victor-agent'
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'desktop-startup.log').write_text(traceback.format_exc(),encoding='utf-8')
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,'VICTOR could not start. Run setup-native.bat and check:\n'+str(folder/'desktop-startup.log'),'VICTOR',0x10)
        else:traceback.print_exc()
        sys.exit(1)
