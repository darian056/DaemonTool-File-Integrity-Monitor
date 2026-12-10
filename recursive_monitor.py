import baselineengine
from pathlib import Path
import time
from colorama import Fore, Back, Style, init
from watchdog.events import FileSystemEvent, FileSystemEventHandler, LoggingEventHandler
from watchdog.observers import Observer
from rich.console import Console
import msvcrt
import threading
import json
import os


class MyEventHandler(FileSystemEventHandler):
    def __init__(self, config_path = "config.json"):
        super().__init__()
        pathin = os.environ["MONITOR_PATHIN"]
        p = Path(pathin)
        self.watch_dir = p.resolve()
        self.logs_dir = (p / "fim_Logs").resolve()
        self.data_dir = (p / "fim_data").resolve()
        self.last_events = {} #keeps track of all of the events taking place all while the daemon is running and flushes once exited
        cfg_file = Path(config_path)
        if not cfg_file.is_absolute():
            cfg_file = Path(__file__).resolve().parent / cfg_file
        try:
            with open (cfg_file, "r", encoding="utf-8") as f:
                self.config = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Warning: could not load {cfg_file} ({e}). Using defaults.")
            self.config = {}

        self.extmap = self.config.get("severity_by_extension", {})
        self.delextmap = self.config.get("deleted_severity_by_extension", {})
        self.default_sev = self.config.get("default_severity", "LOW")
        self.Ignored_dir = self.config.get("excluded_dirs", {})
        self.Ignored_files = self.config.get("excluded_filenames", {})

    def should_ignore(self, p):
        resolved_path = Path(os.fsdecode(p)).resolve()
        
        if resolved_path == self.logs_dir or resolved_path == self.data_dir:
            return True
        if self.logs_dir in resolved_path.parents or self.data_dir in resolved_path.parents:
            return True

        if isinstance(self.Ignored_dir, dict):
            excluded_dirs = self.Ignored_dir.get("excluded_dirs", [])
        elif isinstance(self.Ignored_dir, list):
            excluded_dirs = self.Ignored_dir
        else:
            excluded_dirs = []

        if isinstance(self.Ignored_files, dict):
            excluded_files = self.Ignored_files.get("excluded_filenames", [])
        elif isinstance(self.Ignored_files, list):
            excluded_files = self.Ignored_files
        else:
            excluded_files = []

        excluded_setD = {d.lower() for d in excluded_dirs}
        excluded_setF = {f.lower() for f in excluded_files}

        if any(part.lower() in excluded_setD for part in resolved_path.parts):
            return True
        if resolved_path.name.lower() in excluded_setF:
            return True

        return False
# created this because of duplicated alerts in the dev.logs file as well as the terminal alerts
    def is_debounce(self, p):
        current_time = time.time() #showing the current time
        resolved_path = Path(p).resolve() #current path we are in

        if resolved_path in self.last_events: #checks the dictionary if this path already exists
            if current_time - self.last_events[resolved_path] < 1.5: #checks the value of the path which is the current time, if the current time - logged time whenever it happened is less than 1.5 seconds its detecting two changes in the os so it discounts the second one beingmade to remove any duplicate logs and alerts
                return True
        self.last_events[resolved_path] = current_time 
        return False


    def on_modified(self, event):
        src_path = os.fsdecode(event.src_path)
        if event.is_directory or self.should_ignore(src_path) or self.is_debounce(src_path):
            return
        ext = Path(src_path).suffix.lower()
        severity = self.extmap.get(ext, self.default_sev)
        print(Fore.BLUE + f"Severity: {severity} | File modified: {src_path}")
        baselineengine.Logs(src_path, "MODIFIED", severity)


    def on_created(self, event):
        src_path = os.fsdecode(event.src_path)
        if event.is_directory or self.should_ignore(src_path):
            return
        ext = Path(src_path).suffix.lower()
        severity = self.extmap.get(ext, self.default_sev)
        print(Fore.GREEN+f"Severity: {severity} | File created: {src_path}")
        baselineengine.Logs(src_path, "CREATED", severity)

    def on_deleted(self, event):
        if event.is_directory:
            return
        src_path = os.fsdecode(event.src_path)
        if self.should_ignore(src_path):
            return
        
        ext = Path(src_path).suffix.lower()
        severity = self.delextmap.get(ext, self.default_sev)
        print(Fore.RED+f"Severity: {severity} | File deleted: {event.src_path}")
        baselineengine.Logs(event.src_path, "DELETED", severity)


console = Console() #simple CLI loading animation class object


def _watch_terminal_exit(exit_event: threading.Event):
    while not exit_event.is_set():
        if msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch and ch.casefold() == "e":
                exit_event.set()
                break
        time.sleep(0.1)

def start_fim_daemon():
    observer = None
    exit_requested = threading.Event()
    try:
        event_handler = MyEventHandler()
        w_path = event_handler.watch_dir
        b_path = event_handler.data_dir / "baseline.txt"

        observer = Observer()
        observer.schedule(event_handler, path=str(w_path), recursive=True)
        observer.start()

        key_thread = threading.Thread(
            target=_watch_terminal_exit,
            args=(exit_requested,),
            daemon=True,
        )
        key_thread.start()

        with console.status(Fore.CYAN + "FIM Background Daemon running..."):
            while not exit_requested.is_set():
                time.sleep(0.5)
        with console.status(Fore.RED + "Exiting.."):
            time.sleep(1)
        with console.status(Fore.GREEN + "Backing up baseline"):
            time.sleep(1)
        baselineengine.option_a(b_path)

    except KeyboardInterrupt:
        print(Fore.RED + "Error occurred: KeyboardInterrupt")
        with console.status(Fore.RED + "Stopping Daemon.."):
            time.sleep(1)
    finally:
        exit_requested.set()
        if observer is not None:
            observer.stop()
            observer.join()