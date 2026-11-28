"""Interfaz gráfica (tkinter, incluido en Python para Windows)."""
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import APP_NAME, __version__, dnd
from .converter import GameIndex, convert_pak, find_conflicts, find_paks_dir, mods_dir_for
from .i18n import LANGUAGES, default_language, err_text, tr

CONFIG = os.path.join(os.path.expanduser('~'), '.sade_pak_updater.json')

COMMON_GAME_DIRS = [
    r'C:\Program Files\Rockstar Games\GTA San Andreas - Definitive Edition',
    r'C:\Program Files\Rockstar Games\Grand Theft Auto The Trilogy - The Definitive Edition\GTA San Andreas - Definitive Edition',
    r'C:\Program Files (x86)\Steam\steamapps\common\GTA San Andreas - Definitive Edition',
    r'C:\Program Files\Epic Games\GTASADefinitiveEdition',
]


def _load_config():
    try:
        with open(CONFIG, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def _save_config(cfg):
    try:
        with open(CONFIG, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def detect_mods_dir():
    for d in COMMON_GAME_DIRS:
        m = mods_dir_for(d)
        if m:
            return m
    for drive in 'CDEFGH':
        for sub in (r'Games', r'SteamLibrary\steamapps\common', r'Program Files\Rockstar Games',
                    r'Epic Games', r'Games\GTA Trilogy The Definitive Edition'):
            m = mods_dir_for(os.path.join(drive + ':\\', sub, 'GTA San Andreas - Definitive Edition'))
            if m:
                return m
    return None


class App:
    def __init__(self, root, initial_files=(), tkdnd=False):
        self.root = root
        self.cfg = _load_config()
        self.lang = self.cfg.get('lang') or default_language()
        self.q = queue.Queue()
        self.busy = False
        self.log_entries = []  # (indentación, clave, parámetros) o (None, texto, None)
        root.title('%s %s' % (APP_NAME, __version__))
        root.minsize(720, 540)
        self._build()
        self.dnd_ok = (tkdnd and dnd.enable_tkdnd(root, self._on_files)) or \
            dnd.enable_win32(root, lambda files: self.q.put(('drop', files)))
        self._refresh_texts()
        self.root.after(100, self._poll)
        if initial_files:
            self.root.after(300, self._on_files, list(initial_files))

    # ---- construcción ------------------------------------------------
    def _build(self):
        pad = dict(padx=8, pady=4)
        frm = ttk.Frame(self.root)
        frm.pack(fill='both', expand=True, padx=6, pady=6)
        frm.columnconfigure(1, weight=1)

        top = ttk.Frame(frm)
        top.grid(row=0, column=0, columnspan=3, sticky='ew', **pad)
        top.columnconfigure(0, weight=1)
        self.intro = ttk.Label(top, wraplength=560, foreground='#555')
        self.intro.grid(row=0, column=0, sticky='w')
        lang_box = ttk.Frame(top)
        lang_box.grid(row=0, column=1, sticky='ne')
        self.lang_label = ttk.Label(lang_box)
        self.lang_label.pack(side='left', padx=(0, 4))
        self.lang_var = tk.StringVar(value=LANGUAGES[self.lang])
        cb = ttk.Combobox(lang_box, textvariable=self.lang_var, values=list(LANGUAGES.values()),
                          state='readonly', width=9)
        cb.pack(side='left')
        cb.bind('<<ComboboxSelected>>', self._on_lang)

        self.out_label = ttk.Label(frm)
        self.out_label.grid(row=1, column=0, sticky='w', **pad)
        self.out_var = tk.StringVar(value=self.cfg.get('output') or detect_mods_dir() or '')
        ttk.Entry(frm, textvariable=self.out_var).grid(row=1, column=1, sticky='ew', **pad)
        self.browse_btn = ttk.Button(frm, command=self._pick_out)
        self.browse_btn.grid(row=1, column=2, **pad)
        self.recommended = ttk.Label(frm, wraplength=560, foreground='#555')
        self.recommended.grid(row=2, column=0, columnspan=2, sticky='w', padx=8)
        self.use_mods_btn = ttk.Button(frm, command=self._use_mods)
        self.use_mods_btn.grid(row=2, column=2, **pad)

        self.drop = tk.Label(frm, relief='groove', bd=2, height=5, cursor='hand2',
                             font=('Segoe UI', 11), background='#f3f6fa', foreground='#333')
        self.drop.grid(row=3, column=0, columnspan=3, sticky='ew', padx=8, pady=8)
        self.drop.bind('<Button-1>', lambda e: self._pick_files())

        row = ttk.Frame(frm)
        row.grid(row=4, column=0, columnspan=3, sticky='ew', **pad)
        self.dry_var = tk.BooleanVar(value=False)
        self.dry_chk = ttk.Checkbutton(row, variable=self.dry_var)
        self.dry_chk.pack(side='left')
        self.progress = ttk.Progressbar(row, mode='determinate', length=220)
        self.progress.pack(side='right')

        self.log = tk.Text(frm, height=14, wrap='word', state='disabled',
                           font=('Consolas', 9), background='#1e1e1e', foreground='#dcdcdc')
        self.log.grid(row=5, column=0, columnspan=3, sticky='nsew', **pad)
        frm.rowconfigure(5, weight=1)

    def t(self, key, **kw):
        return tr(self.lang, key, **kw)

    def _refresh_texts(self):
        self.intro.configure(text=self.t('intro'))
        self.lang_label.configure(text=self.t('language'))
        self.out_label.configure(text=self.t('output'))
        self.browse_btn.configure(text=self.t('browse'))
        self.recommended.configure(text=self.t('recommended'))
        self.use_mods_btn.configure(text=self.t('use_mods'))
        self.drop.configure(text=self.t('drop_dnd' if self.dnd_ok else 'drop_nodnd'))
        self.dry_chk.configure(text=self.t('dry'))
        self._render_log()

    def _on_lang(self, _event=None):
        name = self.lang_var.get()
        self.lang = next(k for k, v in LANGUAGES.items() if v == name)
        self.cfg['lang'] = self.lang
        _save_config(self.cfg)
        self._refresh_texts()

    # ---- registro ----------------------------------------------------
    def _line(self, entry):
        indent, key, kw = entry
        if indent is None:
            return key
        return '  ' * indent + self.t(key, **kw)

    def _render_log(self):
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        for e in self.log_entries:
            self.log.insert('end', self._line(e) + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def _append(self, entry):
        self.log_entries.append(entry)
        self.log.configure(state='normal')
        self.log.insert('end', self._line(entry) + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    # ---- acciones ----------------------------------------------------
    def _pick_out(self):
        d = filedialog.askdirectory(title=self.t('pick_out'), initialdir=self.out_var.get() or None)
        if d:
            self._set_out(os.path.normpath(d))

    def _use_mods(self):
        m = mods_dir_for(self.out_var.get()) or detect_mods_dir()
        if m:
            self._set_out(m)
        else:
            messagebox.showinfo(APP_NAME, self.t('mods_not_found'))

    def _set_out(self, path):
        self.out_var.set(path)
        self.cfg['output'] = path
        _save_config(self.cfg)

    def _pick_files(self):
        files = filedialog.askopenfilenames(title=self.t('pick_paks'),
                                            filetypes=[('Unreal pak', '*.pak')])
        if files:
            self._on_files(list(files))

    def _on_files(self, files):
        paks = []
        for f in files:
            f = os.path.normpath(f)
            if os.path.isdir(f):
                paks += [os.path.join(f, n) for n in sorted(os.listdir(f)) if n.lower().endswith('.pak')]
            elif f.lower().endswith('.pak'):
                paks.append(f)
        if not paks:
            return
        if self.busy:
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        out = self.out_var.get().strip()
        if not out:
            messagebox.showwarning(APP_NAME, self.t('no_out'))
            return
        self._set_out(out)
        self.busy = True
        self.drop.configure(state='disabled')
        self.log_entries = []
        self._render_log()
        self.progress['maximum'] = len(paks)
        self.progress['value'] = 0
        threading.Thread(target=self._work, args=(out, paks, self.dry_var.get()), daemon=True).start()

    # ---- trabajo en segundo plano ----------------------------------
    def _poll(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == 'log':
                    self._append(val)
                elif kind == 'progress':
                    self.progress['value'] = val
                elif kind == 'drop':
                    self._on_files(val)
                elif kind == 'done':
                    self.busy = False
                    self.drop.configure(state='normal')
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _work(self, out_dir, paks, dry):
        def log(key, indent=0, **kw):
            self.q.put(('log', (indent, key, kw)))

        counts = dict(c=0, k=0, u=0, e=0)
        results = []
        game = None
        try:
            paks_dir = find_paks_dir(out_dir)
            if paks_dir:
                dsts = [os.path.join(out_dir, os.path.basename(p)) for p in paks]
                game = GameIndex(paks_dir, exclude=paks + dsts, log=lambda k, **kw: log(k, **kw))
            else:
                log('no_game')
            for i, p in enumerate(paks, 1):
                self.q.put(('log', (None, '\n== %s' % os.path.basename(p), None)))
                try:
                    res = convert_pak(p, out_dir, game, dry_run=dry)
                    results.append(res)
                    for key, kw in res.messages:
                        log(key, indent=1, **kw)
                    counts[{'converted': 'c', 'copied': 'k', 'unchanged': 'u', 'error': 'e'}[res.status]] += 1
                except Exception as ex:  # un pak problemático no debe detener el resto
                    log('error', indent=1, err=err_text(self.lang, ex))
                    counts['e'] += 1
                self.q.put(('progress', i))
            self.q.put(('log', (None, '', None)))
            for a, b, mesh in find_conflicts(results, game):
                log('conflict', a=a, b=b, mesh=mesh)
            log('done', **counts)
            in_paks = bool(paks_dir) and os.path.normcase(os.path.abspath(out_dir)).startswith(
                os.path.normcase(os.path.abspath(paks_dir)))
            if (counts['c'] or counts['k']) and not dry and not in_paks:
                log('install')
        except Exception as ex:  # que la ventana nunca se quede colgada
            log('error', err=err_text(self.lang, ex))
        finally:
            self.q.put(('done', None))


def _crash_log():
    """Si la app se cierra de golpe, el motivo queda en este archivo."""
    path = os.path.join(os.path.expanduser('~'), '.sade_pak_updater_crash.log')
    try:
        import faulthandler
        f = open(path, 'w', encoding='utf-8')
        faulthandler.enable(file=f)
        return f
    except Exception:
        return None


def main(initial_files=()):
    log_file = _crash_log()
    root, tkdnd = dnd.make_root()
    try:
        ttk.Style().theme_use('vista')
    except tk.TclError:
        pass

    def report(exc, val, tb):  # errores en callbacks de la interfaz: al archivo y en un aviso
        import traceback
        text = ''.join(traceback.format_exception(exc, val, tb))
        if log_file:
            log_file.write(text)
            log_file.flush()
        messagebox.showerror(APP_NAME, text[-1500:])

    root.report_callback_exception = report
    App(root, initial_files, tkdnd)
    root.mainloop()
