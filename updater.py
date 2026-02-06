import os
from shutil import copy2

def xl_pid_mgr_updater(dst_dirpath = os.getcwd(), dst_filename = 'xl_pid_manager.py'):
    try:
        src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xlpidmanager.py')
        dst_path = os.path.join(dst_dirpath, dst_filename)
        copy2(src_path, dst_path)
    except Exception as e:
        print(f'Excepted when trying to copy2 xlpidmanager.py: {str(e)}')
    return