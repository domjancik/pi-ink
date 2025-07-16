#!/usr/bin/python
# -*- coding:utf-8 -*-
import sys
import os
import requests
import json
import time
import logging
import threading
from PIL import Image, ImageDraw, ImageFont
import traceback

# Setup paths similar to the original code
picdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'pic/2in13')
fontdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'pic')
libdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'lib')
if os.path.exists(libdir):
    sys.path.append(libdir)

from TP_lib import gt1151
from TP_lib import epd2in13_V4

logging.basicConfig(level=logging.DEBUG)
flag_t = 1

class TicketingSystem:
    def __init__(self):
        self.current_number = 0
        self.processing_numbers = []
        self.test_server_url = "http://httpbin.org/post"  # Test server for API calls
        
    def take_number(self):
        """Generate a new ticket number and make API call"""
        self.current_number += 1
        
        # Make API call to test server
        try:
            payload = {
                "action": "take_number",
                "number": self.current_number,
                "timestamp": time.time()
            }
            
            response = requests.post(self.test_server_url, json=payload, timeout=5)
            logging.info(f"API Response: {response.status_code}")
            
            # Add to processing list
            self.processing_numbers.append(self.current_number)
            
            return self.current_number
            
        except requests.exceptions.RequestException as e:
            logging.error(f"API call failed: {e}")
            return self.current_number
    
    def get_processing_numbers(self):
        """Return list of numbers currently being processed"""
        return self.processing_numbers.copy()

def pthread_irq():
    """Touch interrupt handler thread"""
    print("pthread running")
    while flag_t == 1:
        if(gt.digital_read(gt.INT) == 0):
            GT_Dev.Touch = 1
        else:
            GT_Dev.Touch = 0
    print("thread:exit")

def draw_main_screen(image, draw, font24, font15):
    """Draw the main ticketing screen"""
    # Clear the image
    draw.rectangle([(0, 0), (122, 250)], fill=255)
    
    # Title
    draw.text((10, 20), "Ticket System", font=font24, fill=0)
    
    # Take Number Button
    draw.rectangle([(20, 80), (102, 120)], outline=0, width=2)
    draw.text((25, 90), "Take Number", font=font15, fill=0)
    
    # Processing list title
    draw.text((10, 140), "Processing:", font=font15, fill=0)

def draw_number_screen(image, draw, font24, font15, number):
    """Draw screen showing the taken number"""
    # Clear the image
    draw.rectangle([(0, 0), (122, 250)], fill=255)
    
    # Title
    draw.text((10, 20), "Your Number:", font=font15, fill=0)
    
    # Large number display
    draw.text((45, 60), str(number), font=font24, fill=0)
    
    # Back button
    draw.rectangle([(20, 150), (102, 190)], outline=0, width=2)
    draw.text((40, 160), "Back", font=font15, fill=0)

def draw_processing_list(image, draw, font15, processing_numbers):
    """Draw the list of processing numbers"""
    y_offset = 160
    for i, num in enumerate(processing_numbers[-5:]):  # Show last 5 numbers
        if y_offset < 240:
            draw.text((15, y_offset), f"#{num}", font=font15, fill=0)
            y_offset += 15

