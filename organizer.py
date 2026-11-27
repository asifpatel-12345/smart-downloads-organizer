import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
HISTORY_PATH = BASE_DIR / "organizer_history.json"


def load_config() -> dict:
    default_config = {
        "categories": {
            "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"],
            "Documents": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv"],
            "Videos": [".mp4", ".mkv", ".avi", ".mov", ".webm"],
            "Audio": [".mp3", ".wav", ".aac", ".flac", ".m4a"],
            "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
            "Code_and_Dev": [".py", ".js", ".html", ".css", ".json", ".c", ".cpp", ".java", ".sql"],
            "Executables_and_Installers": [".exe", ".msi", ".apk", ".iso"],
        },
        "ignore_extensions": [".tmp", ".crdownload", ".part"],
        "other_folder": "Others",
        "duplicates_folder": "Duplicates",
    }

    if not CONFIG_PATH.exists():
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(default_config, f, indent=2)
        return default_config

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "categories" not in data:
            return default_config
        return data
    except (json.JSONDecodeError, OSError):
        return default_config


def calculate_sha256(file_path: Path) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def get_unique_destination(dest_path: Path) -> Path:
    if not dest_path.exists():
        return dest_path
    stem = dest_path.stem
    suffix = dest_path.suffix
    parent = dest_path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def detect_category(ext: str, categories: dict, other_folder: str) -> str:
    ext_lower = ext.lower()
    for category, extensions in categories.items():
        if isinstance(extensions, list) and ext_lower in [e.lower() for e in extensions]:
            return category
    return other_folder


def save_run_history(moves: list[dict], target_dir: Path) -> None:
    if not moves:
        return
    history = []
    if HISTORY_PATH.exists():
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    history = loaded
        except (json.JSONDecodeError, OSError):
            history = []

    history.append(
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "target_dir": str(target_dir),
            "moves": moves,
        }
    )
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def organize_folder(target_dir: Path, config: dict, dry_run: bool = False) -> dict:
    summary = {
        "scanned": 0,
        "moved": 0,
        "duplicates": 0,
        "ignored": 0,
        "errors": 0,
        "by_category": {},
    }

    if not target_dir.exists() or not target_dir.is_dir():
        print(f"[ERROR] Invalid folder path: {target_dir}")
        return summary

    categories = config.get("categories", {})
    ignore_exts = {e.lower() for e in config.get("ignore_extensions", [])}
    other_folder = config.get("other_folder", "Others")
    dup_folder = config.get("duplicates_folder", "Duplicates")

    seen_hashes: dict[str, Path] = {}
    # Pre-populate hashes of already organized files in category/duplicate folders
    managed_dirs = set(categories.keys()) | {other_folder, dup_folder}
    for root, _, files in os.walk(target_dir):
        root_path = Path(root)
        # Skip scanning inside managed folders for initial hash index unless needed
        for fname in files:
            fpath = root_path / fname
            try:
                if fpath.is_file():
                    file_hash = calculate_sha256(fpath)
                    if file_hash not in seen_hashes:
                        seen_hashes[file_hash] = fpath
            except OSError:
                continue

    moves_record: list[dict] = []

    for entry in sorted(target_dir.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_dir():
            continue

        # Skip script's own history file if run inside project dir
        if entry.resolve() == HISTORY_PATH.resolve():
            continue

        summary["scanned"] += 1
        ext = entry.suffix.lower()

        if ext in ignore_exts:
            summary["ignored"] += 1
            print(f"[IGNORED - In-progress/temp] {entry.name}")
            continue

        try:
            file_hash = calculate_sha256(entry)
        except OSError as exc:
            summary["errors"] += 1
            print(f"[ERROR - Read failed] {entry.name}: {exc}")
            continue

        is_duplicate = False
        if file_hash in seen_hashes and seen_hashes[file_hash].resolve() != entry.resolve():
            is_duplicate = True
            dest_dir = target_dir / dup_folder
            cat_label = dup_folder
        else:
            seen_hashes[file_hash] = entry
            cat_label = detect_category(ext, categories, other_folder)
            dest_dir = target_dir / cat_label

        dest_path = get_unique_destination(dest_dir / entry.name)

        if dry_run:
            tag = "DUPLICATE" if is_duplicate else cat_label
            print(f"[DRY-RUN -> {tag}] {entry.name}  ==>  {dest_path.relative_to(target_dir)}")
            summary["moved"] += 1
            if is_duplicate:
                summary["duplicates"] += 1
            summary["by_category"][cat_label] = summary["by_category"].get(cat_label, 0) + 1
            continue

        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(entry), str(dest_path))
            # Update seen_hashes to new path
            seen_hashes[file_hash] = dest_path
            moves_record.append({"from": str(dest_path), "to": str(entry)})
            summary["moved"] += 1
            if is_duplicate:
                summary["duplicates"] += 1
            summary["by_category"][cat_label] = summary["by_category"].get(cat_label, 0) + 1
            print(f"[MOVED -> {cat_label}] {entry.name}  ==>  {dest_path.name}")
        except OSError as exc:
            summary["errors"] += 1
            print(f"[ERROR - Move failed] {entry.name}: {exc}")

    if not dry_run and moves_record:
        save_run_history(moves_record, target_dir)

    return summary


