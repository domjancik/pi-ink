#!/bin/bash

# Raspberry Pi Configuration Management Script
# This script helps manage the pi_config.json file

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

show_help() {
    echo "🔧 Raspberry Pi Configuration Management"
    echo ""
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "Commands:"
    echo "  show                  Show current configuration"
    echo "  set-ip [ip]          Set Pi IP address"
    echo "  set-password [pwd]   Set Pi password"
    echo "  add-wifi [ssid] [password] [priority] [description]"
    echo "                       Add WiFi network"
    echo "  remove-wifi [ssid]   Remove WiFi network"
    echo "  list-wifi            List WiFi networks"
    echo "  set-script [script]  Set default deployment script"
    echo "  validate             Validate configuration file"
    echo "  help                 Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 show"
    echo "  $0 set-ip 192.168.1.100"
    echo "  $0 add-wifi 'MyWiFi' 'password123' 2 'Home network'"
    echo "  $0 remove-wifi 'OldWiFi'"
    echo "  $0 set-script 'eink_pomodoro.py'"
}

show_config() {
    echo "📋 Current Configuration:"
    echo ""
    echo "🖥️  Pi Connection:"
    echo "  Host: $(jq -r '.pi_connection.host' "$SCRIPT_DIR/$CONFIG_FILE")"
    echo "  Base Directory: $(jq -r '.pi_connection.base_dir' "$SCRIPT_DIR/$CONFIG_FILE")"
    echo "  Examples Directory: $(jq -r '.pi_connection.examples_dir' "$SCRIPT_DIR/$CONFIG_FILE")"
    echo ""
    echo "🌐 WiFi Networks:"
    jq -r '.wifi_networks[] | "  • \(.ssid) (Priority: \(.priority)) - \(.description)"' "$SCRIPT_DIR/$CONFIG_FILE"
    echo ""
    echo "🚀 Deployment:"
    echo "  Default Script: $(jq -r '.deployment.default_script' "$SCRIPT_DIR/$CONFIG_FILE")"
    echo "  Python Dependencies: $(jq -r '.deployment.python_dependencies | join(", ")' "$SCRIPT_DIR/$CONFIG_FILE")"
}

set_ip() {
    local new_ip="$1"
    if [ -z "$new_ip" ]; then
        echo "❌ Error: IP address required"
        echo "Usage: $0 set-ip [ip_address]"
        exit 1
    fi
    
    # Extract username from current host
    local username=$(jq -r '.pi_connection.host' "$SCRIPT_DIR/$CONFIG_FILE" | cut -d'@' -f1)
    local new_host="${username}@${new_ip}"
    
    # Update configuration
    jq ".pi_connection.host = \"$new_host\"" "$SCRIPT_DIR/$CONFIG_FILE" > "/tmp/pi_config_temp.json"
    mv "/tmp/pi_config_temp.json" "$SCRIPT_DIR/$CONFIG_FILE"
    
    echo "✅ Pi IP address updated to: $new_ip"
    echo "   Full host: $new_host"
}

set_password() {
    local new_password="$1"
    if [ -z "$new_password" ]; then
        echo "❌ Error: Password required"
        echo "Usage: $0 set-password [password]"
        exit 1
    fi
    
    # Update configuration
    jq ".pi_connection.password = \"$new_password\"" "$SCRIPT_DIR/$CONFIG_FILE" > "/tmp/pi_config_temp.json"
    mv "/tmp/pi_config_temp.json" "$SCRIPT_DIR/$CONFIG_FILE"
    
    echo "✅ Pi password updated"
}

add_wifi() {
    local ssid="$1"
    local password="$2"
    local priority="${3:-5}"
    local description="${4:-WiFi network}"
    
    if [ -z "$ssid" ] || [ -z "$password" ]; then
        echo "❌ Error: SSID and password required"
        echo "Usage: $0 add-wifi [ssid] [password] [priority] [description]"
        exit 1
    fi
    
    # Check if network already exists
    if jq -e ".wifi_networks[] | select(.ssid == \"$ssid\")" "$SCRIPT_DIR/$CONFIG_FILE" > /dev/null; then
        echo "⚠️  Network '$ssid' already exists. Updating..."
        jq "(.wifi_networks[] | select(.ssid == \"$ssid\")) |= {ssid: \"$ssid\", password: \"$password\", priority: $priority, description: \"$description\"}" "$SCRIPT_DIR/$CONFIG_FILE" > "/tmp/pi_config_temp.json"
    else
        echo "➕ Adding new network '$ssid'..."
        jq ".wifi_networks += [{ssid: \"$ssid\", password: \"$password\", priority: $priority, description: \"$description\"}]" "$SCRIPT_DIR/$CONFIG_FILE" > "/tmp/pi_config_temp.json"
    fi
    
    mv "/tmp/pi_config_temp.json" "$SCRIPT_DIR/$CONFIG_FILE"
    echo "✅ WiFi network '$ssid' added/updated"
}