try:
    logging.info("Ticketing System Starting...")
    
    # Initialize hardware
    epd = epd2in13_V4.EPD()
    gt = gt1151.GT1151()
    GT_Dev = gt1151.GT_Development()
    GT_Old = gt1151.GT_Development()
    
    # Initialize ticketing system
    ticket_system = TicketingSystem()
    
    logging.info("Initializing display and touch...")
    epd.init(epd.FULL_UPDATE)
    gt.GT_Init()
    epd.Clear(0xFF)
    
    # Start touch interrupt thread
    t = threading.Thread(target=pthread_irq)
    t.setDaemon(True)
    t.start()
    
    # Load fonts
    try:
        font15 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 15)
        font24 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 24)
    except:
        # Fallback to default font if Font.ttc is not available
        font15 = ImageFont.load_default()
        font24 = ImageFont.load_default()
    
    # Create image and drawing context
    image = Image.new('1', (epd.height, epd.width), 255)
    draw = ImageDraw.Draw(image)
    
    # Initialize display
    draw_main_screen(image, draw, font24, font15)
    draw_processing_list(image, draw, font15, ticket_system.get_processing_numbers())
    
    epd.displayPartBaseImage(epd.getbuffer(image))
    epd.init(epd.PART_UPDATE)
    
    # Main loop variables
    i = j = k = ReFlag = SelfFlag = 0
    current_screen = "main"  # "main" or "number"
    displayed_number = 0
    
    logging.info("System ready. Touch the screen to interact.")
    
    while True:
        # Handle display refresh logic (from original code)
        if i > 12 or ReFlag == 1:
            epd.displayPartial_Wait(epd.getbuffer(image))
            i = 0
            k = 0
            j += 1
            ReFlag = 0
            print("*** Draw Refresh ***")
        elif k > 50000 and i > 0:
            epd.displayPartial(epd.getbuffer(image))
            i = 0
            k = 0
            j += 1
            print("*** Overtime Refresh ***")
        elif j > 50 or SelfFlag:
            SelfFlag = 0
            j = 0
            epd.init(epd.FULL_UPDATE)
            epd.displayPartBaseImage(epd.getbuffer(image))
            epd.init(epd.PART_UPDATE)
            print("--- Self Refresh ---")
        else:
            k += 1
            
        # Read touch input
        gt.GT_Scan(GT_Dev, GT_Old)
        if (GT_Old.X[0] == GT_Dev.X[0] and GT_Old.Y[0] == GT_Dev.Y[0] and GT_Old.S[0] == GT_Dev.S[0]):
            continue
            
        if GT_Dev.TouchpointFlag:
            i += 1
            GT_Dev.TouchpointFlag = 0
            
            print(f"Touch detected at ({GT_Dev.X[0]}, {GT_Dev.Y[0]})")
            
            if current_screen == "main" and ReFlag == 0:
                # Check if "Take Number" button was pressed
                if (GT_Dev.X[0] > 20 and GT_Dev.X[0] < 102 and 
                    GT_Dev.Y[0] > 80 and GT_Dev.Y[0] < 120):
                    
                    print("Take Number button pressed!")
                    
                    # Take a number
                    new_number = ticket_system.take_number()
                    displayed_number = new_number
                    
                    # Switch to number display screen
                    current_screen = "number"
                    draw_number_screen(image, draw, font24, font15, new_number)
                    ReFlag = 1
                    
                    logging.info(f"Number {new_number} taken and API call made")
                    
            elif current_screen == "number" and ReFlag == 0:
                # Check if "Back" button was pressed
                if (GT_Dev.X[0] > 20 and GT_Dev.X[0] < 102 and 
                    GT_Dev.Y[0] > 150 and GT_Dev.Y[0] < 190):
                    
                    print("Back button pressed!")
                    
                    # Switch back to main screen
                    current_screen = "main"
                    draw_main_screen(image, draw, font24, font15)
                    draw_processing_list(image, draw, font15, ticket_system.get_processing_numbers())
                    ReFlag = 1
        
        # Small delay to prevent excessive CPU usage
        time.sleep(0.01)

except IOError as e:
    logging.error(f"IO Error: {e}")
    
except KeyboardInterrupt:
    logging.info("Program interrupted by user")
    
except Exception as e:
    logging.error(f"Unexpected error: {e}")
    traceback.print_exc()
    
finally:
    # Clean up
    flag_t = 0
    if 'epd' in locals():
        epd.sleep()
    time.sleep(2)
    if 't' in locals():
        t.join()
    if 'epd' in locals():
        epd.Dev_exit()
    print("Ticketing system shutting down...")
