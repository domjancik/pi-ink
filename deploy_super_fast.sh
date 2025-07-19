#!/bin/bash

# Super Fast Raspberry Pi E-ink Deployment Script
# This script eliminates all interactive delays for maximum performance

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
LOCAL_FILE="${1:-$(jq -r '.deployment.default_script' "$SCRIPT_DIR/$CONFIG_FILE")}"

# SSH options for maximum performance
SSH_OPTS="-o ConnectTimeout=3 -o BatchMode=no -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o PasswordAuthentication=yes"

echo "🚀 Super Fast Deployment: $LOCAL_FILE"

# Check if local file exists
if [ ! -f "$LOCAL_FILE" ]; then
    echo "❌ Error: $LOCAL_FILE not found"
    exit 1
fi

# Function to check SSH key auth quickly
check_ssh_key_auth() {
    timeout 2 ssh -o PasswordAuthentication=no -o ConnectTimeout=2 "$PI_HOST" "exit" 2>/dev/null
}

# Create a comprehensive deployment command that does everything in one go
create_deployment_command() {
    cat << EOF
chmod +x $REMOTE_EXAMPLES_DIR/$LOCAL_FILE 2>/dev/null || true
pip3 install requests pillow --user --quiet 2>/dev/null || true
cd $REMOTE_EXAMPLES_DIR
exec python3 $LOCAL_FILE
EOF
}

# Function for super fast file copy
fast_copy() {
    if check_ssh_key_auth; then
        echo "⚡ Using SSH key (super fast)"
        scp $SSH_OPTS "$LOCAL_FILE" "$PI_HOST:$REMOTE_EXAMPLES_DIR/" 2>/dev/null
    else
        echo "⚡ Using password (fast)"
        expect -c "
            set timeout 10
            spawn scp $SSH_OPTS $LOCAL_FILE $PI_HOST:$REMOTE_EXAMPLES_DIR/
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        " 2>/dev/null
    fi
}

# Function for super fast execution
fast_execute() {
    local cmd="$1"
    if check_ssh_key_auth; then
        ssh $SSH_OPTS "$PI_HOST" "$cmd"
    else
        expect -c "
            set timeout 30
            spawn ssh $SSH_OPTS $PI_HOST {$cmd}
            expect \"password:\"
            send \"$PI_PASSWORD\r\"
            expect eof
        " 2>/dev/null
    fi
}

# Execute deployment
echo "📤 Copying file..."
fast_copy

echo "🎯 Running application..."
echo "=== OUTPUT FROM PI ==="

# Create and execute the deployment command
DEPLOYMENT_CMD=$(create_deployment_command)
fast_execute "$DEPLOYMENT_CMD"

echo "=== END OUTPUT ==="
echo "✅ Done!"
