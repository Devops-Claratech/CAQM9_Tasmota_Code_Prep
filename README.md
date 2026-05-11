# CAQM-Tasmota-CodePrep.py

A Python script that prepares the Tasmota codebase for ESP32 compilation with custom modifications required by the Claratech AQM9 air quality monitor.

## License

Copyright (C) 2026, Claratech Innovations Pvt. Ltd.

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

See [GNU GPL v3](https://www.gnu.org/licenses/gpl-3.0.html) for details.

## Why This Script is Needed

The Claratech AQM9 requires several modifications to the stock Tasmota firmware that cannot be achieved through runtime configuration alone. These include:

1. **Library Relocation** - Certain I2C libraries (Adafruit_BusIO, Sensirion_Core, arduino-i2c-sgp41) must be moved from `lib_i2c` to `libesp32` for proper ESP32 compilation. The script accepts both legacy unsuffixed folder names (e.g. `Adafruit_BusIO`) and the newer version-suffixed names used by current Tasmota releases (e.g. `Adafruit_BusIO-1.17.4`).
2. **Buzzer Support** - The buzzer feature is disabled by default in Tasmota configurations and must be re-enabled
3. ~~**Driver Toggle Behavior**~~ - *(DEPRECATED)* ~~Tasmota normally restarts when toggling I2C drivers or sensors; this is disabled for smoother operation~~
4. ~~**Sensor Initialization**~~ - *(DEPRECATED)* ~~All I2C drivers are force-enabled on every boot to ensure consistent sensor detection~~
5. **Humidity Offset Range** - The humidity compensation range is expanded from the default limits

## Prerequisites

1. Download and extract the Tasmota source code as `Tasmota-master` folder
2. Place `user_config_override.h` (your custom Tasmota build configuration) in the same directory as this script

Directory structure:
```
your-folder/
├── CAQM-Tasmota-CodePrep.py
├── user_config_override.h
└── Tasmota-master/
    └── ... (Tasmota source files)
```

## Usage

```bash
python CAQM-Tasmota-CodePrep.py
```

The script will:
1. Verify all required files and folders exist
2. Create backups before making any changes
3. Apply all modifications
4. Clean up backups on success

If any step fails, the script automatically rolls back all changes to their original state.

## Modifications Applied

| Step | File/Location | Change |
|------|---------------|--------|
| 1 | Library folders | Moves Adafruit_BusIO, Sensirion_Core, arduino-i2c-sgp41 to libesp32 |
| 2 | user_config_override.h | Copies to Tasmota source directory |
| 3 | tasmota_configurations.h | Enables buzzer (`#undef USE_BUZZER` → commented out) |
| 4 | ~~support_command.ino~~ | ~~Disables restart when toggling I2C drivers/sensors~~ *(DEPRECATED)* |
| 5 | ~~tasmota.ino~~ | ~~Forces all I2C drivers enabled on boot~~ *(DEPRECATED)* |
| 6 | support_command.ino, support.ino | Expands humidity offset range to -128 to +127 |

## Features

- **Idempotent** - Safe to run multiple times; skips already-applied modifications
- **Automatic Rollback** - Restores all files if any modification fails
- **Verbose Logging** - Shows timestamped progress with clear status indicators

## After Running

Once the script completes successfully, you can compile the modified Tasmota firmware using PlatformIO with your desired ESP32 environment.
