#!/bin/bash

# Generalized Auto-start Setup Script for E-ink Applications
# This script configures the Pi to automatically run any e-ink app on boot

# Load configuration
CONFIG_FILE="pi_config.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if config file exists
if [ ! -f "$SCRIPT_DIR/$CONFIG_FILE" ]; then
    echo "❌ Error: Configuration file $CONFIG_FILE not found in $SCRIPT_DIR"
    echo "Please ensure the pi_config.json file exists"
    exit 1
fi

# Extract configuration using jq (install with: brew install jq)
if ! command -v jq &> /dev/null; then
    echo "❌ Error: jq is required but not installed"
    echo "Please install jq with: brew install jq"
    exit 1
fi

# Read configuration
PI_HOST=$(jq -r '.pi_connection.host' "$SCRIPT_DIR/$CONFIG_FILE")
PI_PASSWORD=$(jq -r '.pi_connection.password' "$SCRIPT_DIR/$CONFIG_FILE")
REMOTE_EXAMPLES_DIR=$(jq -r '.pi_connection.examples_dir' "$SCRIPT_DIR/$CONFIG_FILE")

# Parse command line arguments
APP_NAME="${1:-eink_pomodoro_circular.py}"
SERVICE_NAME="eink-autostart"

# SSH options
SSH_OPTS="-o ConnectTimeout=5 -o BatchMode=no -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"

echo "🔄 Setting up auto-start for E-ink Pomodoro Circle Timer"
echo "📱 App: $APP_NAME"
echo "🎯 Target: $PI_HOST"
echo ""

# Function to check SSH key auth
check_ssh_key_auth() {
    timeout 2 ssh -o PasswordAuthentication=no -o ConnectTimeout=2 "$PI_HOST" "exit" 2>/dev/null
}

# Function to run commands on Pi
run_remote_command() {
    local cmd="$1"
    if check_ssh_key_auth; then
        ssh $SSH_OPTS "$PI_HOST" "$cmd"
    else
        expect -c "
            spawn ssh $SSH_OPTS $PI_HOST {$cmd}
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        " 2>/dev/null
    fi
}

# Function to copy files to Pi
copy_to_remote() {
    local local_content="$1"
    local remote_path="$2"
    if check_ssh_key_auth; then
        echo "$local_content" | ssh $SSH_OPTS "$PI_HOST" "cat > $remote_path"
    else
        expect -c "
            spawn ssh $SSH_OPTS $PI_HOST
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect \"$ \"
            send \"cat > $remote_path << 'AUTOSTART_EOF'\r\"
            send \"$local_content\r\"
            send \"AUTOSTART_EOF\r\"
            expect \"$ \"
            send \"exit\r\"
            expect eof
        " 2>/dev/null
    fi
}

# Check if app file exists locally
if [ ! -f "$APP_NAME" ]; then
    echo "❌ Error: $APP_NAME not found in current directory"
    echo "Please ensure the app file exists before setting up auto-start"
    exit 1
fi

# First, deploy the latest version of the app
echo "📤 Deploying latest version of $APP_NAME..."
./deploy_super_fast.sh "$APP_NAME" &
wait

echo ""
echo "🔧 Setting up auto-start configuration..."

# Create systemd service file content
SERVICE_CONTENT="[Unit]
Description=E-ink Pomodoro Circle Timer
After=network.target
StartLimitIntervalSec=0

[Service]
Type=simple
Restart=always
RestartSec=5
User=pi
WorkingDirectory=/home/pi/$REMOTE_EXAMPLES_DIR
Environment=PYTHONPATH=/home/pi/$REMOTE_EXAMPLES_DIR
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/python3 /home/pi/$REMOTE_EXAMPLES_DIR/$APP_NAME
StandardOutput=journal
StandardError=journal
SyslogIdentifier=$SERVICE_NAME

[Install]
WantedBy=multi-user.target"

# Create the systemd service
echo "📝 Creating systemd service..."
copy_to_remote "$SERVICE_CONTENT" "/tmp/$SERVICE_NAME.service"

# Install and enable the service
echo "⚙️ Installing and enabling service..."
INSTALL_COMMANDS="
sudo mv /tmp/$SERVICE_NAME.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable $SERVICE_NAME.service
sudo systemctl stop $SERVICE_NAME.service 2>/dev/null || true
echo 'Service installed and enabled'
"

run_remote_command "$INSTALL_COMMANDS"

# Create a startup script as backup method
echo "🔄 Creating backup startup script..."
STARTUP_SCRIPT="#!/bin/bash
# Auto-start script for E-ink Pomodoro Circle Timer
sleep 15
cd /home/pi/$REMOTE_EXAMPLES_DIR
/usr/bin/python3 $APP_NAME &
"

copy_to_remote "$STARTUP_SCRIPT" "/home/pi/start_eink_pomodoro.sh"

# Make startup script executable and add to crontab
echo "📅 Setting up crontab backup..."
CRONTAB_SETUP="
chmod +x /home/pi/start_eink_pomodoro.sh
# Remove existing crontab entry if it exists
(crontab -l 2>/dev/null | grep -v 'start_eink_pomodoro.sh') | crontab -
# Add new crontab entry
(crontab -l 2>/dev/null; echo '@reboot /home/pi/start_eink_pomodoro.sh') | crontab -
echo 'Crontab backup configured'
"

run_remote_command "$CRONTAB_SETUP"

echo ""
echo "✅ Auto-start configuration completed!"
echo ""
echo "📋 Configuration Summary:"
echo "  • Systemd service: $SERVICE_NAME.service"
echo "  • Backup crontab: @reboot /home/pi/start_eink_pomodoro.sh"
echo "  • App location: /home/pi/$REMOTE_EXAMPLES_DIR/$APP_NAME"
echo "  • Service will start 10 seconds after boot"
echo "  • Auto-restart on failure enabled"
echo ""
echo "🔧 Management Commands:"
echo "  Start service:    ssh $PI_HOST 'sudo systemctl start $SERVICE_NAME'"
echo "  Stop service:     ssh $PI_HOST 'sudo systemctl stop $SERVICE_NAME'"
echo "  Check status:     ssh $PI_HOST 'sudo systemctl status $SERVICE_NAME'"
echo "  View logs:        ssh $PI_HOST 'journalctl -u $SERVICE_NAME -f'"
echo "  Disable auto-start: ssh $PI_HOST 'sudo systemctl disable $SERVICE_NAME'"
echo ""
echo "🔄 To test the setup:"
echo "  1. Reboot Pi: ssh $PI_HOST 'sudo reboot'"
echo "  2. Wait ~15 seconds after boot"
echo "  3. Check if app is running: ssh $PI_HOST 'pgrep -f $APP_NAME'"
echo ""

# Offer to start the service now
read -p "Would you like to start the service now? (y/N): " start_now
if [[ $start_now =~ ^[Yy]$ ]]; then
    echo "🚀 Starting service..."
    run_remote_command "sudo systemctl start $SERVICE_NAME"
    echo "✅ Service started!"
    echo ""
    echo "📊 Service status:"
    run_remote_command "sudo systemctl status $SERVICE_NAME --no-pager"
fi

echo ""
echo "🎉 Setup complete! The E-ink Pomodoro Circle Timer will now start automatically on boot."
