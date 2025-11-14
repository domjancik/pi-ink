#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
Schema-Lite Controller
======================

An E-ink interface for monitoring and controlling schema-lite service on Raspberry Pi.

Features:
- Service status monitoring
- Two toggle buttons for OSC control
- One slider for OSC parameter control
- Visual feedback for service state
"""

import sys
import os
import time
import logging
import subprocess
from PIL import Image, ImageDraw, ImageFont
from typing import Optional
from pythonosc import udp_client

# Setup paths similar to the original code
picdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'pic/2in13')
fontdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'pic')
libdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'lib')
if os.path.exists(libdir):
    sys.path.append(libdir)

from TP_lib import gt1151
from TP_lib import epd2in13_V4

logging.basicConfig(level=logging.DEBUG)

# Configuration
OSC_HOST = "127.0.0.1"  # localhost - schema-lite runs on same Pi
OSC_PORT = 7000  # default OSC port, adjust as needed
SERVICE_NAME = "schema-lite"  # systemd service name

class SchemaController:
    """Controller for schema-lite service and OSC communication"""
    
    def __init__(self, osc_host: str = OSC_HOST, osc_port: int = OSC_PORT):
        self.osc_client = udp_client.SimpleUDPClient(osc_host, osc_port)
        self.service_name = SERVICE_NAME
        
        # Control state
        self.toggle1_state = False  # Toggle button 1
        self.toggle2_state = False  # Toggle button 2
        self.slider_value = 0.5  # Slider position (0.0 - 1.0)
        
        # Service monitoring
        self.service_status = "unknown"  # unknown, active, inactive, error
        self.last_check_time = 0
        self.check_interval = 5  # seconds
        
        logging.info(f"Schema controller initialized - OSC: {osc_host}:{osc_port}")
    
    def check_service_status(self) -> str:
        """Check if schema-lite service is running"""
        current_time = time.time()
        
        # Only check periodically to avoid system overhead
        if current_time - self.last_check_time < self.check_interval:
            return self.service_status
        
        self.last_check_time = current_time
        
        try:
            # Check systemd service status
            result = subprocess.run(
                ['systemctl', 'is-active', self.service_name],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            status = result.stdout.strip()
            
            if status == "active":
                self.service_status = "active"
            elif status == "inactive":
                self.service_status = "inactive"
            else:
                self.service_status = "unknown"
                
            logging.debug(f"Service status: {self.service_status}")
            
        except subprocess.TimeoutExpired:
            self.service_status = "error"
            logging.error("Service check timeout")
        except Exception as e:
            self.service_status = "error"
            logging.error(f"Service check failed: {e}")
        
        return self.service_status
    
    def toggle_button1(self):
        """Toggle button 1 and send OSC message"""
        self.toggle1_state = not self.toggle1_state
        
        try:
            # Send OSC message: /schema/toggle1 with value 1 (on) or 0 (off)
            value = 1 if self.toggle1_state else 0
            self.osc_client.send_message("/schema/toggle1", value)
            logging.info(f"Toggle 1: {value}")
        except Exception as e:
            logging.error(f"Failed to send OSC toggle1: {e}")
    
    def toggle_button2(self):
        """Toggle button 2 and send OSC message"""
        self.toggle2_state = not self.toggle2_state
        
        try:
            # Send OSC message: /schema/toggle2 with value 1 (on) or 0 (off)
            value = 1 if self.toggle2_state else 0
            self.osc_client.send_message("/schema/toggle2", value)
            logging.info(f"Toggle 2: {value}")
        except Exception as e:
            logging.error(f"Failed to send OSC toggle2: {e}")
    
    def set_slider_value(self, value: float):
        """Set slider value and send OSC message"""
        # Clamp value between 0 and 1
        self.slider_value = max(0.0, min(1.0, value))
        
        try:
            # Send OSC message: /schema/slider with float value 0.0-1.0
            self.osc_client.send_message("/schema/slider", self.slider_value)
            logging.info(f"Slider: {self.slider_value:.2f}")
        except Exception as e:
            logging.error(f"Failed to send OSC slider: {e}")
    
    def adjust_slider(self, delta: float):
        """Adjust slider by delta amount"""
        new_value = self.slider_value + delta
        self.set_slider_value(new_value)


def draw_ui(image, draw, fonts, controller):
    """Draw the main UI"""
    font24, font18, font15, font12 = fonts
    
    # Clear the image (rotated coordinates: 122x250)
    draw.rectangle([(0, 0), (122, 250)], fill=255)
    
    # --- Header Section ---
    draw.text((5, 5), "Schema Control", font=font18, fill=0)
    
    # Service status indicator
    status = controller.check_service_status()
    status_text = f"Service: {status.upper()}"
    status_color = 0 if status == "active" else 128
    draw.text((5, 28), status_text, font=font12, fill=status_color)
    
    # Divider line
    draw.line([(0, 48), (122, 48)], fill=0, width=1)
    
    # --- Toggle Buttons Section ---
    y_offset = 55
    
    # Toggle 1
    toggle1_fill = 0 if controller.toggle1_state else 255
    toggle1_outline = 0
    draw.rectangle([(5, y_offset), (60, y_offset + 30)], 
                   fill=toggle1_fill, outline=toggle1_outline, width=2)
    toggle1_text_color = 255 if controller.toggle1_state else 0
    draw.text((12, y_offset + 8), "Toggle 1", font=font12, fill=toggle1_text_color)
    
    # Toggle 2
    toggle2_fill = 0 if controller.toggle2_state else 255
    toggle2_outline = 0
    draw.rectangle([(65, y_offset), (120, y_offset + 30)], 
                   fill=toggle2_fill, outline=toggle2_outline, width=2)
    toggle2_text_color = 255 if controller.toggle2_state else 0
    draw.text((72, y_offset + 8), "Toggle 2", font=font12, fill=toggle2_text_color)
    
    # --- Slider Section ---
    y_offset = 95
    draw.text((5, y_offset), "Slider Control:", font=font12, fill=0)
    
    # Slider value display
    value_text = f"{int(controller.slider_value * 100)}%"
    draw.text((90, y_offset), value_text, font=font12, fill=0)
    
    # Slider track
    slider_y = y_offset + 18
    slider_track_left = 10
    slider_track_right = 112
    slider_track_width = slider_track_right - slider_track_left
    
    # Draw track
    draw.rectangle([(slider_track_left, slider_y), 
                    (slider_track_right, slider_y + 8)], 
                   outline=0, width=1)
    
    # Draw slider thumb
    thumb_x = slider_track_left + int(controller.slider_value * slider_track_width)
    draw.rectangle([(thumb_x - 3, slider_y - 2), 
                    (thumb_x + 3, slider_y + 10)], 
                   fill=0)
    
    # Slider adjustment buttons
    button_y = slider_y + 20
    
    # Minus button
    draw.rectangle([(10, button_y), (35, button_y + 25)], outline=0, width=1)
    draw.text((18, button_y + 6), "-", font=font15, fill=0)
    
    # Plus button
    draw.rectangle([(87, button_y), (112, button_y + 25)], outline=0, width=1)
    draw.text((94, button_y + 6), "+", font=font15, fill=0)
    
    # Percentage display in middle
    draw.text((45, button_y + 8), value_text, font=font12, fill=0)
    
    # --- Bottom Info ---
    draw.line([(0, 175), (122, 175)], fill=0, width=1)
    draw.text((5, 180), "OSC: 127.0.0.1:7000", font=font12, fill=128)
    
    # Exit button at bottom
    draw.rectangle([(30, 200), (92, 225)], outline=0, width=2)
    draw.text((45, 207), "EXIT", font=font15, fill=0)


def handle_touch(touch_x, touch_y, controller):
    """Handle touch events"""
    logging.info(f"Touch detected at: ({touch_x}, {touch_y})")
    
    # Toggle 1 button (5, 55, 60, 85)
    if 5 <= touch_x <= 60 and 55 <= touch_y <= 85:
        controller.toggle_button1()
        return True
    
    # Toggle 2 button (65, 55, 120, 85)
    elif 65 <= touch_x <= 120 and 55 <= touch_y <= 85:
        controller.toggle_button2()
        return True
    
    # Slider minus button (10, button_y, 35, button_y+25)
    # button_y = 133
    elif 10 <= touch_x <= 35 and 133 <= touch_y <= 158:
        controller.adjust_slider(-0.1)
        return True
    
    # Slider plus button (87, button_y, 112, button_y+25)
    elif 87 <= touch_x <= 112 and 133 <= touch_y <= 158:
        controller.adjust_slider(0.1)
        return True
    
    # Exit button (30, 200, 92, 225)
    elif 30 <= touch_x <= 92 and 200 <= touch_y <= 225:
        logging.info("Exit button pressed")
        return "exit"
    
    return False


def main():
    """Main application loop"""
    logging.info("Schema Controller Starting...")
    
    try:
        # Initialize hardware
        epd = epd2in13_V4.EPD_2in13_V4_Portrait()
        gt = gt1151.GT1151()
        GT_Dev = gt1151.GT_Development()
        GT_Old = gt1151.GT_Development()
        
        logging.info("Initializing display...")
        epd.init()
        gt.GT_Init()
        
        # Load fonts
        try:
            font24 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 24)
            font18 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 18)
            font15 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 15)
            font12 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 12)
        except:
            logging.warning("Using default font")
            font24 = ImageFont.load_default()
            font18 = ImageFont.load_default()
            font15 = ImageFont.load_default()
            font12 = ImageFont.load_default()
        
        fonts = (font24, font18, font15, font12)
        
        # Initialize controller
        controller = SchemaController()
        
        # Create image buffer
        image = Image.new('1', (122, 250), 255)
        draw = ImageDraw.Draw(image)
        
        # Initial draw
        draw_ui(image, draw, fonts, controller)
        epd.display(epd.getbuffer(image))
        
        logging.info("Entering main loop...")
        
        last_update_time = time.time()
        update_interval = 1.0  # Update display every second
        needs_redraw = False
        
        # Main loop
        while True:
            # Read touch input
            gt.GT_Scan(GT_Dev, GT_Old)
            
            if GT_Dev.Touch == 1:
                # Convert hardware coordinates to screen coordinates
                # Hardware: GT_Dev.X[0] = Y position, GT_Dev.Y[0] = X position
                screen_x = 250 - GT_Dev.Y[0]  # X: 0=left, 250=right
                screen_y = GT_Dev.X[0]  # Y: 0=top, 122=bottom
                
                # Handle touch
                result = handle_touch(screen_y, screen_x, controller)
                
                if result == "exit":
                    break
                elif result:
                    needs_redraw = True
                
                # Debounce
                time.sleep(0.2)
            
            # Periodic display update
            current_time = time.time()
            if needs_redraw or (current_time - last_update_time >= update_interval):
                draw_ui(image, draw, fonts, controller)
                epd.display(epd.getbuffer(image))
                last_update_time = current_time
                needs_redraw = False
            
            time.sleep(0.05)  # 50ms loop delay
        
        # Cleanup
        logging.info("Shutting down...")
        epd.Clear()
        epd.sleep()
        epd.Dev_exit()
        
    except KeyboardInterrupt:
        logging.info("Keyboard interrupt - shutting down...")
        epd.Clear()
        epd.sleep()
        epd.Dev_exit()
    except Exception as e:
        logging.error(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
