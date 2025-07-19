#!/bin/bash

# Reliable Auto-start Setup Script for E-ink Applications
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

echo "🔄 Setting up auto-start for E-ink Application"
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

# Function to create service file using a more reliable method
create_service_file() {
    local service_content="$1"
    local temp_file="/tmp/service_setup_$$"
    
    # Create local temp file
    cat > "$temp_file" << 'EOF'
#!/bin/bash
cat > /tmp/eink-autostart.service << 'SERVICE_EOF'
[Unit]
Description=E-ink Auto-start Application
After=network.target
StartLimitIntervalSec=0

[Service]
Type=simple
Restart=always
RestartSec=5
User=pi
WorkingDirectory=/home/pi/Touch_e-Paper_Code/python/examples
Environment=PYTHONPATH=/home/pi/Touch_e-Paper_Code/python/examples
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/python3 /home/pi/Touch_e-Paper_Code/python/examples/APP_NAME_PLACEHOLDER
StandardOutput=journal
StandardError=journal
SyslogIdentifier=eink-autostart

[Install]
WantedBy=multi-user.target
SERVICE_EOF

# Replace placeholder with actual app name
sed -i "s/APP_NAME_PLACEHOLDER/$1/g" /tmp/eink-autostart.service

# Install the service
sudo mv /tmp/eink-autostart.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable eink-autostart.service
sudo systemctl stop eink-autostart.service 2>/dev/null || true

echo "Service installed and enabled for $1"
EOF

    # Copy and run the setup script
    if check_ssh_key_auth; then
        scp $SSH_OPTS "$temp_file" "$PI_HOST:/tmp/setup_service.sh"
        ssh $SSH_OPTS "$PI_HOST" "chmod +x /tmp/setup_service.sh && /tmp/setup_service.sh '$APP_NAME' && rm /tmp/setup_service.sh"
    else
        expect -c "
            spawn scp $SSH_OPTS $temp_file $PI_HOST:/tmp/setup_service.sh
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        " 2>/dev/null
        
        expect -c "
            spawn ssh $SSH_OPTS $PI_HOST \"chmod +x /tmp/setup_service.sh && /tmp/setup_service.sh '$APP_NAME' && rm /tmp/setup_service.sh\"
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        " 2>/dev/null
    fi
    
    # Clean up local temp file
    rm -f "$temp_file"
}

# Check if app file exists locally
if [ ! -f "$APP_NAME" ]; then
    echo "❌ Error: $APP_NAME not found in current directory"
    echo "Please ensure the app file exists before setting up auto-start"
    exit 1
fi

# First, deploy the latest version of the app
echo "📤 Deploying latest version of $APP_NAME..."
if [ -f "./deploy_super_fast.sh" ]; then
    ./deploy_super_fast.sh "$APP_NAME" > /dev/null 2>&1
else
    echo "⚠️  deploy_super_fast.sh not found, copying manually..."
    if check_ssh_key_auth; then
        scp $SSH_OPTS "$APP_NAME" "$PI_HOST:$REMOTE_EXAMPLES_DIR/"
    else
        expect -c "
            spawn scp $SSH_OPTS $APP_NAME $PI_HOST:$REMOTE_EXAMPLES_DIR/
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        " 2>/dev/null
    fi
fi

echo ""
echo "🔧 Setting up auto-start configuration..."

# Create systemd service
echo "📝 Creating systemd service..."
create_service_file

# Create backup crontab entry
echo "📅 Setting up crontab backup..."
CRONTAB_SETUP="
# Remove existing crontab entries for eink apps
(crontab -l 2>/dev/null | grep -v 'eink_' | grep -v 'python3.*\.py') | crontab -
# Add new crontab entry
(crontab -l 2>/dev/null; echo '@reboot sleep 15 && cd /home/pi/$REMOTE_EXAMPLES_DIR && /usr/bin/python3 $APP_NAME &') | crontab -
echo 'Crontab backup configured for $APP_NAME'
"

run_remote_command "$CRONTAB_SETUP"

echo ""
echo "✅ Auto-start configuration completed!"
echo ""
echo "📋 Configuration Summary:"
echo "  • Systemd service: $SERVICE_NAME.service"
echo "  • Backup crontab: @reboot for $APP_NAME"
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

# Test the service setup
echo "🔍 Testing service setup..."
if run_remote_command "sudo systemctl status $SERVICE_NAME --no-pager" | grep -q "Loaded:"; then
    echo "✅ Service is properly installed"
else
    echo "❌ Service installation may have failed"
fi

# Offer to start the service now
read -p "Would you like to start the service now? (y/N): " start_now
if [[ $start_now =~ ^[Yy]$ ]]; then
    echo "🚀 Starting service..."
    run_remote_command "sudo systemctl start $SERVICE_NAME"
    sleep 2
    echo "📊 Service status:"
    run_remote_command "sudo systemctl status $SERVICE_NAME --no-pager"
fi

echo ""
echo "🔄 To test auto-start:"
echo "  1. Reboot Pi: ssh $PI_HOST 'sudo reboot'"
echo "  2. Wait ~15 seconds after boot"
echo "  3. Check: ./manage_autostart.sh status"
echo ""
echo "🎉 Setup complete! The app will now start automatically on boot."
