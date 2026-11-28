"""Lectura y edición mínima de paquetes .uasset cocinados (UE 4.26, sin versión)."""
import struct

from .pak import read_fstring, write_fstring

PACKAGE_TAG = 0x9E2A83C1
PKG_FILTER_EDITOR_ONLY = 0x80000000
PKG_UNVERSIONED_PROPERTIES = 0x2000
EXPORT_ENTRY_SIZE = 104
IMPORT_ENTRY_SIZE = 28


class UAssetError(Exception):
    pass


class Package:
    """Cabecera de un paquete (.uasset). Los datos de los objetos están en el .uexp."""

    def __init__(self, data):
        self.data = bytearray(data)
        self._parse()

    # ---- lectura -------------------------------------------------------
    def _i32(self, o):
        return struct.unpack_from('<i', self.data, o)[0]

    def field(self, name):
        pos, fmt = self.fields[name]
        return struct.unpack_from('<' + fmt, self.data, pos)[0]

    def set_field(self, name, value):
        pos, fmt = self.fields[name]
        struct.pack_into('<' + fmt, self.data, pos, value)

    def _parse(self):
        b = self.data
        tag, legacy = struct.unpack_from('<Ii', b, 0)
        if tag != PACKAGE_TAG:
            raise UAssetError('No es un .uasset válido.')
        if legacy != -7:
            raise UAssetError('Versión de paquete no soportada (%d).' % legacy)
        o = 8
        _ue3, ue4, _lic = struct.unpack_from('<iii', b, o)
        o += 12
        ncv = self._i32(o)
        o += 4 + 20 * ncv
        F = {}

        def fld(name, fmt='i'):
            nonlocal o
            F[name] = (o, fmt)
            o += struct.calcsize('<' + fmt)

        fld('TotalHeaderSize')
        _, o = read_fstring(b, o)
        fld('PackageFlags', 'I')
        flags = struct.unpack_from('<I', b, F['PackageFlags'][0])[0]
        if not flags & PKG_FILTER_EDITOR_ONLY:
            raise UAssetError('El paquete no está cocinado para el juego.')
        if flags & PKG_UNVERSIONED_PROPERTIES:
            raise UAssetError('Paquete con propiedades sin versión (no soportado).')
        fld('NameCount')
        fld('NameOffset')
        for k in ('GatherableTextDataCount', 'GatherableTextDataOffset',
                  'ExportCount', 'ExportOffset', 'ImportCount', 'ImportOffset',
                  'DependsOffset', 'SoftPackageReferencesCount',
                  'SoftPackageReferencesOffset', 'SearchableNamesOffset',
                  'ThumbnailTableOffset'):
            fld(k)
        o += 16  # Guid
        ngen = self._i32(o)
        o += 4 + 8 * ngen
        for _ in range(2):  # SavedByEngineVersion, CompatibleWithEngineVersion
            o += 2 + 2 + 2 + 4
            _, o = read_fstring(b, o)
        o += 4  # CompressionFlags
        if self._i32(o) != 0:
            raise UAssetError('Paquete comprimido (no soportado).')
        o += 4
        o += 4  # PackageSource
        nadd = self._i32(o)
        o += 4
        for _ in range(nadd):
            _, o = read_fstring(b, o)
        fld('AssetRegistryDataOffset')
        fld('BulkDataStartOffset', 'q')
        fld('WorldTileInfoDataOffset')
        nchunks = self._i32(o)
        o += 4 + 4 * nchunks
        fld('PreloadDependencyCount')
        fld('PreloadDependencyOffset')
        self.fields = F
        if o != self.field('NameOffset'):
            raise UAssetError('Cabecera con un formato inesperado.')
        self._read_tables()

    def _read_tables(self):
        b = self.data
        o = self.field('NameOffset')
        self.names = []
        self.name_spans = []
        for _ in range(self.field('NameCount')):
            start = o
            s, o = read_fstring(b, o)
            o += 4  # hashes (el motor los ignora al cargar)
            self.names.append(s)
            self.name_spans.append((start, o))
        self.names_end = o
        o = self.field('ImportOffset')
        self.imports = []
        for _ in range(self.field('ImportCount')):
            cp, _, cn, _, outer, on, _ = struct.unpack_from('<iiiiiii', b, o)
            self.imports.append((self.names[cp], self.names[cn], outer, self.names[on]))
            o += IMPORT_ENTRY_SIZE
        self.exports = []
        o = self.field('ExportOffset')
        for _ in range(self.field('ExportCount')):
            cls, _sup, _tmpl, _outer, name, _num = struct.unpack_from('<iiiiii', b, o)
            size, offset = struct.unpack_from('<qq', b, o + 28)
            self.exports.append(dict(entry=o, class_index=cls, name=self.names[name],
                                     serial_size=size, serial_offset=offset))
            o += EXPORT_ENTRY_SIZE

    def export_class(self, exp):
        ci = exp['class_index']
        if ci < 0:
            return self.imports[-ci - 1][3]
        return None

    def import_packages(self):
        """Rutas /Game/... de los paquetes de los que se importan objetos, con la clase del objeto."""
        out = []
        for _cp, cls, outer, name in self.imports:
            if outer < 0:
                pkg = self.imports[-outer - 1][3]
                if pkg.startswith('/'):
                    out.append((cls, pkg, name))
        return out

    def header_size(self):
        return self.field('TotalHeaderSize')

    # ---- edición -------------------------------------------------------
    def resize_export(self, index, delta):
        """Un objeto del .uexp ha cambiado de tamaño en `delta` bytes."""
        if delta == 0:
            return
        exp = self.exports[index]
        exp['serial_size'] += delta
        struct.pack_into('<q', self.data, exp['entry'] + 28, exp['serial_size'])
        for other in self.exports:
            if other['serial_offset'] > exp['serial_offset']:
                other['serial_offset'] += delta
                struct.pack_into('<q', self.data, other['entry'] + 36, other['serial_offset'])
        self.set_field('BulkDataStartOffset', self.field('BulkDataStartOffset') + delta)

    def rename(self, mapping):
        """Cambia nombres de la tabla de nombres. mapping: {nombre_minúsculas: nuevo_nombre}.

        Devuelve la lista de (antes, después) aplicados.
        """
        changes = []
        new_table = bytearray()
        for s, (start, end) in zip(self.names, self.name_spans):
            new = mapping.get(s.lower())
            if new is not None and new != s:
                changes.append((s, new))
                new_table += write_fstring(new) + self.data[end - 4:end]
            else:
                new_table += self.data[start:end]
        if not changes:
            return changes
        start = self.field('NameOffset')
        old_end = self.names_end
        delta = len(new_table) - (old_end - start)
        self.data[start:old_end] = new_table
        if delta:
            for k, (pos, fmt) in self.fields.items():
                if k.endswith('Count') or k in ('NameOffset', 'PackageFlags'):
                    continue
                v = struct.unpack_from('<' + fmt, self.data, pos)[0]
                if k == 'BulkDataStartOffset' or v >= old_end:
                    struct.pack_into('<' + fmt, self.data, pos, v + delta)
            # el resto de tablas se han desplazado: volver a leerlas
            for i, exp in enumerate(self.exports):
                entry = exp['entry'] + delta if exp['entry'] >= old_end else exp['entry']
                off, = struct.unpack_from('<q', self.data, entry + 36)
                struct.pack_into('<q', self.data, entry + 36, off + delta)
        self._read_tables()
        return changes

    def to_bytes(self):
        return bytes(self.data)


def read_properties(uexp, names, start):
    """Propiedades con etiqueta de un objeto. Devuelve ({nombre: (tipo, valor_bool)}, fin)."""
    o = start
    props = {}
    while True:
        n, _ = struct.unpack_from('<ii', uexp, o)
        o += 8
        if n < 0 or n >= len(names):
            raise UAssetError('Propiedades ilegibles.')
        pname = names[n]
        if pname == 'None':
            return props, o
        t, _, size, _ = struct.unpack_from('<iiii', uexp, o)
        o += 16
        ptype = names[t]
        boolval = None
        if ptype == 'StructProperty':
            o += 8 + 16
        elif ptype == 'BoolProperty':
            boolval = uexp[o] != 0
            o += 1
        elif ptype in ('ByteProperty', 'EnumProperty', 'ArrayProperty', 'SetProperty'):
            o += 8
        elif ptype == 'MapProperty':
            o += 16
        has_guid = uexp[o]
        o += 1
        if has_guid:
            o += 16
        props[pname] = (ptype, boolval)
        o += size
