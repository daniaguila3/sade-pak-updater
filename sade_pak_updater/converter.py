"""Conversión de un pak completo."""
import gzip
import json
import os
import shutil

from . import materials
from .i18n import LocalizedError
from .mesh import find_adjacency, strip_adjacency
from .pak import ModPak, PakError, list_pak_files, write_mod_pak
from .uasset import Package, UAssetError

GAME_PAK = 'pakchunk0-WindowsNoEditor.pak'
DATA_FILE_HINTS = ('handling.cfg', 'carcols.dat', 'vehicles.ide', 'carmods.dat')
BACKUP_DIR_NAME = 'SADE-Pak-Updater backup'
CACHE_FILE = os.path.join(os.path.expanduser('~'), '.sade_pak_updater_cache.json.gz')


class ConvertError(LocalizedError):
    pass


def _same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def find_paks_dir(path):
    """Busca la carpeta Paks del juego en `path` o en sus carpetas superiores
    (sirve tanto la carpeta del juego como ~mods)."""
    if not path:
        return None
    p = os.path.abspath(path)
    while True:
        for cand in (p, os.path.join(p, 'Gameface', 'Content', 'Paks')):
            if os.path.isfile(os.path.join(cand, GAME_PAK)):
                return cand
        parent = os.path.dirname(p)
        if parent == p:
            return None
        p = parent


def mods_dir_for(game_dir):
    paks = find_paks_dir(game_dir)
    return os.path.join(paks, '~mods') if paks else None


def backup_dir_for(src):
    """Carpeta para el original cuando se convierte encima de sí mismo.
    Siempre fuera de Paks, para que el juego no la cargue."""
    paks = find_paks_dir(os.path.dirname(src))
    if paks:
        root = os.path.dirname(os.path.dirname(os.path.dirname(paks)))  # ...\GTA San Andreas - Definitive Edition
        return os.path.join(root, BACKUP_DIR_NAME)
    return os.path.join(os.path.dirname(os.path.abspath(src)), BACKUP_DIR_NAME)


