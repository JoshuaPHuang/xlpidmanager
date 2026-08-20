# Usage (update local package if site-packages is present, then import local package):
#
# try:
#     from xlpidmanager import xl_pid_mgr_pkg_updater
#     xl_pid_mgr_pkg_updater()
# except Exception:
#     pass
# from xl_pid_manager import xl_pid_mgr
#
# Usage (optional storage path):
#
# xl_pid_mgr.storage_txt_filepath = r'.txt PATH STR'
# storage_txt_filepath defaults to an appdata filepath unique to the parent script path
#
# Usage (snapshot, record, clear):
#
# xl_pid_mgr.get()
# xl_pid_mgr.record()
# xl_pid_mgr.clear()
# xl_pid_mgr.clear(verbose = True)
#
# Usage (manual pid / hwnd):
#
# xl_pid_mgr.record(pid = [#####, #####])
# xl_pid_mgr.record(hwnd = [#####, #####])
# record(pid = ...) / record(hwnd = ...) may be a list of strings, a list of ints, a string, or an int



import psutil
import os
from pathlib import Path
import sys
import hashlib
from typing import List, Union



class XlPid():

    def __init__(self, storage_txt_filepath: str):
        import os
        # Storage must be a .txt so the PID list stays a simple one-pid-per-line file
        if not storage_txt_filepath.lower().endswith('.txt'):
            raise Exception(f'Xl PID Manager storage_txt_filepath: "{storage_txt_filepath}" must be a .txt file')
        # Create the file (and parent dirs) if this script path has never recorded PIDs
        if not os.path.exists(storage_txt_filepath):
            os.makedirs(os.path.dirname(storage_txt_filepath), exist_ok = True)
            with open(storage_txt_filepath, 'w') as f:
                pass
        self.storage_txt_filepath = storage_txt_filepath
        # all_xl_pid_set = snapshot from get(); owned_xl_pid_set = PIDs this script spawned
        self.all_xl_pid_set = set()
        self.owned_xl_pid_set = set()
        return

    def get(self):
        # Snapshot every Excel PID that already exists so record() can tell which ones are new
        for process in psutil.process_iter(['pid', 'name']):
            # Name can be None if psutil cannot read the process; treat that as not Excel
            if (process.info.get('name') or '').lower() == 'excel.exe':
                self.all_xl_pid_set.add(process.info['pid'])
        return
    
    def record(self, pid: Union[int, str, List[Union[int, str]]] = [], hwnd: Union[int, str, List[Union[int, str]]] = [], verbose = False):
        input_list = []
        # Manual PID list (int, str, or list of either); skip auto-detect later if anything was passed
        if pid:
            input_list.extend(pid if isinstance(pid, list) else [pid])
        # Manual hwnd list: resolve each window handle to a PID via win32
        if hwnd:
            import win32process
            if isinstance(hwnd, list):
                for tmp_hwnd in hwnd:
                    thread_id, tmp_pid = win32process.GetWindowThreadProcessId(int(str(tmp_hwnd).strip()))
                    input_list.append(tmp_pid)
            else:
                thread_id, tmp_pid = win32process.GetWindowThreadProcessId(int(str(hwnd).strip()))
                input_list.append(tmp_pid)
        for tmp_pid in input_list:
            if verbose:
                print(f'Recording Xl PID: {tmp_pid}')
            self.owned_xl_pid_set.add(str(tmp_pid).strip())
        # If the caller did not pass pid/hwnd, treat any Excel PID not in the get() snapshot as owned
        if not input_list:
            for process in psutil.process_iter(['pid', 'name']):
                if ((process.info.get('name') or '').lower() == 'excel.exe') and (process.info['pid'] not in self.all_xl_pid_set):
                    if verbose:
                        print(f'Recording Xl PID: {str(process.info["pid"])}')
                    self.owned_xl_pid_set.add(str(process.info['pid']))
        # Append only PIDs that are not already in the storage file (avoid duplicate lines)
        if self.owned_xl_pid_set:
            existing_set = set()
            try:
                with open(self.storage_txt_filepath, 'r') as f:
                    existing_set = set(line.strip() for line in f if line.strip())
            except Exception as e:
                if verbose:
                    print(f'XlPid.record() excepted: {e}')
            new_pid_set = self.owned_xl_pid_set - existing_set
            if new_pid_set:
                with open(self.storage_txt_filepath, 'a') as f:
                    f.writelines(pid + '\n' for pid in new_pid_set)
                if verbose:
                    print(f'Xl PIDs {new_pid_set} written to {self.storage_txt_filepath}')
        # Reset snapshots so the next get()/record() pair starts clean
        self.all_xl_pid_set = set()
        self.owned_xl_pid_set = set()
        return
    
    def clear(self, kill_wait_s: int = 2, verbose: bool = False):
        # Loop 1: courtesy terminate every stored PID that is still an Excel process
        pid_kill_list = []
        try:
            if verbose:
                print(f'Attempting Xl PID read from {self.storage_txt_filepath}')
            with open(self.storage_txt_filepath, 'r') as f:
                pid_kill_list = f.readlines()
            for pid_str in pid_kill_list:
                try:
                    pid_str = pid_str.strip()
                    # Blank lines in the storage file are leftover junk; skip them
                    if not pid_str:
                        continue
                    pid_int = int(pid_str)
                    if 'excel' in psutil.Process(pid_int).name().lower():
                        if verbose:
                            print(f'Trying to kill Xl PID: {pid_str}')
                        # Soft signal first so a healthy Excel can shut down cleanly
                        psutil.Process(pid_int).terminate()
                    else:
                        # PID was reused by a non-Excel process; drop it so we never kill the wrong thing later
                        self.rm_pid(pid_str = pid_str)
                except psutil.NoSuchProcess as e:
                    # Process already gone; just drop it from storage
                    if verbose:
                        print(f'PID {pid_str} does not exist; removing from storage...')
                    self.rm_pid(pid_str = pid_str)
                except Exception as e:
                    if verbose:
                        print(f'XlPid.clear() excepted: {e}')
        except Exception as e:
            if verbose:
                print(f'XlPid.clear() excepted: {e}')
        # Loop 2: if Excel is still alive after terminate, force kill immediately
        try:
            for pid_str in pid_kill_list:
                try:
                    pid_str = pid_str.strip()
                    if not pid_str:
                        continue
                    pid_int = int(pid_str)
                    if 'excel' in psutil.Process(pid_int).name().lower():
                        kill_proc = psutil.Process(pid_int)
                        if verbose:
                            print(f'Trying again to kill Xl PID: {pid_str}')
                        # Hard kill; do not wait for terminate() to finish first
                        kill_proc.kill()
                        try:
                            # Wait only to confirm death, then remove from storage
                            kill_proc.wait(timeout = kill_wait_s)
                            self.rm_pid(pid_str = pid_str)
                        except psutil.TimeoutExpired:
                            # Still alive after kill(); leave in storage so a later clear() can retry
                            pass
                        except psutil.NoSuchProcess:
                            self.rm_pid(pid_str = pid_str)
                    else:
                        # Died or was replaced by a non-Excel process between the two loops
                        self.rm_pid(pid_str = pid_str)
                except psutil.NoSuchProcess as e:
                    if verbose:
                        print(f'PID {pid_str} does not exist; removing from storage...')
                    self.rm_pid(pid_str = pid_str)
                except Exception as e:
                    if verbose:
                        print(f'XlPid.clear() excepted: {e}')
        except Exception as e:
            if verbose:
                print(f'XlPid.clear() excepted: {e}')
        return
    
    def rm_pid(self, pid_str: str):
        # Strip both sides so "1234\n" from readlines() still matches the stored line
        pid_str = str(pid_str).strip()
        if not pid_str:
            return
        with open(self.storage_txt_filepath, 'r') as f:
            current_list = f.readlines()
        current_list = [pid.strip() for pid in current_list]
        new_list = [pid for pid in current_list if pid != pid_str]
        with open(self.storage_txt_filepath, 'w') as f:
            f.writelines(pid + '\n' for pid in new_list)
        return



# Hash the parent script path so each caller gets its own AppData PID file
called_path = Path(sys.argv[0]).resolve()
called_path_hash = hashlib.md5(str(called_path).encode()).hexdigest()
uniq_appdata_dir = os.path.join(os.getenv('LOCALAPPDATA'), 'python', 'XlPid', called_path_hash)
os.makedirs(uniq_appdata_dir, exist_ok = True)
storage_txt_filepath = os.path.join(uniq_appdata_dir, 'xl_pids.txt')
xl_pid_mgr = XlPid(storage_txt_filepath = storage_txt_filepath)
