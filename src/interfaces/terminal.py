from ..core.permissions import PermissionManager
import time
import sys

class TerminalInterface:
    def __init__(self, permission_manager: PermissionManager):
        self.pm = permission_manager
        self.running = True

    def run_input_loop(self):
        """
        Runs in a separate thread. Checks for permissions request or User commands.
        """
        print("Terminal Interface Ready. Type 'stop' to exit.")
        while self.running:
            # 1. Check if permission needed
            pending = self.pm.get_pending_action()
            if pending:
                print(f"\n[!] PERMISSION REQUIRED: {pending}")
                print("Type 'Accept' to run, 'Reject' to skip, or 'Stop' to terminate.")
                
                user_input = input("Decision: ").strip().lower()
                if user_input == 'accept':
                    self.pm.grant()
                elif user_input == 'reject':
                    self.pm.deny()
                elif user_input == 'stop':
                    print("Stopping agent...")
                    sys.exit(0) # Or signal main thread to stop
            
            # Simple sleep to check periodically if no input
            # Note: blocking on input() prevents async checks perfectly in this simple model, 
            # but for this prototype, we rely on the user seeing the prompt.
            # In a robust app, we'd use select() or msvcrt for non-blocking input.
            time.sleep(0.5)

    def prompt(self, message):
        print(message)
