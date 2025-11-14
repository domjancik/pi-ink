# Raspberry Pi E-ink Touch Screen Applications

This project contains E-ink touch screen applications for Raspberry Pi, including Pomodoro timers and a ticketing system, with a centralized configuration system for easy deployment and WiFi management.

## 🚀 Quick Start

1. **Setup Configuration**:
   ```bash
   # View current configuration
   ./manage_config.sh show
   
   # Update Pi IP address if needed
   ./manage_config.sh set-ip 192.168.1.100
   ```

2. **Deploy to Pi**:
   ```bash
   # Deploy using configuration file
   ./deploy_to_pi_config.sh
   
   # Or deploy a specific script
   ./deploy_to_pi_config.sh eink_pomodoro.py
   ```

3. **Setup WiFi** (if needed):
   ```bash
   ./setup_wifi.sh
   ```

## 📁 Scripts Overview

### New Configuration-Based Scripts (Recommended)

#### 1. `deploy_to_pi_config.sh` (Recommended)
Configuration-based deployment script that uses `pi_config.json` for all settings.

**Usage:**
```bash
# Deploy default script (from config)
./deploy_to_pi_config.sh

# Deploy specific script
./deploy_to_pi_config.sh eink_pomodoro_circular.py
```

#### 2. `manage_config.sh`
Configuration management utility for updating Pi settings and WiFi networks.

**Usage:**
```bash
# View current configuration
./manage_config.sh show

# Update Pi settings
./manage_config.sh set-ip 192.168.1.100
./manage_config.sh set-password newpassword

# Manage WiFi networks
./manage_config.sh add-wifi 'MyWiFi' 'password123' 2 'Home network'
./manage_config.sh remove-wifi 'OldWiFi'
./manage_config.sh list-wifi

# Set default deployment script
./manage_config.sh set-script eink_pomodoro.py
```

#### 3. `setup_wifi.sh`
WiFi configuration script with multiple network support.

**Usage:**
```bash
# Setup WiFi with all configured networks
./setup_wifi.sh
```

### Legacy Scripts

#### 1. `manage_eink_app.sh`
The original app management script. Still functional but superseded by config-based scripts.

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

#### 2. `deploy_to_pi.sh` & `deploy_to_pi_optimized.sh`
Original deployment scripts. Use `deploy_to_pi_config.sh` instead.

#### 3. `setup_ssh_key.sh`
SSH key setup script for faster deployments.

## ⚙️ Configuration System

### Configuration File (`pi_config.json`)

The central configuration file contains:

```json
{
  "pi_connection": {
    "host": "pi@192.168.1.188",
    "password": "securityrisk",
    "base_dir": "Touch_e-Paper_Code",
    "examples_dir": "Touch_e-Paper_Code/python/examples",
    "ssh_options": "-o ConnectTimeout=5 -o BatchMode=no -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"
  },
  "wifi_networks": [
    {
      "ssid": "ROOMS BY FATTAL",
      "password": "ILOVEROOMS",
      "priority": 1,
      "description": "Hotel WiFi"
    }
  ],
  "deployment": {
    "default_script": "ticketing_system.py",
    "python_dependencies": ["requests", "pillow"]
  }
}
```

### WiFi Networks

The system comes with these WiFi networks pre-configured:

1. **ROOMS BY FATTAL** (Priority 1) - Hotel WiFi
   - Password: `ILOVEROOMS`

2. **YourHomeWiFi** (Priority 2) - Replace with your home network
   - Password: `your_home_password`

3. **YourPhoneHotspot** (Priority 3) - Replace with your mobile hotspot
   - Password: `your_hotspot_password`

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

### 3. `eink_schema.py`
A controller interface for schema-lite service.

**Features:**
- Real-time schema-lite service status monitoring
- Two toggle buttons for OSC control
- Slider control with percentage display
- OSC communication via `/schema/toggle1`, `/schema/toggle2`, `/schema/slider`
- Clean exit button

**See `EINK_SCHEMA_README.md` for detailed documentation.**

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
- `python-osc` (required for eink_schema.py)

## Troubleshooting

### Common Issues:
1. **"No such file or directory"** - Make sure the file exists in the current directory
2. **"Permission denied"** - Run `chmod +x script_name.sh` to make scripts executable
3. **SSH connection fails** - Check Pi IP address and ensure it's powered on
4. **Touch not working** - Ensure you're in the correct directory with the Touch_e-Paper_Code library

### Manual Commands:
```bash
# Connect to Pi manually (IP from config)
ssh $(jq -r '.pi_connection.host' pi_config.json)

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
├── eink_schema.py            # Schema-lite controller app
├── eink_ui_lib.py            # UI library for building apps
├── manage_eink_app.sh        # Main management script
├── deploy_to_pi_config.sh    # Config-based deployment
├── manage_config.sh          # Configuration management
├── deploy_to_pi.sh           # Basic deployment script
├── run_on_pi.sh              # Quick run script
├── README.md                 # Main documentation
├── EINK_SCHEMA_README.md     # Schema controller docs
└── EINK_UI_LIBRARY_USAGE.md  # UI library docs
```
