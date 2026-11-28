"""Uso por línea de comandos."""
import argparse
import glob
import os
import sys

from . import APP_NAME, __version__
from .converter import GameIndex, convert_pak, find_conflicts, find_paks_dir
from .i18n import default_language, err_text, tr


def expand(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += sorted(glob.glob(os.path.join(p, '*.pak')))
        else:
            out += sorted(glob.glob(p)) or [p]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog='sade-pak-updater',
        description='%s %s - convert pre-1.112 .pak mods for GTA San Andreas - The Definitive '
                    'Edition / convierte mods .pak anteriores a la 1.112.' % (APP_NAME, __version__))
    ap.add_argument('paks', nargs='+', help='.pak files or folders / archivos .pak o carpetas')
    ap.add_argument('-o', '--output',
                    help='output folder, e.g. the game\'s ~mods (default: "converted" next to each pak) / '
                         'carpeta de salida, p. ej. ~mods del juego')
    ap.add_argument('-n', '--dry-run', action='store_true', help='analyze only / solo analizar')
    ap.add_argument('--lang', choices=('es', 'en'), default=default_language())
    args = ap.parse_args(argv)
    lang = args.lang

    def say(key, **kw):
        print(tr(lang, key, **kw))

    paks = expand(args.paks)
    if not paks:
        ap.error('no .pak files found')
    outs = [args.output or os.path.join(os.path.dirname(os.path.abspath(p)),
                                        'convertidos' if lang == 'es' else 'converted') for p in paks]
    paks_dir = find_paks_dir(args.output) if args.output else None
    game = None
    if paks_dir:
        dsts = [os.path.join(o, os.path.basename(p)) for p, o in zip(paks, outs)]
        game = GameIndex(paks_dir, exclude=paks + dsts, log=say)
    else:
        say('no_game')

    counts = dict(c=0, k=0, u=0, e=0)
    results = []
    for p, out in zip(paks, outs):
        print('\n== %s' % os.path.basename(p))
        try:
            res = convert_pak(p, out, game, dry_run=args.dry_run)
        except Exception as ex:  # un pak problemático no debe detener el resto
            say('error', err=err_text(lang, ex))
            counts['e'] += 1
            continue
        results.append(res)
        for key, kw in res.messages:
            print('  ' + tr(lang, key, **kw))
        counts[{'converted': 'c', 'copied': 'k', 'unchanged': 'u', 'error': 'e'}[res.status]] += 1
    print()
    for a, b, mesh in find_conflicts(results, game):
        say('conflict', a=a, b=b, mesh=mesh)
    say('done', **counts)
    return 1 if counts['e'] else 0


if __name__ == '__main__':
    sys.exit(main())
