#!/usr/bin/python
# -*- coding:utf-8 -*-
# APP_META: Pomodoro Timer (Circular) - Touch-responsive timer with circular progress and display timeout recovery
import sys
import os
import time
import logging
import threading
import math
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

logging.basicConfig(level=logging.INFO)
flag_t = 1

class PomodoroTimer:
    def __init__(self):
        self.work_duration = 25 * 60  # 25 minutes in seconds
        self.short_break_duration = 5 * 60  # 5 minutes in seconds
        self.long_break_duration = 15 * 60  # 15 minutes in seconds
        self.pomodoros_until_long_break = 4
        
        self.current_state = "ready"  # ready, working, short_break, long_break
        self.time_remaining = 0
        self.total_duration = 0  # For progress calculation
        self.pomodoros_completed = 0
        self.start_time = None
        self.is_running = False
        
    def start_work_session(self):
        """Start a work session"""
        self.current_state = "working"
        self.time_remaining = self.work_duration
        self.total_duration = self.work_duration
        self.start_time = datetime.now()
        self.is_running = True
        logging.info("Work session started")
        
    def start_break_session(self):
        """Start appropriate break session"""
        if (self.pomodoros_completed + 1) % self.pomodoros_until_long_break == 0:
            self.current_state = "long_break"
            self.time_remaining = self.long_break_duration
            self.total_duration = self.long_break_duration
            logging.info("Long break started")
        else:
            self.current_state = "short_break"
            self.time_remaining = self.short_break_duration
            self.total_duration = self.short_break_duration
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
        self.total_duration = 0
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
    
    def get_progress_ratio(self):
        """Get progress ratio for circular indicator (0.0 to 1.0)"""
        if self.current_state == "ready" or self.total_duration == 0:
            return 1.0
        return self.time_remaining / self.total_duration

def draw_circular_progress(draw, center_x, center_y, radius, progress_ratio, inner_radius=None):
    """Draw a circular progress indicator that empties out as time passes"""
    if inner_radius is None:
        inner_radius = radius - 8
    
    # Draw outer circle border
    draw.ellipse([center_x - radius, center_y - radius, 
                  center_x + radius, center_y + radius], 
                 outline=0, width=2)
    
    # Draw inner circle border
    draw.ellipse([center_x - inner_radius, center_y - inner_radius, 
                  center_x + inner_radius, center_y + inner_radius], 
                 outline=0, width=1)
    
    # Calculate the angle for the progress (starting from top, going clockwise)
    # Full circle is 360 degrees, we want to show remaining time
    start_angle = -90  # Start from top
    end_angle = start_angle + (360 * progress_ratio)
    
    # Draw the filled arc for remaining time
    if progress_ratio > 0:
        # For PIL, we need to draw a filled arc
        # Create a temporary image for the arc
        temp_img = Image.new('L', (radius * 2 + 10, radius * 2 + 10), 255)
        temp_draw = ImageDraw.Draw(temp_img)
        
        # Draw filled circle
        temp_draw.ellipse([5, 5, radius * 2 + 5, radius * 2 + 5], fill=0)
        
        # Draw the "empty" part (the part that represents elapsed time)
        if progress_ratio < 1.0:
            # Calculate the pie slice to remove
            empty_angle = 360 * (1 - progress_ratio)
            temp_draw.pieslice([5, 5, radius * 2 + 5, radius * 2 + 5], 
                              start=start_angle, end=start_angle + empty_angle, 
                              fill=255)
        
        # Draw inner circle (hollow)
        temp_draw.ellipse([5 + (radius - inner_radius), 5 + (radius - inner_radius), 
                          radius * 2 + 5 - (radius - inner_radius), 
                          radius * 2 + 5 - (radius - inner_radius)], fill=255)
        
        # Paste the temporary image onto the main image
        # Convert temp_img to match the main image mode
        temp_img = temp_img.convert('1')
        
        # Calculate position to paste
        paste_x = center_x - radius - 5
        paste_y = center_y - radius - 5
        
        # Create a mask for the paste operation
        mask = temp_img.copy()
        
        # Get the main image from the draw object
        main_img = draw.im
        main_img.paste(temp_img, (paste_x, paste_y), mask)

