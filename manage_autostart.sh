#!/bin/bash

# Management Script for E-ink Pomodoro Auto-start Service
# This script helps manage the auto-start service on the Raspberry Pi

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
SERVICE_NAME="eink-autostart"
APP_NAME="${1:-eink_pomodoro_circular.py}"

# SSH options
SSH_OPTS="-o ConnectTimeout=5 -o BatchMode=no -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"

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

# Function to show service status
show_status() {
    echo "📊 Service Status:"
    echo "==================="
    run_remote_command "sudo systemctl status $SERVICE_NAME --no-pager"
    echo ""
    echo "📋 Process Information:"
    run_remote_command "pgrep -f $APP_NAME && echo 'App is running' || echo 'App is not running'"
    echo ""
    echo "🔄 Auto-start Status:"
    run_remote_command "sudo systemctl is-enabled $SERVICE_NAME && echo 'Auto-start is enabled' || echo 'Auto-start is disabled'"
}

# Function to start service
start_service() {
    echo "🚀 Starting $SERVICE_NAME service..."
    run_remote_command "sudo systemctl start $SERVICE_NAME"
    echo "✅ Service started!"
    sleep 2
    show_status
}

# Function to stop service
stop_service() {
    echo "🛑 Stopping $SERVICE_NAME service..."
    run_remote_command "sudo systemctl stop $SERVICE_NAME"
    echo "✅ Service stopped!"
    sleep 1
    show_status
}

# Function to restart service
restart_service() {
    echo "🔄 Restarting $SERVICE_NAME service..."
    run_remote_command "sudo systemctl restart $SERVICE_NAME"
    echo "✅ Service restarted!"
    sleep 2
    show_status
}

# Function to enable auto-start
enable_autostart() {
    echo "🔧 Enabling auto-start..."
    run_remote_command "sudo systemctl enable $SERVICE_NAME"
    echo "✅ Auto-start enabled!"
    show_status
}

# Function to disable auto-start
disable_autostart() {
    echo "🔧 Disabling auto-start..."
    run_remote_command "sudo systemctl disable $SERVICE_NAME"
    echo "✅ Auto-start disabled!"
    show_status
}

# Function to show logs
show_logs() {
    echo "📜 Service Logs (last 50 lines):"
    echo "=================================="
    run_remote_command "journalctl -u $SERVICE_NAME -n 50 --no-pager"
    echo ""
    echo "💡 To follow logs in real-time: ssh $PI_HOST 'journalctl -u $SERVICE_NAME -f'"
}

# Function to reboot Pi
reboot_pi() {
    echo "⚠️  This will reboot the Raspberry Pi!"
    read -p "Are you sure you want to reboot? (y/N): " confirm
    if [[ $confirm =~ ^[Yy]$ ]]; then
        echo "🔄 Rebooting Pi..."
        run_remote_command "sudo reboot"
        echo "✅ Reboot command sent!"
        echo "💡 Wait about 30 seconds, then check status"
    else
        echo "❌ Reboot cancelled"
    fi
}

# Function to update app
update_app() {
    echo "📤 Updating $APP_NAME..."
    if [ -f "$APP_NAME" ]; then
        ./deploy_super_fast.sh "$APP_NAME"
        echo "🔄 Restarting service with new version..."
        restart_service
    else
        echo "❌ Error: $APP_NAME not found in current directory"
    fi
}

# Function to setup autostart
setup_autostart() {
    echo "🔧 Setting up auto-start for $APP_NAME..."
    if [ -f "./setup_autostart_v2.sh" ]; then
        ./setup_autostart_v2.sh "$APP_NAME"
    else
        echo "❌ Error: setup_autostart_v2.sh not found"
        echo "Please ensure the setup script is in the current directory"
    fi
}

# Function to show help
show_help() {
    echo "🔧 E-ink Pomodoro Auto-start Management"
    echo "======================================"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  status     - Show service status and process information"
    echo "  setup      - Set up auto-start for an app"
    echo "  start      - Start the service"
    echo "  stop       - Stop the service"
    echo "  restart    - Restart the service"
    echo "  enable     - Enable auto-start on boot"
    echo "  disable    - Disable auto-start on boot"
    echo "  logs       - Show service logs"
    echo "  update     - Update app and restart service"
    echo "  reboot     - Reboot the Raspberry Pi"
    echo "  help       - Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 status           # Check if service is running"
    echo "  $0 restart          # Restart the service"
    echo "  $0 logs             # View service logs"
    echo "  $0 update           # Update app and restart"
    echo ""
    echo "🎯 Target: $PI_HOST"
    echo "📱 App: $APP_NAME"
    echo "🔧 Service: $SERVICE_NAME"
}

# Main script logic
case "${1:-status}" in
    "status")
        show_status
        ;;
    "setup")
        setup_autostart
        ;;
    "start")
        start_service
        ;;
    "stop")
        stop_service
        ;;
    "restart")
        restart_service
        ;;
    "enable")
        enable_autostart
        ;;
    "disable")
        disable_autostart
        ;;
    "logs")
        show_logs
        ;;
    "update")
        update_app
        ;;
    "reboot")
        reboot_pi
        ;;
    "help"|"--help"|"-h")
        show_help
        ;;
    *)
        echo "❌ Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
