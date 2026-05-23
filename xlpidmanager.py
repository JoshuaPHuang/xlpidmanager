# Usage:
# from excel_pid_manager import xl_pid_mgr
# xl_pid_mgr.storage_txt_filepath = {.txt PATH STR} to change the storage path; otherwise, it will be stored in a filepath under appdata unique to the running path of the parent script
# Call xl_pid_mgr.get() to get a list of PIDs before initializing a new insatnce of EXCEL.exe
# Call xl_pid_mgr.record() immediately after initializing a new instance to write any new Xl PIDs to the record
# Or call xl_pid_mgr.record(pid = [#####, #####]) or xl_pid_mgr.record(hwnd = [#####, #####]) to manually write; [#####, #####] may be a list of strings, a list of ints, a string, or an int
# Call xl_pid_mgr.clear() to kill old Excel instances which were previously spawned by the current script path



import psutil
import os
from pathlib import Path
import sys
import hashlib
from typing import List, Union



class XlPid():

    def __init__(self, storage_txt_filepath: str):
        import os
        if not storage_txt_filepath.lower().endswith('.txt'):
            raise Exception(f'Xl PID Manager storage_txt_filepath: "{storage_txt_filepath}" must be a .txt file')
        if not os.path.exists(storage_txt_filepath):
            os.makedirs(os.path.dirname(storage_txt_filepath), exist_ok = True)
            with open(storage_txt_filepath, 'w') as f:
                pass
        self.storage_txt_filepath = storage_txt_filepath
        self.all_xl_pid_set = set()
        self.owned_xl_pid_set = set()
        return

    def get(self):
        # Get list of all existing Excel processes' PIDs
        for process in psutil.process_iter(['pid', 'name']):
            if process.info['name'].lower() == 'excel.exe':
                self.all_xl_pid_set.add(process.info['pid'])
        return
    
    def record(self, pid: Union[int, str, List[Union[int, str]]] = [], hwnd: Union[int, str, List[Union[int, str]]] = [], verbose = False):
        input_list = []
        if pid:
            input_list.extend(pid if isinstance(pid, list) else [pid])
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
        # Write all PIDs which were not found by get(self)
        if not input_list:
            for process in psutil.process_iter(['pid', 'name']):
                if (process.info['name'].lower() == 'excel.exe') and (process.info['pid'] not in self.all_xl_pid_set):
                    if verbose:
                        print(f'Recording Xl PID: {str(process.info["pid"])}')
                    self.owned_xl_pid_set.add(str(process.info['pid']))
        if self.owned_xl_pid_set:
            with open(self.storage_txt_filepath, 'a') as f:
                f.writelines(pid + '\n' for pid in self.owned_xl_pid_set)
            if verbose:
                print(f'Xl PIDs {self.owned_xl_pid_set} written to {self.storage_txt_filepath}')
        # Clear PID lists
        self.all_xl_pid_set = set()
        self.owned_xl_pid_set = set()
        return
    
    def clear(self, kill_wait_s: int = 2, verbose: bool = False):
        # Try to get a PID kill list and kill if they are Excel processes
        pid_kill_list = []
        try:
            if verbose:
                print(f'Attempting Xl PID read from {self.storage_txt_filepath}')
            with open(self.storage_txt_filepath, 'r') as f:
                pid_kill_list = f.readlines()
            for pid_str in pid_kill_list:
                try:
                    pid_int = int(pid_str.strip())
                    if 'excel' in psutil.Process(pid_int).name().lower():
                        if verbose:
                            print(f'Trying to kill Xl PID: {pid_str}')
                        psutil.Process(pid_int).terminate()
                        self.rm_pid(pid_str = pid_str)
                except psutil.NoSuchProcess as e:
                    if verbose:
                        print(f'PID {pid_str} does not exist; removing from storage...')
                        self.rm_pid(pid_str = pid_str)
                except:
                    if verbose:
                        print(f'XlPid.clear() excepted: {e}')
        except Exception as e:
            if verbose:
                print(f'XlPid.clear() excepted: {e}')
        # Wait for the kill to complete
        try:
            for pid_str in pid_kill_list:
                try:
                    pid_int = int(pid_str.strip())
                    if 'excel' in psutil.Process(pid_int).name().lower():
                        kill_proc = psutil.Process(pid_int)
                        try:
                            kill_proc.wait(timeout = kill_wait_s)
                        except psutil.TimeoutExpired:
                            if verbose:
                                print(f'Trying again to kill Xl PID: {pid_str}')
                            kill_proc.terminate()
                except psutil.NoSuchProcess as e:
                    pass
                except Exception as e:
                    if verbose:
                        print(f'XlPid.clear() excepted: {e}')
        except Exception as e:
            if verbose:
                print(f'XlPid.clear() excepted: {e}')
        return
    
    def rm_pid(self, pid_str: str):
        with open(self.storage_txt_filepath, 'r') as f:
            current_list = f.readlines()
        current_list = [pid.strip() for pid in current_list]
        new_list = [pid for pid in current_list if pid != pid_str]
        with open(self.storage_txt_filepath, 'w') as f:
            f.writelines(pid + '\n' for pid in new_list)
        print(f'DEBUG: Removed {pid_str}.')
        return



called_path = Path(sys.argv[0]).resolve()
called_path_hash = hashlib.md5(str(called_path).encode()).hexdigest()
uniq_appdata_dir = os.path.join(os.getenv('LOCALAPPDATA'), 'python', 'XlPid', called_path_hash)
os.makedirs(uniq_appdata_dir, exist_ok = True)
storage_txt_filepath = os.path.join(uniq_appdata_dir, 'xl_pids.txt')
xl_pid_mgr = XlPid(storage_txt_filepath = storage_txt_filepath)
