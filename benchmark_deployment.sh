#!/bin/bash

# Performance Benchmark Script for Pi Deployment
# Compares original vs optimized deployment scripts

echo "📊 Pi Deployment Performance Benchmark"
echo "======================================"
echo ""

# Check if required files exist
if [ ! -f "deploy_to_pi.sh" ]; then
    echo "❌ Original script (deploy_to_pi.sh) not found"
    exit 1
fi

if [ ! -f "deploy_to_pi_optimized.sh" ]; then
    echo "❌ Optimized script (deploy_to_pi_optimized.sh) not found"
    exit 1
fi

if [ ! -f "ticketing_system.py" ]; then
    echo "❌ Test file (ticketing_system.py) not found"
    exit 1
fi

# Function to measure execution time
measure_time() {
    local script="$1"
    local label="$2"
    
    echo "🕐 Testing $label..."
    echo "   Command: $script"
    
    # Use timeout to prevent hanging
    local start_time=$(date +%s)
    
    # Run the script with timeout (30 seconds max)
    timeout 30s bash -c "$script" >/dev/null 2>&1
    local exit_code=$?
    
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    if [ $exit_code -eq 124 ]; then
        echo "   ⏰ Timeout after 30 seconds"
        echo "   🔴 Status: TIMEOUT"
        return 124
    elif [ $exit_code -eq 0 ]; then
        echo "   ⏱️  Duration: ${duration}s"
        echo "   🟢 Status: SUCCESS"
        return 0
    else
        echo "   ⏱️  Duration: ${duration}s"
        echo "   🟡 Status: FAILED (exit code: $exit_code)"
        return $exit_code
    fi
}

# Test original script
echo "1️⃣ Testing Original Script"
echo "------------------------"
original_time=$(measure_time "./deploy_to_pi.sh" "Original deployment")
original_exit=$?
echo ""

# Test optimized script
echo "2️⃣ Testing Optimized Script"
echo "-------------------------"
optimized_time=$(measure_time "./deploy_to_pi_optimized.sh" "Optimized deployment")
optimized_exit=$?
echo ""

# Results summary
echo "📈 Performance Comparison Results"
echo "==============================="
echo ""

if [ $original_exit -eq 0 ] && [ $optimized_exit -eq 0 ]; then
    echo "✅ Both scripts completed successfully"
    echo ""
    echo "⏱️  Original script:  ${original_time}s"
    echo "⏱️  Optimized script: ${optimized_time}s"
    echo ""
    
    if [ $optimized_time -lt $original_time ]; then
        local improvement=$((original_time - optimized_time))
        local percentage=$((improvement * 100 / original_time))
        echo "🚀 Improvement: ${improvement}s faster (${percentage}% improvement)"
    elif [ $optimized_time -eq $original_time ]; then
        echo "⚖️  Performance: Same duration"
    else
        local regression=$((optimized_time - original_time))
        echo "📉 Regression: ${regression}s slower"
    fi
    
elif [ $original_exit -eq 124 ] && [ $optimized_exit -eq 0 ]; then
    echo "🎉 Major improvement! Original script timed out, optimized completed in ${optimized_time}s"
    
elif [ $original_exit -eq 0 ] && [ $optimized_exit -eq 124 ]; then
    echo "❌ Regression: Original worked (${original_time}s), optimized timed out"
    
elif [ $original_exit -eq 124 ] && [ $optimized_exit -eq 124 ]; then
    echo "⚠️  Both scripts timed out - check Pi connectivity"
    
else
    echo "⚠️  Mixed results:"
    echo "   Original: exit code $original_exit"
    echo "   Optimized: exit code $optimized_exit"
fi

echo ""
echo "🔧 Optimization Features Applied:"
echo "• SSH connection reuse"
echo "• Batch command execution"
echo "• SSH key authentication support"
echo "• Reduced expect process spawning"
echo "• Improved error handling"
echo "• Connection timeout settings"
echo ""

echo "💡 To get the best performance:"
echo "1. Run: ./setup_ssh_key.sh"
echo "2. Use: ./deploy_to_pi_optimized.sh"
echo "3. Use: ./manage_eink_app_optimized.sh"
