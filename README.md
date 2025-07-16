# Raspberry Pi E-ink Touch Screen Development Pipeline

This directory contains scripts for developing and deploying e-ink touch screen applications to a Raspberry Pi.

## Scripts Overview

### 1. `manage_eink_app.sh` (Recommended)
The main script for managing e-ink applications. It ensures only one e-ink app runs at a time.

**Usage:**
```bash
./manage_eink_app.sh [OPTIONS] [command]
```

**Commands:**
- `run` (default) - Stop existing apps, deploy, and run current app
- `deploy` - Same as run
- `stop` - Stop all running e-ink applications
- `list` - List currently running e-ink applications

**Options:**
- `--app <filename>` - Specify which app to deploy (default: eink_pomodoro.py)
- `--list-apps` - Show available applications

**Examples:**
```bash
# Deploy and run the default app (Pomodoro timer)
./manage_eink_app.sh run

# Run the ticketing system
./manage_eink_app.sh --app ticketing_system.py run

# Run the Pomodoro timer
./manage_eink_app.sh --app eink_pomodoro.py run

# Show available apps
./manage_eink_app.sh --list-apps

# Just stop all e-ink applications
./manage_eink_app.sh stop

# Check what e-ink apps are currently running
./manage_eink_app.sh list
```

### 2. `deploy_to_pi.sh`
Basic deployment script that copies the file to Pi and runs it.

**Usage:**
```bash
./deploy_to_pi.sh
```

### 3. `run_on_pi.sh`
Quick script to run an already deployed application on the Pi.

**Usage:**
```bash
./run_on_pi.sh
```

## Configuration

All scripts are configured for:
- **Pi Host:** `pi@192.168.1.188`
- **Password:** `securityrisk`
- **Remote Directory:** `Touch_e-Paper_Code/python/examples`
- **Default App:** `eink_pomodoro.py`

## Available Applications

### 1. `eink_pomodoro.py` (Default)
A Pomodoro timer application with touch interface.

**Features:**
- 25-minute work sessions
- 5-minute short breaks
- 15-minute long breaks (every 4 pomodoros)
- Touch controls for start, pause, skip, and reset
- Progress tracking
- Celebration screen on completion

### 2. `ticketing_system.py`
A ticket number management system.

**Features:**
- Generate sequential ticket numbers
- API integration for ticket tracking
- Touch interface for taking numbers
- Processing queue display

## E-ink Application Detection

The `manage_eink_app.sh` script identifies e-ink applications using these patterns:
- `ticketing_system.py`
- `eink_`
- `epd2in13`
- `touch_`
- `display_`

To add new patterns, edit the `EINK_APP_PATTERNS` array in the script.

## Best Practices

1. **Use `manage_eink_app.sh`** for all deployments - it prevents conflicts between multiple e-ink applications
2. **Name your e-ink apps** with prefixes like `eink_`, `touch_`, or `display_` for easy identification
3. **Test locally first** before deploying to Pi
4. **Use Ctrl+C** to stop applications when connected via SSH

## Dependencies

The scripts automatically install these Python dependencies on the Pi:
- `requests`
- `pillow`

## Troubleshooting

### Common Issues:
1. **"No such file or directory"** - Make sure the file exists in the current directory
2. **"Permission denied"** - Run `chmod +x script_name.sh` to make scripts executable
3. **SSH connection fails** - Check Pi IP address and ensure it's powered on
4. **Touch not working** - Ensure you're in the correct directory with the Touch_e-Paper_Code library

### Manual Commands:
```bash
# Connect to Pi manually
ssh pi@192.168.1.188

# Check running processes
ps aux | grep -E "eink_|ticketing|epd2in13"

# Kill specific process
pkill -f "ticketing_system.py"

# Navigate to examples directory
cd Touch_e-Paper_Code/python/examples
```

## Development Workflow

1. Edit your Python e-ink application locally
2. Run `./manage_eink_app.sh run` to deploy and test
3. Use Ctrl+C to stop the application
4. Repeat as needed for development iterations

## File Structure

```
pi-ink/
├── eink_pomodoro.py          # Pomodoro timer app (default)
├── ticketing_system.py       # Ticketing system app
├── manage_eink_app.sh        # Main management script
├── deploy_to_pi.sh           # Basic deployment script
├── run_on_pi.sh              # Quick run script
└── README.md                 # This documentation
```
