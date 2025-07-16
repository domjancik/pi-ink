#!/usr/bin/python
# -*- coding:utf-8 -*-
import sys
import os
import time
import logging
import threading
from PIL import Image, ImageDraw, ImageFont
import traceback
from datetime import datetime, timedelta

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

class PomodoroTimer:
    def __init__(self):
        self.work_duration = 25 * 60  # 25 minutes in seconds
        self.short_break_duration = 5 * 60  # 5 minutes in seconds
        self.long_break_duration = 15 * 60  # 15 minutes in seconds
        self.pomodoros_until_long_break = 4
        
        self.current_state = "ready"  # ready, working, short_break, long_break
        self.time_remaining = 0
        self.pomodoros_completed = 0
        self.start_time = None
        self.is_running = False
        
    def start_work_session(self):
        """Start a work session"""
        self.current_state = "working"
        self.time_remaining = self.work_duration
        self.start_time = datetime.now()
        self.is_running = True
        logging.info("Work session started")
        
    def start_break_session(self):
        """Start appropriate break session"""
        if (self.pomodoros_completed + 1) % self.pomodoros_until_long_break == 0:
            self.current_state = "long_break"
            self.time_remaining = self.long_break_duration
            logging.info("Long break started")
        else:
            self.current_state = "short_break"
            self.time_remaining = self.short_break_duration
            logging.info("Short break started")
        
        self.start_time = datetime.now()
        self.is_running = True
        
    def pause_resume(self):
        """Toggle pause/resume"""
        self.is_running = not self.is_running
        if self.is_running:
            logging.info("Timer resumed")
        else:
            logging.info("Timer paused")
            
    def reset(self):
        """Reset timer to ready state"""
        self.current_state = "ready"
        self.time_remaining = 0
        self.is_running = False
        logging.info("Timer reset")
        
    def skip_session(self):
        """Skip current session"""
        if self.current_state == "working":
            self.pomodoros_completed += 1
            self.start_break_session()
        elif self.current_state in ["short_break", "long_break"]:
            self.current_state = "ready"
            self.is_running = False
            
    def update(self):
        """Update timer state"""
        if self.is_running and self.time_remaining > 0:
            self.time_remaining -= 1
            
            # Check if session completed
            if self.time_remaining <= 0:
                if self.current_state == "working":
                    self.pomodoros_completed += 1
                    self.start_break_session()
                elif self.current_state in ["short_break", "long_break"]:
                    self.current_state = "ready"
                    self.is_running = False
                    
    def get_time_display(self):
        """Get formatted time display"""
        if self.current_state == "ready":
            return "25:00"
        
        minutes = self.time_remaining // 60
        seconds = self.time_remaining % 60
        return f"{minutes:02d}:{seconds:02d}"
        
    def get_state_display(self):
        """Get current state display text"""
        state_map = {
            "ready": "Ready to Focus",
            "working": "Work Session",
            "short_break": "Short Break",
            "long_break": "Long Break"
        }
        return state_map.get(self.current_state, "Unknown")
        
    def get_progress_info(self):
        """Get progress information"""
        return f"Pomodoros: {self.pomodoros_completed}"

def pthread_irq():
    """Touch interrupt handler thread"""
    print("pthread running")
    while flag_t == 1:
        if(gt.digital_read(gt.INT) == 0):
            GT_Dev.Touch = 1
        else:
            GT_Dev.Touch = 0
    print("thread:exit")

def draw_main_screen(image, draw, font24, font18, font15, timer):
    """Draw the main pomodoro screen"""
    # Clear the image
    draw.rectangle([(0, 0), (122, 250)], fill=255)
    
    # Title
    draw.text((20, 10), "Pomodoro", font=font18, fill=0)
    
    # Time display (large)
    time_text = timer.get_time_display()
    draw.text((25, 40), time_text, font=font24, fill=0)
    
    # State display
    state_text = timer.get_state_display()
    draw.text((10, 75), state_text, font=font15, fill=0)
    
    # Progress info
    progress_text = timer.get_progress_info()
    draw.text((10, 95), progress_text, font=font15, fill=0)
    
    # Buttons based on current state
    if timer.current_state == "ready":
        # Start button
        draw.rectangle([(10, 120), (112, 150)], outline=0, width=2)
        draw.text((35, 130), "Start Work", font=font15, fill=0)
        
        # Reset button
        draw.rectangle([(10, 160), (112, 190)], outline=0, width=2)
        draw.text((45, 170), "Reset", font=font15, fill=0)
        
    else:
        # Pause/Resume button
        pause_text = "Resume" if not timer.is_running else "Pause"
        draw.rectangle([(10, 120), (112, 150)], outline=0, width=2)
        draw.text((40, 130), pause_text, font=font15, fill=0)
        
        # Skip button
        draw.rectangle([(10, 160), (112, 190)], outline=0, width=2)
        draw.text((45, 170), "Skip", font=font15, fill=0)
        
        # Reset button
        draw.rectangle([(10, 200), (112, 230)], outline=0, width=2)
        draw.text((45, 210), "Reset", font=font15, fill=0)

