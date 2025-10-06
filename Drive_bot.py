import os
import json
import logging
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
SELECTING_CATEGORY, SELECTING_FOLDER, UPLOADING_FILE, CREATING_FOLDER = range(4)

# Storage file
STORAGE_FILE = 'storage.json'

class StorageManager:
    """Manages file storage structure using JSON"""
    
    def __init__(self):
        self.default_categories = [
            "Wedding", "Birthday", "Engagements", 
            "Graduations", "Events", "Other"
        ]
        self.storage = self.load_storage()
    
    def load_storage(self):
        """Load storage from JSON file"""
        if os.path.exists(STORAGE_FILE):
            with open(STORAGE_FILE, 'r') as f:
                return json.load(f)
        else:
            # Initialize with default structure
            storage = {
                "categories": {}
            }
            for category in self.default_categories:
                storage["categories"][category] = {
                    "folders": {},
                    "files": []
                }
            self.save_storage(storage)
            return storage
    
    def save_storage(self, storage=None):
        """Save storage to JSON file"""
        if storage is None:
            storage = self.storage
        with open(STORAGE_FILE, 'w') as f:
            json.dump(storage, f, indent=2)
    
    def get_categories(self):
        """Get all categories"""
        return list(self.storage["categories"].keys())
    
    def get_folders(self, category):
        """Get all folders in a category"""
        if category in self.storage["categories"]:
            return list(self.storage["categories"][category]["folders"].keys())
        return []
    
    def create_folder(self, category, folder_name):
        """Create a new folder in a category"""
        if category in self.storage["categories"]:
            if folder_name not in self.storage["categories"][category]["folders"]:
                self.storage["categories"][category]["folders"][folder_name] = {
                    "files": [],
                    "created_at": datetime.now().isoformat()
                }
                self.save_storage()
                return True
        return False
    
    def add_file(self, category, folder, file_data):
        """Add file to category/folder"""
        if folder:
            # Add to specific folder
            if category in self.storage["categories"]:
                if folder in self.storage["categories"][category]["folders"]:
                    self.storage["categories"][category]["folders"][folder]["files"].append(file_data)
                    self.save_storage()
                    return True
        else:
            # Add to category root
            if category in self.storage["categories"]:
                self.storage["categories"][category]["files"].append(file_data)
                self.save_storage()
                return True
        return False
    
    def get_files(self, category, folder=None):
        """Get files from category/folder"""
        if category in self.storage["categories"]:
            if folder:
                if folder in self.storage["categories"][category]["folders"]:
                    return self.storage["categories"][category]["folders"][folder]["files"]
            else:
                return self.storage["categories"][category]["files"]
        return []
    
    def get_stats(self):
        """Get storage statistics"""
        total_files = 0
        for category in self.storage["categories"].values():
            total_files += len(category["files"])
            for folder in category["folders"].values():
                total_files += len(folder["files"])
        return {
            "total_categories": len(self.storage["categories"]),
            "total_files": total_files
        }

