"""Compile a package folder into a .ts4script. Must run on Python 3.7."""
import argparse
import importlib.util
import marshal
import os
import sys
import zipfile

if sys.version_info[:2] != (3, 7):
    sys.exit('The Sims 4 needs Python 3.7 bytecode; this is ' + sys.version.split()[0])


def compile_file(path, archive_name):
    with open(path, 'rb') as handle:
        source = handle.read()
    # Use the archive name so no local path ends up in the released file.
    code = compile(source, archive_name, 'exec', dont_inherit=True, optimize=0)
    header = importlib.util.MAGIC_NUMBER + bytes(12)
    return header + marshal.dumps(code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', help='folder of the Python package')
    parser.add_argument('output', help='path of the .ts4script to write')
    options = parser.parse_args()
    package = os.path.abspath(options.package)
    root = os.path.dirname(package)
    os.makedirs(os.path.dirname(os.path.abspath(options.output)), exist_ok=True)
    with zipfile.ZipFile(options.output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for folder, folders, files in os.walk(package):
            folders[:] = sorted(f for f in folders if f != '__pycache__')
            for name in sorted(files):
                if not name.endswith('.py'):
                    continue
                path = os.path.join(folder, name)
                archive_name = os.path.relpath(path, root).replace(os.sep, '/')
                # A fixed timestamp keeps builds reproducible.
                info = zipfile.ZipInfo(archive_name + 'c', (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, compile_file(path, archive_name))
    print('built', options.output)


if __name__ == '__main__':
    main()