def draw_celebration_screen(image, draw, font24, font15, timer):
    """Draw celebration screen for completed pomodoro"""
    # Clear the image
    draw.rectangle([(0, 0), (122, 250)], fill=255)
    
    # Celebration message
    draw.text((15, 30), "Great Job!", font=font24, fill=0)
    draw.text((10, 60), "Pomodoro", font=font15, fill=0)
    draw.text((10, 75), "Complete!", font=font15, fill=0)
    
    # Progress
    progress_text = timer.get_progress_info()
    draw.text((10, 100), progress_text, font=font15, fill=0)
    
    # Next session info
    next_session = "Long Break" if (timer.pomodoros_completed % timer.pomodoros_until_long_break == 0) else "Short Break"
    draw.text((10, 120), f"Next: {next_session}", font=font15, fill=0)
    
    # Continue button
    draw.rectangle([(10, 160), (112, 190)], outline=0, width=2)
    draw.text((35, 170), "Continue", font=font15, fill=0)

try:
    logging.info("Pomodoro Timer Starting...")
    
    # Initialize hardware
    epd = epd2in13_V4.EPD()
    gt = gt1151.GT1151()
    GT_Dev = gt1151.GT_Development()
    GT_Old = gt1151.GT_Development()
    
    # Initialize pomodoro timer
    pomodoro = PomodoroTimer()
    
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
        font18 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 18)
        font24 = ImageFont.truetype(os.path.join(fontdir, 'Font.ttc'), 24)
    except:
        # Fallback to default font if Font.ttc is not available
        font15 = ImageFont.load_default()
        font18 = ImageFont.load_default()
        font24 = ImageFont.load_default()
    
    # Create image and drawing context
    image = Image.new('1', (epd.height, epd.width), 255)
    draw = ImageDraw.Draw(image)
    
    # Initialize display
    draw_main_screen(image, draw, font24, font18, font15, pomodoro)
    
    epd.displayPartBaseImage(epd.getbuffer(image))
    epd.init(epd.PART_UPDATE)
    
    # Main loop variables
    i = j = k = ReFlag = SelfFlag = 0
    last_update = time.time()
    show_celebration = False
    celebration_start_time = 0
    
    logging.info("Pomodoro Timer ready. Touch the screen to interact.")
    
    while True:
        current_time = time.time()
        
        # Update timer every second
        if current_time - last_update >= 1.0:
            old_time_remaining = pomodoro.time_remaining
            old_state = pomodoro.current_state
            
            pomodoro.update()
            last_update = current_time
            
            # Check if we need to show celebration
            if (old_state == "working" and pomodoro.current_state == "short_break") or \
               (old_state == "working" and pomodoro.current_state == "long_break"):
                show_celebration = True
                celebration_start_time = current_time
            
            # Redraw if time changed or state changed
            if old_time_remaining != pomodoro.time_remaining or old_state != pomodoro.current_state:
                if show_celebration:
                    draw_celebration_screen(image, draw, font24, font15, pomodoro)
                else:
                    draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                ReFlag = 1
        
        # Hide celebration after 3 seconds
        if show_celebration and current_time - celebration_start_time > 3.0:
            show_celebration = False
            draw_main_screen(image, draw, font24, font18, font15, pomodoro)
            ReFlag = 1
        
        # Handle display refresh logic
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
            
            if not show_celebration and ReFlag == 0:
                if pomodoro.current_state == "ready":
                    # Start Work button
                    if (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                        GT_Dev.Y[0] > 120 and GT_Dev.Y[0] < 150):
                        print("Start Work button pressed!")
                        pomodoro.start_work_session()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                    
                    # Reset button
                    elif (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                          GT_Dev.Y[0] > 160 and GT_Dev.Y[0] < 190):
                        print("Reset button pressed!")
                        pomodoro.reset()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                        
                else:  # Timer is running or paused
                    # Pause/Resume button
                    if (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                        GT_Dev.Y[0] > 120 and GT_Dev.Y[0] < 150):
                        print("Pause/Resume button pressed!")
                        pomodoro.pause_resume()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                    
                    # Skip button
                    elif (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                          GT_Dev.Y[0] > 160 and GT_Dev.Y[0] < 190):
                        print("Skip button pressed!")
                        pomodoro.skip_session()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                    
                    # Reset button
                    elif (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                          GT_Dev.Y[0] > 200 and GT_Dev.Y[0] < 230):
                        print("Reset button pressed!")
                        pomodoro.reset()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                        
            elif show_celebration:
                # Continue button during celebration
                if (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                    GT_Dev.Y[0] > 160 and GT_Dev.Y[0] < 190):
                    print("Continue button pressed!")
                    show_celebration = False
                    draw_main_screen(image, draw, font24, font18, font15, pomodoro)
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
    print("Pomodoro Timer shutting down...")
