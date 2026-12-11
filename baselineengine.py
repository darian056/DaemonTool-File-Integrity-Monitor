import recursive_monitor
import hashlib
from pathlib import Path
from colorama import Fore, Back, Style, init
import logging
from rich.console import Console
import time
import json
import os
import stat


def Calculate_File_hash(path):

    try:
        with open(path, "rb") as f:
            digest = hashlib.file_digest(f, "sha256")

        file_hash = digest.hexdigest()
        f_path_hash = str(Path(path).resolve()) + " | " + file_hash + "\n"

        return f_path_hash
    except (OSError, TypeError) as e:
        print(f"Error hashing file {path}: {e}")


def _get_watch_root(b_path: Path) -> Path:
    try:
        env_path = os.environ.get("MONITOR_PATHIN")
        if env_path:
            return Path(env_path).resolve()
        return Path(b_path).resolve().parent.parent
    except (OSError, TypeError, AttributeError) as e:
        print(f"Incorrect path type: {e}")
        return Path(b_path).resolve().parent.parent if b_path else Path.cwd()


def Logs(path, event=None, severity=None):
    try:
        watch_dir = _get_watch_root(Path(path))
        log_dir = watch_dir / "fim_Logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            filename=log_dir / "dev.log",
            filemode="a",
            level=logging.INFO,
            format="%(asctime)s %(process)d %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        logs = log_dir / "dev.log"
        if logs.exists():
            os.chmod(logs, stat.S_IWRITE | stat.S_IREAD)

        resolved_path = Path(path).resolve()
        message = f"{event} | {resolved_path} | {severity}"
        logging.info(message)
    except OSError as e:
        print(f"Failed to write log for {path}: {e}")


def option_a(b_path):
    size_dict = {}
    config_path = Path(__file__).resolve().parent / "config.json"
    try:
        with open(config_path, "r", encoding="utf-8") as cfg_file:
            data = json.load(cfg_file)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        data = {}

    ignored_dirs = data.get("excluded_dirs", [])
    ignored_files = data.get("excluded_filenames", [])

    try:
        b_path = Path(b_path).resolve()
        b_path.parent.mkdir(parents=True, exist_ok=True)

        if b_path.exists():
            b_path.unlink()
    except OSError as e:
        print(f"Failed to prepare baseline path {b_path}: {e}")
        return size_dict

    watch_dir = _get_watch_root(b_path)
    data_dir = (watch_dir / "fim_data").resolve()
    log_dir = (watch_dir / "fim_Logs").resolve()

    try:
        with open(b_path, "a", encoding="utf-8") as basefile:
            for f in watch_dir.rglob("*"):
                try:
                    resolved_f = f.resolve()
                    if (
                        resolved_f == b_path
                        or resolved_f.is_relative_to(data_dir)
                        or resolved_f.is_relative_to(log_dir)
                    ):
                        continue
                    rel_parts = resolved_f.relative_to(watch_dir).parts
                    if any(part in ignored_dirs for part in rel_parts):
                        continue
                    if any(part in ignored_files for part in rel_parts):
                        continue
                    if f.is_file():
                        hashed = Calculate_File_hash(f)
                        if hashed:
                            basefile.write(hashed)
                        size_dict[str(resolved_f)] = f.stat().st_size
                except OSError as e:
                    print(f"Skipping {f}: {e}")
    except OSError as e:
        print(f"Failed to write baseline file {b_path}: {e}")

    return size_dict


def get_path(pathin):
    return pathin


def option_b(b_path):
    fileHashDict = {}
    try:
        b_path = Path(b_path).resolve()
        watch_dir = _get_watch_root(b_path)
        logs_dir = (watch_dir / "fim_Logs").resolve()
        data_dir = (watch_dir / "fim_data").resolve()

        if b_path.exists():
            with open(b_path, "r", encoding="utf-8") as file:
                for line in file:
                    parts = line.strip().split(" | ")
                    if len(parts) == 2:
                        fileHashDict[str(Path(parts[0]).resolve())] = parts[1]
    except OSError as e:
        print(f"Error loading baseline {b_path}: {e}")

    try:
        recursive_monitor.start_fim_daemon()
    except Exception as e:
        print(f"Monitor daemon stopped with error: {e}")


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

    try:
        userin = input(Fore.YELLOW + ">> " + Style.RESET_ALL).strip().lower()
        pathin = input(Fore.YELLOW + ">> Enter monitoring PATH: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        raise SystemExit(0)

    os.environ["MONITOR_PATHIN"] = pathin

    path = Path(pathin)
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
        print(Fore.RED + "Error: Invalid input " + userin + " Expected a or b.")