remove_wifi() {
    local ssid="$1"
    if [ -z "$ssid" ]; then
        echo "❌ Error: SSID required"
        echo "Usage: $0 remove-wifi [ssid]"
        exit 1
    fi
    
    # Check if network exists
    if ! jq -e ".wifi_networks[] | select(.ssid == \"$ssid\")" "$SCRIPT_DIR/$CONFIG_FILE" > /dev/null; then
        echo "❌ Error: Network '$ssid' not found"
        list_wifi
        exit 1
    fi
    
    # Remove network
    jq ".wifi_networks = (.wifi_networks | map(select(.ssid != \"$ssid\")))" "$SCRIPT_DIR/$CONFIG_FILE" > "/tmp/pi_config_temp.json"
    mv "/tmp/pi_config_temp.json" "$SCRIPT_DIR/$CONFIG_FILE"
    
    echo "✅ WiFi network '$ssid' removed"
}

list_wifi() {
    echo "🌐 Configured WiFi Networks:"
    jq -r '.wifi_networks[] | "  • \(.ssid) (Priority: \(.priority)) - \(.description)"' "$SCRIPT_DIR/$CONFIG_FILE"
}

set_script() {
    local script="$1"
    if [ -z "$script" ]; then
        echo "❌ Error: Script name required"
        echo "Usage: $0 set-script [script_name]"
        exit 1
    fi
    
    # Check if script exists
    if [ ! -f "$script" ]; then
        echo "⚠️  Warning: Script '$script' not found in current directory"
        echo "Available Python files:"
        ls -la *.py 2>/dev/null || echo "No Python files found"
        echo ""
        read -p "Continue anyway? (y/N): " continue_anyway
        if [[ ! $continue_anyway =~ ^[Yy]$ ]]; then
            echo "❌ Cancelled"
            exit 1
        fi
    fi
    
    # Update configuration
    jq ".deployment.default_script = \"$script\"" "$SCRIPT_DIR/$CONFIG_FILE" > "/tmp/pi_config_temp.json"
    mv "/tmp/pi_config_temp.json" "$SCRIPT_DIR/$CONFIG_FILE"
    
    echo "✅ Default script updated to: $script"
}

validate_config() {
    echo "🔍 Validating configuration file..."
    
    # Check JSON syntax
    if ! jq empty "$SCRIPT_DIR/$CONFIG_FILE" 2>/dev/null; then
        echo "❌ Error: Invalid JSON syntax in configuration file"
        exit 1
    fi
    
    # Check required fields
    local required_fields=(
        ".pi_connection.host"
        ".pi_connection.password"
        ".pi_connection.base_dir"
        ".pi_connection.examples_dir"
        ".deployment.default_script"
        ".deployment.python_dependencies"
        ".wifi_networks"
    )
    
    for field in "${required_fields[@]}"; do
        if ! jq -e "$field" "$SCRIPT_DIR/$CONFIG_FILE" > /dev/null; then
            echo "❌ Error: Missing required field: $field"
            exit 1
        fi
    done
    
    # Check if default script exists
    local default_script=$(jq -r '.deployment.default_script' "$SCRIPT_DIR/$CONFIG_FILE")
    if [ ! -f "$default_script" ]; then
        echo "⚠️  Warning: Default script '$default_script' not found"
    fi
    
    # Check WiFi networks have required fields
    if ! jq -e '.wifi_networks[] | select(.ssid and .password and .priority and .description)' "$SCRIPT_DIR/$CONFIG_FILE" > /dev/null; then
        echo "⚠️  Warning: Some WiFi networks may be missing required fields (ssid, password, priority, description)"
    fi
    
    echo "✅ Configuration file is valid"
}

# Main command processing
case "$1" in
    "show")
        show_config
        ;;
    "set-ip")
        set_ip "$2"
        ;;
    "set-password")
        set_password "$2"
        ;;
    "add-wifi")
        add_wifi "$2" "$3" "$4" "$5"
        ;;
    "remove-wifi")
        remove_wifi "$2"
        ;;
    "list-wifi")
        list_wifi
        ;;
    "set-script")
        set_script "$2"
        ;;
    "validate")
        validate_config
        ;;
    "help"|"--help"|"-h")
        show_help
        ;;
    "")
        show_help
        ;;
    *)
        echo "❌ Error: Unknown command '$1'"
        echo ""
        show_help
        exit 1
        ;;
esac
