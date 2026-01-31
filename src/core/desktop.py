import pyautogui
import io
import time
from PIL import Image

class DesktopController:
    """
    Handles interactions with the operating system: screenshots, mouse, keyboard.
    """
    def __init__(self):
        # Fail-safe: moving mouse to corner will throw exception
        pyautogui.FAILSAFE = True
        # Slow down actions slightly for reliability
        pyautogui.PAUSE = 0.1
        self.screen_width, self.screen_height = pyautogui.size()

    def take_screenshot(self) -> Image.Image:
        """Captures the current screen."""
        screenshot = pyautogui.screenshot()
        return screenshot

    def take_screenshot_bytes(self) -> bytes:
        """Captures screen and returns bytes for API usage."""
        screenshot = self.take_screenshot()
        img_byte_arr = io.BytesIO()
        screenshot.save(img_byte_arr, format='PNG')
        return img_byte_arr.getvalue()

    def execute(self, command: dict):
        """
        Executes a low-level command.
        Supports keyboard shortcuts like 'win+e', 'ctrl+shift+n', etc.
        """
        action = command.get('action')
        
        if action == 'move_click':
            x = command.get('x')
            y = command.get('y')
            if x is not None and y is not None:
                # Sanity check coordinates
                x = max(0, min(x, self.screen_width - 1))
                y = max(0, min(y, self.screen_height - 1))
                pyautogui.click(x, y)
                
        elif action == 'type':
            text = command.get('text')
            if text:
                # Use typewrite for better compatibility, with interval for reliability
                pyautogui.typewrite(text, interval=0.05)
                
        elif action == 'press':
            key = command.get('key')
            if key:
                # Handle keyboard shortcuts (e.g., 'win+e', 'ctrl+shift+n', 'alt+f4')
                if '+' in key:
                    # It's a keyboard shortcut - split and use hotkey
                    keys = [k.strip() for k in key.split('+')]
                    # Map common key names to pyautogui names
                    key_map = {
                        'win': 'win',
                        'windows': 'win',
                        'ctrl': 'ctrl',
                        'control': 'ctrl',
                        'alt': 'alt',
                        'shift': 'shift',
                        'cmd': 'win',  # For Mac compatibility
                        'command': 'win',
                    }
                    mapped_keys = [key_map.get(k.lower(), k.lower()) for k in keys]
                    print(f"[Desktop] Executing hotkey: {mapped_keys}")
                    pyautogui.hotkey(*mapped_keys)
                else:
                    # Single key press
                    print(f"[Desktop] Pressing key: {key}")
                    pyautogui.press(key)
                    
        elif action == 'scroll':
            amount = command.get('amount')
            if amount:
                pyautogui.scroll(amount)
        
        # Small delay after action for UI to respond
        time.sleep(0.3)

    def get_screen_size(self):
        return self.screen_width, self.screen_height
