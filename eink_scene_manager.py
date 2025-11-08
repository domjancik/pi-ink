#!/usr/bin/python
# -*- coding:utf-8 -*-
# APP_META: Scene Manager - Dynamic app switcher with gesture control

"""
Scene Manager
=============

A manager to discover and switch between different application scenes
running on an e-Paper display. Supports dynamic loading of apps
that utilize the E-Ink UI Library.

Features:
- Discovers and loads library-based apps dynamically
- Switches between apps using corner tap gesture
- Manages scene state transitions
- Shows app selection overlay

Hardware: Waveshare 2.13-inch Touch e-Paper Display (250x122px)
"""

import os
import sys
import time
import logging
import importlib.util
from typing import Dict, List, Optional, Type
from eink_ui_lib import (
    EInkApp, Screen, TouchEvent, Rect, Button, TextLabel, 
    FontManager, DISPLAY_WIDTH, DISPLAY_HEIGHT
)

class AppInfo:
    """Information about a discoverable app"""
    def __init__(self, name: str, file_path: str, meta: str, screen_class: Optional[Type[Screen]] = None):
        self.name = name
        self.file_path = file_path
        self.meta = meta
        self.screen_class = screen_class
        self.screen_instance: Optional[Screen] = None

class AppSelectionScreen(Screen):
    """Screen for selecting between available apps"""
    
    def __init__(self, scene_manager):
        self.scene_manager = scene_manager
        self.selected_index = 0
        self.buttons: List[Button] = []
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup selection UI"""
        self.title_label = TextLabel(
            DISPLAY_WIDTH // 2, 10, "SELECT APP", 14, align="center"
        )
        
        self.instruction_label = TextLabel(
            DISPLAY_WIDTH // 2, 25, "Tap to select app", 10, align="center"
        )
    
    def refresh_apps(self):
        """Refresh the list of available apps"""
        self.buttons.clear()
        
        y_pos = 45
        button_height = 15
        
        for i, (app_name, app_info) in enumerate(self.scene_manager.discovered_apps.items()):
            button = Button(
                Rect(10, y_pos + i * (button_height + 2), DISPLAY_WIDTH - 20, button_height),
                f"{i+1}. {app_info.meta[:30]}",
                lambda name=app_name: self.scene_manager.switch_to_app(name),
                font_size=10
            )
            self.buttons.append(button)
    
    def draw(self, draw, fonts):
        """Draw the app selection screen"""
        font_small = fonts.get_font(10)
        font_medium = fonts.get_font(12)
        font_large = fonts.get_font(14)
        
        self.title_label.draw(draw, font_large)
        self.instruction_label.draw(draw, font_small)
        
        # Draw app buttons
        for button in self.buttons:
            button.draw(draw, font_small)
        
        # Draw back instruction
        back_label = TextLabel(
            DISPLAY_WIDTH // 2, DISPLAY_HEIGHT - 15, 
            "Tap corner to return", 8, align="center"
        )
        back_label.draw(draw, font_small)
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch on app selection"""
        # Check corner tap to go back
        if touch.x > DISPLAY_WIDTH - 30 and touch.y < 30:
            self.scene_manager.hide_app_selector()
            return True
        
        # Check app buttons
        for button in self.buttons:
            if button.handle_touch(touch):
                return True
        
        return False

class SceneManagerScreen(Screen):
    """Main scene manager screen"""
    
    def __init__(self, scene_manager):
        self.scene_manager = scene_manager
        self.current_app_screen: Optional[Screen] = None
        self.show_app_info = False
        self.app_info_timer = 0.0
        
        # Corner tap detection
        self.corner_tap_area = Rect(DISPLAY_WIDTH - 30, 0, 30, 30)
    
    def set_current_app_screen(self, screen: Optional[Screen]):
        """Set the currently active app screen"""
        self.current_app_screen = screen
    
    def draw(self, draw, fonts):
        """Draw the current app or fallback"""
        if self.current_app_screen:
            # Draw the current app
            self.current_app_screen.draw(draw, fonts)
            
            # Draw small indicator in corner
            draw.rectangle([
                (DISPLAY_WIDTH - 25, 5),
                (DISPLAY_WIDTH - 5, 15)
            ], outline=0, width=1)
            draw.text((DISPLAY_WIDTH - 22, 7), "≡", font=fonts.get_font(8), fill=0)
            
            # Show app info if requested
            if self.show_app_info and self.scene_manager.current_app:
                info = self.scene_manager.discovered_apps[self.scene_manager.current_app]
                draw.rectangle([(5, 5), (DISPLAY_WIDTH - 35, 25)], fill=255, outline=0, width=1)
                draw.text((8, 8), info.meta[:35], font=fonts.get_font(10), fill=0)
        else:
            # No app loaded - show instructions
            font_medium = fonts.get_font(12)
            draw.text((10, 40), "No app loaded", font=font_medium, fill=0)
            draw.text((10, 60), "Tap corner to select app", font=fonts.get_font(10), fill=0)
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        """Handle touch events"""
        # Check corner tap for app selector
        if self.corner_tap_area.contains_point(touch.x, touch.y):
            self.scene_manager.show_app_selector()
            return True
        
        # Pass touch to current app
        if self.current_app_screen:
            return self.current_app_screen.handle_touch(touch)
        
        return False
    
    def update(self, dt: float):
        """Update current app and manage app info display"""
        if self.current_app_screen:
            self.current_app_screen.update(dt)
        
        # Manage app info display timer
        if self.show_app_info:
            self.app_info_timer += dt
            if self.app_info_timer >= 2.0:  # Show for 2 seconds
                self.show_app_info = False

