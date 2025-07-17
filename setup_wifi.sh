#!/bin/bash

# Raspberry Pi WiFi Setup Script
# This script configures WiFi on the Raspberry Pi with multiple network support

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
SSH_OPTS=$(jq -r '.pi_connection.ssh_options' "$SCRIPT_DIR/$CONFIG_FILE")

echo "🌐 Setting up WiFi on Raspberry Pi..."
echo "🎯 Target: $PI_HOST"
echo ""

# Function to check if SSH key authentication is available
check_ssh_key_auth() {
    if ssh $SSH_OPTS -o PasswordAuthentication=no "$PI_HOST" "exit" 2>/dev/null; then
        return 0
    else
        return 1
    fi
}

# Function to run commands on remote Pi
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
        "
    fi
}

# Function to copy files to remote Pi
copy_to_remote() {
    local local_file="$1"
    local remote_path="$2"
    if check_ssh_key_auth; then
        scp $SSH_OPTS "$local_file" "$PI_HOST:$remote_path"
    else
        expect -c "
            spawn scp $SSH_OPTS $local_file $PI_HOST:$remote_path
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        "
    fi
}

# Create temporary wpa_supplicant.conf file
TEMP_WPA_CONF="/tmp/wpa_supplicant.conf"
echo "📝 Creating WiFi configuration..."

cat > "$TEMP_WPA_CONF" << 'EOF'
ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
update_config=1
country=US

EOF

# Add WiFi networks from config
echo "📡 Adding WiFi networks from configuration..."
jq -r '.wifi_networks[] | "# \(.description)\nnetwork={\n    ssid=\"\(.ssid)\"\n    psk=\"\(.password)\"\n    priority=\(.priority)\n    id_str=\"\(.ssid | gsub(" "; "_") | ascii_downcase)\"\n}\n"' "$SCRIPT_DIR/$CONFIG_FILE" >> "$TEMP_WPA_CONF"

echo "📤 Copying WiFi configuration to Pi..."
copy_to_remote "$TEMP_WPA_CONF" "/tmp/wpa_supplicant.conf"

echo "🔧 Installing WiFi configuration on Pi..."
setup_commands="
sudo cp /tmp/wpa_supplicant.conf /etc/wpa_supplicant/wpa_supplicant.conf
sudo chown root:root /etc/wpa_supplicant/wpa_supplicant.conf
sudo chmod 600 /etc/wpa_supplicant/wpa_supplicant.conf
echo 'WiFi configuration installed'
"

if check_ssh_key_auth; then
    ssh $SSH_OPTS "$PI_HOST" "$setup_commands"
else
    expect -c "
        spawn ssh $SSH_OPTS $PI_HOST
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect \"$ \"
        send \"$setup_commands\r\"
        expect \"$ \"
        send \"exit\r\"
        expect eof
    "
fi

echo "🔄 Restarting WiFi services..."
restart_commands="
sudo systemctl restart dhcpcd
sudo wpa_cli -i wlan0 reconfigure
echo 'WiFi services restarted'
"

if check_ssh_key_auth; then
    ssh $SSH_OPTS "$PI_HOST" "$restart_commands"
else
    expect -c "
        spawn ssh $SSH_OPTS $PI_HOST
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect \"$ \"
        send \"$restart_commands\r\"
        expect \"$ \"
        send \"exit\r\"
        expect eof
    "
fi

echo "⏳ Waiting for WiFi to connect..."
sleep 10

echo "🔍 Checking WiFi connection status..."
check_commands="
echo '=== WiFi Status ==='
sudo wpa_cli -i wlan0 status
echo ''
echo '=== Available Networks ==='
sudo wpa_cli -i wlan0 list_networks
echo ''
echo '=== Current IP Address ==='
hostname -I
echo ''
echo '=== Connection Test ==='
ping -c 3 8.8.8.8 || echo 'No internet connection'
"

if check_ssh_key_auth; then
    ssh $SSH_OPTS "$PI_HOST" "$check_commands"
else
    expect -c "
        spawn ssh $SSH_OPTS $PI_HOST
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect \"$ \"
        send \"$check_commands\r\"
        expect \"$ \"
        send \"exit\r\"
        expect eof
    "
fi

# Clean up temporary file
rm -f "$TEMP_WPA_CONF"

echo ""
echo "✅ WiFi setup completed!"
echo ""
echo "📋 Configured Networks:"
jq -r '.wifi_networks[] | "  • \(.ssid) (Priority: \(.priority)) - \(.description)"' "$SCRIPT_DIR/$CONFIG_FILE"
echo ""
echo "💡 To check WiFi status manually:"
echo "   ssh $PI_HOST"
echo "   sudo wpa_cli -i wlan0 status"
echo "   sudo wpa_cli -i wlan0 list_networks"
echo ""
echo "🔧 To add more networks, edit $CONFIG_FILE and run this script again"
