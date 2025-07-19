# E-Ink UI Library Usage Guide

## Overview

The E-Ink UI Library is a minimalistic framework for building touch-enabled applications for the Waveshare 2.13inch Touch e-Paper Display (250x122px). It provides a clean abstraction over the hardware interfaces and common UI patterns.

## Key Concepts

### 1. Hardware Coordinate Mapping

The library handles the coordinate transformation between the touch sensor and display:

- **Touch Hardware**: 
  - `GT_Dev.X[0]` = Y position (0=top, 122=bottom)
  - `GT_Dev.Y[0]` = X position (0=left, 250=right)
- **Library Coordinates**:
  - `TouchEvent.x` = X position (0=left, 250=right)
  - `TouchEvent.y` = Y position (0=top, 122=bottom)

### 2. Core Components

#### `EInkApp` - Main Application Framework
```python
from eink_ui_lib import EInkApp

app = EInkApp("My Application", font_dir="/path/to/fonts")
app.add_screen("main", my_main_screen)
app.run()
```

#### `Screen` - Abstract Screen Class
```python
from eink_ui_lib import Screen, TouchEvent
from PIL import ImageDraw

class MyScreen(Screen):
    def draw(self, draw: ImageDraw.Draw, fonts: FontManager):
        # Draw your screen content
        pass
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        # Handle touch events, return True if consumed
        return False
    
    def update(self, dt: float):
        # Update screen state (called every frame)
        pass
```

#### `ButtonBar` - Bottom Button Strip
```python
from eink_ui_lib import ButtonBar

# Create button bar at bottom of screen
button_bar = ButtonBar()
button_bar.set_buttons([
    ("Start", lambda: self.start_action()),
    ("Stop", lambda: self.stop_action()),
    ("Reset", lambda: self.reset_action())
])

# In your screen's draw method:
button_bar.draw(draw, fonts.get_font(15))

# In your screen's handle_touch method:
if button_bar.handle_touch(touch):
    return True
```

#### `CircularProgress` - Progress Indicator
```python
from eink_ui_lib import CircularProgress

progress = CircularProgress(
    center_x=125,  # Screen center X
    center_y=50,   # Screen center Y  
    radius=35,     # Outer radius
    inner_radius=29  # Inner radius (optional)
)

# In your draw method:
progress_ratio = 0.75  # 75% complete
progress.draw(draw, progress_ratio)
```

#### `TextLabel` - Text Display
```python
from eink_ui_lib import TextLabel

title = TextLabel(
    x=125,  # X position
    y=5,    # Y position  
    text="My App Title",
    align="center"  # "left", "center", "right"
)

# In your draw method:
title.draw(draw, fonts.get_font(18))
```

## Basic Application Structure

```python
from eink_ui_lib import EInkApp, Screen, TouchEvent, ButtonBar, TextLabel
from PIL import ImageDraw

class MainScreen(Screen):
    def __init__(self):
        self.title = TextLabel(125, 5, "Hello World", align="center")
        self.button_bar = ButtonBar()
        self.button_bar.set_buttons([
            ("Button 1", self.button1_pressed),
            ("Button 2", self.button2_pressed)
        ])
    
    def draw(self, draw: ImageDraw.Draw, fonts):
        self.title.draw(draw, fonts.get_font(18))
        self.button_bar.draw(draw, fonts.get_font(15))
    
    def handle_touch(self, touch: TouchEvent) -> bool:
        return self.button_bar.handle_touch(touch)
    
    def button1_pressed(self):
        print("Button 1 pressed!")
    
    def button2_pressed(self):
        print("Button 2 pressed!")

# Create and run application
app = EInkApp("My App")
app.add_screen("main", MainScreen())
app.run()
```

## Advanced Features

### Display Refresh Management

The library automatically handles display refresh with timeout recovery:

```python
# The DisplayManager handles:
# - Partial refresh for fast updates
# - Full refresh for recovery
# - Hardware reset if needed
# - Automatic timeout handling
```

