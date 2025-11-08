#!/usr/bin/python
# -*- coding:utf-8 -*-
# APP_META: Simon Says Memory Game - Touch sequence memory challenge

"""
Simon Says Memory Game for E-Ink Display
========================================

A classic Simon Says memory game implemented using the E-Ink UI Library.
Players must repeat increasingly complex touch sequences.

Game Features:
- 4 touch zones (quadrants) for sequence input
- Visual feedback with filled rectangles
- Progressive difficulty with longer sequences
- Score tracking and best score memory
- Audio-like visual cues for sequence playback

Hardware: Waveshare 2.13-inch Touch e-Paper Display (250x122px)
"""

import sys
import os
import time
import logging
import random
from enum import Enum
from typing import List, Optional, Tuple
from dataclasses import dataclass

# Import the UI library
from eink_ui_lib import (
    EInkApp, Screen, TouchEvent, Rect, Button, TextLabel, 
    FontManager, DISPLAY_WIDTH, DISPLAY_HEIGHT
)

class GameState(Enum):
    MENU = "menu"
    SHOWING_SEQUENCE = "showing"
    PLAYER_INPUT = "input"
    GAME_OVER = "game_over"
    CELEBRATING = "celebrating"

@dataclass
class GameZone:
    """Represents one of the four game zones"""
    id: int
    rect: Rect
    color_normal: int = 255  # White
    color_active: int = 0    # Black
    is_active: bool = False

