#!/bin/bash

# SSH Key Setup Script for Raspberry Pi
# This script sets up SSH key authentication for faster deployments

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

# SSH options
SSH_OPTS="-o ConnectTimeout=5 -o BatchMode=no -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"

echo "🔑 Setting up SSH key authentication for Raspberry Pi..."
echo "🎯 Target: $PI_HOST"
echo ""

# Check if SSH key already exists
if [ -f ~/.ssh/id_rsa ]; then
    echo "✅ SSH key already exists at ~/.ssh/id_rsa"
else
    echo "📝 Generating SSH key pair..."
    ssh-keygen -t rsa -b 2048 -f ~/.ssh/id_rsa -N ""
    echo "✅ SSH key generated"
fi

# Test if key authentication is already working
echo "🔍 Testing current SSH key authentication..."
if ssh $SSH_OPTS -o PasswordAuthentication=no "$PI_HOST" "exit" 2>/dev/null; then
    echo "✅ SSH key authentication is already working!"
    echo "🚀 Your deployments should be fast now!"
    exit 0
fi

echo "📤 Copying SSH key to Raspberry Pi..."
echo "💡 You will be prompted for the Pi password: $PI_PASSWORD"
echo ""

# Copy SSH key to Pi
if command -v ssh-copy-id >/dev/null 2>&1; then
    expect -c "
        spawn ssh-copy-id $SSH_OPTS $PI_HOST
        expect {
            \"password:\" {
                send \"$PI_PASSWORD\r\"
                exp_continue
            }
            \"(yes/no)\" {
                send \"yes\r\"
                exp_continue
            }
            eof
        }
    "
else
    echo "❌ ssh-copy-id not found. Installing SSH key manually..."
    # Manual installation
    PUBLIC_KEY=$(cat ~/.ssh/id_rsa.pub)
    expect -c "
        spawn ssh $SSH_OPTS $PI_HOST
        expect \"password:\"
        send \"$PI_PASSWORD\r\"
        expect \"$ \"
        send \"mkdir -p ~/.ssh\r\"
        expect \"$ \"
        send \"echo '$PUBLIC_KEY' >> ~/.ssh/authorized_keys\r\"
        expect \"$ \"
        send \"chmod 700 ~/.ssh\r\"
        expect \"$ \"
        send \"chmod 600 ~/.ssh/authorized_keys\r\"
        expect \"$ \"
        send \"exit\r\"
        expect eof
    "
fi

echo ""
echo "🔍 Testing SSH key authentication..."

# Test the connection
if ssh $SSH_OPTS -o PasswordAuthentication=no "$PI_HOST" "exit" 2>/dev/null; then
    echo "✅ SSH key authentication set up successfully!"
    echo "🚀 Your deployments will now be much faster!"
    echo ""
    echo "💡 Try running your deployment script now:"
    echo "   ./deploy_to_pi_optimized.sh"
    echo "   ./manage_eink_app_optimized.sh"
else
    echo "❌ SSH key authentication setup failed"
    echo "🔍 Troubleshooting tips:"
    echo "  1. Check if SSH is enabled on the Pi"
    echo "  2. Verify the Pi's IP address: $PI_HOST"
    echo "  3. Ensure password authentication is enabled on the Pi"
    echo "  4. Try running the setup again"
    echo ""
    echo "📋 Manual setup steps:"
    echo "  1. ssh $PI_HOST"
    echo "  2. mkdir -p ~/.ssh"
    echo "  3. Copy your public key to ~/.ssh/authorized_keys"
    echo "  4. chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"
    exit 1
fi
