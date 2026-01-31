import asyncio
import sys
import os
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.core.desktop import DesktopController
from src.core.gemini_agent import GeminiAgent
from src.core.permissions import PermissionManager
from src.interfaces.telegram_bot import TelegramBotInterface

def main():
    load_dotenv()
    
    print("=" * 50)
    print("  ARIA - AI Desktop Assistant")
    print("  (Keyboard shortcuts prioritized)")
    print("=" * 50)
    
    desktop = DesktopController()
    try:
        gemini = GeminiAgent()
        print("[✓] Gemini Agent initialized")
    except Exception as e:
        print(f"[✗] Failed to init Gemini: {e}")
        return

    permission_manager = PermissionManager()
    print("[✓] Permission Manager ready")

    # Track active tasks to prevent duplicates
    active_tasks = {}

    async def process_message(user_message: str, chat_id: int, send_reply, send_permission_request):
        """Process a user message."""
        
        # Cancel any existing task for this chat
        if chat_id in active_tasks:
            active_tasks[chat_id].cancel()
            try:
                await active_tasks[chat_id]
            except asyncio.CancelledError:
                pass
        
        print(f"\n[User] {user_message}")
        
        if user_message.lower() == '/clear':
            response = gemini.clear_history()
            await send_reply(chat_id, response['message'])
            return
        
        # Take screenshot for context
        screenshot = desktop.take_screenshot()
        screen_size = desktop.get_screen_size()
        
        response = gemini.chat(user_message, screenshot, screen_size)
        print(f"[ARIA] {response}")
        
        if response.get('mode') == 'chat':
            await send_reply(chat_id, response.get('message', ''))
            
        elif response.get('mode') == 'action':
            await execute_action_loop(response, user_message, chat_id, send_reply, send_permission_request, desktop, gemini, permission_manager)
                
        elif response.get('mode') == 'error':
            await send_reply(chat_id, f"⚠️ Error: {response.get('message')}")

    async def execute_action_loop(initial_action, original_task, chat_id, send_reply, send_permission_request, desktop, gemini, permission_manager):
        """Execute actions with visual feedback after each step."""
        current_action = initial_action
        max_steps = 12
        
        for step in range(max_steps):
            action_type = current_action.get('action')
            reason = current_action.get('reason', '')
            
            if action_type == 'done':
                await send_reply(chat_id, f"✅ {current_action.get('summary', 'Done!')}")
                return
            
            # Request permission
            action_desc = f"Step {step + 1}: {action_type} - {reason}"
            print(f"[*] {action_desc}")
            
            try:
                await send_permission_request(chat_id, action_desc)
            except Exception as e:
                print(f"[!] Permission request error: {e}")
                
            print("[*] Waiting for approval...")
            
            try:
                approved = await asyncio.wait_for(
                    asyncio.to_thread(permission_manager.request_permission, action_desc),
                    timeout=120.0
                )
            except asyncio.TimeoutError:
                await send_reply(chat_id, "⏰ Permission request timed out.")
                return
            
            if not approved:
                await send_reply(chat_id, "❌ Cancelled.")
                return
            
            # Execute
            print(f"[*] Executing: {action_type}")
            desktop.execute(current_action)
            
            try:
                await send_reply(chat_id, f"✅ {reason}")
            except:
                pass
            
            # Wait for UI
            await asyncio.sleep(1.5)
            
            # Take new screenshot
            new_screenshot = desktop.take_screenshot()
            screen_size = desktop.get_screen_size()
            
            print("[*] Analyzing screen...")
            
            # Ask what's next
            next_response = gemini.chat(
                f"I did: {action_type} - {reason}. Original task: {original_task}. What's next?",
                new_screenshot, 
                screen_size
            )
            print(f"[ARIA] {next_response}")
            
            if next_response.get('mode') == 'chat':
                await send_reply(chat_id, next_response.get('message', ''))
                return
            elif next_response.get('mode') == 'action':
                current_action = next_response
            else:
                await send_reply(chat_id, f"⚠️ {next_response.get('message', 'Error')}")
                return
        
        await send_reply(chat_id, "⚠️ Max steps reached.")

    # Setup interface
    orchestrator_callbacks = {'process_message': process_message}
    
    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if telegram_token:
        bot_interface = TelegramBotInterface(permission_manager, orchestrator_callbacks)
        print("[✓] Telegram Bot ready")
        print("\n🚀 Send a message to your bot!")
        print("   /start, /clear\n")
        
        try:
            bot_interface.run()
        except KeyboardInterrupt:
            print("\n[*] Shutting down...")
    else:
        print("[!] No TELEGRAM_BOT_TOKEN. Console mode:")
        asyncio.run(console_mode(gemini, desktop, permission_manager))

async def console_mode(gemini, desktop, permission_manager):
    """Console interface."""
    print("\n💬 Type messages (exit to quit)\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() == 'exit':
                break
            if not user_input:
                continue
            
            screenshot = desktop.take_screenshot()
            response = gemini.chat(user_input, screenshot, desktop.get_screen_size())
            
            if response.get('mode') == 'chat':
                print(f"ARIA: {response.get('message')}\n")
            elif response.get('mode') == 'action':
                current = response
                while current.get('action') != 'done':
                    desc = f"{current.get('action')}: {current.get('reason')}"
                    print(f"[ACTION] {desc}")
                    if input("Execute? (y/n): ").lower() != 'y':
                        print("Cancelled.\n")
                        break
                    
                    desktop.execute(current)
                    print("Done!")
                    
                    import time
                    time.sleep(1.5)
                    
                    new_ss = desktop.take_screenshot()
                    next_r = gemini.chat(f"Executed {current.get('action')}. What's next?", new_ss, desktop.get_screen_size())
                    
                    if next_r.get('mode') == 'action':
                        current = next_r
                    else:
                        print(f"ARIA: {next_r.get('message', 'Done!')}\n")
                        break
                
                if current.get('action') == 'done':
                    print(f"✅ {current.get('summary')}\n")
                    
        except (EOFError, KeyboardInterrupt):
            break
    
    print("Goodbye!")

if __name__ == "__main__":
    main()
