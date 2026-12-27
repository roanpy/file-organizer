# -*- coding: utf-8 -*-
"""
Transfer Module - Handles moving and deletion of software packages.

Contains:
- Software move operations
- Software deletion operations
- Transfer logging
"""

import os
import shutil
import tempfile
from typing import Any, Dict, Optional

from .config import save_history_item


def revision_from_stat(info: os.stat_result) -> str:
    return f"{info.st_dev}:{info.st_ino}:{info.st_size}:{info.st_mtime_ns}:{info.st_ctime_ns}"


def file_revision(path: str) -> str:
    return revision_from_stat(os.stat(path, follow_symlinks=False))


def move_software(
    source_path: str,
    destination_dir: str,
    new_filename: Optional[str] = None,
    overwrite: bool = False,
) -> Dict[str, Any]:
    """
    Move a software package to the target directory.

    Args:
        source_path: Path to the source file.
        destination_dir: Target destination directory.
        new_filename: Optional new filename (defaults to original).
        overwrite: Whether to overwrite existing files.

    Returns:
        Operation results dictionary.
    """
    if new_filename and (new_filename in (".", "..") or "/" in new_filename or "\\" in new_filename
                         or os.path.splitdrive(new_filename)[0] or "\x00" in new_filename):
        return {"success": False, "error": "Invalid target filename"}
    if os.path.islink(source_path) or not os.path.isfile(source_path):
        return {"success": False, "error": "Source file does not exist"}

    if not os.path.isdir(destination_dir):
        try:
            os.makedirs(destination_dir)
        except OSError:
            return {
                "success": False,
                "error": "Could not create target directory",
            }

    filename = new_filename or os.path.basename(source_path)
    dest_path = os.path.join(destination_dir, filename)

    if os.path.islink(dest_path):
        return {"success": False, "error": "Symbolic link targets are not supported"}
    if os.path.exists(dest_path) and os.path.samefile(source_path, dest_path):
        return {
            "success": True,
            "source": source_path,
            "destination": dest_path,
            "unchanged": True,
        }

    # Check if target file already exists
    if os.path.exists(dest_path):
        if not overwrite:
            return {
                "success": False,
                "code": "target_exists",
                "error": "Target file already exists",
            }
        if not os.path.isfile(dest_path):
            return {
                "success": False,
                "error": "Target path is not a file",
            }

    temp_path = None
    try:
        if overwrite and os.path.exists(dest_path):
            source_revision = file_revision(source_path)
            target_revision = file_revision(dest_path)
            fd, temp_path = tempfile.mkstemp(prefix=".file-organizer-", dir=destination_dir)
            os.close(fd)
            shutil.copy2(source_path, temp_path)
            if (file_revision(source_path) != source_revision
                    or file_revision(dest_path) != target_revision):
                return {"success": False, "error": "文件已变化，请重新扫描后再处理"}
            os.replace(temp_path, dest_path)
            temp_path = None
            if file_revision(source_path) != source_revision:
                return {"success": False, "error": "目标已更新，源文件已变化并保留，请重新扫描"}
            os.remove(source_path)
        else:
            shutil.move(source_path, dest_path)

        # Log transfer history (JSON)
        save_history_item(
            filename, "transferred", {"source": source_path, "destination": dest_path}
        )

        return {"success": True, "source": source_path, "destination": dest_path}
    except PermissionError:
        return {"success": False, "error": "Permission denied"}
    except Exception:
        return {"success": False, "error": "File operation failed"}
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


def delete_software(file_path: str) -> Dict[str, Any]:
    """
    Delete a software package.

    Args:
        file_path: Path to the file.

    Returns:
        Operation results dictionary.
    """
    if os.path.islink(file_path) or not os.path.isfile(file_path):
        return {"success": False, "error": "File does not exist"}

    try:
        filename = os.path.basename(file_path)
        os.remove(file_path)

        # Log deletion history (JSON - legacy compatibility)
        save_history_item(filename, "deleted", {"path": file_path})

        return {"success": True, "deleted": file_path}
    except PermissionError:
        return {"success": False, "error": "Permission denied"}
    except Exception:
        return {"success": False, "error": "File operation failed"}


def batch_move(
    file_paths: list, destination_dir: str, overwrite: bool = False
) -> Dict[str, Any]:
    """
    Move software packages in a batch.

    Args:
        file_paths: List of source file paths.
        destination_dir: Target destination directory.
        overwrite: Whether to overwrite existing files.

    Returns:
        Operation results summary.
    """
    results = {"success": [], "failed": []}

    for path in file_paths:
        result = move_software(path, destination_dir, overwrite=overwrite)
        if result["success"]:
            results["success"].append(result)
        else:
            results["failed"].append(
                {
                    "path": path,
                    "code": result.get("code", "unknown_error"),
                    "error": result.get("error", "Unknown error"),
                }
            )

    return results


def batch_delete(file_paths: list) -> Dict[str, Any]:
    """
    Delete software packages in a batch.

    Args:
        file_paths: List of file paths to delete.

    Returns:
        Operation results summary.
    """
    results = {"success": [], "failed": []}

    for path in file_paths:
        result = delete_software(path)
        if result["success"]:
            results["success"].append(result)
        else:
            results["failed"].append(
                {"path": path, "error": result.get("error", "Unknown error")}
            )

    return results
