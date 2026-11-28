"""Lectura y escritura de archivos .pak de Unreal Engine 4.

- Paks de mods (versión 3): lectura completa y escritura.
- Paks del juego (versión 11): solo se lee la lista de archivos (no hace
  falta descomprimir nada, así que no se necesita Oodle).
"""
import hashlib
import os
import struct
import zlib

from .i18n import LocalizedError

PAK_MAGIC = 0x5A6F12E1
COMP_NONE = 0
COMP_ZLIB = 1


class PakError(LocalizedError):
    pass


def read_fstring(buf, off):
    n, = struct.unpack_from('<i', buf, off)
    off += 4
    if n == 0:
        return '', off
    if n > 0:
        return buf[off:off + n - 1].decode('latin-1'), off + n
    n = -n
    return buf[off:off + 2 * n - 2].decode('utf-16-le'), off + 2 * n


def write_fstring(s):
    try:
        raw = s.encode('ascii')
        return struct.pack('<i', len(raw) + 1) + raw + b'\0'
    except UnicodeEncodeError:
        raw = s.encode('utf-16-le')
        return struct.pack('<i', -(len(raw) // 2 + 1)) + raw + b'\0\0'


def _find_footer(f, size):
    tail_len = min(size, 512)
    f.seek(size - tail_len)
    tail = f.read(tail_len)
    pos = tail.rfind(struct.pack('<I', PAK_MAGIC))
    if pos < 0:
        raise PakError('err_not_pak')
    magic, version, index_off, index_size = struct.unpack_from('<IIQQ', tail, pos)
    encrypted_index = version >= 4 and pos > 0 and tail[pos - 1] == 1
    return version, index_off, index_size, encrypted_index


class PakEntry:
    __slots__ = ('name', 'offset', 'size', 'usize', 'comp', 'blocks',
                 'encrypted', 'block_size', 'sha1')

    def header_size(self):
        n = 8 + 8 + 8 + 4 + 20
        if self.comp != COMP_NONE:
            n += 4 + 16 * len(self.blocks)
        return n + 1 + 4


class ModPak:
    """Pak de versión 3 (el formato que usan los mods de la Definitive Edition)."""

    def __init__(self, path):
        self.path = path
        self._f = open(path, 'rb')
        size = os.path.getsize(path)
        version, index_off, index_size, enc_index = _find_footer(self._f, size)
        if version != 3:
            self._f.close()
            raise PakError('err_pak_version', v=version)
        self._f.seek(index_off)
        idx = self._f.read(index_size)
        self.mount, o = read_fstring(idx, 0)
        count, = struct.unpack_from('<i', idx, o)
        o += 4
        self.entries = {}
        for _ in range(count):
            name, o = read_fstring(idx, o)
            e = PakEntry()
            e.name = name
            e.offset, e.size, e.usize, e.comp = struct.unpack_from('<qqqi', idx, o)
            o += 28
            e.sha1 = idx[o:o + 20]
            o += 20
            e.blocks = []
            if e.comp != COMP_NONE:
                nb, = struct.unpack_from('<i', idx, o)
                o += 4
                for _ in range(nb):
                    e.blocks.append(struct.unpack_from('<qq', idx, o))
                    o += 16
            e.encrypted = idx[o] != 0
            e.block_size, = struct.unpack_from('<I', idx, o + 1)
            o += 5
            self.entries[name] = e

    def close(self):
        self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def read(self, name):
        e = self.entries[name]
        if e.encrypted:
            raise PakError('err_encrypted')
        if e.comp == COMP_NONE:
            self._f.seek(e.offset + e.header_size())
            return self._f.read(e.size)
        if e.comp != COMP_ZLIB:
            raise PakError('err_compression')
        out = bytearray()
        for start, end in e.blocks:
            self._f.seek(start)
            out += zlib.decompress(self._f.read(end - start))
        if len(out) != e.usize:
            raise PakError('err_size')
        return bytes(out)

    def read_raw(self, name):
        """Datos tal cual están guardados (sin la cabecera), para copiarlos sin recomprimir."""
        e = self.entries[name]
        self._f.seek(e.offset + e.header_size())
        return self._f.read(e.size)

    def content_root(self):
        """Ruta (relativa a la raíz del juego) donde se monta el pak, p. ej. 'Gameface/Content/SanAndreas/'."""
        return normalize_mount(self.mount)


def normalize_mount(mount):
    m = mount.replace('\\', '/')
    while m.startswith('../'):
        m = m[3:]
    if m and not m.endswith('/'):
        m += '/'
    return m


def _record(e, offset, blocks):
    b = struct.pack('<qqqi', offset, e.size, e.usize, e.comp) + e.sha1
    if e.comp != COMP_NONE:
        b += struct.pack('<i', len(blocks))
        for s, t in blocks:
            b += struct.pack('<qq', s, t)
    return b + b'\0' + struct.pack('<I', e.block_size)


def write_mod_pak(path, mount, items):
    """Escribe un pak de versión 3.

    items: lista de (nombre, ('data', bytes)) para archivos nuevos/modificados
           (se guardan sin comprimir) o (nombre, ('raw', PakEntry, bytes)) para
           copiar un archivo original tal cual, conservando su compresión.
    """
    records = []
    with open(path, 'wb') as out:
        pos = 0
        for name, item in items:
            if item[0] == 'data':
                data = item[1]
                e = PakEntry()
                e.size = e.usize = len(data)
                e.comp = COMP_NONE
                e.sha1 = hashlib.sha1(data).digest()
                e.block_size = 0
                e.blocks = []
                hdr = _record(e, 0, [])
                out.write(hdr)
                out.write(data)
                records.append((name, _record(e, pos, [])))
                pos += len(hdr) + len(data)
            else:
                _, src, raw = item
                hsize = src.header_size()
                data_start = pos + hsize
                old_start = src.offset + hsize
                blocks = [(s - old_start + data_start, t - old_start + data_start)
                          for s, t in src.blocks]
                hdr = _record(src, 0, blocks)
                assert len(hdr) == hsize
                out.write(hdr)
                out.write(raw)
                records.append((name, _record(src, pos, blocks)))
                pos += hsize + len(raw)
        index = bytearray(write_fstring(mount))
        index += struct.pack('<i', len(records))
        for name, rec in records:
            index += write_fstring(name) + rec
        out.write(index)
        out.write(struct.pack('<IIQQ', PAK_MAGIC, 3, pos, len(index)))
        out.write(hashlib.sha1(index).digest())


def list_pak_files(path):
    """Devuelve la lista de rutas (relativas a la raíz del juego) de cualquier pak v3 u v8-v11."""
    with open(path, 'rb') as f:
        size = os.path.getsize(path)
        version, index_off, index_size, enc_index = _find_footer(f, size)
        if enc_index:
            raise PakError('err_encrypted')
        f.seek(index_off)
        idx = f.read(index_size)
        mount, o = read_fstring(idx, 0)
        root = normalize_mount(mount)
        if version < 10:
            pak = ModPak(path) if version == 3 else None
            if pak is None:
                raise PakError('err_pak_version', v=version)
            with pak:
                return [root + n for n in pak.entries]
        # Versión 10/11: índice de directorios completo
        o += 4  # número de archivos
        o += 8  # semilla del hash de rutas
        has_phi, = struct.unpack_from('<I', idx, o)
        o += 4
        if has_phi:
            o += 8 + 8 + 20
        has_fdi, = struct.unpack_from('<I', idx, o)
        o += 4
        if not has_fdi:
            raise PakError('err_no_fdi')
        fdi_off, fdi_size = struct.unpack_from('<qq', idx, o)
        f.seek(fdi_off)
        fdi = f.read(fdi_size)
    files = []
    o = 0
    ndirs, = struct.unpack_from('<i', fdi, o)
    o += 4
    for _ in range(ndirs):
        d, o = read_fstring(fdi, o)
        nfiles, = struct.unpack_from('<i', fdi, o)
        o += 4
        d = d.lstrip('/')
        for _ in range(nfiles):
            n, o = read_fstring(fdi, o)
            o += 4
            files.append(root + d + n)
    return files