class SimonSaysScreen(Screen):
    """Simon Says game screen"""
    
    def __init__(self):
        self.state = GameState.MENU
        self.sequence: List[int] = []  # The sequence to repeat
        self.player_input: List[int] = []  # Player's current input
        self.current_step = 0  # Current step in sequence playback
        self.score = 0
        self.best_score = 0
        self.level = 1
        
        # Timing
        self.sequence_timer = 0.0
        self.sequence_step_duration = 1.0  # Time each step is shown
        self.celebration_timer = 0.0
        self.game_over_timer = 0.0
        
        # UI Elements
        self._setup_zones()
        self._setup_buttons()
        self._setup_labels()
        
        # Load best score from a simple file (if exists)
        self._load_best_score()
    
    def _setup_zones(self):
        """Setup the four game zones (quadrants)"""
        zone_width = DISPLAY_WIDTH // 2 - 2  # Small gap between zones
        zone_height = 70  # Leave space for UI at bottom
        
        self.zones = [
            GameZone(0, Rect(2, 2, zone_width, zone_height)),           # Top-left
            GameZone(1, Rect(zone_width + 4, 2, zone_width, zone_height)),  # Top-right
            GameZone(2, Rect(2, zone_height + 4, zone_width, zone_height//2)),  # Bottom-left
            GameZone(3, Rect(zone_width + 4, zone_height + 4, zone_width, zone_height//2))  # Bottom-right
        ]
    
    def _setup_buttons(self):
        """Setup UI buttons"""
        button_width = DISPLAY_WIDTH // 3
        button_y = DISPLAY_HEIGHT - 20
        
        self.start_button = Button(
            Rect(5, button_y, button_width - 10, 18),
            "START", self._start_game, font_size=12
        )
        
        self.reset_button = Button(
            Rect(button_width + 5, button_y, button_width - 10, 18),
            "RESET", self._reset_game, font_size=12
        )
        
        self.menu_button = Button(
            Rect(2 * button_width + 5, button_y, button_width - 10, 18),
            "MENU", self._show_menu, font_size=12
        )
    
    def _setup_labels(self):
        """Setup text labels"""
        self.title_label = TextLabel(
            DISPLAY_WIDTH // 2, 5, "SIMON SAYS", 14, align="center"
        )
        
        self.score_label = TextLabel(
            10, DISPLAY_HEIGHT - 35, f"Score: {self.score}", 12
        )
        
        self.best_label = TextLabel(
            DISPLAY_WIDTH - 10, DISPLAY_HEIGHT - 35, f"Best: {self.best_score}", 12, align="right"
        )
        
        self.instruction_label = TextLabel(
            DISPLAY_WIDTH // 2, 88, "Touch START to begin", 10, align="center"
        )
        
        self.level_label = TextLabel(
            DISPLAY_WIDTH // 2, DISPLAY_HEIGHT - 35, f"Level: {self.level}", 12, align="center"
        )
    
    def draw(self, draw, fonts):
        """Draw the game screen"""
        font_small = fonts.get_font(10)
        font_medium = fonts.get_font(12)
        font_large = fonts.get_font(14)
        
        # Draw title
        self.title_label.draw(draw, font_large)
        
        # Draw game zones
        for zone in self.zones:
            color = zone.color_active if zone.is_active else zone.color_normal
            
            # Draw zone rectangle
            draw.rectangle([
                (zone.rect.x, zone.rect.y),
                (zone.rect.x + zone.rect.width, zone.rect.y + zone.rect.height)
            ], fill=color, outline=0, width=2)
            
            # Draw zone number
            number_x = zone.rect.center_x
            number_y = zone.rect.center_y
            zone_font_color = 255 if zone.is_active else 0
            draw.text((number_x - 5, number_y - 6), str(zone.id + 1), 
                     font=font_medium, fill=zone_font_color)
        
        # Draw state-specific UI
        if self.state == GameState.MENU:
            self.instruction_label.text = "Touch START to begin"
            self.instruction_label.draw(draw, font_small)
            self.start_button.draw(draw, font_medium)
            
        elif self.state == GameState.SHOWING_SEQUENCE:
            self.instruction_label.text = f"Watch sequence (Step {self.current_step + 1})"
            self.instruction_label.draw(draw, font_small)
            
        elif self.state == GameState.PLAYER_INPUT:
            remaining = len(self.sequence) - len(self.player_input)
            self.instruction_label.text = f"Repeat sequence ({remaining} left)"
            self.instruction_label.draw(draw, font_small)
            
        elif self.state == GameState.GAME_OVER:
            self.instruction_label.text = "Game Over! Try again?"
            self.instruction_label.draw(draw, font_small)
            self.reset_button.draw(draw, font_medium)
            
        elif self.state == GameState.CELEBRATING:
            self.instruction_label.text = "Great! Next level..."
            self.instruction_label.draw(draw, font_small)
        
        # Draw score info
        self.score_label.text = f"Score: {self.score}"
        self.score_label.draw(draw, font_medium)
        
        self.best_label.text = f"Best: {self.best_score}"
        self.best_label.draw(draw, font_medium)
        
        self.level_label.text = f"Level: {self.level}"
        self.level_label.draw(draw, font_medium)
        
        # Always show menu button in corner
        if self.state != GameState.MENU:
            self.menu_button.draw(draw, font_small)
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch events"""
        # Menu button (always available except in menu state)
        if self.state != GameState.MENU and self.menu_button.handle_touch(touch):
            return True
        
        if self.state == GameState.MENU:
            return self.start_button.handle_touch(touch)
            
        elif self.state == GameState.PLAYER_INPUT:
            # Check if touch is in any game zone
            for zone in self.zones:
                if zone.rect.contains_point(touch.x, touch.y):
                    self._handle_zone_touch(zone.id)
                    return True
            return False
            
        elif self.state == GameState.GAME_OVER:
            return self.reset_button.handle_touch(touch)
        
        return False
    
    def update(self, dt: float):
        """Update game state"""
        if self.state == GameState.SHOWING_SEQUENCE:
            self.sequence_timer += dt
            
            # Check if it's time for next step or end of sequence
            if self.sequence_timer >= self.sequence_step_duration:
                self._deactivate_all_zones()
                
                if self.current_step < len(self.sequence) - 1:
                    # Move to next step
                    self.current_step += 1
                    self._show_current_step()
                    self.sequence_timer = 0.0
                else:
                    # Sequence shown, wait for player input
                    self.state = GameState.PLAYER_INPUT
                    self.current_step = 0
                    self.player_input.clear()
            
            # Show current step for half the duration
            elif self.sequence_timer >= self.sequence_step_duration * 0.3:
                if self.current_step < len(self.sequence):
                    zone_id = self.sequence[self.current_step]
                    self.zones[zone_id].is_active = True
        
        elif self.state == GameState.CELEBRATING:
            self.celebration_timer += dt
            if self.celebration_timer >= 1.5:  # Celebrate for 1.5 seconds
                self._next_level()
        
        elif self.state == GameState.GAME_OVER:
            self.game_over_timer += dt
            # Auto-reset after 5 seconds of inactivity
            if self.game_over_timer >= 5.0:
                self._show_menu()
    
    def _start_game(self):
        """Start a new game"""
        self.score = 0
        self.level = 1
        self.sequence.clear()
        self.player_input.clear()
        self._add_to_sequence()
        self._show_sequence()
    
    def _reset_game(self):
        """Reset to current level"""
        self.player_input.clear()
        self._show_sequence()
    
    def _show_menu(self):
        """Return to menu"""
        self.state = GameState.MENU
        self._deactivate_all_zones()
    
    def _add_to_sequence(self):
        """Add a random step to the sequence"""
        new_step = random.randint(0, 3)
        self.sequence.append(new_step)
    
    def _show_sequence(self):
        """Start showing the sequence"""
        self.state = GameState.SHOWING_SEQUENCE
        self.current_step = 0
        self.sequence_timer = 0.0
        self._deactivate_all_zones()
        self._show_current_step()
    
    def _show_current_step(self):
        """Show the current step in sequence"""
        if self.current_step < len(self.sequence):
            self.sequence_timer = 0.0  # Reset timer for this step
    
    def _handle_zone_touch(self, zone_id: int):
        """Handle touch on a game zone"""
        # Add to player input
        self.player_input.append(zone_id)
        
        # Visual feedback
        self.zones[zone_id].is_active = True
        
        # Check if input matches sequence so far
        if self.player_input[-1] != self.sequence[len(self.player_input) - 1]:
            # Wrong input - game over
            self._game_over()
            return
        
        # Check if sequence is complete
        if len(self.player_input) == len(self.sequence):
            # Sequence completed correctly!
            self.score += len(self.sequence)
            if self.score > self.best_score:
                self.best_score = self.score
                self._save_best_score()
            
            self.state = GameState.CELEBRATING
            self.celebration_timer = 0.0
        
        # Deactivate zone after brief visual feedback
        # (In a real implementation, you might want a timer for this)
        self.zones[zone_id].is_active = False
    
    def _next_level(self):
        """Advance to next level"""
        self.level += 1
        self.player_input.clear()
        self._add_to_sequence()
        self._show_sequence()
    
    def _game_over(self):
        """Handle game over"""
        self.state = GameState.GAME_OVER
        self.game_over_timer = 0.0
        self._deactivate_all_zones()
        
        # Highlight wrong zone briefly
        if self.player_input:
            wrong_zone = self.player_input[-1]
            self.zones[wrong_zone].is_active = True
    
    def _deactivate_all_zones(self):
        """Turn off all zone highlights"""
        for zone in self.zones:
            zone.is_active = False
    
    def _load_best_score(self):
        """Load best score from file"""
        try:
            with open('/tmp/simon_says_best_score.txt', 'r') as f:
                self.best_score = int(f.read().strip())
        except:
            self.best_score = 0
    
    def _save_best_score(self):
        """Save best score to file"""
        try:
            with open('/tmp/simon_says_best_score.txt', 'w') as f:
                f.write(str(self.best_score))
        except:
            pass  # Fail silently


def main():
    """Main entry point"""
    app = EInkApp("Simon Says Memory Game")
    
    # Add the game screen
    game_screen = SimonSaysScreen()
    app.add_screen("game", game_screen)
    
    # Run the application
    app.run()


if __name__ == '__main__':
    main()
