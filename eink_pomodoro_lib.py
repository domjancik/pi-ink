#!/usr/bin/python
# -*- coding:utf-8 -*-
# APP_META: Pomodoro Timer (Library Version) - Clean refactored timer using E-Ink UI Library
"""
Pomodoro Timer using E-Ink UI Library
=====================================

A clean, refactored Pomodoro timer application built with the E-Ink UI Library.
Features a circular progress indicator and touch-responsive button interface.

Timer Configuration:
- Work sessions: 25 minutes
- Short breaks: 5 minutes  
- Long breaks: 15 minutes
- Long break interval: Every 4 pomodoros
"""

import logging
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

from eink_ui_lib import (
    HorizontalProgressBar,
    EInkApp, Screen, TouchEvent, ButtonBar, TextLabel, 
    CircularProgress, DISPLAY_WIDTH, DISPLAY_HEIGHT
)
from PIL import ImageDraw

class PomodoroState(Enum):
    """Pomodoro timer states"""
    READY = "ready"
    WORKING = "working"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"

class PomodoroTimer:
    """Core Pomodoro timer logic"""
    
    def __init__(self):
        # Timer configuration (in seconds)
        self.work_duration = 25 * 60      # 25 minutes
        self.short_break_duration = 5 * 60  # 5 minutes
        self.long_break_duration = 15 * 60  # 15 minutes
        self.long_break_interval = 4       # Every 4 pomodoros
        
        # State management
        self.state = PomodoroState.READY
        self.time_remaining = 0
        self.total_duration = 0  # For progress calculation
        self.pomodoros_completed = 0
        self.is_running = False
        self.start_time: Optional[datetime] = None
    
    def start_work_session(self):
        """Start a work session"""
        self.state = PomodoroState.WORKING
        self.time_remaining = self.work_duration
        self.total_duration = self.work_duration
        self.is_running = True
        self.start_time = datetime.now()
        logging.info("Work session started")
    
    def start_break_session(self):
        """Start appropriate break session"""
        if (self.pomodoros_completed + 1) % self.long_break_interval == 0:
            self.state = PomodoroState.LONG_BREAK
            self.time_remaining = self.long_break_duration
            self.total_duration = self.long_break_duration
            logging.info("Long break started")
        else:
            self.state = PomodoroState.SHORT_BREAK
            self.time_remaining = self.short_break_duration
            self.total_duration = self.short_break_duration
            logging.info("Short break started")
        
        self.is_running = True
        self.start_time = datetime.now()
    
    def pause_resume(self):
        """Toggle pause/resume state"""
        self.is_running = not self.is_running
        action = "resumed" if self.is_running else "paused"
        logging.info(f"Timer {action}")
    
    def skip_session(self):
        """Skip current session and move to next phase"""
        if self.state == PomodoroState.WORKING:
            self.pomodoros_completed += 1
            self.start_break_session()
        elif self.state in [PomodoroState.SHORT_BREAK, PomodoroState.LONG_BREAK]:
            self.reset()
        logging.info("Session skipped")
    
    def reset(self):
        """Reset timer to ready state"""
        self.state = PomodoroState.READY
        self.time_remaining = 0
        self.total_duration = 0
        self.is_running = False
        self.start_time = None
        logging.info("Timer reset")
    
    def update(self, dt: float):
        """Update timer state (called every frame with delta time)"""
        if self.is_running and self.time_remaining > 0:
            self.time_remaining -= dt
            
            # Check if session completed
            if self.time_remaining <= 0:
                self.time_remaining = 0
                
                if self.state == PomodoroState.WORKING:
                    self.pomodoros_completed += 1
                    self.start_break_session()
                elif self.state in [PomodoroState.SHORT_BREAK, PomodoroState.LONG_BREAK]:
                    self.reset()
    
    def get_time_display(self) -> str:
        """Get formatted time display"""
        if self.state == PomodoroState.READY:
            return "25:00"
        
        minutes = int(self.time_remaining // 60)
        seconds = int(self.time_remaining % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def get_state_display(self) -> str:
        """Get current state display text with abbreviation"""
        state_map = {
            PomodoroState.READY: "Ready",
            PomodoroState.WORKING: "Working",
            PomodoroState.SHORT_BREAK: "Break",
            PomodoroState.LONG_BREAK: "Long Break"
        }
        return state_map[self.state]
    
    def get_progress_ratio(self) -> float:
        """Get progress ratio for circular indicator (0.0 to 1.0)"""
        if self.state == PomodoroState.READY or self.total_duration == 0:
            return 1.0
        return max(0.0, self.time_remaining / self.total_duration)

class PomodoroScreen(Screen):
    """Main Pomodoro timer screen"""
    
    def __init__(self):
        self.timer = PomodoroTimer()
        self.last_timer_update = time.time()
        
        # UI Components
        self.title_label = TextLabel(
            x=DISPLAY_WIDTH // 2,
            y=5,
            text="Pomodoro",
            align="center"
        )
        
        self.progress_bar = HorizontalProgressBar(
            x=5,
            y=15,
            width=DISPLAY_WIDTH - 10,
            height=15
        )
            center_x=DISPLAY_WIDTH // 2,
            center_y=50,
            radius=35,
            inner_radius=29
        )
        
        self.time_label = TextLabel(
            x=DISPLAY_WIDTH // 2,
            y=41,  # Centered in progress circle
            text="25:00",
            align="center"
        )
        
            x=DISPLAY_WIDTH // 2,
            y=90,
            text="Ready • #0",
            align="center"
        )
        
        self.button_bar = ButtonBar(
            y_position=DISPLAY_HEIGHT - 20,
            height=20
        )
        
        self._update_buttons()
        self.needs_redraw = False
    
    def _update_buttons(self):
        """Update button bar based on current timer state"""
        if self.timer.state == PomodoroState.READY:
            self.button_bar.set_buttons([
                ("START", self._start_pressed),
                ("RESET", self._reset_pressed)
            ])
        else:
            pause_text = "RESUME" if not self.timer.is_running else "PAUSE"
            self.button_bar.set_buttons([
                (pause_text, self._pause_resume_pressed),
                ("SKIP", self._skip_pressed),
                ("RESET", self._reset_pressed)
            ])
    
    def draw(self, draw: ImageDraw.Draw, fonts):
        """Draw the Pomodoro screen"""
        # Update display text
        self.time_label.text = self.timer.get_time_display()
        self.status_label.text = f"{self.timer.get_state_display()} • #{self.timer.pomodoros_completed}"
        
        # Draw components
        self.title_label.draw(draw, fonts.get_font(18))
        self.progress_bar.draw(draw, 1 - self.timer.get_progress_ratio())
        self.time_label.draw(draw, fonts.get_font(18))
        self.button_bar.draw(draw, fonts.get_font(15))
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch events"""
        logging.debug(f"Touch at screen coordinates: X={touch.x}, Y={touch.y}")
        
        if self.button_bar.handle_touch(touch):
            self._update_buttons()  # Refresh buttons after state change
            self.needs_redraw = True
            return True
        
        return False
    
    def update(self, dt: float):
        """Update timer state"""
        current_time = time.time()
        
        # Update timer with real elapsed time (more accurate than dt)
        if current_time - self.last_timer_update >= 1.0:
            old_state = self.timer.state
            old_remaining = self.timer.time_remaining
            
            self.timer.update(1.0)  # Update by 1 second
            self.last_timer_update = current_time
            
            # Check if we need to update buttons due to state change
            if old_state != self.timer.state:
                self._update_buttons()
                self.needs_redraw = True
                logging.info(f"State changed from {old_state.value} to {self.timer.state.value}")
            elif old_remaining != self.timer.time_remaining:
                # Timer updated, request redraw to show new time
                self.needs_redraw = True
    
    def _start_pressed(self):
        """Handle START button press"""
        logging.info("START button pressed")
        self.timer.start_work_session()
    
    def _pause_resume_pressed(self):
        """Handle PAUSE/RESUME button press"""
        action = "RESUME" if not self.timer.is_running else "PAUSE"
        logging.info(f"{action} button pressed")
        self.timer.pause_resume()
    
    def _skip_pressed(self):
        """Handle SKIP button press"""
        logging.info("SKIP button pressed")
        self.timer.skip_session()
    
    def _reset_pressed(self):
        """Handle RESET button press"""
        logging.info("RESET button pressed")
        self.timer.reset()

class PomodoroApp(EInkApp):
    """Pomodoro Timer Application"""
    
    def __init__(self):
        super().__init__("Pomodoro Timer (Library Version)")
        
        # Add the main pomodoro screen
        self.add_screen("pomodoro", PomodoroScreen())
        
        # Set logging level for cleaner output
        logging.getLogger().setLevel(logging.INFO)

def main():
    """Main entry point"""
    try:
        app = PomodoroApp()
        app.run()
    except Exception as e:
        logging.error(f"Application failed to start: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