class SceneManager(EInkApp):
    """Manages different app scenes"""
    
    def __init__(self):
        super().__init__("E-Ink Scene Manager")
        self.discovered_apps: Dict[str, AppInfo] = {}
        self.current_app: Optional[str] = None
        self.showing_selector = False
        
        # Setup screens
        self.manager_screen = SceneManagerScreen(self)
        self.selector_screen = AppSelectionScreen(self)
        
        self.add_screen("manager", self.manager_screen)
        self.add_screen("selector", self.selector_screen)
        
        self.current_screen = "manager"
    
    def discover_and_load_apps(self):
        """Discover and dynamically load library-based apps"""
        logging.info("Discovering library-based apps...")
        
        app_dir = os.path.dirname(os.path.realpath(__file__))
        
        for file in os.listdir(app_dir):
            if not file.endswith('.py') or file in ['eink_ui_lib.py', 'eink_scene_manager.py']:
                continue
            
            file_path = os.path.join(app_dir, file)
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    
                # Check for APP_META and library usage
                if '# APP_META:' in content and 'from eink_ui_lib import' in content:
                    # Extract metadata
                    for line in content.split('\n'):
                        if line.strip().startswith('# APP_META:'):
                            meta = line.replace('# APP_META:', '').strip()
                            break
                    else:
                        meta = "Library-based app"
                    
                    app_name = file.replace('.py', '')
                    app_info = AppInfo(app_name, file_path, meta)
                    
                    # Try to dynamically import and find Screen class
                    try:
                        spec = importlib.util.spec_from_file_location(app_name, file_path)
                        module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(module)
                        
                        # Look for Screen subclass
                        for attr_name in dir(module):
                            attr = getattr(module, attr_name)
                            if (isinstance(attr, type) and 
                                issubclass(attr, Screen) and 
                                attr != Screen):
                                app_info.screen_class = attr
                                break
                        
                        self.discovered_apps[app_name] = app_info
                        logging.info(f"Loaded app: {app_name} - {meta}")
                        
                    except Exception as e:
                        logging.warning(f"Failed to load {app_name}: {e}")
            
            except Exception as e:
                logging.warning(f"Failed to process {file}: {e}")
        
        logging.info(f"Discovered {len(self.discovered_apps)} apps")
    
    def switch_to_app(self, app_name: str):
        """Switch to a specific app"""
        if app_name not in self.discovered_apps:
            logging.warning(f"App {app_name} not found")
            return
        
        app_info = self.discovered_apps[app_name]
        
        # Create screen instance if needed
        if not app_info.screen_instance and app_info.screen_class:
            try:
                app_info.screen_instance = app_info.screen_class()
                logging.info(f"Created instance of {app_name}")
            except Exception as e:
                logging.error(f"Failed to create {app_name}: {e}")
                return
        
        # Switch to the app
        self.current_app = app_name
        self.manager_screen.set_current_app_screen(app_info.screen_instance)
        self.manager_screen.show_app_info = True
        self.manager_screen.app_info_timer = 0.0
        
        # Hide selector
        self.hide_app_selector()
        
        logging.info(f"Switched to app: {app_name}")
    
    def show_app_selector(self):
        """Show the app selection screen"""
        self.selector_screen.refresh_apps()
        self.switch_screen("selector")
        self.showing_selector = True
    
    def hide_app_selector(self):
        """Hide the app selector and return to manager"""
        self.switch_screen("manager")
        self.showing_selector = False
    
    def run(self):
        """Run the scene manager"""
        try:
            self.discover_and_load_apps()
            
            # Start with first app if available
            if self.discovered_apps:
                first_app = list(self.discovered_apps.keys())[0]
                self.switch_to_app(first_app)
            
            super().run()
        
        except Exception as e:
            logging.error(f"Scene manager error: {e}")
            import traceback
            traceback.print_exc()


def main():
    """Main entry point"""
    logging.basicConfig(level=logging.INFO)
    scene_manager = SceneManager()
    scene_manager.run()


if __name__ == '__main__':
    main()
