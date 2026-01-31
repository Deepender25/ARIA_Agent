import threading
import time

class PermissionManager:
    """
    Manages user permissions for actions.
    Thread-safe to allow multiple interfaces (Terminal, Telegram) to approve/reject.
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._pending_action = None
        self._event = threading.Event()
        self._decision = None  # True (Accept), False (Reject), None (Pending)

    def request_permission(self, action_description: str) -> bool:
        """
        Blocks until permission is granted or denied.
        Returns True if accepted, False if rejected.
        """
        with self._lock:
            self._pending_action = action_description
            self._decision = None
            self._event.clear()
        
        print(f"[*] PERMISSION REQUEST: {action_description}")
        
        # Wait for decision
        self._event.wait()
        
        with self._lock:
            result = self._decision
            self._pending_action = None
            return result

    def grant(self):
        """Grants permission for the pending action."""
        with self._lock:
            if self._pending_action is not None:
                self._decision = True
                self._event.set()
                print("[*] Permission GRANTED.")

    def deny(self):
        """Denies permission for the pending action."""
        with self._lock:
            if self._pending_action is not None:
                self._decision = False
                self._event.set()
                print("[*] Permission DENIED.")

    def get_pending_action(self):
        """Returns the current pending action description, or None."""
        with self._lock:
            return self._pending_action
