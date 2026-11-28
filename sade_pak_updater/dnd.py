"""Arrastrar y soltar archivos desde el Explorador.

1. Si está instalado `tkinterdnd2` (el .exe lo incluye), se usa: es la vía
   estándar y probada para tkinter.
2. Si no, en Windows se activa WM_DROPFILES con ctypes. El procedimiento de
   ventana NO llama a tkinter (hacerlo desde ahí bloquea o tumba el proceso):
   solo deja la lista de archivos en una cola que la interfaz lee después.
"""
import sys

_keep = []  # referencias vivas a los callbacks de ctypes


def make_root():
    """Crea la ventana principal. Devuelve (root, usa_tkinterdnd2)."""
    try:
        from tkinterdnd2 import TkinterDnD
        return TkinterDnD.Tk(), True
    except Exception:
        import tkinter as tk
        return tk.Tk(), False


def _all_widgets(w):
    yield w
    for child in w.winfo_children():
        yield from _all_widgets(child)


def enable_tkdnd(root, on_files):
    """on_files(lista) se llama en el hilo de la interfaz."""
    try:
        from tkinterdnd2 import DND_FILES
    except Exception:
        return False

    def handler(event):
        files = list(root.tk.splitlist(event.data))
        root.after_idle(on_files, files)
        return event.action

    ok = False
    for w in _all_widgets(root):
        try:
            w.drop_target_register(DND_FILES)
            w.dnd_bind('<<Drop>>', handler)
            ok = True
        except Exception:
            pass
    return ok


def enable_win32(root, put):
    """put(lista) se llama desde el procedimiento de ventana: debe ser seguro
    sin tkinter (por ejemplo, queue.Queue.put)."""
    if sys.platform != 'win32':
        return False
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                                     wintypes.WPARAM, wintypes.LPARAM)
        if ctypes.sizeof(ctypes.c_void_p) == 8:
            set_proc = user32.SetWindowLongPtrW
        else:
            set_proc = user32.SetWindowLongW
        set_proc.restype = ctypes.c_void_p
        set_proc.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        call_proc = user32.CallWindowProcW
        call_proc.restype = LRESULT
        call_proc.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT,
                              wintypes.WPARAM, wintypes.LPARAM]
        user32.GetParent.restype = wintypes.HWND
        user32.GetParent.argtypes = [wintypes.HWND]
        shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
        shell32.DragQueryFileW.restype = wintypes.UINT
        shell32.DragQueryFileW.argtypes = [ctypes.c_void_p, wintypes.UINT,
                                           ctypes.c_wchar_p, wintypes.UINT]
        shell32.DragFinish.argtypes = [ctypes.c_void_p]
        WM_DROPFILES = 0x0233
        GWLP_WNDPROC = -4

        def hook(hwnd):
            old = [None]

            def proc(h, msg, wparam, lparam):
                if msg == WM_DROPFILES:
                    try:
                        hdrop = ctypes.c_void_p(wparam)
                        count = shell32.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
                        files = []
                        for i in range(count):
                            size = shell32.DragQueryFileW(hdrop, i, None, 0) + 1
                            buf = ctypes.create_unicode_buffer(size)
                            shell32.DragQueryFileW(hdrop, i, buf, size)
                            files.append(buf.value)
                        shell32.DragFinish(hdrop)
                        put(files)
                    except Exception:
                        pass
                    return 0
                return call_proc(old[0], h, msg, wparam, lparam)

            cb = WNDPROC(proc)
            _keep.append(cb)
            old[0] = set_proc(hwnd, GWLP_WNDPROC, ctypes.cast(cb, ctypes.c_void_p))
            shell32.DragAcceptFiles(hwnd, True)

        root.update_idletasks()
        inner = root.winfo_id()
        hook(inner)
        outer = user32.GetParent(inner)
        if outer:
            hook(outer)
        return True
    except Exception:
        return False
