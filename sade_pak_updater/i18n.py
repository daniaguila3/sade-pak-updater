"""Textos de la aplicación en español e inglés."""
import locale

LANGUAGES = {'es': 'Español', 'en': 'English'}

TEXTS = {
    'es': {
        # interfaz
        'intro': 'Convierte mods de vehículos (.pak) hechos antes del parche 1.112 (noviembre de 2024) '
                 'para que funcionen en la versión actual. Los archivos originales no se modifican.',
        'language': 'Idioma:',
        'output': 'Carpeta de salida:',
        'browse': 'Examinar…',
        'use_mods': 'Usar ~mods del juego',
        'recommended': 'Recomendado: …\\GTA San Andreas - Definitive Edition\\Gameface\\Content\\Paks\\~mods '
                       '(los mods convertidos quedan instalados directamente).',
        'drop_dnd': 'Arrastra aquí uno o varios archivos .pak\no haz clic para elegirlos',
        'drop_nodnd': 'Haz clic aquí para elegir uno o varios archivos .pak',
        'dry': 'Solo analizar (no escribe nada)',
        'busy': 'Espera a que termine la conversión en curso.',
        'no_out': 'Elige primero la carpeta de salida.',
        'mods_not_found': 'No se ha encontrado la carpeta del juego. Elige la carpeta ~mods con "Examinar…".',
        'pick_paks': 'Elige los mods (.pak)',
        'pick_out': 'Elige la carpeta de salida',
        # registro
        'read_game': 'Leyendo la lista de archivos del juego…',
        'game_files': '  {n} archivos en el juego.',
        'no_game': 'La carpeta de salida no está dentro del juego: no se comprobará si faltan materiales.',
        'pak_unreadable': '  Aviso: no se pudo leer {name} ({err})',
        'data_file': 'Aviso: incluye {name} (archivo de datos de una versión anterior; sustituye al del juego completo).',
        'mesh_fail': '{mesh}: no se puede convertir ({err}). Se deja como estaba.',
        'adjacency': '{mesh}: quitado el buffer de adyacencia antiguo ({kb} KB).',
        'material': '{mesh}: material {old} -> {new}',
        'missing': '{mesh}: falta {pkg} en el juego (se verá con cuadros grises).',
        'compatible': '{mesh}: ya es compatible con la versión actual.',
        'no_changes': 'No necesita cambios.',
        'copied': 'Copiado sin cambios a la carpeta de salida.',
        'would_copy': 'Se copiaría sin cambios a la carpeta de salida.',
        'backup': 'Original guardado en {path}',
        'written': '-> {path}',
        'error': 'ERROR: {err}',
        'in_use': 'no se puede escribir {path}. ¿Está el juego abierto?',
        'not_written': 'No se ha escrito nada porque hay modelos que no se pueden convertir.',
        'done': 'Terminado: {c} convertidos, {k} copiados sin cambios, {u} sin cambios, {e} con errores.',
        'install': 'Si la salida no es ~mods, copia los paks a Gameface\\Content\\Paks\\~mods y quita de ahí las versiones antiguas.',
        'conflict': 'Aviso: {a} y {b} sustituyen el mismo vehículo ({mesh}); deja solo uno en ~mods.',
        # errores
        'err_not_pak': 'no es un archivo .pak válido',
        'err_pak_version': 'versión de pak {v} no soportada',
        'err_encrypted': 'el pak está cifrado',
        'err_compression': 'compresión no soportada',
        'err_size': 'datos dañados al descomprimir',
        'err_no_fdi': 'el pak no tiene índice de directorios',
        'err_same_folder': 'la carpeta de salida es la del propio archivo',
        'err_verify': 'la verificación del pak escrito ha fallado en {name}',
        'err_mesh_format': 'formato no soportado: {what}',
    },
    'en': {
        'intro': 'Converts vehicle mods (.pak) made before patch 1.112 (November 2024) '
                 'so they work on the current version. Original files are never modified.',
        'language': 'Language:',
        'output': 'Output folder:',
        'browse': 'Browse…',
        'use_mods': "Use the game's ~mods",
        'recommended': 'Recommended: …\\GTA San Andreas - Definitive Edition\\Gameface\\Content\\Paks\\~mods '
                       '(converted mods are installed right away).',
        'drop_dnd': 'Drop one or more .pak files here\nor click to choose them',
        'drop_nodnd': 'Click here to choose one or more .pak files',
        'dry': 'Analyze only (writes nothing)',
        'busy': 'Please wait for the current conversion to finish.',
        'no_out': 'Choose the output folder first.',
        'mods_not_found': 'The game folder was not found. Pick the ~mods folder with "Browse…".',
        'pick_paks': 'Choose the mods (.pak)',
        'pick_out': 'Choose the output folder',
        'read_game': "Reading the game's file list…",
        'game_files': '  {n} files in the game.',
        'no_game': 'The output folder is not inside the game: missing materials will not be checked.',
        'pak_unreadable': '  Warning: could not read {name} ({err})',
        'data_file': 'Warning: includes {name} (data file from an older version; it replaces the whole game file).',
        'mesh_fail': '{mesh}: cannot be converted ({err}). Left unchanged.',
        'adjacency': '{mesh}: removed the old adjacency buffer ({kb} KB).',
        'material': '{mesh}: material {old} -> {new}',
        'missing': '{mesh}: {pkg} is missing from the game (it will show a grey checkerboard).',
        'compatible': '{mesh}: already compatible with the current version.',
        'no_changes': 'No changes needed.',
        'copied': 'Copied unchanged to the output folder.',
        'would_copy': 'Would be copied unchanged to the output folder.',
        'backup': 'Original saved to {path}',
        'written': '-> {path}',
        'error': 'ERROR: {err}',
        'in_use': 'cannot write {path}. Is the game running?',
        'not_written': 'Nothing was written because some meshes cannot be converted.',
        'done': 'Done: {c} converted, {k} copied unchanged, {u} unchanged, {e} with errors.',
        'install': 'If the output is not ~mods, copy the paks to Gameface\\Content\\Paks\\~mods and remove the old versions from there.',
        'conflict': 'Warning: {a} and {b} replace the same vehicle ({mesh}); keep only one in ~mods.',
        'err_not_pak': 'not a valid .pak file',
        'err_pak_version': 'pak version {v} is not supported',
        'err_encrypted': 'the pak is encrypted',
        'err_compression': 'unsupported compression',
        'err_size': 'corrupt data while decompressing',
        'err_no_fdi': 'the pak has no directory index',
        'err_same_folder': 'the output folder is the file\'s own folder',
        'err_verify': 'verification of the written pak failed at {name}',
        'err_mesh_format': 'unsupported format: {what}',
    },
}