def undo_last_run() -> None:
    if not HISTORY_PATH.exists():
        print("[INFO] No history found to undo.")
        return

    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            history = json.load(f)
    except (json.JSONDecodeError, OSError):
        print("[ERROR] Could not read history file.")
        return

    if not isinstance(history, list) or not history:
        print("[INFO] History is empty.")
        return

    last_batch = history.pop()
    moves = last_batch.get("moves", [])
    restored = 0
    failed = 0

    for item in reversed(moves):
        src = Path(item.get("from", ""))
        dst = Path(item.get("to", ""))
        if src.exists():
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                final_dst = get_unique_destination(dst)
                shutil.move(str(src), str(final_dst))
                restored += 1
            except OSError as exc:
                failed += 1
                print(f"[ERROR] Failed restoring {src.name}: {exc}")

    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    print(f"[UNDO COMPLETE] Restored {restored} file(s), Failed: {failed}")


def watch_folder(target_dir: Path, config: dict, interval: int = 3) -> None:
    print(f"\n[WATCH MODE] Monitoring '{target_dir}' every {interval}s. Press Ctrl+C to stop.\n")
    try:
        while True:
            res = organize_folder(target_dir, config, dry_run=False)
            if res["moved"] > 0:
                print(f"--- Batch organized: {res['moved']} file(s) ---\n")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[WATCH MODE STOPPED] Back to menu.")


def print_summary(summary: dict, dry_run: bool) -> None:
    mode = "DRY-RUN SUMMARY" if dry_run else "EXECUTION SUMMARY"
    print("\n" + "=" * 44)
    print(f" {mode}")
    print("=" * 44)
    print(f"Files Scanned   : {summary['scanned']}")
    print(f"Files Organized : {summary['moved']}")
    print(f"Duplicates Found: {summary['duplicates']}")
    print(f"Temp/Ignored    : {summary['ignored']}")
    print(f"Errors          : {summary['errors']}")
    if summary["by_category"]:
        print("-" * 44)
        for cat, count in sorted(summary["by_category"].items()):
            print(f"  • {cat}: {count}")
    print("=" * 44 + "\n")


def prompt_target_folder() -> Path:
    default_downloads = Path.home() / "Downloads"
    raw = input(f"Enter target folder path [Enter for {default_downloads}]: ").strip().strip('"')
    if not raw:
        return default_downloads
    return Path(raw).expanduser()


def main() -> None:
    config = load_config()
    while True:
        print("\n=== SMART DOWNLOADS ORGANIZER ===")
        print("1. Dry-Run Preview (Safe - No files moved)")
        print("2. Organize Folder Now")
        print("3. Real-Time Watch Mode (Auto-organize)")
        print("4. Undo Last Organization")
        print("5. Exit")

        choice = input("Select an option (1-5): ").strip()

        if choice == "1":
            folder = prompt_target_folder()
            summary = organize_folder(folder, config, dry_run=True)
            print_summary(summary, dry_run=True)
        elif choice == "2":
            folder = prompt_target_folder()
            summary = organize_folder(folder, config, dry_run=False)
            print_summary(summary, dry_run=False)
        elif choice == "3":
            folder = prompt_target_folder()
            if not folder.exists() or not folder.is_dir():
                print(f"[ERROR] Folder does not exist: {folder}")
                continue
            watch_folder(folder, config, interval=3)
        elif choice == "4":
            undo_last_run()
        elif choice == "5":
            print("Exiting. Good luck with your hackathon!")
            sys.exit(0)
        else:
            print("[WARN] Invalid choice. Enter 1 to 5.")


if __name__ == "__main__":
    main()