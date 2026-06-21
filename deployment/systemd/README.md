# Smart AI Bin systemd deployment

This directory contains the version-controlled service and sudoers templates for the Smart AI Bin automatic workflow.

The service manages:

- `scripts/run_automatic_bin.py`

The service does **not** enable automatic startup on boot by default.

## Expected Raspberry Pi values

- Linux user: `adminpi`
- Project path: `/home/adminpi/smart_bin`
- Virtual environment Python: `/home/adminpi/binsorter-env/bin/python`
- Service name: `smart-bin.service`
- YOLO config directory: `/home/adminpi/smart_bin/Ultralytics`

## Before installation

1. Stop any manually started automatic-bin process first.
   Do not run `scripts/run_automatic_bin.py` manually while `smart-bin.service` is active.
2. Verify the project path exists:

   ```bash
   ls -ld /home/adminpi/smart_bin
   ```

3. Verify the virtual-environment Python exists:

   ```bash
   ls -l /home/adminpi/binsorter-env/bin/python
   ```

4. Verify the Ultralytics config directory exists and is writable by `adminpi`:

   ```bash
   ls -ld /home/adminpi/smart_bin/Ultralytics
   sudo -u adminpi test -d /home/adminpi/smart_bin/Ultralytics
   sudo -u adminpi test -w /home/adminpi/smart_bin/Ultralytics
   ```

5. Verify the `systemctl` path before installing the sudoers rule:

   ```bash
   command -v systemctl
   ```

   The provided `smart-bin.sudoers` template is correct only if the command returns:

   ```bash
   /usr/bin/systemctl
   ```

6. Verify the service user belongs to the required groups:

   ```bash
   id adminpi
   ```

   The user should typically be in:

   - `gpio`
   - `i2c`
   - `video`

## Install the service

1. Copy the service file:

   ```bash
   sudo cp deployment/systemd/smart-bin.service /etc/systemd/system/smart-bin.service
   ```

2. Reload systemd:

   ```bash
   sudo systemctl daemon-reload
   ```

3. Start the service manually:

   ```bash
   sudo systemctl start smart-bin.service
   ```

4. Check status:

   ```bash
   sudo systemctl status smart-bin.service
   sudo systemctl is-active smart-bin.service
   ```

## Install the restricted sudoers rule

1. If `command -v systemctl` returned `/usr/bin/systemctl`, copy the template:

   ```bash
   sudo cp deployment/systemd/smart-bin.sudoers /etc/sudoers.d/smart-bin
   ```

2. Validate the installed rule:

   ```bash
   sudo visudo -cf /etc/sudoers.d/smart-bin
   ```

3. Ensure permissions are correct:

   ```bash
   sudo chmod 440 /etc/sudoers.d/smart-bin
   ```

## Runtime commands

- Start:

  ```bash
  sudo systemctl start smart-bin.service
  ```

- Stop:

  ```bash
  sudo systemctl stop smart-bin.service
  ```

- Restart:

  ```bash
  sudo systemctl restart smart-bin.service
  ```

- Inspect status:

  ```bash
  sudo systemctl status smart-bin.service
  ```

- View logs:

  ```bash
  sudo journalctl -u smart-bin.service -f
  sudo journalctl -u smart-bin.service -n 100
  ```

## Disable and remove the service

This setup does not enable boot startup automatically. If you later enable it manually, disable it before removal.

1. Stop the service:

   ```bash
   sudo systemctl stop smart-bin.service
   ```

2. Disable it if you had enabled it manually:

   ```bash
   sudo systemctl disable smart-bin.service
   ```

3. Remove the service file:

   ```bash
   sudo rm /etc/systemd/system/smart-bin.service
   sudo systemctl daemon-reload
   ```

4. Remove the sudoers rule:

   ```bash
   sudo rm /etc/sudoers.d/smart-bin
   ```

## Revert to manual execution

1. Stop the service first:

   ```bash
   sudo systemctl stop smart-bin.service
   ```

2. Confirm the service is inactive:

   ```bash
   sudo systemctl is-active smart-bin.service
   ```

3. Then run the script manually from the project directory:

   ```bash
   cd /home/adminpi/smart_bin
   /home/adminpi/binsorter-env/bin/python scripts/run_automatic_bin.py
   ```
