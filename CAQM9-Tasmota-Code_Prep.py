#
# CAQM-Tasmota-CodePrep
# Copyright (C) 2026, Claratech Innovations Pvt. Ltd.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# info@claratech.cx
#

# Tasmota Configuration Script for Claratech AQM9
# Put Tasmota-master folder in the same folder as this file.
# Also put the user_config_override.h in the same folder as this file
#
# This script prepares the Tasmota codebase for ESP32 compilation
# with custom modifications for the Claratech AQM9.

VERSION = "v1.02"

import fileinput
import sys
import os
import shutil
import datetime
from pathlib import Path


class ModificationError(Exception):
    """Custom exception for modification failures."""
    pass


class TasmotaModifier:
    """
    Manages modifications to the Tasmota codebase for Claratech AQM9.

    Provides rollback capability by creating backups before modifications
    and restoring them if any step fails.
    """

    def __init__(self, base_path=None):
        """
        Initialize the modifier with the base path.

        Args:
            base_path (str): Base path where Tasmota-master folder is located.
                           Defaults to current working directory.
        """
        self.base_path = base_path or os.getcwd()
        self.backup_dir = os.path.join(self.base_path, ".tasmota_backup")
        self.backed_up_files = []
        self.moved_folders = []
        self.verbose = True

    def log(self, message, level="INFO"):
        """
        Print a formatted log message.

        Args:
            message (str): The message to log.
            level (str): Log level (INFO, WARNING, ERROR, SUCCESS).
        """
        if self.verbose:
            timestamp = datetime.datetime.now().strftime("%H:%M:%S")
            prefix = {
                "INFO": "[INFO]",
                "WARNING": "[WARN]",
                "ERROR": "[ERROR]",
                "SUCCESS": "[OK]"
            }.get(level, "[INFO]")
            print(f"{timestamp} {prefix} {message}")

    def verify_prerequisites(self):
        """
        Verify that all required files and folders exist before starting.

        Raises:
            ModificationError: If any prerequisite is missing.
        """
        self.log("Verifying prerequisites...")

        tasmota_dir = os.path.join(self.base_path, "Tasmota-master")
        if not os.path.exists(tasmota_dir):
            raise ModificationError(f"Tasmota-master folder not found at: {tasmota_dir}")

        override_file = os.path.join(self.base_path, "user_config_override.h")
        if not os.path.exists(override_file):
            raise ModificationError(f"user_config_override.h not found at: {override_file}")

        required_files = [
            "/Tasmota-master/tasmota/tasmota_support/support.ino",
            "/Tasmota-master/tasmota/tasmota_support/support_command.ino",
            "/Tasmota-master/tasmota/include/tasmota_configurations.h",
            "/Tasmota-master/tasmota/tasmota.ino"
        ]

        for file_path in required_files:
            full_path = self.base_path + file_path
            if not os.path.exists(full_path):
                raise ModificationError(f"Required file not found: {full_path}")

        self.log("All prerequisites verified", "SUCCESS")

    def create_backup(self, file_path):
        """
        Create a backup of a file before modification.

        Args:
            file_path (str): Path to the file to backup.

        Returns:
            str: Path to the backup file.
        """
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
            self.log(f"Created backup directory: {self.backup_dir}")

        # Create relative path structure in backup dir
        rel_path = os.path.relpath(file_path, self.base_path)
        backup_path = os.path.join(self.backup_dir, rel_path)
        backup_parent = os.path.dirname(backup_path)

        if not os.path.exists(backup_parent):
            os.makedirs(backup_parent)

        # Only backup if not already backed up
        if file_path not in self.backed_up_files:
            shutil.copy2(file_path, backup_path)
            self.backed_up_files.append(file_path)
            self.log(f"Backed up: {rel_path}")

        return backup_path

    def rollback(self):
        """
        Restore all backed up files and reverse folder moves.

        Called automatically if any modification fails.
        """
        self.log("Rolling back changes...", "WARNING")

        # Restore backed up files
        for file_path in self.backed_up_files:
            rel_path = os.path.relpath(file_path, self.base_path)
            backup_path = os.path.join(self.backup_dir, rel_path)

            if os.path.exists(backup_path):
                shutil.copy2(backup_path, file_path)
                self.log(f"Restored: {rel_path}")

        # Reverse folder moves
        for source, destination in reversed(self.moved_folders):
            moved_name = os.path.basename(source)
            moved_path = os.path.join(destination, moved_name)

            if os.path.exists(moved_path):
                shutil.move(moved_path, os.path.dirname(source))
                self.log(f"Reversed folder move: {moved_name}")

        self.log("Rollback complete", "SUCCESS")

    def cleanup_backups(self):
        """
        Remove backup directory after successful completion.
        """
        if os.path.exists(self.backup_dir):
            shutil.rmtree(self.backup_dir)
            self.log("Cleaned up backup files", "SUCCESS")

    def replace_in_file(self, file_path, search_exp, replace_exp, replace_all=True):
        """
        Replace text in a file with verification.

        Args:
            file_path (str): Path to the file to modify.
            search_exp (str): Text to search for.
            replace_exp (str): Text to replace with.
            replace_all (bool): If True, replace all occurrences.

        Returns:
            int: Number of replacements made.

        Raises:
            ModificationError: If replacement verification fails.
        """
        # Skip if already replaced (idempotency)
        with open(file_path, 'r') as f:
            content = f.read()

        if search_exp not in content:
            if replace_exp in content:
                self.log(f"Already modified (skipping): {search_exp[:50]}...", "INFO")
                return 0
            else:
                raise ModificationError(f"Search pattern not found in {file_path}: {search_exp[:50]}...")

        # Create backup before modification
        self.create_backup(file_path)

        # Perform replacement
        if replace_all:
            new_content = content.replace(search_exp, replace_exp)
            count = content.count(search_exp)
        else:
            new_content = content.replace(search_exp, replace_exp, 1)
            count = 1

        with open(file_path, 'w') as f:
            f.write(new_content)

        # Verify replacement
        with open(file_path, 'r') as f:
            verify_content = f.read()

        if replace_exp not in verify_content:
            raise ModificationError(f"Replacement verification failed in {file_path}")

        rel_path = os.path.relpath(file_path, self.base_path)
        self.log(f"Replaced in {rel_path}: '{search_exp[:40]}...' -> '{replace_exp[:40]}...' ({count} occurrence(s))", "SUCCESS")

        return count

    def replace_after_marker(self, file_path, marker, search_exp, replace_exp):
        """
        Replace text that appears after a specific marker in the file.

        Only replaces the first occurrence of search_exp that appears
        after the marker is found.

        Args:
            file_path (str): Path to the file to modify.
            marker (str): Text that must appear before the search pattern.
            search_exp (str): Text to search for (after marker).
            replace_exp (str): Text to replace with.

        Returns:
            bool: True if replacement was made.

        Raises:
            ModificationError: If marker or search pattern not found.
        """
        with open(file_path, 'r') as f:
            content = f.read()

        # Check for idempotency - if replace_exp exists after marker, skip
        marker_pos = content.find(marker)
        if marker_pos == -1:
            raise ModificationError(f"Marker not found in {file_path}: {marker[:50]}...")

        content_after_marker = content[marker_pos:]

        if search_exp not in content_after_marker:
            if replace_exp in content_after_marker:
                self.log(f"Already modified after '{marker[:30]}...' (skipping)", "INFO")
                return False
            else:
                raise ModificationError(f"Search pattern not found after marker in {file_path}")

        # Create backup
        self.create_backup(file_path)

        # Perform replacement only after marker
        lines = []
        marker_found = False
        replaced = False

        with open(file_path, 'r') as f:
            for line in f:
                if marker in line:
                    marker_found = True

                if search_exp in line and marker_found and not replaced:
                    line = line.replace(search_exp, replace_exp)
                    replaced = True

                lines.append(line)

        with open(file_path, 'w') as f:
            f.writelines(lines)

        rel_path = os.path.relpath(file_path, self.base_path)
        self.log(f"Replaced after '{marker[:30]}...' in {rel_path}", "SUCCESS")
        self.log(f"  '{search_exp[:50]}...' -> '{replace_exp[:50]}...'")

        return True

    def insert_before_line(self, file_path, target_line, line_to_insert):
        """
        Insert a line before a target line in a file.

        Args:
            file_path (str): Path to the file to modify.
            target_line (str): Text to find (insertion point).
            line_to_insert (str): Text to insert before target.

        Returns:
            bool: True if insertion was made.

        Raises:
            ModificationError: If target line not found.
        """
        with open(file_path, 'r') as f:
            content = f.read()

        # Check for idempotency
        if line_to_insert.strip() in content:
            self.log(f"Line already inserted (skipping): {line_to_insert[:50]}...", "INFO")
            return False

        if target_line not in content:
            raise ModificationError(f"Target line not found in {file_path}: {target_line[:50]}...")

        # Create backup
        self.create_backup(file_path)

        # Perform insertion
        lines = []
        with open(file_path, 'r') as f:
            for line in f:
                if target_line in line:
                    lines.append(line_to_insert + os.linesep)
                lines.append(line)

        with open(file_path, 'w') as f:
            f.writelines(lines)

        rel_path = os.path.relpath(file_path, self.base_path)
        self.log(f"Inserted before '{target_line[:40]}...' in {rel_path}", "SUCCESS")
        self.log(f"  Inserted: '{line_to_insert[:60]}...'")

        return True

    def find_lib_folder(self, parent_dir, base_name):
        """
        Resolve a library folder by its base name, accounting for version
        suffixes added in newer Tasmota releases.

        Strategy:
          1. Exact match first (backwards compatible, e.g. 'Adafruit_BusIO').
          2. Otherwise, the first directory in parent_dir whose name begins
             with '<base_name>-' (e.g. 'Adafruit_BusIO-1.17.4'). If multiple
             match, the highest-sorting name wins (typically newest version).

        Args:
            parent_dir (str): Directory to search in.
            base_name (str): Base folder name without any version suffix.

        Returns:
            str | None: Full path to the resolved folder, or None if not found.
        """
        exact = os.path.join(parent_dir, base_name)
        if os.path.isdir(exact):
            return exact

        if not os.path.isdir(parent_dir):
            return None

        candidates = [
            entry for entry in os.listdir(parent_dir)
            if entry.startswith(base_name + "-")
            and os.path.isdir(os.path.join(parent_dir, entry))
        ]
        if candidates:
            return os.path.join(parent_dir, sorted(candidates)[-1])

        return None

    def move_lib_folder(self, source_parent, dest_parent, base_name):
        """
        Move a library folder from source_parent to dest_parent by base name.

        Tolerates version-suffixed folder names at either side so the script
        works with both the older Tasmota layout (e.g. 'Adafruit_BusIO') and
        the newer layout (e.g. 'Adafruit_BusIO-1.17.4').

        Args:
            source_parent (str): Parent directory the folder is currently in.
            dest_parent (str): Directory to move the folder into.
            base_name (str): Base folder name without any version suffix.

        Returns:
            bool: True if a move occurred, False if it was already moved.

        Raises:
            ModificationError: If neither the source nor a previously moved
                copy at the destination can be found, or if the move fails.
        """
        # Idempotency: if a matching folder already exists at the destination,
        # consider this move already done. This also covers the case where a
        # previous run moved the old, unsuffixed name.
        existing_dest = self.find_lib_folder(dest_parent, base_name)
        if existing_dest:
            self.log(
                f"Folder already moved (skipping): {os.path.basename(existing_dest)}",
                "INFO",
            )
            return False

        # Locate the source folder, accepting either the unsuffixed legacy name
        # or any version-suffixed variant.
        source = self.find_lib_folder(source_parent, base_name)
        if not source:
            raise ModificationError(
                f"Source folder not found: {source_parent}/{base_name}"
                f" (also tried '{base_name}-<version>' variants)"
            )

        try:
            shutil.move(source, dest_parent)
            self.moved_folders.append((source, dest_parent))

            rel_source = os.path.relpath(source, self.base_path)
            rel_dest = os.path.relpath(dest_parent, self.base_path)
            self.log(f"Moved folder: {rel_source} -> {rel_dest}", "SUCCESS")
            return True

        except Exception as e:
            raise ModificationError(f"Failed to move folder {source}: {e}")

    def move_folder(self, source, destination):
        """
        Move a folder from source to destination with tracking for rollback.

        Note:
            Prefer move_lib_folder() for Tasmota library moves so that
            version-suffixed folder names (e.g. 'Adafruit_BusIO-1.17.4') are
            handled transparently. This method is kept for cases where an
            exact path is known.

        Args:
            source (str): Path to the source folder.
            destination (str): Path to the destination directory.

        Returns:
            bool: True if move was successful.

        Raises:
            ModificationError: If source doesn't exist or move fails.
        """
        if not os.path.exists(source):
            folder_name = os.path.basename(source)
            dest_check = os.path.join(destination, folder_name)

            if os.path.exists(dest_check):
                self.log(f"Folder already moved (skipping): {folder_name}", "INFO")
                return False
            else:
                raise ModificationError(f"Source folder not found: {source}")

        try:
            shutil.move(source, destination)
            self.moved_folders.append((source, destination))

            rel_source = os.path.relpath(source, self.base_path)
            rel_dest = os.path.relpath(destination, self.base_path)
            self.log(f"Moved folder: {rel_source} -> {rel_dest}", "SUCCESS")
            return True

        except Exception as e:
            raise ModificationError(f"Failed to move folder {source}: {e}")

    def copy_config_override(self):
        """
        Copy user_config_override.h to the Tasmota source directory.
        """
        source = os.path.join(self.base_path, "user_config_override.h")
        dest = os.path.join(self.base_path, "Tasmota-master/tasmota/user_config_override.h")

        # Backup existing file if present
        if os.path.exists(dest):
            self.create_backup(dest)

        shutil.copyfile(source, dest)
        self.log("Copied user_config_override.h to Tasmota source", "SUCCESS")

    def run(self):
        """
        Execute all modifications with rollback on failure.

        This is the main entry point that orchestrates all modifications.
        """
        print(f"\n{'='*60}")
        print(f"Tasmota Modifier for Claratech AQM9 - {VERSION}")
        print(f"{'='*60}\n")

        try:
            # Verify prerequisites
            self.verify_prerequisites()

            # Define paths
            bp = self.base_path
            file_support = bp + "/Tasmota-master/tasmota/tasmota_support/support.ino"
            file_command = bp + "/Tasmota-master/tasmota/tasmota_support/support_command.ino"
            file_config = bp + "/Tasmota-master/tasmota/include/tasmota_configurations.h"
            file_tasmota = bp + "/Tasmota-master/tasmota/tasmota.ino"

            # Parent directories for the library moves. Individual folder
            # names are resolved at runtime via move_lib_folder() so that the
            # script works with both the legacy unsuffixed names (e.g.
            # 'Adafruit_BusIO') and the newer version-suffixed names shipped
            # in current Tasmota releases (e.g. 'Adafruit_BusIO-1.17.4').
            folder_src = bp + "/Tasmota-master/lib/lib_i2c"
            folder_dest = bp + "/Tasmota-master/lib/libesp32"

            # Step 1: Move library folders
            print("\n--- Step 1: Moving library folders ---")
            self.move_lib_folder(folder_src, folder_dest, "Adafruit_BusIO")
            self.move_lib_folder(folder_src, folder_dest, "Sensirion_Core")
            self.move_lib_folder(folder_src, folder_dest, "arduino-i2c-sgp41")

            # Step 2: Copy user config override
            print("\n--- Step 2: Copying user_config_override.h ---")
            self.copy_config_override()

            # Step 3: Enable buzzer
            print("\n--- Step 3: Enabling buzzer ---")
            self.replace_in_file(
                file_config,
                "#undef USE_BUZZER",
                "//#undef USE_BUZZER"
            )

            # Step 4: Disable restart on driver toggle
            # DEPRECATED: No longer needed - keeping for reference
            # print("\n--- Step 4: Disabling restart on driver toggle ---")
            # self.replace_after_marker(
            #     file_command,
            #     "void CmndI2cDriver(void)",
            #     "TasmotaGlobal.restart_flag = 2;",
            #     "TasmotaGlobal.restart_flag = 0;"
            # )
            # self.replace_after_marker(
            #     file_command,
            #     "void CmndSetSensor(void)",
            #     "TasmotaGlobal.restart_flag = 2;",
            #     "TasmotaGlobal.restart_flag = 0;"
            # )

            # Step 5: Enable all drivers on reboot
            # DEPRECATED: No longer needed - keeping for reference
            # print("\n--- Step 5: Enabling all drivers on reboot ---")
            # self.insert_before_line(
            #     file_tasmota,
            #     "XdrvXsnsCall(FUNC_INIT);",
            #     "  memset(&Settings->sensors, 0xFF, 32);  SettingsEnableAllI2cDrivers();"
            # )

            # Step 6: Update humidity offset limits
            print("\n--- Step 6: Updating humidity offset limits ---")
            self.replace_after_marker(
                file_command,
                "void CmndHumOffset(void)",
                "int value = (int)(CharToFloat(XdrvMailbox.data) * 10);",
                "int value = (int)(CharToFloat(XdrvMailbox.data));"
            )
            self.replace_after_marker(
                file_command,
                "void CmndHumOffset(void)",
                "if ((value > -101) && (value < 101)) {",
                "if ((value > -128) && (value < 127)) {"
            )
            self.replace_after_marker(
                file_command,
                "void CmndHumOffset(void)",
                "ResponseCmndFloat((float)(Settings->hum_comp) / 10, 1);",
                "ResponseCmndFloat((float)(Settings->hum_comp) , 1);"
            )
            self.replace_after_marker(
                file_support,
                "float ConvertHumidity(float h) {",
                "result = result + (0.1f * Settings->hum_comp);",
                "result = result + ( Settings->hum_comp);"
            )

            # Success - cleanup backups
            print("\n--- Cleanup ---")
            self.cleanup_backups()

            print(f"\n{'='*60}")
            print("All modifications completed successfully!")
            print(f"{'='*60}\n")

        except ModificationError as e:
            print(f"\n{'='*60}")
            self.log(str(e), "ERROR")
            self.rollback()
            print(f"{'='*60}\n")
            sys.exit(1)

        except Exception as e:
            print(f"\n{'='*60}")
            self.log(f"Unexpected error: {e}", "ERROR")
            self.rollback()
            print(f"{'='*60}\n")
            sys.exit(1)


def main():
    """
    Main entry point for the script.

    Creates a TasmotaModifier instance and runs all modifications.
    """
    modifier = TasmotaModifier()
    modifier.run()


if __name__ == "__main__":
    main()
