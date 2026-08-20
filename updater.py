# Usage (local package into cwd):
#
# try:
#     from xlpidmanager import xl_pid_mgr_pkg_updater
#     xl_pid_mgr_pkg_updater()
# except Exception:
#     pass
# from xl_pid_manager import xl_pid_mgr
#
# Usage (local package into dst_dirpath):
#
# try:
#     from xlpidmanager.updater import xl_pid_mgr_pkg_updater
#     xl_pid_mgr_pkg_updater(dst_dirpath = r'D:\\scripts', dst_subfolder = 'xl_pid_manager')
# except Exception:
#     pass
# from xl_pid_manager import xl_pid_mgr
#
# Usage (local file into cwd):
#
# try:
#     from xlpidmanager import xl_pid_mgr_updater
#     xl_pid_mgr_updater()
# except Exception:
#     pass
# from xl_pid_manager import xl_pid_mgr
#
# Usage (local file into dst_dirpath):
#
# try:
#     from xlpidmanager.updater import xl_pid_mgr_updater
#     xl_pid_mgr_updater(dst_dirpath = r'D:\\scripts')
# except Exception:
#     pass
# from xl_pid_manager import xl_pid_mgr


import os
import hashlib
from shutil import copy2

# First-line stamp written into copied dest files; compared to a live md5 of the site-packages source
_SRC_MD5_PREFIX = '# xlpidmanager_src_md5 = '

# Function to return the md5 hex digest of a file's current bytes
def _file_md5(path):
    with open(path, 'rb') as in_file:
        return hashlib.md5(in_file.read(), usedforsecurity = False).hexdigest()

# Function to read the xlpidmanager_src_md5 stamp from the first line of dst_path; returns '' if missing
def _read_src_md5_stamp(dst_path):
    if not os.path.exists(dst_path):
        return ''
    with open(dst_path, 'r', encoding = 'utf-8') as in_file:
        first = in_file.readline().strip()
    if first.startswith(_SRC_MD5_PREFIX):
        return first[len(_SRC_MD5_PREFIX):].strip()
    return ''

# Function to write or replace the first-line xlpidmanager_src_md5 stamp on dst_path
def _write_src_md5_stamp(dst_path, src_md5):
    stamp_line = f'{_SRC_MD5_PREFIX}{src_md5}\n'
    with open(dst_path, 'r', encoding = 'utf-8') as in_file:
        first = in_file.readline()
        rest = in_file.read()
    if first.startswith(_SRC_MD5_PREFIX):
        out_txt = stamp_line + rest
    else:
        out_txt = stamp_line + first + rest
    with open(dst_path, 'w', encoding = 'utf-8') as out_file:
        out_file.write(out_txt)
    return

# Function to copy2 src to dst only when dest is missing or its stamp does not match the live source md5
def _copy_if_src_changed(src_path, dst_path):
    try:
        src_md5 = _file_md5(src_path)
        if os.path.exists(dst_path) and (_read_src_md5_stamp(dst_path) == src_md5):
            return False
        copy2(src_path, dst_path)
        _write_src_md5_stamp(dst_path, src_md5)
        return True
    except Exception as e:
        print(f'Excepted when trying to copy_if_src_changed {dst_path}: {str(e)}')
        return False



def xl_pid_mgr_updater(dst_dirpath = None, dst_filename = 'xl_pid_manager.py'):
    """
    Copies xlpidmanager.py into dst_dirpath as a local fallback module.
    Skips copy2 when the dest first-line md5 stamp still matches the live site-packages source.
    dst_dirpath defaults to CWD.
    dst_filename defaults to xl_pid_manager.py.
    Usage (local file into cwd):
        try:
            from xlpidmanager import xl_pid_mgr_updater
            xl_pid_mgr_updater()
        except Exception:
            pass
        from xl_pid_manager import xl_pid_mgr
    Usage (local file into dst_dirpath):
        try:
            from xlpidmanager.updater import xl_pid_mgr_updater
            xl_pid_mgr_updater(dst_dirpath = r'D:\\scripts')
        except Exception:
            pass
        from xl_pid_manager import xl_pid_mgr
    """
    try:
        # Resolve cwd at call time; a default os.getcwd() would freeze the import-time directory
        if dst_dirpath is None:
            dst_dirpath = os.getcwd()
        src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xlpidmanager.py')
        dst_path = os.path.join(dst_dirpath, dst_filename)
        _copy_if_src_changed(src_path, dst_path)
    except Exception as e:
        print(f'Excepted when trying to copy2 xlpidmanager.py: {str(e)}')
    return



def xl_pid_mgr_pkg_updater(dst_dirpath = None, dst_subfolder = 'xl_pid_manager', dst_filename = 'xl_pid_manager.py'):
    """
    Copies xlpidmanager.py into dst_dirpath/dst_subfolder as a local package.
    Skips copy2 when the dest first-line md5 stamp still matches the live site-packages source.
    Writes an explicit __init__.py only if it is missing.
    dst_dirpath defaults to CWD.
    dst_subfolder defaults to xl_pid_manager.
    dst_filename defaults to xl_pid_manager.py.
    Usage (local package into cwd):
        try:
            from xlpidmanager import xl_pid_mgr_pkg_updater
            xl_pid_mgr_pkg_updater()
        except Exception:
            pass
        from xl_pid_manager import xl_pid_mgr
    Usage (local package into dst_dirpath):
        try:
            from xlpidmanager.updater import xl_pid_mgr_pkg_updater
            xl_pid_mgr_pkg_updater(dst_dirpath = r'D:\\scripts', dst_subfolder = 'xl_pid_manager')
        except Exception:
            pass
        from xl_pid_manager import xl_pid_mgr
    """
    src_dirpath = os.path.dirname(os.path.abspath(__file__))
    # Resolve cwd at call time; a default os.getcwd() would freeze the import-time directory
    if dst_dirpath is None:
        dst_dirpath = os.getcwd()
    pkg_dirpath = os.path.join(dst_dirpath, dst_subfolder)
    xl_mod_name = os.path.splitext(os.path.basename(dst_filename))[0]
    try:
        os.makedirs(pkg_dirpath, exist_ok = True)
        print(f'Package dir set to {pkg_dirpath}')
    except Exception as e:
        print(f'Excepted when trying to makedirs package dir: {str(e)}')
    # copy xlpidmanager.py as the local package module
    dst_xl_path = os.path.join(pkg_dirpath, dst_filename)
    _copy_if_src_changed(os.path.join(src_dirpath, 'xlpidmanager.py'), dst_xl_path)
    # write __init__.py if missing
    try:
        init_path = os.path.join(pkg_dirpath, '__init__.py')
        if not os.path.exists(init_path):
            init_txt = (
                f'from .{xl_mod_name} import xl_pid_mgr\n'
                '\n'
                "__all__ = ['xl_pid_mgr']\n"
            )
            with open(init_path, 'w', encoding = 'utf-8') as out_file:
                out_file.write(init_txt)
            print(f'Wrote {init_path}')
    except Exception as e:
        print(f'Excepted when trying to write __init__.py: {str(e)}')
    return
