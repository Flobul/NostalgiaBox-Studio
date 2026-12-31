"""Isolated system entry point; no site packages, editable checkout or cwd."""
import sys

if __name__ == '__main__':
    if not (sys.flags.isolated and sys.flags.no_site):
        raise SystemExit('Utiliser le service nbx-maint.service (Python -I -S).')
    sys.path.insert(0, '/usr/local/lib/nbx-maint')
    from maintenance.server import main

    main()
