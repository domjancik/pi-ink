#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
E-Ink UI Library
================

A minimalistic UI framework for building touch-enabled E-Ink applications.
Designed for the Waveshare 2.13inch Touch e-Paper Display (250x122px).

Key Features:
- Button management with touch detection
- Drawing utilities and components
- Display refresh management with timeout handling
- Font management
- State-based UI management

Hardware Coordinate Mapping:
- GT_Dev.X[0] = Y position (0=top, 122=bottom)
- GT_Dev.Y[0] = X position (0=right, 250=left)
- Display dimensions: 250x122 pixels
"""

import sys
import os
import time
import logging
import threading
import math
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime, timedelta
from typing import List, Tuple, Callable, Optional, Dict, Any
from dataclasses import dataclass
from abc import ABC, abstractmethod

# Hardware imports (assumed to be available in the target environment)
try:
    # Setup paths similar to the original code
    libdir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'lib')
    if os.path.exists(libdir):
        sys.path.append(libdir)
    
    from TP_lib import gt1151, epd2in13_V4
except ImportError as e:
    # Mock for development/testing
    print(f"Hardware import failed: {e}")
    class MockHardware:
        def __init__(self):
            pass
        def __getattr__(self, name):
            return lambda *args, **kwargs: None
    
    gt1151 = MockHardware()
    epd2in13_V4 = MockHardware()

# Constants
DISPLAY_WIDTH = 250
DISPLAY_HEIGHT = 122

@dataclass
class TouchEvent:
    """Represents a touch event with screen coordinates"""
    x: int  # 0=left, 250=right
    y: int  # 0=top, 122=bottom
    raw_x: int  # Original GT_Dev.X[0] value
    raw_y: int  # Original GT_Dev.Y[0] value

@dataclass
class Rect:
    """Rectangle definition for UI elements"""
    x: int
    y: int
    width: int
    height: int
    
    def contains_point(self, x: int, y: int) -> bool:
        """Check if point is inside rectangle"""
        return (self.x <= x <= self.x + self.width and 
                self.y <= y <= self.y + self.height)
    
    @property
    def center_x(self) -> int:
        return self.x + self.width // 2
    
    @property
    def center_y(self) -> int:
        return self.y + self.height // 2

class Button:
    """UI Button component with touch detection"""
    
    def __init__(self, rect: Rect, text: str, action: Callable[[], None], 
                 font_size: int = 15, enabled: bool = True):
        self.rect = rect
        self.text = text
        self.action = action
        self.font_size = font_size
        self.enabled = enabled
        self.visible = True
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch event, return True if consumed"""
        if not self.enabled or not self.visible:
            return False
        
        if self.rect.contains_point(touch.x, touch.y):
            self.action()
            return True
        
        return False
    
    def draw(self, draw: ImageDraw.Draw, font: ImageFont.ImageFont):
        """Draw the button"""
        if not self.visible:
            return
        
        # Draw button border
        color = 0 if self.enabled else 128
        draw.rectangle(
            [(self.rect.x, self.rect.y), 
             (self.rect.x + self.rect.width, self.rect.y + self.rect.height)],
            outline=color, width=1
        )
        
        # Draw text centered in button
        text_width = draw.textlength(self.text, font=font)
        text_height = font.size
        text_x = self.rect.center_x - text_width // 2
        text_y = self.rect.center_y - text_height // 2
        
        draw.text((text_x, text_y), self.text, font=font, fill=color)