# Initialize storage manager
storage_manager = StorageManager()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    user = update.effective_user
    welcome_message = f"""
👋 Welcome to **Snapverse Personal Drive**, {user.first_name}!

📦 Your personal cloud storage on Telegram.

**Available Commands:**
/upload - Upload files to your drive
/browse - Browse your files
/stats - View storage statistics
/help - Show help message

Let's get started! 🚀
"""
    await update.message.reply_text(welcome_message, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command handler"""
    help_text = """
📚 **Snapverse Drive - Help Guide**

**Commands:**
/upload - Start uploading files
/browse - Browse categories and folders
/stats - View your storage stats
/help - Show this help message

**How to Upload:**
1. Use /upload command
2. Select a category
3. Choose or create a folder
4. Send your files (photos, videos, documents)

**Features:**
✅ Unlimited cloud storage via Telegram
✅ Organize files in categories & folders
✅ Easy browsing and downloading
✅ No external database needed

Enjoy your personal cloud! ☁️
"""
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show storage statistics"""
    stats = storage_manager.get_stats()
    stats_text = f"""
📊 **Storage Statistics**

📁 Total Categories: {stats['total_categories']}
📄 Total Files: {stats['total_files']}

💾 All files are safely stored on Telegram's cloud!
"""
    await update.message.reply_text(stats_text, parse_mode='Markdown')

async def upload_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start upload process - show categories"""
    categories = storage_manager.get_categories()
    
    keyboard = []
    for i in range(0, len(categories), 2):
        row = []
        row.append(InlineKeyboardButton(f"📁 {categories[i]}", callback_data=f"cat_{categories[i]}"))
        if i + 1 < len(categories):
            row.append(InlineKeyboardButton(f"📁 {categories[i+1]}", callback_data=f"cat_{categories[i+1]}"))
        keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📂 Select a category for your upload:",
        reply_markup=reply_markup
    )
    
    return SELECTING_CATEGORY

async def category_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle category selection"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "cancel":
        await query.edit_message_text("❌ Upload cancelled.")
        return ConversationHandler.END
    
    category = query.data.replace("cat_", "")
    context.user_data['upload_category'] = category
    
    folders = storage_manager.get_folders(category)
    
    keyboard = []
    keyboard.append([InlineKeyboardButton("📁 Upload to Category Root", callback_data="folder_root")])
    
    for folder in folders:
        keyboard.append([InlineKeyboardButton(f"📂 {folder}", callback_data=f"folder_{folder}")])
    
    keyboard.append([InlineKeyboardButton("➕ Create New Folder", callback_data="create_folder")])
    keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="back_to_categories")])
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"📁 Category: **{category}**\n\nSelect a folder or create a new one:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    
    return SELECTING_FOLDER

async def folder_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle folder selection"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "cancel":
        await query.edit_message_text("❌ Upload cancelled.")
        return ConversationHandler.END
    
    if query.data == "create_folder":
        await query.edit_message_text(
            "📝 Please enter the name for your new folder:\n\n"
            "Type /cancel to abort."
        )
        return CREATING_FOLDER
    
    if query.data == "back_to_categories":
        # Restart category selection
        categories = storage_manager.get_categories()
        keyboard = []
        for i in range(0, len(categories), 2):
            row = []
            row.append(InlineKeyboardButton(f"📁 {categories[i]}", callback_data=f"cat_{categories[i]}"))
            if i + 1 < len(categories):
                row.append(InlineKeyboardButton(f"📁 {categories[i+1]}", callback_data=f"cat_{categories[i+1]}"))
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "📂 Select a category for your upload:",
            reply_markup=reply_markup
        )
        return SELECTING_CATEGORY
    
    folder = query.data.replace("folder_", "")
    if folder == "root":
        folder = None
    
    context.user_data['upload_folder'] = folder
    
    folder_text = folder if folder else "Category Root"
    await query.edit_message_text(
        f"✅ **Upload Destination:**\n"
        f"📁 Category: {context.user_data['upload_category']}\n"
        f"📂 Folder: {folder_text}\n\n"
        f"📤 Now send me your files (photos, videos, or documents).\n"
        f"You can send multiple files.\n\n"
        f"Type /done when finished or /cancel to abort.",
        parse_mode='Markdown'
    )
    
    return UPLOADING_FILE

async def create_folder_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle new folder name"""
    folder_name = update.message.text.strip()
    category = context.user_data.get('upload_category')
    
    if storage_manager.create_folder(category, folder_name):
        context.user_data['upload_folder'] = folder_name
        
        await update.message.reply_text(
            f"✅ Folder '**{folder_name}**' created!\n\n"
            f"📁 Category: {category}\n"
            f"📂 Folder: {folder_name}\n\n"
            f"📤 Now send me your files.\n"
            f"Type /done when finished or /cancel to abort.",
            parse_mode='Markdown'
        )
        return UPLOADING_FILE
    else:
        await update.message.reply_text(
            "❌ Folder already exists. Please choose a different name:"
        )
        return CREATING_FOLDER

async def handle_file_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle file uploads"""
    category = context.user_data.get('upload_category')
    folder = context.user_data.get('upload_folder')
    
    file_data = {
        "uploaded_at": datetime.now().isoformat(),
        "file_name": "",
        "file_id": "",
        "file_type": "",
        "file_size": 0
    }
    
    # Handle different file types
    if update.message.photo:
        photo = update.message.photo[-1]  # Get highest resolution
        file_data["file_id"] = photo.file_id
        file_data["file_type"] = "photo"
        file_data["file_size"] = photo.file_size
        file_data["file_name"] = f"photo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    
    elif update.message.video:
        video = update.message.video
        file_data["file_id"] = video.file_id
        file_data["file_type"] = "video"
        file_data["file_size"] = video.file_size
        file_data["file_name"] = video.file_name or f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
    
    elif update.message.document:
        document = update.message.document
        file_data["file_id"] = document.file_id
        file_data["file_type"] = "document"
        file_data["file_size"] = document.file_size
        file_data["file_name"] = document.file_name or f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    else:
        await update.message.reply_text("❌ Unsupported file type. Please send photos, videos, or documents.")
        return UPLOADING_FILE
    
    # Save file
    if storage_manager.add_file(category, folder, file_data):
        await update.message.reply_text(
            f"✅ File uploaded successfully!\n"
            f"📄 {file_data['file_name']}\n\n"
            f"Send more files or type /done to finish."
        )
    else:
        await update.message.reply_text("❌ Failed to upload file. Please try again.")
    
    return UPLOADING_FILE

async def done_uploading(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Finish upload process"""
    await update.message.reply_text(
        "✅ Upload completed successfully!\n\n"
        "Use /browse to view your files or /upload to upload more."
    )
    context.user_data.clear()
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel current operation"""
    await update.message.reply_text("❌ Operation cancelled.")
    context.user_data.clear()
    return ConversationHandler.END

async def browse_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start browsing files"""
    categories = storage_manager.get_categories()
    
    keyboard = []
    for i in range(0, len(categories), 2):
        row = []
        row.append(InlineKeyboardButton(f"📁 {categories[i]}", callback_data=f"browse_cat_{categories[i]}"))
        if i + 1 < len(categories):
            row.append(InlineKeyboardButton(f"📁 {categories[i+1]}", callback_data=f"browse_cat_{categories[i+1]}"))
        keyboard.append(row)
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📂 Browse your files - Select a category:",
        reply_markup=reply_markup
    )

