# Smart Downloads Organizer

A rule-based, zero-dependency Python utility that automatically categorizes cluttered directories (such as `Downloads`), isolates duplicate files using SHA-256 checksums, previews changes via Dry-Run mode, watches folders in real time, and supports one-step Undo.

## Features
- **Rule-Based Categorization**: Sorts files into `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Code_and_Dev`, `Executables_and_Installers`, and `Others` using `config.json`.
- **SHA-256 Duplicate Detection**: Identifies identical file contents (even with different names) and moves duplicates to `Duplicates/`.
- **Dry-Run Preview**: Shows planned moves without modifying any files.
- **Real-Time Watch Mode**: Monitors a folder continuously and organizes newly downloaded files.
- **Undo Support**: Reverts the most recent batch of file moves using `organizer_history.json`.
- **Safe Collision Handling**: Appends `(1)`, `(2)`, etc. instead of overwriting existing files.

## How to Run
1. Open the project folder in VS Code.
2. Run `python organizer.py` in the terminal.
3. Choose an option (`1` for Dry-Run, `2` to Organize, `3` for Watch Mode, `4` to Undo).