"""Optional Windows desktop tools. All actions require a user-approved plan."""
import ctypes
from ctypes import wintypes
import io
import os
from pathlib import Path
import sys

DESKTOP_ACTIONS={'desktop_inspect','desktop_click','desktop_move','desktop_scroll','desktop_type','desktop_key','screen_analyze'}
INPUT_ACTIONS=DESKTOP_ACTIONS-{'desktop_inspect','screen_analyze'}
KEYS={'tab','enter','escape','backspace','space','up','down','left','right','home','end','pageup','pagedown','ctrl+a','ctrl+c','ctrl+s','ctrl+f','ctrl+z'}
ALLOWED_PROCESSES={'notepad.exe','mspaint.exe','paint.exe','calc.exe','calculatorapp.exe','explorer.exe','code.exe','msedge.exe','chrome.exe','firefox.exe','winword.exe','excel.exe','powerpnt.exe','devenv.exe','wordpad.exe'}

def validate(raw):
    action=raw.get('action')
    if action not in DESKTOP_ACTIONS:raise ValueError('Unknown desktop action')
    out={'action':action}
    if action=='desktop_inspect':return out
    if action=='screen_analyze':
        question=raw.get('question','Describe the visible screen and any errors.')
        if not isinstance(question,str) or not question.strip() or len(question)>1200:raise ValueError('Invalid screen question')
        out['question']=question;return out
    window=raw.get('window')
    if not isinstance(window,str) or not window.strip() or len(window)>300:raise ValueError('Exact foreground window title is required; inspect the window first')
    out['window']=window
    if action in {'desktop_click','desktop_move'}:
        for k in ('x','y'):
            v=raw.get(k)
            if type(v) is not int or not 0<=v<=20000:raise ValueError('Use non-negative integer primary-screen coordinates')
            out[k]=v
        if action=='desktop_click':
            button=raw.get('button','left')
            if button not in ('left','right'):raise ValueError('Invalid mouse button')
            out['button']=button
    elif action=='desktop_scroll':
        amount=raw.get('amount')
        if type(amount) is not int or not -10<=amount<=10 or amount==0:raise ValueError('Scroll must be from -10 to 10, excluding zero')
        out['amount']=amount
    elif action=='desktop_type':
        value=raw.get('text')
        if not isinstance(value,str) or not 1<=len(value)<=250 or any(ord(c)<32 or ord(c)>126 for c in value):raise ValueError('Typing supports 1–250 printable ASCII characters without newlines')
        out['text']=value
    elif action=='desktop_key':
        key=raw.get('key')
        if key not in KEYS:raise ValueError('Unsupported key or shortcut')
        out['key']=key
    return out

def windows():
    if sys.platform!='win32':raise RuntimeError('Desktop controls require Windows')
    u=ctypes.windll.user32
    try:u.SetProcessDPIAware()
    except Exception:pass
    u.GetForegroundWindow.restype=wintypes.HWND
    u.GetWindowTextLengthW.argtypes=[wintypes.HWND]
    u.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    u.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    u.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    return u

def foreground():
    u=windows();h=u.GetForegroundWindow()
    if not h:raise RuntimeError('No foreground window')
    size=u.GetWindowTextLengthW(h);buf=ctypes.create_unicode_buffer(size+1);u.GetWindowTextW(h,buf,len(buf))
    rect=wintypes.RECT()
    if not u.GetWindowRect(h,ctypes.byref(rect)):raise RuntimeError('Cannot read window bounds')
    pid=wintypes.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(pid))
    k=ctypes.windll.kernel32;k.OpenProcess.restype=wintypes.HANDLE
    k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    k.CloseHandle.argtypes=[wintypes.HANDLE]
    k.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    proc=k.OpenProcess(0x1000,False,pid.value);exe=''
    if proc:
        try:
            name=ctypes.create_unicode_buffer(32768);length=wintypes.DWORD(len(name))
            if k.QueryFullProcessImageNameW(proc,0,name,ctypes.byref(length)):exe=Path(name.value).name.lower()
        finally:k.CloseHandle(proc)
    return {'title':buf.value,'process':exe,'bounds':[rect.left,rect.top,rect.right,rect.bottom],'handle':int(h),'screen':[u.GetSystemMetrics(0),u.GetSystemMetrics(1)]}

def gui():
    windows()
    try:import pyautogui
    except ImportError as exc:raise RuntimeError('Install desktop controls using setup-desktop.bat') from exc
    pyautogui.FAILSAFE=True
    pyautogui.PAUSE=.2
    return pyautogui

def guard(step):
    w=foreground()
    if w['title']!=step['window']:raise RuntimeError('Foreground title changed; stopped without input. Inspect the target again.')
    if w['process'] not in ALLOWED_PROCESSES:raise RuntimeError('This app is outside the supported desktop-control allowlist')
    if any(t in w['title'].casefold() for t in ('administrator:','user account control','windows security','password','credential')):
        raise RuntimeError('Sensitive or elevated windows are excluded')
    return w

def check_point(x,y,w):
    l,t,r,b=w['bounds'];sw,sh=w['screen']
    if not (0<=x<sw and 0<=y<sh and l<=x<r and t<=y<b):raise ValueError('Point must be on primary screen inside the approved window')
    u=windows()
    u.WindowFromPoint.argtypes=[wintypes.POINT];u.WindowFromPoint.restype=wintypes.HWND
    u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
    at=u.WindowFromPoint(wintypes.POINT(x,y))
    if not at or int(u.GetAncestor(at,2) or 0)!=w['handle']:raise RuntimeError('Point is covered by a different window')

def perform(step):
    import json
    step=validate(step);action=step['action']
    if action=='desktop_inspect':
        w=foreground();w.pop('handle',None)
        return json.dumps(w,ensure_ascii=False,indent=2)
    g=gui();w=guard(step)
    if action in {'desktop_click','desktop_move'}:
        x,y=step['x'],step['y'];check_point(x,y,w);g.moveTo(x,y,duration=.25)
        w=guard(step);check_point(x,y,w)
        if action=='desktop_click':g.click(button=step['button'])
    elif action=='desktop_scroll':
        x,y=g.position();check_point(x,y,w);g.scroll(step['amount'])
    elif action=='desktop_type':g.write(step['text'],interval=.015)
    elif action=='desktop_key':
        key=step['key']
        if '+' in key:g.hotkey(*key.split('+'))
        else:g.press(key)
    else:raise ValueError('Unsupported input action')
    return 'Input sent to '+w['title']+'; the application result has not been independently verified.'

def capture_screen():
    windows()
    try:from PIL import ImageGrab
    except ImportError as exc:raise RuntimeError('Install screen capture support using setup-desktop.bat') from exc
    im=ImageGrab.grab(all_screens=False).convert('RGB');original=im.size;im.thumbnail((1280,720))
    out=io.BytesIO();im.save(out,format='JPEG',quality=82)
    return out.getvalue(),original,im.size

def admin_console():
    windows()
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('VICTOR should run as a standard user. Close it and restart without elevation.')
    exe=Path(os.environ.get('WINDIR','C:/Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    if not exe.is_file():raise RuntimeError('Windows PowerShell not found')
    f=ctypes.windll.shell32.ShellExecuteW;f.restype=ctypes.c_void_p
    status=f(None,'runas',str(exe),'-NoProfile',None,1)
    if not status or status<=32:raise RuntimeError('Elevation cancelled or failed')
    return 'Windows elevation requested for an interactive PowerShell window. VICTOR does not type into it or execute elevated commands.'
