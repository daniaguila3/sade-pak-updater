"""Conversión de SkeletalMesh cocinados antes del parche 1.112.

Los modelos exportados para versiones anteriores incluyen, en cada LOD, un
buffer de índices de adyacencia (usado para teselación). El juego actualizado
ya no lo lee, así que al cargar el modelo se desalinea y falla con
"Serial size mismatch" o "Corrupt data found". La solución es quitar ese
buffer y ajustar los tamaños en la cabecera.
"""
import struct

from .i18n import LocalizedError
from .uasset import UAssetError, read_properties

LOD_HEADER = b'\x01\x00\x00\x00\x00\x00\x01\x00\x00\x00'
PACKAGE_FILE_TAG = b'\xc1\x83\x2a\x9e'


class MeshError(LocalizedError):
    def __init__(self, what):
        super().__init__('err_mesh_format', what=what)


def _i32(b, o):
    return struct.unpack_from('<i', b, o)[0]


def _bulk(b, o):
    elem, count = struct.unpack_from('<ii', b, o)
    if elem < 0 or count < 0:
        raise MeshError('bounds')
    end = o + 8 + elem * count
    if end > len(b):
        raise MeshError('bounds')
    return end


def find_adjacency(uexp, names, start, size):
    """Analiza un SkeletalMesh que ocupa uexp[start:start+size].

    Devuelve (lista de rangos (ini, fin) a eliminar, info). Lanza MeshError si
    el formato no es el esperado.
    """
    end = start + size
    try:
        props, o = read_properties(uexp, names, start)
    except (UAssetError, IndexError, struct.error):
        raise MeshError('props')
    has_colors = props.get('bHasVertexColors', (None, False))[1] is True
    o += 4          # UObject: bHasGuid
    o += 2          # strip flags
    o += 28         # bounds
    n = _i32(uexp, o)
    o += 4 + 40 * n                 # materiales
    for item in (12, 40, 12):       # esqueleto: huesos, poses, mapa de nombres
        n = _i32(uexp, o)
        if n < 0 or n > 100000:
            raise MeshError('skeleton')
        o += 4 + item * n
    if _i32(uexp, o) != 1:
        raise MeshError('not_cooked')
    o += 4
    nlods = _i32(uexp, o)
    if not 1 <= nlods <= 8:
        raise MeshError('lods')
    o += 4
    cuts = []
    for _lod in range(nlods):
        if uexp[o:o + 10] != LOD_HEADER:
            raise MeshError('streamed')
        o += 10
        n = _i32(uexp, o)
        o += 4 + 2 * n                           # huesos requeridos
        nsec = _i32(uexp, o)
        o += 4
        for _ in range(nsec):
            o += 2 + 2 + 4 + 4 + 4 + 1 + 4 + 4
            if _i32(uexp, o) != 0:
                raise MeshError('cloth')
            o += 4
            n = _i32(uexp, o)
            o += 4 + 2 * n                       # mapa de huesos
            o += 4 + 4                           # vértices, influencias
            if struct.unpack_from('<h', uexp, o)[0] != -1:
                raise MeshError('cloth')
            o += 2 + 16 + 4                      # datos de tela
            n = _i32(uexp, o)
            o += 4 + 4 * n                       # vértices duplicados
            n = _i32(uexp, o)
            o += 4 + 8 * n
            o += 4                               # bDisabled
        n = _i32(uexp, o)
        o += 4 + 2 * n                           # huesos activos
        o += 4                                   # BuffersSize
        o += 2                                   # strip flags
        o += 1
        o = _bulk(uexp, o)                       # índices
        o += 8
        o = _bulk(uexp, o)                       # posiciones
        o += 2 + 16
        o = _bulk(uexp, o)                       # tangentes
        o = _bulk(uexp, o)                       # coordenadas UV
        o += 2 + 20
        o = _bulk(uexp, o)                       # pesos de piel
        o += 2 + 4
        o = _bulk(uexp, o)                       # tabla de búsqueda de pesos
        if has_colors:
            o += 2 + 8
            o = _bulk(uexp, o)                   # colores de vértice
        if _i32(uexp, o) != 0:
            dts = uexp[o]
            if dts in (2, 4) and _i32(uexp, o + 1) == dts:
                cut_start = o
                o = _bulk(uexp, o + 1)           # buffer de adyacencia (formato antiguo)
                cuts.append((cut_start, o))
        if _i32(uexp, o) != 0:
            raise MeshError('profiles')
        o += 4
    o += 2 + 4
    if o != end:
        raise MeshError('end')
    removed = sum(b - a for a, b in cuts)
    return cuts, dict(lods=nlods, vertex_colors=has_colors, removed_bytes=removed)


def strip_adjacency(pkg, uexp):
    """Quita el buffer de adyacencia de todos los SkeletalMesh del paquete.

    Devuelve (nuevo_uexp, informes). Modifica `pkg` (tamaños en la cabecera).
    """
    if not uexp.endswith(PACKAGE_FILE_TAG):
        raise MeshError('tag')
    header = pkg.header_size()
    reports = []
    all_cuts = []
    for i, exp in enumerate(pkg.exports):
        if pkg.export_class(exp) != 'SkeletalMesh':
            continue
        start = exp['serial_offset'] - header
        cuts, info = find_adjacency(uexp, pkg.names, start, exp['serial_size'])
        info['name'] = exp['name']
        reports.append(info)
        all_cuts.append((i, cuts))
    if not any(c for _, c in all_cuts):
        return uexp, reports
    # aplicar los recortes de atrás hacia delante para no mover posiciones pendientes
    new = bytearray(uexp)
    for i, cuts in sorted(all_cuts, key=lambda t: -pkg.exports[t[0]]['serial_offset']):
        for a, b in sorted(cuts, reverse=True):
            del new[a:b]
        pkg.resize_export(i, -sum(b - a for a, b in cuts))
    return bytes(new), reports
