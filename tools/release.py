"""Pack the built files in dist/ into the zip that players download."""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILT = ('Gravida.ts4script', 'Gravida_Tuning.package', 'Gravida_Body.package',
         'Gravida_Motion.package')
OPTIONAL = ('Gravida_WolfMesh.package',)
DOCUMENTS = ('README.md', 'README.zh-TW.md', 'CHANGELOG.md', 'LICENSE')


def version():
    with open(os.path.join(ROOT, 'src', 'gravida', '__init__.py'), encoding='utf-8') as handle:
        return re.search(r"__version__ = '([^']+)'", handle.read()).group(1)


def main():
    files = [(os.path.join(ROOT, 'dist', name), 'Gravida/' + name) for name in BUILT]
    files += [(os.path.join(ROOT, 'dist', name), 'Optional/' + name) for name in OPTIONAL]
    files += [(os.path.join(ROOT, name), name) for name in DOCUMENTS]
    missing = [path for path, _ in files if not os.path.exists(path)]
    if missing:
        sys.exit('build these first: ' + ', '.join(missing))
    output = os.path.join(ROOT, 'dist', 'Gravida_{}.zip'.format(version()))
    with zipfile.ZipFile(output, 'w') as archive:
        for path, name in files:
            # A fixed timestamp keeps releases reproducible.
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(path, 'rb') as handle:
                archive.writestr(info, handle.read())
    print('built', output)


if __name__ == '__main__':
    main()
