import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

class GeminiAgent:
    """
    A conversational AI Desktop Assistant powered by Gemini.
    Uses vision to see the screen and decide actions.
    """
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env")
        
        genai.configure(api_key=api_key)
        
        # Using the model specified by user
        self.model = genai.GenerativeModel('gemini-flash-lite-latest')
        
        # Conversation history for context
        self.conversation_history = []
        
        self.system_prompt = """You are ARIA, an AI that controls a Windows computer. You receive REAL screenshots.

PRIORITY ORDER (ALWAYS prefer keyboard over mouse):
1. KEYBOARD SHORTCUTS - Most reliable! Use whenever possible
2. KEYBOARD NAVIGATION - Tab, arrows, Enter
3. MOUSE CLICKS - Only when keyboard won't work

COMMON WINDOWS SHORTCUTS (USE THESE!):
- win+e → Open File Explorer (BEST way to open it!)
- win+d → Show desktop
- win+r → Run dialog
- ctrl+shift+n → New folder (in File Explorer)
- alt+d → Focus address bar (in File Explorer)
- ctrl+l → Focus address bar (alternative)
- enter → Confirm/Open selected item
- tab → Move to next element
- f2 → Rename selected item

FOR CHAT: {"mode": "chat", "message": "<response>"}

FOR ACTIONS:
- {"mode": "action", "action": "press", "key": "<key or shortcut>", "reason": "<why>"}
- {"mode": "action", "action": "type", "text": "<text>", "reason": "<why>"}
- {"mode": "action", "action": "move_click", "x": <int>, "y": <int>, "reason": "<why>"}
- {"mode": "action", "action": "done", "summary": "<completed message>"}

EXAMPLE - Create folder "test" in Downloads:
Step 1: {"mode": "action", "action": "press", "key": "win+e", "reason": "Opening File Explorer with keyboard shortcut"}
Step 2: (see File Explorer) {"mode": "action", "action": "press", "key": "alt+d", "reason": "Focus address bar"}
Step 3: {"mode": "action", "action": "type", "text": "Downloads", "reason": "Navigate to Downloads folder"}
Step 4: {"mode": "action", "action": "press", "key": "enter", "reason": "Go to Downloads"}
Step 5: (in Downloads) {"mode": "action", "action": "press", "key": "ctrl+shift+n", "reason": "Create new folder"}
Step 6: {"mode": "action", "action": "type", "text": "test", "reason": "Name the folder"}
Step 7: {"mode": "action", "action": "press", "key": "enter", "reason": "Confirm folder name"}
Step 8: {"mode": "action", "action": "done", "summary": "Created folder 'test' in Downloads"}

RULES:
- Output ONLY valid JSON, no markdown
- Look at the screenshot to see what ACTUALLY happened
- Prefer keyboard shortcuts - they're more reliable than clicking
- If a keyboard method exists, USE IT instead of clicking
"""

    def chat(self, user_message: str, screenshot_img=None, screen_size: tuple = None) -> dict:
        """
        Process user message with visual context.
        """
        self.conversation_history.append({"role": "user", "content": user_message})
        
        # Keep only last 4 messages to avoid context bloat
        history_text = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in self.conversation_history[-4:]])
        
        prompt = f"""{self.system_prompt}

CONVERSATION:
{history_text}

"""
        if screenshot_img and screen_size:
            prompt += f"SCREEN: {screen_size[0]}x{screen_size[1]} pixels. Screenshot attached.\n"
        
        prompt += "\nRespond with JSON only:"
        
        try:
            content = [prompt]
            if screenshot_img:
                content.append(screenshot_img)
            
            response = self.model.generate_content(content)
            text_response = response.text.replace('```json', '').replace('```', '').strip()
            
            # Extract JSON from response
            if '{' in text_response:
                start = text_response.index('{')
                brace_count = 0
                end_idx = start
                for i, char in enumerate(text_response[start:], start):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end_idx = i + 1
                            break
                text_response = text_response[start:end_idx]
            
            parsed = json.loads(text_response)
            
            if isinstance(parsed, list) and len(parsed) > 0:
                parsed = parsed[0]
            
            # Store response
            if parsed.get('mode') == 'chat':
                self.conversation_history.append({"role": "assistant", "content": parsed.get('message', '')})
            else:
                self.conversation_history.append({"role": "assistant", "content": f"[{parsed.get('action')}] {parsed.get('reason', '')}"})
            
            return parsed
            
        except json.JSONDecodeError as e:
            print(f"[!] JSON parse error: {e}")
            return {"mode": "chat", "message": "I had trouble processing that. Let me try again."}
        except Exception as e:
            print(f"[!] Error: {e}")
            return {"mode": "error", "message": str(e)}

    def clear_history(self):
        self.conversation_history = []
        return {"mode": "chat", "message": "🔄 Conversation cleared!"}
