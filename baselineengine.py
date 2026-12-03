import recursive_monitor
import hashlib
from pathlib import Path
from colorama import Fore, Back, Style, init
import logging
from rich.console import Console
import time
import json







def Calculate_File_hash(path):
    with open(path, "rb") as f:
        digest = hashlib.file_digest(f, "sha256")

    file_hash = digest.hexdigest()
    f_path_hash = str(Path(path).resolve()) + " | " + file_hash + "\n"

    return f_path_hash


def Logs(path, event=None, severity=None):
    log_dir = Path("fim_Logs")
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
    filename=log_dir / 'dev.log',
    filemode='a',
    level=logging.INFO,
    format='%(asctime)s %(process)d %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S')

    resolved_path = Path(path).resolve()

    if event == "DELETED":
        message = f"{event} | {resolved_path} | {severity}"
    else:
        message = f"{event} | {resolved_path} | {severity}" 

    logging.info(message)

def option_a(b_path):
    size_dict = {}
    config_path = Path(__file__).resolve().parent / "config.json"
    try:
            with open(config_path, "r", encoding="utf-8") as cfg_file:
                data = json.load(cfg_file)
    except (FileNotFoundError, json.JSONDecodeError):
            data = {}
    Ignored_dir = data.get("excluded_dirs", []) #assigning the key to ignored dir
    Ignored_files = data.get("excluded_filenames", [])

    b_path.parent.mkdir(exist_ok=True)#checking if the files already exist

    if b_path.exists():
        b_path.unlink()
    p = Path.cwd()
    data_dir = p / "fim_data"
    log_dir = p / "fim_Logs" 


    

    with open(b_path, "a") as basefile:
        for f in p.rglob("*"):

            if f.is_relative_to(data_dir):
                continue
            elif f.is_relative_to(log_dir):
                continue
            elif any(part in Ignored_dir for part in f.relative_to(p).parts):
                    continue #checking dir name against the json file
            elif any(part in Ignored_files for part in f.relative_to(p).parts):
                continue
            else:
                if f.is_file():
                    basefile.write(Calculate_File_hash(f))
                    file_size = f.stat().st_size
                    key = str(Path(f).resolve())
                    size_dict[key] = file_size

    return size_dict
                        

def get_size_dict(b_path=None):
    if b_path is None:
        b_path = Path.cwd().resolve() / "fim_data" / "baseline.txt"
    return option_a(Path(b_path))


def option_b(b_path):
    fileHashDict = {}
    p = Path.cwd()
    logs_dir = p / "fim_Logs"   
    data_dir = p / "fim_data"

    
    with open(b_path, "r") as file:
        for f in p.rglob("*"):
            if f.is_relative_to(data_dir):
                continue
            elif f.is_relative_to(logs_dir):
                continue
        for line in file:
            parts = line.strip().split(" | ")
            if len(parts) == 2:
                fileHashDict[str(Path(parts[0]).resolve())] = parts[1]

    recursive_monitor.start_fim_daemon()


if __name__ == "__main__":
    init(autoreset=True)

    print(
        Fore.YELLOW
        + r"""  / __\  __  / __  ___
 / _\   / / / /  \/   \
/ /    / / / /  / /\/\ \
\/    /_/ /_/  /\/    \/"""
    )

    print(Fore.LIGHTMAGENTA_EX + "\nFile Monitoring Daemon\nBuilt by Darian Dsouza\n")
    print(Fore.CYAN + "-" * 42)
    print(
        Fore.WHITE
        + "[A] Collect new Baseline\n"
        + "[B] Begin monitoring files with saved Baseline\n"
        + Fore.LIGHTBLACK_EX
        + "Press 'e' to exit when running\n"
    )

    userin = input(Fore.YELLOW + ">> " + Style.RESET_ALL).strip().lower()

    path = Path.cwd()
    b_path = path / "fim_data" / "baseline.txt"
    dict = {}
    if userin == "a":
        option_a(b_path)
        console = Console()
        with console.status("[bold cyan]Sorting through files & creating baseline...[/bold cyan]"):
            time.sleep(2)
        dict = option_a(b_path)
        option_b(b_path)
    elif userin == "b":
        option_b(b_path)
    else:
        print(Fore.RED+"Error: Invalid input " +userin+" Expected a or b.")