class ButtonBar:
    """Horizontal button bar at bottom of screen"""
    
    def __init__(self, y_position: int = DISPLAY_HEIGHT - 20, height: int = 20, 
                 line_thickness: int = 2, line_gap: int = 2):
        self.buttons: List[Button] = []
        self.y_position = y_position
        self.height = height
        self.line_thickness = line_thickness
        self.line_gap = line_gap
    
    def add_button(self, text: str, action: Callable[[], None]) -> Button:
        """Add a button to the bar"""
        button_count = len(self.buttons) + 1
        button_width = DISPLAY_WIDTH // button_count
        
        # Recalculate all button positions
        self.buttons.clear()
        
        # Re-add all buttons with new positions
        # This is simplified - in practice you'd want to store button data separately
        button = Button(
            rect=Rect(0, self.y_position, button_width, self.height),
            text=text,
            action=action
        )
        self.buttons.append(button)
        return button
    
    def set_buttons(self, button_configs: List[Tuple[str, Callable[[], None]]]):
        """Set all buttons at once"""
        self.buttons.clear()
        
        if not button_configs:
            return
        
        button_width = DISPLAY_WIDTH // len(button_configs)
        
        for i, (text, action) in enumerate(button_configs):
            rect = Rect(
                x=i * button_width,
                y=self.y_position,
                width=button_width,
                height=self.height
            )
            button = Button(rect, text, action)
            self.buttons.append(button)
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch event for any button in the bar"""
        for button in self.buttons:
            if button.handle_touch(touch):
                return True
        return False
    
    def draw(self, draw: ImageDraw.Draw, font: ImageFont.ImageFont):
        """Draw button bar with thin lines at bottom"""
        if not self.buttons:
            return
        
        # Draw visual indicator lines at bottom
        line_y = DISPLAY_HEIGHT - self.line_gap - self.line_thickness
        
        for i, button in enumerate(self.buttons):
            if not button.visible:
                continue
            
            # Draw line for this button section
            line_x1 = button.rect.x + 5
            line_x2 = button.rect.x + button.rect.width - 5
            
            draw.rectangle(
                [(line_x1, line_y), 
                 (line_x2, line_y + self.line_thickness)],
                fill=0
            )
            
            # Draw button text above the line
            text_width = draw.textlength(button.text, font=font)
            text_x = button.rect.center_x - text_width // 2
            text_y = line_y - font.size - 2
            
            color = 0 if button.enabled else 128
            draw.text((text_x, text_y), button.text, font=font, fill=color)

class HorizontalProgressBar:
    """Horizontal progress bar component"""
    
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = Rect(x, y, width, height)

    def draw(self, draw: ImageDraw.Draw, progress: float):
        """Draw the horizontal progress bar, depleting from right"""
        # Outline
        draw.rectangle(
            [
                (self.rect.x, self.rect.y),
                (self.rect.x + self.rect.width, self.rect.y + self.rect.height)
            ],
            outline=0
        )

        # Fill
        fill_width = int(self.rect.width * progress)
        fill_x = self.rect.x + self.rect.width - fill_width
        draw.rectangle(
            [
                (fill_x, self.rect.y + 1),
                (fill_x + fill_width, self.rect.y + self.rect.height - 1)
            ],
            fill=0
        )
    """Circular progress indicator component"""
    
    def __init__(self, center_x: int, center_y: int, radius: int, 
                 inner_radius: Optional[int] = None):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.inner_radius = inner_radius or (radius - 6)
    
    def draw(self, draw: ImageDraw.Draw, progress: float):
        """
        Draw circular progress indicator
        
        Args:
            draw: PIL ImageDraw object
            progress: Progress from 0.0 to 1.0 (1.0 = full circle)
        """
        # Draw outer circle
        draw.ellipse(
            [self.center_x - self.radius, self.center_y - self.radius,
             self.center_x + self.radius, self.center_y + self.radius],
            outline=0, width=2
        )
        
        # Draw inner circle
        draw.ellipse(
            [self.center_x - self.inner_radius, self.center_y - self.inner_radius,
             self.center_x + self.inner_radius, self.center_y + self.inner_radius],
            outline=0, width=1
        )
        
        # Draw progress using filled arcs
        if progress > 0:
            # Calculate angle (0 to 360 degrees)
            angle = int(360 * progress)
            
            # Draw filled pie slice for remaining time
            draw.pieslice(
                [self.center_x - self.radius + 1, self.center_y - self.radius + 1,
                 self.center_x + self.radius - 1, self.center_y + self.radius - 1],
                start=270, end=270 + angle, fill=0
            )
            
            # Draw inner white circle to create ring effect
            draw.ellipse(
                [self.center_x - self.inner_radius + 1, self.center_y - self.inner_radius + 1,
                 self.center_x + self.inner_radius - 1, self.center_y + self.inner_radius - 1],
                fill=255
            )

class TextLabel:
    """Simple text label component"""
    
    def __init__(self, x: int, y: int, text: str, font_size: int = 15, 
                 align: str = "left", color: int = 0):
        self.x = x
        self.y = y
        self.text = text
        self.font_size = font_size
        self.align = align  # "left", "center", "right"
        self.color = color
        self.visible = True
    
    def draw(self, draw: ImageDraw.Draw, font: ImageFont.ImageFont):
        """Draw the text label"""
        if not self.visible or not self.text:
            return
        
        text_width = draw.textlength(self.text, font=font)
        
        if self.align == "center":
            draw_x = self.x - text_width // 2
        elif self.align == "right":
            draw_x = self.x - text_width
        else:  # left
            draw_x = self.x
        
        draw.text((draw_x, self.y), self.text, font=font, fill=self.color)

class FontManager:
    """Font management utility"""
    
    def __init__(self, font_dir: str):
        self.font_dir = font_dir
        self.fonts: Dict[int, ImageFont.ImageFont] = {}
        self.default_font = ImageFont.load_default()
    
    def get_font(self, size: int) -> ImageFont.ImageFont:
        """Get font of specified size, with caching"""
        if size not in self.fonts:
            try:
                self.fonts[size] = ImageFont.truetype(
                    os.path.join(self.font_dir, 'Font.ttc'), size
                )
            except:
                # Fallback to default font
                self.fonts[size] = self.default_font
        
        return self.fonts[size]

class DisplayManager:
    """Manages E-Ink display refresh with timeout handling"""
    
    def __init__(self, epd, max_timeouts: int = 3):
        self.epd = epd
        self.max_timeouts = max_timeouts
        self.timeout_count = 0
        self.last_operation = time.time()
        self.refresh_counter = 0
        self.partial_counter = 0
    
    def refresh(self, image_buffer, force_full: bool = False) -> bool:
        """
        Refresh display with timeout handling
        
        Returns:
            bool: True if successful, False if failed
        """
        try:
            if force_full or self.timeout_count >= self.max_timeouts:
                return self._full_refresh(image_buffer)
            else:
                return self._partial_refresh(image_buffer)
        
        except Exception as e:
            logging.warning(f"Display refresh failed: {e}")
            self.timeout_count += 1
            
            if self.timeout_count >= self.max_timeouts:
                logging.info("Forcing full refresh after multiple timeouts")
                return self._recovery_refresh(image_buffer)
            
            return False
    
    def _partial_refresh(self, image_buffer) -> bool:
        """Attempt partial refresh"""
        self.epd.displayPartial_Wait(image_buffer)
        self.timeout_count = 0
        self.partial_counter += 1
        return True
    
    def _full_refresh(self, image_buffer) -> bool:
        """Perform full refresh"""
        self.epd.init(self.epd.FULL_UPDATE)
        self.epd.displayPartBaseImage(image_buffer)
        self.epd.init(self.epd.PART_UPDATE)
        self.timeout_count = 0
        self.refresh_counter += 1
        return True
    
    def _recovery_refresh(self, image_buffer) -> bool:
        """Recovery refresh after failures"""
        try:
            self.epd.Dev_exit()
            time.sleep(1)
            self.epd = epd2in13_V4.EPD()
            self.epd.init(self.epd.FULL_UPDATE)
            self.epd.displayPartBaseImage(image_buffer)
            self.epd.init(self.epd.PART_UPDATE)
            self.timeout_count = 0
            logging.info("Display hardware reset successful")
            return True
        except Exception as e:
            logging.error(f"Hardware reset failed: {e}")
            return False

class Screen(ABC):
    """Abstract base class for application screens"""
    
    @abstractmethod
    def draw(self, draw: ImageDraw.Draw, fonts: FontManager):
        """Draw the screen content"""
        pass
    
    @abstractmethod
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch event, return True if consumed"""
        pass
    
    def update(self, dt: float):
        """Update screen state (called every frame)"""
        pass

