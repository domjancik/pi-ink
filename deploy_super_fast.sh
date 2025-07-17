#!/bin/bash

# Super Fast Raspberry Pi E-ink Deployment Script
# This script eliminates all interactive delays for maximum performance

# Configuration
PI_HOST="pi@192.168.1.188"
PI_PASSWORD="securityrisk"
REMOTE_EXAMPLES_DIR="Touch_e-Paper_Code/python/examples"
LOCAL_FILE="${1:-ticketing_system.py}"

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
