import os
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.request import HTTPXRequest
from ..core.permissions import PermissionManager

class TelegramBotInterface:
    def __init__(self, permission_manager: PermissionManager, orchestrator_callbacks):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.pm = permission_manager
        self.orchestrator = orchestrator_callbacks
        self.app = None

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        welcome = """👋 *Hello! I'm ARIA*
_AI Responsive Interactive Assistant_

I can help you with:
• 💬 Having conversations
• 🖥️ Controlling your computer (with screenshots!)
• 🔍 Opening apps, searching, typing

*I actually SEE your screen* and take screenshots to know what's happening!

*Commands:*
/start - Show this message
/clear - Reset our conversation

Just send me a message to get started!"""
        await update.message.reply_text(welcome, parse_mode='Markdown')

    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if self.orchestrator.get('process_message'):
            async def dummy_reply(chat_id, text):
                await update.message.reply_text(text)
            async def dummy_perm(chat_id, desc):
                pass
            await self.orchestrator['process_message']('/clear', update.effective_chat.id, dummy_reply, dummy_perm)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_message = update.message.text
        chat_id = update.effective_chat.id
        
        # Send typing indicator
        await update.message.chat.send_action('typing')
        
        async def send_reply(cid, text):
            try:
                await self.app.bot.send_message(chat_id=cid, text=text)
            except Exception as e:
                print(f"[!] Failed to send message: {e}")
        
        async def send_permission_request(cid, action_desc):
            keyboard = [
                [
                    InlineKeyboardButton("✅ Accept", callback_data="approve"),
                    InlineKeyboardButton("❌ Reject", callback_data="deny"),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            try:
                await self.app.bot.send_message(
                    chat_id=cid, 
                    text=f"🔐 *Permission Required*\n\n`{action_desc}`", 
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
            except Exception as e:
                print(f"[!] Failed to send permission request: {e}")
        
        # Process the message
        if self.orchestrator.get('process_message'):
            asyncio.create_task(
                self.orchestrator['process_message'](user_message, chat_id, send_reply, send_permission_request)
            )

    async def permission_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        
        try:
            await query.answer()
        except Exception as e:
            print(f"[!] Failed to answer callback: {e}")

        if query.data == "approve":
            self.pm.grant()
            try:
                await query.edit_message_text(text="✅ *Action Approved*", parse_mode='Markdown')
            except Exception as e:
                print(f"[!] Failed to edit message: {e}")
        elif query.data == "deny":
            self.pm.deny()
            try:
                await query.edit_message_text(text="❌ *Action Rejected*", parse_mode='Markdown')
            except Exception as e:
                print(f"[!] Failed to edit message: {e}")

    def run(self):
        """Blocking run call"""
        if not self.token:
            print("[!] Telegram Token not provided. Bot disabled.")
            return

        # Configure with increased timeouts for slow networks
        request = HTTPXRequest(
            connection_pool_size=8, 
            connect_timeout=60.0, 
            read_timeout=60.0,
            write_timeout=60.0
        )
        
        self.app = Application.builder().token(self.token).request(request).build()
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CommandHandler("clear", self.clear_command))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        self.app.add_handler(CallbackQueryHandler(self.permission_callback))
        
        self.app.run_polling(poll_interval=1.0, drop_pending_updates=True)