class EInkApp:
    """Main application framework"""
    
    def __init__(self, title: str, font_dir: str = None):
        self.title = title
        self.screens: Dict[str, Screen] = {}
        self.current_screen: Optional[str] = None
        self.running = False
        
        # Hardware setup
        self.epd = None
        self.gt = None
        self.GT_Dev = None
        self.GT_Old = None
        self.touch_thread = None
        self.flag_t = 1
        
        # UI management
        if font_dir is None:
            # Auto-detect font directory based on common patterns
            base_dir = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
            font_dir = os.path.join(base_dir, 'pic')
        
        self.font_manager = FontManager(font_dir)
        self.display_manager = None
        
        # Drawing context
        self.image = None
        self.draw = None
        
        # Timing
        self.last_update = time.time()
        self.target_fps = 60  # For touch responsiveness
        
        logging.basicConfig(level=logging.INFO)
    
    def add_screen(self, name: str, screen: Screen):
        """Add a screen to the application"""
        self.screens[name] = screen
        if self.current_screen is None:
            self.current_screen = name
    
    def switch_screen(self, name: str):
        """Switch to a different screen"""
        if name in self.screens:
            self.current_screen = name
            self._request_redraw()
    
    def initialize_hardware(self):
        """Initialize E-Ink display and touch hardware"""
        logging.info(f"Initializing {self.title}...")
        
        # Initialize hardware
        self.epd = epd2in13_V4.EPD()
        self.gt = gt1151.GT1151()
        self.GT_Dev = gt1151.GT_Development()
        self.GT_Old = gt1151.GT_Development()
        
        # Setup display
        self.epd.init(self.epd.FULL_UPDATE)
        self.gt.GT_Init()
        self.epd.Clear(0xFF)
        
        # Setup display manager
        self.display_manager = DisplayManager(self.epd)
        
        # Create drawing context
        self.image = Image.new('1', (self.epd.height, self.epd.width), 255)
        self.draw = ImageDraw.Draw(self.image)
        
        # Start touch interrupt thread
        self.touch_thread = threading.Thread(target=self._touch_thread)
        self.touch_thread.setDaemon(True)
        self.touch_thread.start()
        
        # Initial display
        self._draw_current_screen()
        self.epd.displayPartBaseImage(self.epd.getbuffer(self.image))
        self.epd.init(self.epd.PART_UPDATE)
    
    def run(self):
        """Main application loop"""
        try:
            self.initialize_hardware()
            self.running = True
            
            logging.info(f"{self.title} ready. Touch the screen to interact.")
            
            # Main loop variables
            redraw_requested = False
            
            while self.running:
                current_time = time.time()
                dt = current_time - self.last_update
                
                # Update current screen
                if self.current_screen and self.current_screen in self.screens:
                    screen = self.screens[self.current_screen]
                    screen.update(dt)
                
                # Handle touch input
                if self._check_touch():
                    touch = self._get_touch_event()
                    if touch and self.current_screen:
                        screen = self.screens[self.current_screen]
                        if screen.handle_touch(touch):
                            redraw_requested = True
                
                # Redraw if needed
                screen_needs_redraw = (self.current_screen and 
                                     hasattr(self.screens[self.current_screen], 'needs_redraw') and 
                                     self.screens[self.current_screen].needs_redraw)
                
                if redraw_requested or screen_needs_redraw:
                    self._draw_current_screen()
                    if screen_needs_redraw:
                        self.screens[self.current_screen].needs_redraw = False
                    self.display_manager.refresh(self.epd.getbuffer(self.image))
                    redraw_requested = False
                
                self.last_update = current_time
                time.sleep(1.0 / self.target_fps)
        
        except KeyboardInterrupt:
            logging.info("Application interrupted by user")
        except Exception as e:
            logging.error(f"Application error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self._cleanup()
    
    def stop(self):
        """Stop the application"""
        self.running = False
    
    def _touch_thread(self):
        """Touch interrupt handler thread"""
        while self.flag_t == 1:
            if self.gt.digital_read(self.gt.INT) == 0:
                self.GT_Dev.Touch = 1
            else:
                self.GT_Dev.Touch = 0
        logging.info("Touch thread exiting")
    
    def _check_touch(self) -> bool:
        """Check if there's a new touch event"""
        self.gt.GT_Scan(self.GT_Dev, self.GT_Old)
        
        # Check if touch state changed
        return not (self.GT_Old.X[0] == self.GT_Dev.X[0] and 
                   self.GT_Old.Y[0] == self.GT_Dev.Y[0] and 
                   self.GT_Old.S[0] == self.GT_Dev.S[0])
    
    def _get_touch_event(self) -> Optional[TouchEvent]:
        """Get current touch event with coordinate conversion"""
        if not self.GT_Dev.TouchpointFlag:
            return None
        
        self.GT_Dev.TouchpointFlag = 0
        
        # Convert hardware coordinates to screen coordinates
        # GT_Dev.X[0] = Y position (0=top, 122=bottom)  
        # GT_Dev.Y[0] = X position (0=right, 250=left)
        touch_x = DISPLAY_WIDTH - self.GT_Dev.Y[0]
        touch_y = self.GT_Dev.X[0]
        
        return TouchEvent(
            x=touch_x,
            y=touch_y,
            raw_x=self.GT_Dev.X[0],
            raw_y=self.GT_Dev.Y[0]
        )
    
    def _draw_current_screen(self):
        """Draw the current screen"""
        if not self.current_screen or self.current_screen not in self.screens:
            return
        
        # Clear screen
        self.draw.rectangle([(0, 0), (DISPLAY_WIDTH, DISPLAY_HEIGHT)], fill=255)
        
        # Draw current screen
        screen = self.screens[self.current_screen]
        screen.draw(self.draw, self.font_manager)
    
    def _request_redraw(self):
        """Request a screen redraw on next frame"""
        # This could be implemented with a flag if needed
        pass
    
    def _cleanup(self):
        """Clean up resources"""
        logging.info(f"Shutting down {self.title}...")
        
        self.flag_t = 0
        
        if self.epd:
            self.epd.sleep()
        
        if self.touch_thread:
            self.touch_thread.join(timeout=2)
        
        if self.epd:
            self.epd.Dev_exit()
        
        logging.info("Cleanup completed")
