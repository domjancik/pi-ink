# E-ink Schema Controller

A touchscreen interface for monitoring and controlling schema-lite service on Raspberry Pi using a Waveshare 2.13" E-ink touch display.

## Features

### Service Monitoring
- Real-time schema-lite service status monitoring
- Status check every 5 seconds (configurable)
- Visual feedback: Active (black text) / Inactive (gray text)

### OSC Control
- **Toggle Button 1**: Send `/schema/toggle1` with value 0 or 1
- **Toggle Button 2**: Send `/schema/toggle2` with value 0 or 1
- **Slider Control**: Send `/schema/slider` with float value 0.0-1.0

### User Interface
- Clean, minimalistic design optimized for e-ink display
- Visual feedback for toggle states (inverted colors when active)
- Slider with percentage display
- +/- buttons for precise slider adjustment (10% increments)
- Exit button for clean shutdown

## Configuration

### OSC Settings
Edit the configuration constants at the top of `eink_schema.py`:

```python
OSC_HOST = "127.0.0.1"  # OSC server address
OSC_PORT = 7000         # OSC server port
SERVICE_NAME = "schema-lite"  # systemd service name
```

### OSC Message Addresses
The app sends the following OSC messages:

| Control | Address | Type | Range | Description |
|---------|---------|------|-------|-------------|
| Toggle 1 | `/schema/toggle1` | int | 0 or 1 | First toggle button |
| Toggle 2 | `/schema/toggle2` | int | 0 or 1 | Second toggle button |
| Slider | `/schema/slider` | float | 0.0-1.0 | Slider position |

**Customize these addresses** in the `SchemaController` class methods to match your schema-lite setup.

## Installation

### 1. Install Python Dependencies

On the Raspberry Pi:

```bash
pip3 install python-osc pillow
```

### 2. Deploy to Pi

From your development machine:

```bash
# Deploy using the existing deployment script
./deploy_to_pi_config.sh eink_schema.py

# Or use the app manager
./manage_eink_app.sh --app eink_schema.py run
```

### 3. Setup schema-lite Service

Ensure schema-lite is set up as a systemd service:

```bash
# Check service status manually
systemctl status schema-lite

# If service doesn't exist, create it:
sudo nano /etc/systemd/system/schema-lite.service
```

Example service file:
```ini
[Unit]
Description=Schema Lite OSC Server
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/schema-lite
ExecStart=/usr/bin/python3 /home/pi/schema-lite/schema_lite.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl enable schema-lite
sudo systemctl start schema-lite
```

## Usage

### Layout

```
┌─────────────────────────┐
│  Schema Control         │
│  Service: ACTIVE        │
├─────────────────────────┤
│ [Toggle 1]  [Toggle 2]  │
│                         │
│ Slider Control:     50% │
│ ╌╌╌╌╌╌▣╌╌╌╌╌╌         │
│   [-]    50%    [+]     │
│                         │
├─────────────────────────┤
│ OSC: 127.0.0.1:7000    │
│                         │
│       [  EXIT  ]        │
└─────────────────────────┘
```

### Controls

- **Toggle Buttons**: Tap to toggle on/off (black = on, white = off)
- **Slider**: Use +/- buttons to adjust in 10% increments
- **Exit**: Tap to cleanly shut down the application

### Touch Coordinates

The app automatically handles the coordinate mapping for the rotated display:
- Touch detection is optimized for the portrait orientation
- Generous touch zones for reliable interaction with e-ink latency

## Troubleshooting

### Service Status Shows "UNKNOWN" or "ERROR"

1. Check if schema-lite service exists:
   ```bash
   systemctl list-units --type=service | grep schema
   ```

2. Verify service name in `eink_schema.py` matches your actual service name

3. Check service logs:
   ```bash
   journalctl -u schema-lite -f
   ```

### OSC Messages Not Working

1. Test if schema-lite is listening on the correct port:
   ```bash
   netstat -an | grep 7000
   ```

2. Send test OSC message manually:
   ```bash
   pip3 install python-osc
   python3 -c "from pythonosc import udp_client; c = udp_client.SimpleUDPClient('127.0.0.1', 7000); c.send_message('/schema/toggle1', 1)"
   ```

3. Check OSC_HOST and OSC_PORT configuration in `eink_schema.py`

### Display Issues

1. Ensure hardware libraries are installed:
   ```bash
   cd ~/Touch_e-Paper_Code
   git pull
   ```

2. Test with a simple example first:
   ```bash
   cd ~/Touch_e-Paper_Code/python/examples
   python3 epd_2in13_V4_test.py
   ```

3. Check display initialization logs for errors

### Touch Not Responding

- E-ink displays have slower response times - wait for display refresh
- Touch detection has debouncing (200ms) - don't tap too rapidly
- Ensure you're tapping within button boundaries

## Customization

### Changing OSC Addresses

Edit the methods in `SchemaController` class:

```python
def toggle_button1(self):
    value = 1 if self.toggle1_state else 0
    self.osc_client.send_message("/your/custom/address", value)
```

### Adjusting Slider Sensitivity

Change the delta value in `handle_touch()`:

```python
controller.adjust_slider(-0.1)  # Change 0.1 to desired step size
```

### Modifying Service Check Interval

In `SchemaController.__init__()`:

```python
self.check_interval = 5  # Change to desired seconds
```

### UI Customization

Edit the `draw_ui()` function to modify:
- Button positions and sizes
- Text labels
- Colors (0=black, 128=gray, 255=white)
- Layout and spacing

## Integration with Other E-ink Apps

To avoid conflicts with other e-ink apps:

```bash
# Stop all e-ink apps before starting
./manage_eink_app.sh stop

# Then run schema controller
./manage_eink_app.sh --app eink_schema.py run
```

Or use the scene manager if available:
```bash
# Add to scene rotation
# Edit eink_scene_manager.py to include eink_schema
```

## Development

### Running on Pi

```bash
ssh pi@192.168.1.188
cd Touch_e-Paper_Code/python/examples
python3 eink_schema.py
```

### Logging

Application logs include:
- Service status checks
- OSC message sending
- Touch events
- Errors and exceptions

View logs in real-time:
```bash
python3 eink_schema.py 2>&1 | tee schema_controller.log
```

## Performance Notes

- Service status checks: Every 5 seconds (configurable)
- Display updates: 1 second intervals or on touch
- Touch polling: 50ms loop with 200ms debounce
- OSC messages: Sent immediately on interaction

## License

Part of the pi-ink project. See main README for license information.

## See Also

- `eink_pomodoro.py` - Pomodoro timer implementation
- `eink_ui_lib.py` - UI library for building e-ink apps
- `README.md` - Main project documentation
- `deploy_to_pi_config.sh` - Configuration-based deployment
