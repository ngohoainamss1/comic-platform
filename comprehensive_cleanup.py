import os
import shutil
import sys
from pathlib import Path
import datetime

def scan_and_clean():
    print("==================================================================")
    print("   COGNITIVE MESH ULTIMATE — SYSTEM & WORKSPACE CLEANUP ENGINE   ")
    print("==================================================================")
    
    workspace = Path(r"C:\Users\Loki\Desktop\sub-agent")
    temp_dirs = [
        Path(r"C:\Users\Loki\AppData\Local\Temp"),
        Path(r"C:\Windows\Temp")
    ]
    
    deleted_files = []
    deleted_dirs = []
    skipped_items = []
    total_bytes_freed = 0

    # 1. Clean workspace temp/junk/old build artifacts
    junk_extensions = {".tmp", ".log", ".bak", ".dmp", ".cache", ".pyc"}
    specific_junk_files = [
        "CasioFX570.spec",
        "SnakeGame.spec",
        "SuperMarioPro.spec",
        "WordProcessorPro.spec",
        "debug.keystore",
        "Osteboss-v1.5.3-unsigned.apk"
    ]
    
    junk_dirs = [
        ".pytest_cache",
        "build",
        "dist",
        "decompiled_osteboss"
    ]

    print("\n[Phase 1] Scanning and cleaning workspace build artifacts and junk files...")
    for file_name in specific_junk_files:
        f_path = workspace / file_name
        if f_path.exists():
            try:
                size = f_path.stat().st_size
                f_path.unlink()
                deleted_files.append(str(f_path))
                total_bytes_freed += size
                print(f"  [DELETED FILE] {f_path} ({size} bytes)")
            except Exception as e:
                skipped_items.append((str(f_path), str(e)))
                print(f"  [SKIPPED/LOCKED] {f_path}: {e}")

    for d_name in junk_dirs:
        d_path = workspace / d_name
        if d_path.exists() and d_path.is_dir():
            try:
                size = sum(f.stat().st_size for f in d_path.glob('**/*') if f.is_file())
                shutil.rmtree(d_path, ignore_errors=True)
                deleted_dirs.append(str(d_path))
                total_bytes_freed += size
                print(f"  [DELETED DIR] {d_path} (~{size} bytes)")
            except Exception as e:
                skipped_items.append((str(d_path), str(e)))
                print(f"  [SKIPPED/LOCKED DIR] {d_path}: {e}")

    # Recursive scan in workspace for junk extensions
    for path in workspace.rglob('*'):
        if path.is_file() and path.suffix.lower() in junk_extensions:
            if ".git" in path.parts:
                continue
            try:
                size = path.stat().st_size
                path.unlink()
                deleted_files.append(str(path))
                total_bytes_freed += size
                print(f"  [DELETED JUNK] {path}")
            except Exception as e:
                skipped_items.append((str(path), str(e)))

    # 2. Clean system temp directories
    print("\n[Phase 2] Scanning system temp directories for junk and cache...")
    for t_dir in temp_dirs:
        if t_dir.exists() and t_dir.is_dir():
            print(f"  Scanning {t_dir}...")
            for item in t_dir.iterdir():
                try:
                    if item.is_file():
                        size = item.stat().st_size
                        item.unlink()
                        deleted_files.append(str(item))
                        total_bytes_freed += size
                    elif item.is_dir():
                        size = sum(f.stat().st_size for f in item.glob('**/*') if f.is_file())
                        shutil.rmtree(item, ignore_errors=True)
                        deleted_dirs.append(str(item))
                        total_bytes_freed += size
                except Exception as e:
                    pass

    print("\n==================================================================")
    print(f"   CLEANUP COMPLETE SUMMARY")
    print(f"   - Files Deleted: {len(deleted_files)}")
    print(f"   - Directories Deleted: {len(deleted_dirs)}")
    print(f"   - Items Skipped/Locked: {len(skipped_items)}")
    print(f"   - Total Storage Freed: {total_bytes_freed / (1024*1024):.2f} MB")
    print("==================================================================")

    # Write report artifact in brain directory
    report_path = workspace / "brain" / "15abe5d3-bee9-42cb-89bb-52717981b22b" / "cleanup_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    dirs_str = "\n".join([f"- `{d}`" for d in deleted_dirs])
    files_sample = deleted_files[:100]
    files_str = "\n".join([f"- `{f}`" for f in files_sample])
    if len(deleted_files) > 100:
        files_str += f"\n- (and {len(deleted_files)-100} more)"
        
    skipped_str = "\n".join([f"- `{item[0]}`: {item[1]}" for item in skipped_items])

    report_content = f"""# System & Workspace Cleanup Report
**Timestamp**: {datetime.datetime.now().isoformat()}

## Summary
- **Files Deleted**: {len(deleted_files)}
- **Directories Deleted**: {len(deleted_dirs)}
- **Locked/Skipped Items**: {len(skipped_items)}
- **Total Storage Freed**: {total_bytes_freed / (1024*1024):.2f} MB

## Deleted Files & Directories
### Directories Cleared:
{dirs_str}

### Files Cleared:
{files_str}

### Locked / Skipped Items (In Use by Active Apps):
{skipped_str}
"""
    report_path.write_text(report_content, encoding='utf-8')
    print(f"Report written to {report_path}")

if __name__ == "__main__":
    scan_and_clean()
