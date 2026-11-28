import os
import sys


def run():
    args = sys.argv[1:]
    # Archivos soltados sobre el .exe (o pasados sin opciones): abrir la ventana y convertirlos.
    if args and not any(a.startswith('-') for a in args) and \
            all(a.lower().endswith('.pak') or os.path.isdir(a) for a in args):
        from .gui import main
        main(initial_files=args)
        return
    if args:
        from .cli import main
        sys.exit(main())
    from .gui import main
    main()


if __name__ == '__main__':
    run()