async def browse_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Browse files in a category"""
    query = update.callback_query
    await query.answer()
    
    category = query.data.replace("browse_cat_", "")
    folders = storage_manager.get_folders(category)
    root_files = storage_manager.get_files(category, None)
    
    keyboard = []
    
    if root_files:
        keyboard.append([InlineKeyboardButton(
            f"📄 Category Root ({len(root_files)} files)", 
            callback_data=f"browse_files_{category}_root"
        )])
    
    for folder in folders:
        files = storage_manager.get_files(category, folder)
        keyboard.append([InlineKeyboardButton(
            f"📂 {folder} ({len(files)} files)", 
            callback_data=f"browse_files_{category}_{folder}"
        )])
    
    keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="browse_back")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"📁 **{category}**\n\nSelect a folder to view files:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def browse_files(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show files in a folder"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "browse_back":
        # Return to category selection
        categories = storage_manager.get_categories()
        keyboard = []
        for i in range(0, len(categories), 2):
            row = []
            row.append(InlineKeyboardButton(f"📁 {categories[i]}", callback_data=f"browse_cat_{categories[i]}"))
            if i + 1 < len(categories):
                row.append(InlineKeyboardButton(f"📁 {categories[i+1]}", callback_data=f"browse_cat_{categories[i+1]}"))
            keyboard.append(row)
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("📂 Browse your files - Select a category:", reply_markup=reply_markup)
        return
    
    parts = query.data.replace("browse_files_", "").split("_", 1)
    category = parts[0]
    folder = parts[1] if parts[1] != "root" else None
    
    files = storage_manager.get_files(category, folder)
    
    if not files:
        await query.edit_message_text(
            f"📂 This folder is empty.\n\nUse /upload to add files.",
        )
        return
    
    folder_name = folder if folder else "Category Root"
    await query.edit_message_text(
        f"📁 {category} / {folder_name}\n\n"
        f"Found {len(files)} file(s). Sending them now..."
    )
    
    # Send files
    for file_info in files:
        caption = f"📄 {file_info['file_name']}\n📅 {file_info['uploaded_at'][:10]}"
        
        try:
            if file_info['file_type'] == 'photo':
                await context.bot.send_photo(
                    chat_id=query.message.chat_id,
                    photo=file_info['file_id'],
                    caption=caption
                )
            elif file_info['file_type'] == 'video':
                await context.bot.send_video(
                    chat_id=query.message.chat_id,
                    video=file_info['file_id'],
                    caption=caption
                )
            elif file_info['file_type'] == 'document':
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=file_info['file_id'],
                    caption=caption
                )
        except Exception as e:
            logger.error(f"Error sending file: {e}")

def main():
    """Main function to run the bot"""
    # Get bot token from environment variable
    TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not TOKEN:
        print("Error: Please set TELEGRAM_BOT_TOKEN environment variable")
        return
    
    # Create application
    application = Application.builder().token(TOKEN).build()
    
    # Upload conversation handler
    upload_conv = ConversationHandler(
        entry_points=[CommandHandler('upload', upload_start)],
        states={
            SELECTING_CATEGORY: [CallbackQueryHandler(category_selected)],
            SELECTING_FOLDER: [CallbackQueryHandler(folder_selected)],
            CREATING_FOLDER: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, create_folder_name),
                CommandHandler('cancel', cancel)
            ],
            UPLOADING_FILE: [
                MessageHandler(
                    filters.PHOTO | filters.VIDEO | filters.Document.ALL,
                    handle_file_upload
                ),
                CommandHandler('done', done_uploading),
                CommandHandler('cancel', cancel)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(upload_conv)
    application.add_handler(CommandHandler("browse", browse_start))
    application.add_handler(CallbackQueryHandler(browse_category, pattern="^browse_cat_"))
    application.add_handler(CallbackQueryHandler(browse_files, pattern="^browse_files_"))
    
    # Start bot
    print("🤖 Snapverse Drive Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()