def draw_simple_circular_progress(draw, center_x, center_y, radius, progress_ratio):
    """Simplified circular progress using basic shapes"""
    # Draw outer circle
    draw.ellipse([center_x - radius, center_y - radius, 
                  center_x + radius, center_y + radius], 
                 outline=0, width=2)
    
    # Draw inner circle
    inner_radius = radius - 6
    draw.ellipse([center_x - inner_radius, center_y - inner_radius, 
                  center_x + inner_radius, center_y + inner_radius], 
                 outline=0, width=1)
    
    # Draw progress using filled arcs
    if progress_ratio > 0:
        # Calculate angle (0 to 360 degrees)
        angle = int(360 * progress_ratio)
        
        # Draw filled pie slice for remaining time
        draw.pieslice([center_x - radius + 1, center_y - radius + 1, 
                      center_x + radius - 1, center_y + radius - 1], 
                     start=270, end=270 + angle, fill=0)
        
        # Draw inner white circle to create ring effect
        draw.ellipse([center_x - inner_radius + 1, center_y - inner_radius + 1, 
                      center_x + inner_radius - 1, center_y + inner_radius - 1], 
                     fill=255)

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
    """Draw the main pomodoro screen with larger circular progress and thin button lines at bottom"""
    # Clear the image (actual dimensions are 250x122)
    draw.rectangle([(0, 0), (250, 122)], fill=255)
    
    # Screen dimensions and margins
    screen_width = 250
    screen_height = 122
    screen_center_x = screen_width // 2
    
    # Title at top
    title_text = "Pomodoro"
    title_width = draw.textlength(title_text, font=font18)
    title_x = screen_center_x - title_width // 2
    draw.text((title_x, 5), title_text, font=font18, fill=0)
    
    # Larger circular progress indicator
    center_x, center_y = screen_center_x, 50
    radius = 35  # Much larger radius now that buttons are smaller
    progress_ratio = timer.get_progress_ratio()
    
    draw_simple_circular_progress(draw, center_x, center_y, radius, progress_ratio)
    
    # Time display in the center of the circle
    time_text = timer.get_time_display()
    text_width = draw.textlength(time_text, font=font18)
    text_x = center_x - text_width // 2
    text_y = center_y - 9
    draw.text((text_x, text_y), time_text, font=font18, fill=0)
    
    # State and progress info below the circle
    state_text = timer.get_state_display()
    state_abbreviations = {
        "Ready to Focus": "Ready",
        "Work Session": "Working",
        "Short Break": "Break",
        "Long Break": "Long Break"
    }
    state_text = state_abbreviations.get(state_text, state_text)
    
    # Combine state and progress info
    info_text = f"{state_text} • #{timer.pomodoros_completed}"
    info_width = draw.textlength(info_text, font=font15)
    info_x = screen_center_x - info_width // 2
    draw.text((info_x, 90), info_text, font=font15, fill=0)
    
    # Thin button lines at the bottom - just visual indicators
    button_line_y = screen_height - 4  # 2px gap from bottom (122 - 2 - 2 = 118)
    button_line_height = 2
    
    if timer.current_state == "ready":
        # Two button areas: Start (left half) and Reset (right half)
        mid_x = screen_width // 2
        
        # Start button area (left half) - draw line
        draw.rectangle([(5, button_line_y), (mid_x - 2, button_line_y + button_line_height)], fill=0)
        start_text = "START"
        start_text_width = draw.textlength(start_text, font=font15)
        start_text_x = (mid_x // 2) - (start_text_width // 2)
        draw.text((start_text_x, 105), start_text, font=font15, fill=0)
        
        # Reset button area (right half) - draw line  
        draw.rectangle([(mid_x + 2, button_line_y), (screen_width - 5, button_line_y + button_line_height)], fill=0)
        reset_text = "RESET"
        reset_text_width = draw.textlength(reset_text, font=font15)
        reset_text_x = mid_x + (mid_x // 2) - (reset_text_width // 2)
        draw.text((reset_text_x, 105), reset_text, font=font15, fill=0)
        
    else:
        # Three button areas: Pause/Resume, Skip, Reset
        third_x = screen_width // 3
        
        # Pause/Resume button area (left third)
        draw.rectangle([(5, button_line_y), (third_x - 2, button_line_y + button_line_height)], fill=0)
        pause_text = "RESUME" if not timer.is_running else "PAUSE"
        pause_text_width = draw.textlength(pause_text, font=font15)
        pause_text_x = (third_x // 2) - (pause_text_width // 2)
        draw.text((pause_text_x, 105), pause_text, font=font15, fill=0)
        
        # Skip button area (middle third)
        draw.rectangle([(third_x + 2, button_line_y), (2 * third_x - 2, button_line_y + button_line_height)], fill=0)
        skip_text = "SKIP"
        skip_text_width = draw.textlength(skip_text, font=font15)
        skip_text_x = third_x + (third_x // 2) - (skip_text_width // 2)
        draw.text((skip_text_x, 105), skip_text, font=font15, fill=0)
        
        # Reset button area (right third)
        draw.rectangle([(2 * third_x + 2, button_line_y), (screen_width - 5, button_line_y + button_line_height)], fill=0)
        reset_text = "RESET"
        reset_text_width = draw.textlength(reset_text, font=font15)
        reset_text_x = 2 * third_x + (third_x // 2) - (reset_text_width // 2)
        draw.text((reset_text_x, 105), reset_text, font=font15, fill=0)

def draw_celebration_screen(image, draw, font24, font15, timer):
    """Draw celebration screen for completed pomodoro"""
    # Clear the image
    draw.rectangle([(0, 0), (122, 250)], fill=255)
    
    # Celebration message
    great_text = "Great Job!"
    great_width = draw.textlength(great_text, font=font24)
    great_x = 61 - great_width // 2
    draw.text((great_x, 30), great_text, font=font24, fill=0)
    
    complete_text = "Pomodoro Complete!"
    complete_width = draw.textlength(complete_text, font=font15)
    complete_x = 61 - complete_width // 2
    draw.text((complete_x, 60), complete_text, font=font15, fill=0)
    
    # Progress
    progress_text = timer.get_progress_info()
    progress_width = draw.textlength(progress_text, font=font15)
    progress_x = 61 - progress_width // 2
    draw.text((progress_x, 90), progress_text, font=font15, fill=0)
    
    # Next session info
    next_session = "Long Break" if (timer.pomodoros_completed % timer.pomodoros_until_long_break == 0) else "Short Break"
    next_text = f"Next: {next_session}"
    next_width = draw.textlength(next_text, font=font15)
    next_x = 61 - next_width // 2
    draw.text((next_x, 110), next_text, font=font15, fill=0)
    
    # Continue button
    draw.rectangle([(10, 150), (112, 180)], outline=0, width=2)
    continue_text = "Continue"
    continue_width = draw.textlength(continue_text, font=font15)
    continue_x = 61 - continue_width // 2
    draw.text((continue_x, 160), continue_text, font=font15, fill=0)

try:
    logging.info("Pomodoro Timer (Circular) Starting...")
    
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
    display_timeout_count = 0
    last_display_operation = time.time()
    
    logging.info("Pomodoro Timer (Circular) ready. Touch the screen to interact.")
    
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
            try:
                # Try partial refresh first
                epd.displayPartial_Wait(epd.getbuffer(image))
                display_timeout_count = 0
                print("*** Draw Refresh ***")
            except Exception as e:
                logging.warning(f"Display refresh failed: {e}")
                display_timeout_count += 1
                
                # If we've had multiple failures, force a full refresh
                if display_timeout_count >= 3:
                    try:
                        logging.info("Forcing full display refresh after timeouts")
                        epd.init(epd.FULL_UPDATE)
                        epd.displayPartBaseImage(epd.getbuffer(image))
                        epd.init(epd.PART_UPDATE)
                        display_timeout_count = 0
                        print("*** Full Refresh Recovery ***")
                    except Exception as e2:
                        logging.error(f"Full refresh also failed: {e2}")
                        # Reset display completely
                        try:
                            epd.Dev_exit()
                            time.sleep(1)
                            epd = epd2in13_V4.EPD()
                            epd.init(epd.FULL_UPDATE)
                            epd.displayPartBaseImage(epd.getbuffer(image))
                            epd.init(epd.PART_UPDATE)
                            display_timeout_count = 0
                            print("*** Display Hardware Reset ***")
                        except Exception as e3:
                            logging.error(f"Hardware reset failed: {e3}")
                            # At this point, we might need to restart the app
                            break
            
            i = 0
            k = 0
            j += 1
            ReFlag = 0
            last_display_operation = current_time
        elif k > 50000 and i > 0:
            epd.displayPartial(epd.getbuffer(image))
            i = 0
            k = 0
            j += 1
            print("*** Overtime Refresh ***")
        elif j > 5000 or SelfFlag:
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
            
            # Reduced logging - only show touch coordinates in debug mode
            if logging.getLogger().level == logging.DEBUG:
                print(f"Touch at ({GT_Dev.X[0]}, {GT_Dev.Y[0]})")
            
            if not show_celebration and ReFlag == 0:
                # Touch coordinate handling based on actual readouts:
                # GT_Dev.X[0] is Y position (top to bottom, 0-122)
                # GT_Dev.Y[0] is X position (left to right, 0-250)
                # Screen dimensions: 250x122
                
                # Extract actual screen coordinates
                touch_x = GT_Dev.Y[0]  # X position (0=left, 250=right)
                touch_y = GT_Dev.X[0]  # Y position (0=top, 122=bottom)
                
                print(f"Touch at screen coordinates: X={touch_x}, Y={touch_y}")
                
                if pomodoro.current_state == "ready":
                    # Two button areas based on X coordinate:
                    # Start: X < 125 (left half)
                    # Reset: X >= 125 (right half)
                    
                    if touch_x >= 125:
                        print("START button pressed!")
                        pomodoro.start_work_session()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                    else:
                        print("RESET button pressed!")
                        pomodoro.reset()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                        
                else:  # Timer is running or paused
                    # Three button areas based on X coordinate:
                    # Pause/Resume: X >= 167 (right third) - based on readout Y=209
                    # Skip: X 84-166 (middle third) - based on readout Y=125  
                    # Reset: X < 84 (left third) - based on readout Y=35
                    
                    if touch_x >= 167:
                        print("PAUSE/RESUME button pressed!")
                        pomodoro.pause_resume()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                    elif touch_x >= 84:
                        print("SKIP button pressed!")
                        pomodoro.skip_session()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                    else:
                        print("RESET button pressed!")
                        pomodoro.reset()
                        draw_main_screen(image, draw, font24, font18, font15, pomodoro)
                        ReFlag = 1
                        
            elif show_celebration:
                # Continue button during celebration
                if (GT_Dev.X[0] > 10 and GT_Dev.X[0] < 112 and 
                    GT_Dev.Y[0] > 150 and GT_Dev.Y[0] < 180):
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
    print("Pomodoro Timer (Circular) shutting down...")