def _base_files(paks_dir, log):
    """Archivos de los paks oficiales del juego, con caché (leer el índice tarda unos segundos)."""
    base = [os.path.join(paks_dir, f) for f in sorted(os.listdir(paks_dir))
            if f.lower().startswith('pakchunk') and f.lower().endswith('.pak')]
    key = [[p, os.path.getsize(p), int(os.path.getmtime(p))] for p in base]
    try:
        with gzip.open(CACHE_FILE, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        if data.get('key') == key:
            return set(data['files'])
    except Exception:
        pass
    log('read_game')
    files = set()
    for p in base:
        files.update(n.lower() for n in list_pak_files(p))
    try:
        with gzip.open(CACHE_FILE, 'wt', encoding='utf-8') as f:
            json.dump({'key': key, 'files': sorted(files)}, f)
    except OSError:
        pass
    return files


class GameIndex:
    """Lista de archivos del juego instalado y de los mods de ~mods."""

    def __init__(self, paks_dir, exclude=(), log=lambda key, **kw: None):
        self.paks_dir = paks_dir
        self.files = set(_base_files(paks_dir, log))
        self.owners = {}  # modelo de vehículo -> pak instalado que lo sustituye
        for root, _dirs, fnames in os.walk(paks_dir):
            for fn in fnames:
                p = os.path.join(root, fn)
                if (not fn.lower().endswith('.pak') or fn.lower().startswith('pakchunk')
                        or any(_same(p, e) for e in exclude)):
                    continue
                try:
                    for n in list_pak_files(p):
                        n = n.lower()
                        self.files.add(n)
                        if n.endswith('.uasset') and os.path.basename(n).startswith('skr_') \
                                and not n.endswith(('_skel.uasset', '_physics.uasset')):
                            self.owners.setdefault(n[:-len('.uasset')], fn)
                except Exception as ex:  # un pak raro no debe parar todo
                    log('pak_unreadable', name=fn, err=ex)
        log('game_files', n=len(self.files))

    def exists(self, pkg):
        return materials.package_to_file(pkg) in self.files


class PakResult:
    def __init__(self, src):
        self.src = src
        self.status = 'unchanged'     # converted, copied, unchanged, error
        self.messages = []            # (clave, parámetros)
        self.output = None
        self.meshes = []              # rutas de los SkeletalMesh que contiene

    def add(self, key, **kw):
        self.messages.append((key, kw))


def convert_pak(src, out_dir, game=None, dry_run=False):
    """Convierte un pak y lo deja en out_dir con el mismo nombre.

    Si out_dir es la carpeta del propio pak, el original se guarda antes en
    una carpeta de copia de seguridad fuera de Paks.
    """
    res = PakResult(src)
    dst = os.path.join(out_dir, os.path.basename(src)) if out_dir else None
    try:
        pak = ModPak(src)
    except (PakError, OSError) as ex:
        res.status = 'error'
        res.add('error', err=ex)
        return res
    with pak:
        root = pak.content_root()
        own = set((root + n).lower() for n in pak.entries)

        def exists(pkg):
            f = materials.package_to_file(pkg)
            if f in own:
                return True
            return game.exists(pkg) if game else None

        changed = {}
        failed = False
        for name in pak.entries:
            low = name.lower()
            if low.endswith(DATA_FILE_HINTS):
                res.add('data_file', name=name.rsplit('/', 1)[-1])
            if not low.endswith('.uasset'):
                continue
            uexp_name = name[:-len('.uasset')] + '.uexp'
            if uexp_name not in pak.entries:
                continue
            try:
                pkg = Package(pak.read(name))
            except (UAssetError, PakError):
                continue  # no es un paquete que sepamos tratar: se copia tal cual
            if not any(pkg.export_class(e) == 'SkeletalMesh' for e in pkg.exports):
                continue
            short = name.rsplit('/', 1)[-1][:-len('.uasset')]
            res.meshes.append(root + name[:-len('.uasset')])
            try:
                uexp = pak.read(uexp_name)
                new_uexp, reports = strip_adjacency(pkg, uexp)
            except Exception as ex:  # MeshError, struct.error, etc.
                res.add('mesh_fail', mesh=short, err=ex)
                failed = True
                continue
            removed = sum(r['removed_bytes'] for r in reports)
            mapping, applied, missing = materials.plan_renames(
                [p for _c, p, _n in pkg.import_packages()], exists)
            if mapping:
                pkg.rename(mapping)
            if removed:
                res.add('adjacency', mesh=short, kb=removed // 1024)
            for old, new in applied:
                if old.rsplit('/', 1)[-1].lower() == new.rsplit('/', 1)[-1].lower():
                    res.add('material', mesh=short, old=old, new=new)
                else:
                    res.add('material', mesh=short, old=old.rsplit('/', 1)[-1],
                            new=new.rsplit('/', 1)[-1])
            for m in missing:
                res.add('missing', mesh=short, pkg=m)
            if removed or applied:
                # comprobación: el modelo resultante debe leerse completo y sin adyacencia
                check = Package(pkg.to_bytes())
                for exp in check.exports:
                    if check.export_class(exp) == 'SkeletalMesh':
                        cuts, _ = find_adjacency(new_uexp, check.names,
                                                 exp['serial_offset'] - check.header_size(),
                                                 exp['serial_size'])
                        if cuts:
                            raise ConvertError('err_verify', name=short)
                changed[name] = pkg.to_bytes()
                changed[uexp_name] = new_uexp
            elif not missing:
                res.add('compatible', mesh=short)

        if failed:
            res.status = 'error'
            res.add('not_written')
            return res

        if not changed:
            res.add('no_changes')
            if dst and not _same(src, dst):
                res.status = 'copied'
                if dry_run:
                    res.add('would_copy')
                else:
                    os.makedirs(out_dir, exist_ok=True)
                    shutil.copy2(src, dst)
                    res.output = dst
                    res.add('copied')
            return res

        res.status = 'converted'
        if dry_run or not dst:
            return res
        os.makedirs(out_dir, exist_ok=True)
        items = []
        for name, entry in pak.entries.items():
            if name in changed:
                items.append((name, ('data', changed[name])))
            else:
                items.append((name, ('raw', entry, pak.read_raw(name))))
        tmp = dst + '.sade-tmp'
        write_mod_pak(tmp, pak.mount, items)

    # verificar el pak escrito antes de darlo por bueno
    try:
        with ModPak(tmp) as check, ModPak(src) as orig:
            for name in orig.entries:
                expected = changed.get(name)
                if expected is None:
                    expected = orig.read(name)
                if check.read(name) != expected:
                    raise ConvertError('err_verify', name=name)
    except Exception:
        os.remove(tmp)
        raise
    if _same(src, dst):
        bdir = backup_dir_for(src)
        os.makedirs(bdir, exist_ok=True)
        bpath = os.path.join(bdir, os.path.basename(src))
        shutil.copy2(src, bpath)
        res.add('backup', path=bpath)
    try:
        os.replace(tmp, dst)
    except PermissionError:
        os.remove(tmp)
        raise ConvertError('in_use', path=dst)
    res.output = dst
    res.add('written', path=dst)
    return res


def find_conflicts(results, game=None):
    """Pares de paks que sustituyen el mismo modelo (entre sí o con los ya instalados)."""
    seen = {}
    out = []
    if game:
        for r in results:
            name = os.path.basename(r.src).lower()
            for m in r.meshes:
                other = game.owners.get(m.lower())
                if other and other.lower() != name:
                    out.append((other, os.path.basename(r.src), m.rsplit('/', 1)[-1]))
    for r in results:
        if r.status not in ('converted', 'copied', 'unchanged'):
            continue
        for m in r.meshes:
            k = m.lower()
            if k in seen and seen[k] != r.src:
                out.append((os.path.basename(seen[k]), os.path.basename(r.src), m.rsplit('/', 1)[-1]))
            seen.setdefault(k, r.src)
    return out