# descripciones cortas de formatos de modelo no soportados
MESH_WHAT = {
    'es': {
        'props': 'propiedades ilegibles', 'skeleton': 'esqueleto ilegible',
        'not_cooked': 'modelo sin datos cocinados', 'lods': 'número de LOD inesperado',
        'streamed': 'LOD en streaming', 'cloth': 'física de tela',
        'profiles': 'perfiles de pesos de piel', 'end': 'el modelo no termina donde se esperaba',
        'bounds': 'buffer fuera de los límites', 'tag': 'firma del .uexp incorrecta',
    },
    'en': {
        'props': 'unreadable properties', 'skeleton': 'unreadable skeleton',
        'not_cooked': 'mesh without cooked data', 'lods': 'unexpected LOD count',
        'streamed': 'streamed LOD', 'cloth': 'cloth physics',
        'profiles': 'skin weight profiles', 'end': 'the mesh does not end where expected',
        'bounds': 'buffer out of bounds', 'tag': 'wrong .uexp signature',
    },
}


def default_language():
    try:
        code = (locale.getlocale()[0] or '').lower()
        if not code:
            import ctypes  # Windows: idioma de la interfaz del sistema
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return 'es' if (lcid & 0x3FF) == 0x0A else 'en'
    except Exception:
        code = ''
    return 'es' if code.startswith(('es', 'spanish')) else 'en'


class LocalizedError(Exception):
    """Error con clave de traducción."""

    def __init__(self, key, **kw):
        super().__init__(key)
        self.key = key
        self.kw = kw

    def text(self, lang):
        return tr(lang, self.key, **self.kw)

    def __str__(self):
        return self.text('es')


def tr(lang, key, **kw):
    table = TEXTS.get(lang, TEXTS['en'])
    if key == 'err_mesh_format' and 'what' in kw:
        kw = dict(kw, what=MESH_WHAT[lang if lang in MESH_WHAT else 'en'].get(kw['what'], kw['what']))
    kw = {k: (err_text(lang, v) if isinstance(v, BaseException) else v) for k, v in kw.items()}
    if isinstance(kw.get('kb'), int):
        kw['kb'] = format(kw['kb'], ',').replace(',', '.' if lang == 'es' else ',')
    return table.get(key, key).format(**kw)


def err_text(lang, ex):
    if isinstance(ex, LocalizedError):
        return ex.text(lang)
    if isinstance(ex, PermissionError):
        return tr(lang, 'in_use', path=getattr(ex, 'filename', '') or '')
    return str(ex) or ex.__class__.__name__