### Font Management

Fonts are cached automatically:

```python
# In your screen's draw method:
small_font = fonts.get_font(12)
medium_font = fonts.get_font(15)
large_font = fonts.get_font(24)
```

### Multi-Screen Applications

```python
class Screen1(Screen):
    # ... implementation

class Screen2(Screen):
    # ... implementation

app = EInkApp("Multi-Screen App")
app.add_screen("screen1", Screen1())
app.add_screen("screen2", Screen2())

# Switch screens programmatically:
app.switch_screen("screen2")
```

## Button Layout Patterns

### Two-Button Layout (Ready State)
```python
button_bar.set_buttons([
    ("START", start_action),
    ("RESET", reset_action)
])
```

### Three-Button Layout (Active State)
```python
button_bar.set_buttons([
    ("PAUSE", pause_action),
    ("SKIP", skip_action), 
    ("RESET", reset_action)
])
```

## Drawing Utilities

### Basic Shapes
```python
# Rectangle
draw.rectangle([(x1, y1), (x2, y2)], fill=255, outline=0)

# Circle
draw.ellipse([(x1, y1), (x2, y2)], fill=255, outline=0)

# Line
draw.line([(x1, y1), (x2, y2)], fill=0, width=2)
```

### Text Centering
```python
text = "My Text"
font = fonts.get_font(15)
text_width = draw.textlength(text, font=font)
center_x = 125  # Screen center
text_x = center_x - text_width // 2
draw.text((text_x, y), text, font=font, fill=0)
```

## Error Handling and Logging

The library includes comprehensive logging:

```python
import logging

# Set logging level
logging.basicConfig(level=logging.DEBUG)

# The library logs:
# - Hardware initialization
# - Display refresh operations
# - Touch events (in debug mode)
# - Error recovery attempts
```

## Best Practices

### 1. Minimize Drawing Operations
- Only redraw when necessary
- Use the library's automatic refresh management
- Combine multiple changes into single redraws

### 2. Handle Touch Responsively
- Return `True` from `handle_touch()` when consuming events
- Keep touch handlers lightweight
- Use button components for consistent behavior

### 3. State Management
- Use the `update()` method for time-based state changes
- Store application state in screen classes
- Consider using state machines for complex interactions

### 4. Display Considerations
- Design for high contrast (black on white)
- Use appropriate font sizes (12-24pt recommended)
- Leave sufficient margins around touch targets

### 5. Performance
- The main loop runs at 60fps for touch responsiveness
- Display refreshes are managed automatically
- Avoid heavy computations in draw/update methods

## Constants and Dimensions

```python
from eink_ui_lib import DISPLAY_WIDTH, DISPLAY_HEIGHT

# Screen dimensions
DISPLAY_WIDTH = 250   # pixels
DISPLAY_HEIGHT = 122  # pixels

# Common positions
SCREEN_CENTER_X = DISPLAY_WIDTH // 2   # 125
SCREEN_CENTER_Y = DISPLAY_HEIGHT // 2  # 61

# Button bar defaults
BUTTON_BAR_HEIGHT = 20
BUTTON_LINE_THICKNESS = 2
BUTTON_LINE_GAP = 2
```

## Troubleshooting

### Display Issues
- The library includes automatic timeout recovery
- Hardware reset is attempted if multiple failures occur
- Check log messages for specific error details

### Touch Issues
- Verify coordinate mapping in TouchEvent
- Use debug logging to see raw touch coordinates
- Ensure button areas are large enough (minimum 30x30 pixels recommended)

### Font Issues
- The library falls back to default fonts if Font.ttc is not available
- Verify font directory path in EInkApp constructor
- Use relative sizes for better compatibility

### Memory Issues
- Restart the application if display becomes unresponsive
- The library includes cleanup procedures for graceful shutdown
- Monitor for stuck display refresh operations
