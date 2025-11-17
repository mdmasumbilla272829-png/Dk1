# --- Imports ---

 telebot

from telebot import types

import pickle

import os

from datetime import datetime, timedelta

import uuid # For unique promotion IDs

import threading # New: For the visit timer


# --- Configuration ---

API_TOKEN = '7556789321:AAHjeflCunvj4PlETpo810KexBeK3OHZAE0'

ADMIN_USERNAME = "Tasklora"  # Without @

ADMIN_PASSWORD = "@Mo321321@##"  # Corrected variable name

DEPOSIT_CHARGE_PERCENT = 1.5  # 1.5% charge on deposits


# New: Withdrawal Settings

WITHDRAWAL_CHARGE_PERCENT = 10.0 # 10% charge on withdrawals

MIN_WITHDRAWAL_DOLLAR = 2.0  # Minimum withdrawal amount in dollars


# Promotion Settings

DEFAULT_VISIT_DURATION_SECONDS = 60 # 1 minute

MIN_VISITS = 1000

MAX_VISITS = 10000

COST_PER_1000_VISITS_DOLLAR = 0.25

COST_PER_1000_VISITS_DIAMOND = 200


# Earn Settings

DIAMOND_PER_VISIT = 5

DOLLAR_PER_VISIT = 0.025


# Initialize bot

bot = telebot.TeleBot(API_TOKEN)


# --- Database setup ---

def load_data(filename, default=None):

    """Loads data from a pickle file."""

    try:

        if os.path.exists(filename):

            with open(filename, 'rb') as f:

                return pickle.load(f)

    except (FileNotFoundError, EOFError):

        return default

    except Exception as e:

        print(f"Error loading {filename}: {e}")

    return default if default is not None else {}


def save_data(filename, data):

    """Saves data to a pickle file."""

    try:

        with open(filename, 'wb') as f:

                pickle.dump(data, f)

    except Exception as e:

        print(f"Error saving {filename}: {e}")


# Load databases

users = load_data('users.pkl', {})

deposits = load_data('deposits.pkl', [])

withdrawals = load_data('withdrawals.pkl', []) # New: Load withdrawals

transactions = load_data('transactions.pkl', [])

wallets = load_data('wallets.pkl', {})

promotions = load_data('promotions.pkl', [])

tasks = load_data('tasks.pkl', [])

admin_settings = load_data('admin_settings.pkl', {}) # New: For admin settings


user_states = {}

ADMIN_CHAT_ID = None


# Default wallet information

WALLETS = {

    "bkash": {

        "name": "বিকাশ",

        "number": "01234567890",

        "type": "Personal"

    },

    "nagad": {

        "name": "নগদ",

        "number": "01234567891",

        "type": "Personal"

    },

    "upay": {

        "name": "উপায়",

        "number": "01234567892",

        "type": "Personal"

    },

    "payeer": {

        "name": "Payeer",

        "number": "P123456789",

        "type": "Wallet"

    }

}


# Update wallets with saved data (if any changes were made and saved)

WALLETS.update(wallets)


# New: Apply saved admin settings

WITHDRAWAL_CHARGE_PERCENT = admin_settings.get('withdrawal_charge_percent', WITHDRAWAL_CHARGE_PERCENT)

MIN_WITHDRAWAL_DOLLAR = admin_settings.get('min_withdrawal_dollar', MIN_WITHDRAWAL_DOLLAR)



# --- Helper functions ---

def calculate_charge(amount):

    """Calculates the deposit charge."""

    charge = amount * (DEPOSIT_CHARGE_PERCENT / 100)

    return round(charge, 2), DEPOSIT_CHARGE_PERCENT


def calculate_withdrawal_charge(amount):

    """Calculates the withdrawal charge."""

    charge = amount * (WITHDRAWAL_CHARGE_PERCENT / 100)

    return round(charge, 2), WITHDRAWAL_CHARGE_PERCENT


def is_logged_in(chat_id):

    """Checks if a user is currently logged in."""

    return user_states.get(chat_id, {}).get('step') in ['logged_in', 'promotions_earn_menu', 'promote_title_description', 'promote_link_url', 'promote_visits_count', 'view_promotion_details', 'awaiting_visit', 'awaiting_screenshot_1', 'awaiting_screenshot_2', 'view_promotion_tasks', 'my_tasks_menu', 'withdrawal_wallet', 'withdrawal_amount', 'withdrawal_account_number']


def get_username(chat_id):

    """Retrieves the username of the logged-in user."""

    return user_states.get(chat_id, {}).get('username')


def reset_user_state(chat_id):

    """Resets the user's state to the main menu."""

    user_states[chat_id] = {'step': 'menu'}


def save_wallets():

    """Saves the current WALLETS configuration to file."""

    save_data('wallets.pkl', WALLETS)


def save_admin_settings():

    """Saves the current admin settings to file."""

    global WITHDRAWAL_CHARGE_PERCENT, MIN_WITHDRAWAL_DOLLAR

    settings_to_save = {

        'withdrawal_charge_percent': WITHDRAWAL_CHARGE_PERCENT,

        'min_withdrawal_dollar': MIN_WITHDRAWAL_DOLLAR

    }

    save_data('admin_settings.pkl', settings_to_save)


def filter_deposits_by_timeframe(timeframe):

    """Filters deposits based on a given timeframe."""

    now = datetime.now()

    if timeframe == 'Today':

        return [d for d in deposits if datetime.strptime(d['date'], "%Y-%m-%d %H:%M:%S").date() == now.date()]

    elif timeframe == 'Yesterday':

        yesterday = now.date() - timedelta(days=1)

        return [d for d in deposits if datetime.strptime(d['date'], "%Y-%m-%d %H:%M:%S").date() == yesterday]

    elif timeframe == 'Last 7 Days':

        last_week = now.date() - timedelta(days=7)

        return [d for d in deposits if datetime.strptime(d['date'], "%Y-%m-%d %H:%M:%S").date() >= last_week]

    elif timeframe == 'This Month':

        return [d for d in deposits if datetime.strptime(d['date'], "%Y-%m-%d %H:%M:%S").month == now.month]

    else:  # All Time

        return deposits


# --- Menu Functions ---

def create_main_menu(show_admin=False):

    """Creates the main menu keyboard."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    buttons = ['🔐 Sign Up', '🔓 Login']

    if show_admin:

        buttons.append('👑 Admin Panel')

    markup.add(*buttons)

    return markup


def back_markup():

    """Creates a simple 'Back' button keyboard."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    markup.add('⬅️ Back')

    return markup


def account_menu():

    """Creates the account management menu keyboard."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('💰 Dollar Balance', '💎 Diamond Balance')

    markup.add('📥 Deposit', '📤 Withdraw') # New: Withdraw button

    markup.add('📊 Deposit History', '📊 Withdrawal History') # New: Withdrawal History button

    markup.add('⚙️ Promotions & Earn')

    markup.add('👤 Account Info')

    markup.add('⬅️ Back')

    return markup


def admin_menu():

    """Creates the admin panel menu keyboard."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('👥 Total Users', '📝 Pending Deposits')

    markup.add('📝 Pending Withdrawals', '💵 Total Balance') # New: Pending Withdrawals

    markup.add('📝 Manage User Balance', '💳 Manage Wallets') 

    markup.add('📊 Deposit History', '⚙️ Manage Withdrawal') # New: Manage Withdrawal settings

    markup.add('⬅️ Back')

    return markup


def manage_balance_menu():

    """Creates the balance management menu for admin."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('💰 Add Dollar', '💰 Minus Dollar')

    markup.add('💎 Add Diamond', '💎 Minus Diamond')

    markup.add('⬅️ Back')

    return markup


def withdrawal_wallet_menu():

    """New: Creates the wallet selection menu for withdrawals."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('📱 বিকাশ', '📱 নগদ')

    markup.add('📱 উপায়', '📱 Payeer')

    markup.add('⬅️ Back')

    return markup


def wallet_menu():

    """Creates the wallet selection menu for deposits."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('📱 বিকাশ', '📱 নগদ')

    markup.add('📱 উপায়', '📱 Payeer')

    markup.add('⬅️ Back')

    return markup


def wallet_management_menu():

    """Creates the wallet management menu for admin."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('📱 Edit Bkash', '📱 Edit Nagad')

    markup.add('📱 Edit Upay', '📱 Edit Payeer')

    markup.add('⬅️ Back')

    return markup


def wallet_type_menu():

    """Creates the wallet type selection menu for admin."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('Personal', 'Business')

    markup.add('Wallet', 'Bank')

    markup.add('⬅️ Back')

    return markup


def deposit_history_menu():

    """Creates the deposit history filter menu for admin."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('📅 Today', '📅 Yesterday')

    markup.add('📅 Last 7 Days', '📅 This Month')

    markup.add('📅 All Time', '🗑️ Delete History')

    markup.add('⬅️ Back')

    return markup


def deposit_delete_menu():

    """Creates the deposit deletion options menu for admin."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add('❌ Delete Single Deposit', '🗑️ Delete All Deposits')

    markup.add('⬅️ Back')

    return markup


# New Promotion & Earn Menus

def promotions_earn_menu():

    """Menu for Promotions & Earn features."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)

    markup.add('🎯 Promote Your Link', '📜 Promote History', '💰 Visit & Earn', '🎛️ My Tasks')

    markup.add('⬅️ Back')

    return markup


def promote_visits_menu():

    """Menu for selecting number of visits."""

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)

    markup.add('1000', '2000', '3000')

    markup.add('4000', '5000', '6000')

    markup.add('7000', '8000', '9000', '10000')

    markup.add('⬅️ Back')

    return markup


# --- Command Handlers ---

@bot.message_handler(commands=['start'])

def start(message):

    """Handles the /start command."""

    global ADMIN_CHAT_ID

    # Set ADMIN_CHAT_ID if the sender is the configured admin

    if message.from_user and message.from_user.username == ADMIN_USERNAME:

        ADMIN_CHAT_ID = message.chat.id

    

    show_admin = message.from_user and message.from_user.username == ADMIN_USERNAME

    user_states[message.chat.id] = {'step': 'menu'}

    bot.send_message(message.chat.id, "👋 Welcome! Choose an option:", 

                   reply_markup=create_main_menu(show_admin))


# --- Message Handler ---

@bot.message_handler(func=lambda msg: True)

def handle_message(message):

    """Handles all incoming text messages."""

    if not message.text:

        # Ignore non-text messages unless we're in a state that expects them

        chat_id = message.chat.id

        state = user_states.get(chat_id, {'step': 'menu'})

        if state['step'] not in ['awaiting_screenshot_1', 'awaiting_screenshot_2']:

            return

    

    chat_id = message.chat.id

    text = message.text

    state = user_states.get(chat_id, {'step': 'menu'})

    current_user = message.from_user.username if message.from_user else None


    # Handle 'Back' button universally

    if text == '⬅️ Back':

        handle_back_button(chat_id, state, current_user)

        return


    # Admin panel system

    if text == '👑 Admin Panel' and current_user == ADMIN_USERNAME:

        user_states[chat_id] = {'step': 'admin_password'}

        bot.send_message(chat_id, "🔑 Enter admin password:", reply_markup=back_markup())

    

    elif state['step'] == 'admin_password':

        handle_admin_password(chat_id, text)

    

    elif state.get('step') == 'admin_panel':

        handle_admin_panel(chat_id, text)

    

    # New Balance Management System

    elif text == '📝 Manage User Balance' and current_user == ADMIN_USERNAME:

        user_states[chat_id]['step'] = 'manage_balance_start'

        bot.send_message(chat_id, "👤 Enter the username of the user whose balance you want to manage:", reply_markup=back_markup())

    

    elif state.get('step') == 'manage_balance_start':

        handle_manage_balance_start(chat_id, text)

    

    elif state.get('step') == 'manage_balance_menu':

        handle_manage_balance_menu(chat_id, text)

    

    elif state.get('step') == 'add_dollar_amount':

        handle_add_dollar_amount(chat_id, text)

    

    elif state.get('step') == 'minus_dollar_amount':

        handle_minus_dollar_amount(chat_id, text)

    

    elif state.get('step') == 'add_diamond_amount':

        handle_add_diamond_amount(chat_id, text)

    

    elif state.get('step') == 'minus_diamond_amount':

        handle_minus_diamond_amount(chat_id, text)

    

    # Wallet management system (Admin only)

    elif text == '💳 Manage Wallets' and current_user == ADMIN_USERNAME:

        user_states[chat_id] = {'step': 'wallet_management'}

        bot.send_message(chat_id, "💳 Select wallet to edit:", reply_markup=wallet_management_menu())

    

    elif state.get('step') == 'wallet_management':

        handle_wallet_management(chat_id, text)

    

    elif state.get('step') == 'edit_wallet_name':

        handle_edit_wallet_name(chat_id, text)

    

    elif state.get('step') == 'edit_wallet_number':

        handle_edit_wallet_number(chat_id, text)

    

    elif state.get('step') == 'edit_wallet_type':

        handle_edit_wallet_type(chat_id, text)

    

    # Deposit history system (Admin only)

    elif text == '📊 Deposit History' and current_user == ADMIN_USERNAME:

        user_states[chat_id] = {'step': 'admin_deposit_history_menu'}

        bot.send_message(chat_id, "Select timeframe for deposit history:", reply_markup=deposit_history_menu())

    

    elif state.get('step') == 'admin_deposit_history_menu':

        handle_admin_deposit_history(chat_id, text)

    

    elif state.get('step') == 'delete_deposit':

        handle_delete_deposit(chat_id, text)

    

    elif state.get('step') == 'delete_single_deposit':

        handle_delete_single_deposit(chat_id, text)

    

    elif state.get('step') == 'confirm_delete_all':

        handle_confirm_delete_all(chat_id, text)

    

    # Deposit system (User)

    elif text == '📥 Deposit':

        handle_deposit_start(chat_id)

    

    elif state['step'] == 'deposit_wallet':

        handle_wallet_selection(chat_id, text)

    

    elif state['step'] == 'deposit_amount':

        handle_deposit_amount(chat_id, text)

    

    elif state['step'] == 'deposit_trxid':

        handle_deposit_trxid(chat_id, text)

    

    # New: Withdrawal System (User)

    elif text == '📤 Withdraw':

        handle_withdrawal_start(chat_id)


    elif state['step'] == 'withdrawal_wallet':

        handle_withdrawal_wallet_selection(chat_id, text)

    

    elif state['step'] == 'withdrawal_amount':

        handle_withdrawal_amount(chat_id, text)

    

    elif state['step'] == 'withdrawal_account_number':

        handle_withdrawal_account_number(chat_id, text)

        

    # User Deposit History

    elif text == '📊 Deposit History':

        handle_user_deposit_history(chat_id)


    # New: User Withdrawal History

    elif text == '📊 Withdrawal History':

        handle_user_withdrawal_history(chat_id)

    

    # New Promotions & Earn Feature

    elif text == '⚙️ Promotions & Earn':

        handle_promotions_earn_start(chat_id)


    # Promote Your Link Flow

    elif text == '🎯 Promote Your Link':

        handle_promote_link_start(chat_id)

    elif state['step'] == 'promote_title_description':

        handle_promote_title_description(chat_id, text)

    elif state['step'] == 'promote_link_url':

        handle_promote_link_url(chat_id, text)

    elif state['step'] == 'promote_visits_count':

        handle_promote_visits_count(chat_id, text)


    # Visit & Earn Flow

    elif text == '💰 Visit & Earn':

        if not is_logged_in(chat_id):

            bot.send_message(chat_id, "❌ Please login first.", reply_markup=create_main_menu())

            return

        handle_visit_earn_start(chat_id)

    elif state['step'] in ['view_promotion_details', 'awaiting_visit', 'awaiting_screenshot_1', 'awaiting_screenshot_2']:

        bot.send_message(chat_id, "Please select a task from the list above.", reply_markup=promotions_earn_menu())

    

    # Promote History Flow

    elif text == '📜 Promote History':

        handle_promote_history_start(chat_id)

    elif state['step'] == 'view_promotion_tasks':

        bot.send_message(chat_id, "Please select a promotion to view its tasks.", reply_markup=promotions_earn_menu())


    # My Tasks Flow (New)

    elif text == '🎛️ My Tasks':

        handle_my_tasks_start(chat_id)

        

    # Sign up system (User)

    elif text == '🔐 Sign Up':

        handle_signup_start(chat_id)

    

    elif state['step'] == 'signup_name':

        handle_signup_name(chat_id, text)

    

    elif state['step'] == 'signup_username':

        handle_signup_username(chat_id, text)

    

    elif state['step'] == 'signup_email':

        handle_signup_email(chat_id, text)

    

    elif state['step'] == 'signup_password':

        handle_signup_password(chat_id, text, current_user)

    

    # Login system (User)

    elif text == '🔓 Login':

        handle_login_start(chat_id)

    

    elif state['step'] == 'login_username':

        handle_login_username(chat_id, text)

    

    elif state['step'] == 'login_password':

        handle_login_password(chat_id, text, current_user)

    

    # Account management (Logged-in user)

    elif state.get('step') == 'logged_in':

        handle_logged_in_user(chat_id, text, current_user)

    

    # New: Admin withdrawal management

    elif text == '📝 Pending Withdrawals' and current_user == ADMIN_USERNAME:

        handle_pending_withdrawals(chat_id)

    

    elif text == '⚙️ Manage Withdrawal' and current_user == ADMIN_USERNAME:

        handle_manage_withdrawal_settings_start(chat_id)


    elif state.get('step') == 'manage_withdrawal_settings_menu':

        handle_manage_withdrawal_settings_menu(chat_id, text)


    elif state.get('step') == 'set_withdrawal_charge':

        handle_set_withdrawal_charge(chat_id, text)

    

    elif state.get('step') == 'set_min_withdrawal':

        handle_set_min_withdrawal(chat_id, text)

    

    else:

        bot.send_message(chat_id, "❌ Invalid command. Please select from the menu:", 

                       reply_markup=create_main_menu(current_user == ADMIN_USERNAME))


def handle_back_button(chat_id, state, current_user):

    """Handles logic for the '⬅️ Back' button based on current state."""

    # Admin-related back logic

    if state.get('step') in ['admin_password', 'wallet_management', 'edit_wallet_name', 

                             'edit_wallet_number', 'edit_wallet_type', 'admin_deposit_history_menu', 

                             'delete_deposit', 'confirm_delete_all', 'delete_single_deposit', 

                             'awaiting_single_deposit_deletion_confirmation', 'manage_balance_start', 

                             'manage_withdrawal_settings_menu', 'set_withdrawal_charge', 'set_min_withdrawal']:

        user_states[chat_id]['step'] = 'admin_panel'

        bot.send_message(chat_id, "👑 Admin Panel", reply_markup=admin_menu())

    

    # New balance management back logic

    elif state.get('step') in ['manage_balance_menu', 'add_dollar_amount', 'minus_dollar_amount', 'add_diamond_amount', 'minus_diamond_amount']:

        user_states[chat_id]['step'] = 'admin_panel'

        bot.send_message(chat_id, "👑 Admin Panel", reply_markup=admin_menu())

    

    # User-related back

    elif state.get('step') in ['deposit_wallet', 'deposit_amount', 'deposit_trxid', 'user_deposit_history',

                                'promote_title_description', 'promote_link_url', 'promote_visits_count',

                                'view_promotion_details', 'awaiting_visit', 'awaiting_screenshot_1', 'awaiting_screenshot_2',

                                'view_promotion_tasks', 'my_tasks_menu', 'review_my_task',

                                'withdrawal_wallet', 'withdrawal_amount', 'withdrawal_account_number', 'user_withdrawal_history']:

        

        if state.get('step') in ['promote_title_description', 'promote_link_url', 'promote_visits_count',

                                'view_promotion_details', 'awaiting_visit', 'awaiting_screenshot_1', 'awaiting_screenshot_2',

                                'view_promotion_tasks', 'my_tasks_menu', 'review_my_task']:

            user_states[chat_id]['step'] = 'promotions_earn_menu'

            bot.send_message(chat_id, "🔙 Returning to Promotions & Earn menu...", reply_markup=promotions_earn_menu())

        else:

            user_states[chat_id]['step'] = 'logged_in'

            bot.send_message(chat_id, "🔙 Returning to account menu...", reply_markup=account_menu())

    

    elif state.get('step') == 'promotions_earn_menu':

        user_states[chat_id]['step'] = 'logged_in'

        bot.send_message(chat_id, "🔙 Returning to account menu...", reply_markup=account_menu())


    elif state.get('step') in ['signup_name', 'signup_username', 'signup_email', 'signup_password',

                                'login_username', 'login_password', 'logged_in']:

        show_admin = current_user == ADMIN_USERNAME

        reset_user_state(chat_id)

        bot.send_message(chat_id, "🔙 Returning to main menu...", 

                       reply_markup=create_main_menu(show_admin))

    else:

        show_admin = current_user == ADMIN_USERNAME

        reset_user_state(chat_id)

        bot.send_message(chat_id, "🔙 Returning to main menu...", 

                       reply_markup=create_main_menu(show_admin))


def handle_admin_password(chat_id, text):

    """Handles admin password verification."""

    if text == ADMIN_PASSWORD:

        user_states[chat_id] = {'step': 'admin_panel'}

        bot.send_message(chat_id, "👑 Welcome to Admin Panel", reply_markup=admin_menu())

    else:

        bot.send_message(chat_id, "❌ Wrong password!", reply_markup=create_main_menu(True))

        reset_user_state(chat_id)


def handle_admin_panel(chat_id, text):

    """Handles actions within the admin panel."""

    if text == '👥 Total Users':

        total = len(users)

        bot.send_message(chat_id, f"👥 Total Registered Users: {total}", reply_markup=admin_menu())

    

    elif text == '💵 Total Balance':

        total_dollar = sum(float(u.get('dollar', '0.00000')) for u in users.values())

        total_diamond = sum(float(u.get('diamond', '0.00')) for u in users.values())

        msg = f"""📊 Total System Balance:

💰 Dollar: {total_dollar:.5f}

💎 Diamond: {total_diamond:.2f}"""

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=admin_menu())

    

    elif text == '📝 Pending Deposits':

        pending = [d for d in deposits if d.get('status') == 'pending']

        if not pending:

            bot.send_message(chat_id, "✅ No pending deposits", reply_markup=admin_menu())

        else:

            for deposit_item in pending:

                msg = f"""📌 Pending Deposit #{deposit_item.get('id', 'N/A')}

                

👤 User: {deposit_item.get('username', 'N/A')}

💳 Method: {WALLETS.get(deposit_item.get('wallet'), {}).get('name', 'Unknown')}

💵 Amount: {deposit_item.get('amount', 0)}

🔢 Transaction ID: {deposit_item.get('trxid', 'N/A')}

📅 Date: {deposit_item.get('date', 'N/A')}


Approve or reject?"""

                

                markup = types.InlineKeyboardMarkup()

                markup.add(

                    types.InlineKeyboardButton("✅ Approve", callback_data=f"approve_deposit_{deposit_item.get('id', 0)}"),

                    types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_deposit_{deposit_item.get('id', 0)}")

                )

                bot.send_message(chat_id, msg, reply_markup=markup)

            bot.send_message(chat_id, "Choose action for each deposit:", reply_markup=admin_menu())


    # New: Handle pending withdrawals

    elif text == '📝 Pending Withdrawals':

        pending = [w for w in withdrawals if w.get('status') == 'pending']

        if not pending:

            bot.send_message(chat_id, "✅ No pending withdrawals", reply_markup=admin_menu())

        else:

            for withdrawal_item in pending:

                msg = f"""📌 Pending Withdrawal #{withdrawal_item.get('id', 'N/A')}

                

👤 User: {withdrawal_item.get('username', 'N/A')}

💳 Method: {withdrawal_item.get('wallet_name', 'Unknown')}

💵 Amount: {withdrawal_item.get('amount', 0):.2f} (Net: {withdrawal_item.get('net_amount', 0):.2f})

🔢 Account Number: {withdrawal_item.get('account_number', 'N/A')}

📅 Date: {withdrawal_item.get('date', 'N/A')}


Approve or reject?"""

                

                markup = types.InlineKeyboardMarkup()

                markup.add(

                    types.InlineKeyboardButton("✅ Approve", callback_data=f"approve_withdrawal_{withdrawal_item.get('id', 0)}"),

                    types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_withdrawal_{withdrawal_item.get('id', 0)}")

                )

                bot.send_message(chat_id, msg, reply_markup=markup)

            bot.send_message(chat_id, "Choose action for each withdrawal:", reply_markup=admin_menu())

    

    elif text == '💳 Manage Wallets':

        user_states[chat_id] = {'step': 'wallet_management'}

        bot.send_message(chat_id, "💳 Select wallet to edit:", reply_markup=wallet_management_menu())

    

    elif text == '📊 Deposit History':

        user_states[chat_id] = {'step': 'admin_deposit_history_menu'}

        bot.send_message(chat_id, "Select timeframe for deposit history:", reply_markup=deposit_history_menu())

    

    elif text == '📝 Manage User Balance':

        user_states[chat_id]['step'] = 'manage_balance_start'

        bot.send_message(chat_id, "👤 Enter the username of the user whose balance you want to manage:", reply_markup=back_markup())

    

    # New: Manage Withdrawal settings

    elif text == '⚙️ Manage Withdrawal':

        handle_manage_withdrawal_settings_start(chat_id)

        

    else:

        bot.send_message(chat_id, "❌ Invalid option selected", reply_markup=admin_menu())


# --- New: Manage Withdrawal Settings (Admin) ---


def handle_manage_withdrawal_settings_start(chat_id):

    """Starts the withdrawal settings management for admin."""

    global WITHDRAWAL_CHARGE_PERCENT, MIN_WITHDRAWAL_DOLLAR

    user_states[chat_id]['step'] = 'manage_withdrawal_settings_menu'

    

    msg = f"""⚙️ Withdrawal Settings:

    

**Current Withdrawal Charge:** {WITHDRAWAL_CHARGE_PERCENT}%

**Current Minimum Withdrawal:** ${MIN_WITHDRAWAL_DOLLAR:.2f}


Select an option to change:"""

    

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)

    markup.add('💸 Set Withdrawal Charge %', '💵 Set Min Withdrawal Amount', '⬅️ Back')

    

    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=markup)


def handle_manage_withdrawal_settings_menu(chat_id, text):

    """Handles admin's selection for withdrawal settings."""

    if text == '💸 Set Withdrawal Charge %':

        user_states[chat_id]['step'] = 'set_withdrawal_charge'

        bot.send_message(chat_id, "Enter new withdrawal charge percentage (e.g., 10 for 10%):", reply_markup=back_markup())

    elif text == '💵 Set Min Withdrawal Amount':

        user_states[chat_id]['step'] = 'set_min_withdrawal'

        bot.send_message(chat_id, "Enter new minimum withdrawal amount in dollars (e.g., 5.0):", reply_markup=back_markup())

    else:

        handle_manage_withdrawal_settings_start(chat_id)


def handle_set_withdrawal_charge(chat_id, text):

    """Handles setting a new withdrawal charge percentage."""

    global WITHDRAWAL_CHARGE_PERCENT

    try:

        new_charge = float(text)

        if new_charge < 0:

            raise ValueError

        

        WITHDRAWAL_CHARGE_PERCENT = new_charge

        save_admin_settings()

        

        bot.send_message(chat_id, f"✅ Withdrawal charge successfully set to {WITHDRAWAL_CHARGE_PERCENT}%.", reply_markup=admin_menu())

        user_states[chat_id]['step'] = 'admin_panel'

    except ValueError:

        bot.send_message(chat_id, "❌ Invalid percentage. Please enter a valid number.", reply_markup=back_markup())

        user_states[chat_id]['step'] = 'set_withdrawal_charge'


def handle_set_min_withdrawal(chat_id, text):

    """Handles setting a new minimum withdrawal amount."""

    global MIN_WITHDRAWAL_DOLLAR

    try:

        new_min = float(text)

        if new_min <= 0:

            raise ValueError

        

        MIN_WITHDRAWAL_DOLLAR = new_min

        save_admin_settings()

        

        bot.send_message(chat_id, f"✅ Minimum withdrawal amount successfully set to ${MIN_WITHDRAWAL_DOLLAR:.2f}.", reply_markup=admin_menu())

        user_states[chat_id]['step'] = 'admin_panel'

    except ValueError:

        bot.send_message(chat_id, "❌ Invalid amount. Please enter a valid number greater than 0.", reply_markup=back_markup())

        user_states[chat_id]['step'] = 'set_min_withdrawal'


# --- New Balance Management System Handlers ---


def handle_manage_balance_start(chat_id, text):

    """Handles username input for balance management."""

    username_to_manage = text.strip()

    if username_to_manage not in users:

        bot.send_message(chat_id, "❌ User not found. Please enter a valid username:", reply_markup=back_markup())

        return

    

    user_states[chat_id]['username_to_manage'] = username_to_manage

    user_states[chat_id]['step'] = 'manage_balance_menu'

    

    user = users[username_to_manage]

    msg = f"""💰 **User Balance for {username_to_manage}:**

    

**Dollar Balance:** {float(user.get('dollar', 0)):.5f}

**Diamond Balance:** {float(user.get('diamond', 0)):.2f}


Select an action:"""

    

    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=manage_balance_menu())


def handle_manage_balance_menu(chat_id, text):

    """Handles action selection for balance management."""

    username_to_manage = user_states[chat_id].get('username_to_manage')

    if not username_to_manage or username_to_manage not in users:

        bot.send_message(chat_id, "❌ User not found. Please start over.", reply_markup=admin_menu())

        user_states[chat_id]['step'] = 'admin_panel'

        return


    if text == '💰 Add Dollar':

        user_states[chat_id]['step'] = 'add_dollar_amount'

        bot.send_message(chat_id, "Enter dollar amount to add:", reply_markup=back_markup())

    elif text == '💰 Minus Dollar':

        user_states[chat_id]['step'] = 'minus_dollar_amount'

        bot.send_message(chat_id, "Enter dollar amount to subtract:", reply_markup=back_markup())

    elif text == '💎 Add Diamond':

        user_states[chat_id]['step'] = 'add_diamond_amount'

        bot.send_message(chat_id, "Enter diamond amount to add:", reply_markup=back_markup())

    elif text == '💎 Minus Diamond':

        user_states[chat_id]['step'] = 'minus_diamond_amount'

        bot.send_message(chat_id, "Enter diamond amount to subtract:", reply_markup=back_markup())

    else:

        bot.send_message(chat_id, "❌ Invalid option selected", reply_markup=manage_balance_menu())


def update_balance(chat_id, amount_str, balance_type, action):

    """Generic function to update user balance."""

    username_to_manage = user_states[chat_id].get('username_to_manage')

    

    try:

        amount = float(amount_str)

        if amount < 0:

            raise ValueError("Amount cannot be negative")

        

        user = users[username_to_manage]

        current_balance = float(user.get(balance_type, 0))


        if action == 'add':

            new_balance = current_balance + amount

        elif action == 'minus':

            new_balance = current_balance - amount

            if new_balance < 0:

                new_balance = 0 # Prevent negative balance


        user[balance_type] = str(new_balance)

        save_data('users.pkl', users)

        

        msg = f"✅ Successfully updated {username_to_manage}'s balance."

        msg += f"\n**New {balance_type.capitalize()} Balance:** {new_balance:.5f if balance_type == 'dollar' else new_balance:.2f}"

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=admin_menu())

        

        # Notify the user whose balance was changed

        user_chat_id = next((cid for cid, state in user_states.items() 

                            if state.get('username') == username_to_manage), None)

        if user_chat_id:

            action_text = 'added to' if action == 'add' else 'subtracted from'

            notification = f"🔔 Your {balance_type} balance has been changed by an admin. "

            notification += f"{amount:.5f if balance_type == 'dollar' else amount:.2f} {balance_type} was {action_text} your account. "

            notification += f"Your new balance is {new_balance:.5f if balance_type == 'dollar' else new_balance:.2f}."

            bot.send_message(user_chat_id, notification)


    except ValueError:

        bot.send_message(chat_id, "❌ Invalid amount. Please enter a number.", reply_markup=back_markup())

    

    user_states[chat_id]['step'] = 'admin_panel'



def handle_add_dollar_amount(chat_id, text):

    """Handles adding dollar amount."""

    update_balance(chat_id, text, 'dollar', 'add')


def handle_minus_dollar_amount(chat_id, text):

    """Handles subtracting dollar amount."""

    update_balance(chat_id, text, 'dollar', 'minus')


def handle_add_diamond_amount(chat_id, text):

    """Handles adding diamond amount."""

    update_balance(chat_id, text, 'diamond', 'add')


def handle_minus_diamond_amount(chat_id, text):

    """Handles subtracting diamond amount."""

    update_balance(chat_id, text, 'diamond', 'minus')


# --- Existing functions (unchanged) ---


def handle_admin_deposit_history(chat_id, text):

    """Handles filtering and displaying deposit history for admin."""

    timeframes = {

        '📅 Today': 'Today',

        '📅 Yesterday': 'Yesterday',

        '📅 Last 7 Days': 'Last 7 Days',

        '📅 This Month': 'This Month',

        '📅 All Time': 'All Time',

        '🗑️ Delete History': 'Delete'

    }

    

    if text == '🗑️ Delete History':

        user_states[chat_id]['step'] = 'delete_deposit'

        bot.send_message(chat_id, "Select deletion option:", reply_markup=deposit_delete_menu())

    elif text in timeframes and timeframes[text] != 'Delete':

        timeframe = timeframes[text]

        filtered_deposits = filter_deposits_by_timeframe(timeframe)

        

        if not filtered_deposits:

            bot.send_message(chat_id, f"No deposits found for {timeframe}", reply_markup=deposit_history_menu())

            return

        

        total_deposits = len(filtered_deposits)

        total_amount = sum(float(d['amount']) for d in filtered_deposits)

        total_charge = sum(calculate_charge(float(d['amount']))[0] for d in filtered_deposits)

        

        msg = f"""📊 Deposit History ({timeframe})

        

**Total Deposits:** {total_deposits}

**Total Amount:** {total_amount:.2f}

**Total Charge ({DEPOSIT_CHARGE_PERCENT}%):** {total_charge:.2f}

**Net Amount:** {total_amount - total_charge:.2f}


Recent Deposits:"""

        

        for deposit_item in filtered_deposits[-5:]:

            charge_amount, charge_percent = calculate_charge(float(deposit_item['amount']))

            msg += f"""

            

---

📅 {deposit_item.get('date', 'N/A')}

👤 {deposit_item.get('username', 'N/A')}

💵 Amount: {deposit_item.get('amount', 0)} (Charge: {charge_amount:.2f} @ {charge_percent}%)

💳 Method: {WALLETS.get(deposit_item.get('wallet'), {}).get('name', 'Unknown')}

🔢 TrxID: {deposit_item.get('trxid', 'N/A')}

✅ Status: {deposit_item.get('status', 'N/A')}"""

        

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=deposit_history_menu())

    else:

        bot.send_message(chat_id, "❌ Invalid timeframe selected", reply_markup=deposit_history_menu())


def handle_delete_deposit(chat_id, text):

    """Handles navigation for deposit deletion options."""

    if text == '❌ Delete Single Deposit':

        user_states[chat_id]['step'] = 'delete_single_deposit'

        bot.send_message(chat_id, "অনুগ্রহ করে সেই ডিপোজিট লেনদেন আইডিটি লিখুন যেটি আপনি মুছে ফেলতে চান।", reply_markup=back_markup())

    elif text == '🗑️ Delete All Deposits':

        user_states[chat_id]['step'] = 'confirm_delete_all'

        bot.send_message(chat_id, "⚠️ আপনি কি নিশ্চিত যে আপনি সমস্ত ডিপোজিট হিস্টরি মুছে ফেলতে চান? এটি ফিরিয়ে আনা যাবে না!\n\nএগিয়ে যেতে **'CONFIRM DELETE'** টাইপ করুন:", 

                       parse_mode='Markdown', reply_markup=back_markup())

    else:

        bot.send_message(chat_id, "❌ Invalid option selected", reply_markup=deposit_delete_menu())


def handle_delete_single_deposit(chat_id, trxid_to_find):

    """Finds deposits by TrxID and asks for confirmation to delete."""

    found_deposits = [d for d in deposits if d.get('trxid') == trxid_to_find]

    

    if not found_deposits:

        bot.send_message(chat_id, "❌ এই লেনদেন আইডি দিয়ে কোনো ডিপোজিট খুঁজে পাওয়া যায়নি।", reply_markup=deposit_delete_menu())

        user_states[chat_id]['step'] = 'delete_deposit'

        return


    msg = f"🔍 লেনদেন আইডি: **{trxid_to_find}** এর সাথে সম্পর্কিত ডিপোজিট বিবরণ:\n\n"

    for deposit_item in found_deposits:

        charge_amount, charge_percent = calculate_charge(float(deposit_item['amount']))

        msg += f"""

---

📅 তারিখ: {deposit_item.get('date', 'N/A')}

👤 ব্যবহারকারী: {deposit_item.get('username', 'N/A')}

💵 পরিমাণ: {deposit_item.get('amount', 0)} (চার্জ: {charge_amount:.2f} @ {charge_percent}%)

💳 পদ্ধতি: {WALLETS.get(deposit_item.get('wallet'), {}).get('name', 'Unknown')}

✅ স্ট্যাটাস: {deposit_item.get('status', 'N/A')}

ডিপোজিট আইডি: {deposit_item.get('id', 'N/A')}

"""

    msg += "\nআপনি কি এই ডিপোজিট(গুলি) মুছে ফেলতে চান?"

    

    markup = types.InlineKeyboardMarkup()

    markup.add(types.InlineKeyboardButton("✅ CONFIRM DELETE", callback_data=f"confirm_delete_trxid_{trxid_to_find}"))

    markup.add(types.InlineKeyboardButton("❌ Cancel", callback_data="cancel_delete_trxid"))


    user_states[chat_id]['trxid_to_delete'] = trxid_to_find

    user_states[chat_id]['step'] = 'awaiting_single_deposit_deletion_confirmation'

    

    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=markup)



@bot.callback_query_handler(func=lambda call: call.data.startswith('confirm_delete_trxid_') or call.data == 'cancel_delete_trxid')

def handle_single_deposit_deletion_callback(call):

    """Handles the callback for confirming or canceling single deposit deletion."""

    chat_id = call.message.chat.id

    

    if call.data.startswith('confirm_delete_trxid_'):

        trxid_to_delete = call.data.split('confirm_delete_trxid_')[1]

        

        global deposits, transactions

        initial_deposit_count = len(deposits)

        

        deposits_before_delete = list(deposits)

        deposits = [d for d in deposits if d.get('trxid') != trxid_to_delete]

        

        if trxid_to_delete in transactions:

            transactions.remove(trxid_to_delete)

        

        save_data('deposits.pkl', deposits)

        save_data('transactions.pkl', transactions)

        

        if len(deposits) < initial_deposit_count:

            bot.edit_message_text(

                chat_id=chat_id,

                message_id=call.message.message_id,

                text=f"✅ লেনদেন আইডি: **{trxid_to_delete}** এর সাথে সম্পর্কিত ডিপোজিট(গুলি) সফলভাবে মুছে ফেলা হয়েছে।",

                parse_mode='Markdown',

                reply_markup=None

            )

            bot.send_message(chat_id, "ডিপোজিট হিস্টরি মেনুতে ফিরে যান:", reply_markup=admin_menu())

        else:

            bot.edit_message_text(

                chat_id=chat_id,

                message_id=call.message.message_id,

                text=f"❌ লেনদেন আইডি: **{trxid_to_find}** এর সাথে কোনো ডিপোজিট খুঁজে পাওয়া যায়নি, অথবা মুছতে সমস্যা হয়েছে।",

                parse_mode='Markdown',

                reply_markup=None

            )

            bot.send_message(chat_id, "ডিপোজিট হিস্টরি মেনুতে ফিরে যান:", reply_markup=admin_menu())

        

        user_states[chat_id]['step'] = 'admin_panel'

        bot.answer_callback_query(call.id, "ডিপোজিট মুছে ফেলা হয়েছে।")

    

    elif call.data == 'cancel_delete_trxid':

        bot.edit_message_text(

            chat_id=chat_id,

            message_id=call.message.message_id,

            text="ডিলিট বাতিল করা হয়েছে।",

            reply_markup=None

        )

        bot.send_message(chat_id, "ডিপোজিট ডিলিট মেনুতে ফিরে যান:", reply_markup=deposit_delete_menu())

        user_states[chat_id]['step'] = 'delete_deposit'

        bot.answer_callback_query(call.id, "ডিলিট বাতিল করা হয়েছে।")



def handle_confirm_delete_all(chat_id, text):

    """Handles confirmation for deleting all deposit history."""

    if text == 'CONFIRM DELETE':

        global deposits, transactions

        deposits.clear()

        save_data('deposits.pkl', deposits)

        transactions.clear()

        save_data('transactions.pkl', transactions)

        bot.send_message(chat_id, "✅ All deposit history has been deleted!", reply_markup=admin_menu())

        user_states[chat_id]['step'] = 'admin_panel'

    else:

        bot.send_message(chat_id, "Deletion canceled", reply_markup=deposit_delete_menu())

        user_states[chat_id]['step'] = 'delete_deposit'


def handle_wallet_management(chat_id, text):

    """Handles selection of wallet for editing by admin."""

    wallet_map = {

        '📱 Edit Bkash': 'bkash',

        '📱 Edit Nagad': 'nagad',

        '📱 Edit Upay': 'upay',

        '📱 Edit Payeer': 'payeer'

    }

    

    if text in wallet_map:

        wallet_key = wallet_map[text]

        user_states[chat_id]['editing_wallet'] = wallet_key

        user_states[chat_id]['step'] = 'edit_wallet_name'

        

        wallet = WALLETS.get(wallet_key, {})

        msg = f"""Editing {wallet.get('name', wallet_key)} wallet:

        

**Current Name:** {wallet.get('name', 'Not set')}

**Current Number:** {wallet.get('number', 'Not set')}

**Current Type:** {wallet.get('type', 'Not set')}


Please enter new name for this wallet:"""

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=back_markup())

    else:

        bot.send_message(chat_id, "❌ Invalid option selected", reply_markup=wallet_management_menu())


def handle_edit_wallet_name(chat_id, text):

    """Handles updating the name of a selected wallet."""

    wallet_key = user_states[chat_id].get('editing_wallet')

    if wallet_key not in WALLETS:

        bot.send_message(chat_id, "❌ Wallet not found", reply_markup=wallet_management_menu())

        user_states[chat_id]['step'] = 'wallet_management'

        return

    

    WALLETS[wallet_key]['name'] = text

    user_states[chat_id]['step'] = 'edit_wallet_number'

    bot.send_message(chat_id, "📱 Enter new wallet number:", reply_markup=back_markup())


def handle_edit_wallet_number(chat_id, text):

    """Handles updating the number of a selected wallet."""

    wallet_key = user_states[chat_id].get('editing_wallet')

    if wallet_key not in WALLETS:

        bot.send_message(chat_id, "❌ Wallet not found", reply_markup=wallet_management_menu())

        user_states[chat_id]['step'] = 'wallet_management'

        return

    

    WALLETS[wallet_key]['number'] = text

    user_states[chat_id]['step'] = 'edit_wallet_type'

    bot.send_message(chat_id, "💳 Select wallet type:", reply_markup=wallet_type_menu())


def handle_edit_wallet_type(chat_id, text):

    """Handles updating the type of a selected wallet and saves changes."""

    wallet_key = user_states[chat_id].get('editing_wallet')

    if wallet_key not in WALLETS:

        bot.send_message(chat_id, "❌ Wallet not found", reply_markup=wallet_management_menu())

        user_states[chat_id]['step'] = 'wallet_management'

        return

    

    if text in ['Personal', 'Business', 'Wallet', 'Bank']:

        WALLETS[wallet_key]['type'] = text

        save_wallets()

        

        wallet = WALLETS[wallet_key]

        msg = f"""✅ Wallet updated successfully:

        

**Name:** {wallet.get('name')}

**Number:** {wallet.get('number')}

**Type:** {wallet.get('type')}"""

        

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=wallet_management_menu())

        user_states[chat_id]['step'] = 'wallet_management'

    else:

        bot.send_message(chat_id, "❌ Invalid wallet type selected", reply_markup=wallet_type_menu())


# --- Deposit Process (User) ---

def handle_deposit_start(chat_id):

    """Starts the deposit process for a user."""

    if not is_logged_in(chat_id):

        bot.send_message(chat_id, "❌ Please login first", reply_markup=create_main_menu())

        return

    

    user_states[chat_id]['step'] = 'deposit_wallet'

    bot.send_message(chat_id, "💳 Select payment method:", reply_markup=wallet_menu())


def handle_wallet_selection(chat_id, text):

    """Handles user's wallet selection for deposit."""

    wallet_map = {

        '📱 বিকাশ': 'bkash',

        '📱 নগদ': 'nagad',

        '📱 উপায়': 'upay',

        '📱 Payeer': 'payeer'

    }

    

    if text in wallet_map:

        wallet = wallet_map[text]

        user_states[chat_id]['deposit_wallet'] = wallet

        user_states[chat_id]['step'] = 'deposit_amount'

        

        wallet_info = WALLETS.get(wallet, {'name': 'Unknown', 'type': 'Unknown', 'number': 'N/A'})

        msg = f"""📌 {wallet_info['name']} Deposit:

        

**🔢 {wallet_info['type']} Number:** `{wallet_info['number']}`


💵 Now enter the amount you want to deposit:"""

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=back_markup())

    else:

        bot.send_message(chat_id, "❌ Invalid wallet selected", reply_markup=wallet_menu())


def handle_deposit_amount(chat_id, text):

    """Handles user's deposit amount input."""

    try:

        amount = float(text)

        if amount <= 0:

            raise ValueError("Amount must be positive")

        

        charge_amount, charge_percent = calculate_charge(amount)

        net_amount = amount - charge_amount

        

        user_states[chat_id]['deposit_amount'] = amount

        user_states[chat_id]['charge_amount'] = charge_amount

        user_states[chat_id]['step'] = 'deposit_trxid'

        

        msg = f"""**💵 Deposit Amount:** {amount:.2f}

**💸 Charge ({charge_percent}%):** {charge_amount:.2f}

**💰 Net Amount:** {net_amount:.2f}


🔢 Now enter your transaction ID:"""

        

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=back_markup())

    except ValueError:

        bot.send_message(chat_id, "❌ Invalid amount. Please enter a valid number greater than 0")


def handle_deposit_trxid(chat_id, text):

    """Handles user's transaction ID input and submits deposit request."""

    username = get_username(chat_id)

    if not username or username not in users:

        bot.send_message(chat_id, "❌ User not found. Please login again.", reply_markup=create_main_menu())

        reset_user_state(chat_id)

        return

    

    trxid = text.strip()

    if not trxid:

        bot.send_message(chat_id, "❌ Transaction ID cannot be empty")

        return

    

    if any(d['trxid'] == trxid for d in deposits):

        bot.send_message(chat_id, "❌ This transaction ID has already been used. Please contact support if this is an error.")

        user_states[chat_id] = {'step': 'logged_in', 'username': username} 

        bot.send_message(chat_id, "Choose an option from your account menu:", reply_markup=account_menu())

        return

    

    wallet = user_states[chat_id].get('deposit_wallet', 'unknown')

    amount = user_states[chat_id].get('deposit_amount', 0)

    charge_amount = user_states[chat_id].get('charge_amount', 0)

    

    deposit_data = {

        'username': username,

        'wallet': wallet,

        'amount': amount,

        'charge': charge_amount,

        'charge_percent': DEPOSIT_CHARGE_PERCENT,

        'net_amount': amount - charge_amount,

        'trxid': trxid,

        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

        'status': 'pending',

        'id': str(uuid.uuid4())

    }

    

    deposits.append(deposit_data)

    save_data('deposits.pkl', deposits)

    

    if ADMIN_CHAT_ID:

        wallet_info = WALLETS.get(wallet, {'name': 'Unknown', 'type': 'Unknown'})

        msg = f"""🆕 New Deposit Request #{deposit_data['id'][:8]}...

            

**👤 User:** {username}

**💳 Method:** {wallet_info.get('name', 'Unknown')}

**💵 Amount:** {amount:.2f}

**💸 Charge ({DEPOSIT_CHARGE_PERCENT}%):** {charge_amount:.2f}

**💰 Net Amount:** {amount - charge_amount:.2f}

**🔢 Transaction ID:** `{trxid}`

**📅 Date:** {deposit_data['date']}"""

        

        markup = types.InlineKeyboardMarkup()

        markup.add(

            types.InlineKeyboardButton("✅ Approve", callback_data=f"approve_deposit_{deposit_data['id']}"),

            types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_deposit_{deposit_data['id']}")

        )

        

        bot.send_message(ADMIN_CHAT_ID, msg, parse_mode='Markdown', reply_markup=markup)

    

    bot.send_message(chat_id, "✅ Deposit request submitted! Admin will review it soon.", 

                   reply_markup=account_menu())

    user_states[chat_id] = {'step': 'logged_in', 'username': username}


def handle_user_deposit_history(chat_id):

    """Displays the deposit history for the logged-in user."""

    username = get_username(chat_id)

    if not username:

        bot.send_message(chat_id, "❌ Please login first to view deposit history.", reply_markup=create_main_menu())

        return


    user_deposits = [d for d in deposits if d.get('username') == username]

    

    if not user_deposits:

        bot.send_message(chat_id, "ℹ️ আপনার কোনো ডিপোজিট হিস্টরি নেই।", reply_markup=account_menu())

        return

    

    msg = "📊 আপনার ডিপোজিট হিস্টরি:\n\n"

    user_deposits.sort(key=lambda x: datetime.strptime(x['date'], "%Y-%m-%d %H:%M:%S"), reverse=True)


    for d in user_deposits:

        status_emoji = "⏳" if d.get('status') == 'pending' else \

                       "✅" if d.get('status') == 'approved' else \

                       "❌" if d.get('status') == 'rejected' else "❓"

        

        msg += f"""---

**📅 তারিখ:** {d.get('date', 'N/A')}

**💵 পরিমাণ:** {d.get('amount', 0):.2f}

**💳 পদ্ধতি:** {WALLETS.get(d.get('wallet'), {}).get('name', 'Unknown')}

**🔢 TrxID:** `{d.get('trxid', 'N/A')}`

**স্ট্যাটাস:** {status_emoji} {d.get('status', 'N/A').capitalize()}

"""

    

    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=account_menu())

    user_states[chat_id]['step'] = 'user_deposit_history'


# New: Withdrawal Process (User)

def handle_withdrawal_start(chat_id):

    """Starts the withdrawal process for a user."""

    if not is_logged_in(chat_id):

        bot.send_message(chat_id, "❌ Please login first", reply_markup=create_main_menu())

        return


    user = users.get(get_username(chat_id))

    if float(user.get('dollar', 0)) < MIN_WITHDRAWAL_DOLLAR:

        bot.send_message(chat_id, f"❌ আপনার ব্যালেন্স যথেষ্ট নয়। উত্তোলনের জন্য আপনার সর্বনিম্ন ${MIN_WITHDRAWAL_DOLLAR:.2f} ডলার প্রয়োজন।", reply_markup=account_menu())

        user_states[chat_id]['step'] = 'logged_in'

        return


    user_states[chat_id]['step'] = 'withdrawal_wallet'

    bot.send_message(chat_id, "💳 উত্তোলনের জন্য একটি পেমেন্ট পদ্ধতি বেছে নিন:", reply_markup=withdrawal_wallet_menu())


def handle_withdrawal_wallet_selection(chat_id, text):

    """Handles user's wallet selection for withdrawal."""

    wallet_map = {

        '📱 বিকাশ': 'bkash',

        '📱 নগদ': 'nagad',

        '📱 উপায়': 'upay',

        '📱 Payeer': 'payeer'

    }

    

    if text in wallet_map:

        wallet_key = wallet_map[text]

        user_states[chat_id]['withdrawal_wallet'] = wallet_key

        user_states[chat_id]['withdrawal_wallet_name'] = WALLETS[wallet_key]['name']

        user_states[chat_id]['step'] = 'withdrawal_amount'

        

        bot.send_message(chat_id, f"💵 কত টাকা উত্তোলন করতে চান? (সর্বনিম্ন ${MIN_WITHDRAWAL_DOLLAR:.2f}):", parse_mode='Markdown', reply_markup=back_markup())

    else:

        bot.send_message(chat_id, "❌ Invalid wallet selected", reply_markup=withdrawal_wallet_menu())


def handle_withdrawal_amount(chat_id, text):

    """Handles user's withdrawal amount input."""

    username = get_username(chat_id)

    user = users.get(username)

    

    try:

        amount = float(text)

        if amount < MIN_WITHDRAWAL_DOLLAR:

            bot.send_message(chat_id, f"❌ উত্তোলনের পরিমাণ ${MIN_WITHDRAWAL_DOLLAR:.2f} এর কম হতে পারে না।", reply_markup=back_markup())

            return

            

        if amount > float(user.get('dollar', 0)):

            bot.send_message(chat_id, "❌ আপনার অ্যাকাউন্টে পর্যাপ্ত ডলার নেই।", reply_markup=back_markup())

            return

            

        charge_amount, charge_percent = calculate_withdrawal_charge(amount)

        net_amount = amount - charge_amount

        

        user_states[chat_id]['withdrawal_amount'] = amount

        user_states[chat_id]['net_amount'] = net_amount

        user_states[chat_id]['step'] = 'withdrawal_account_number'

        

        msg = f"""**💵 উত্তোলনের পরিমাণ:** {amount:.2f}

**💸 চার্জ ({charge_percent}%):** {charge_amount:.2f}

**💰 আপনি পাবেন:** {net_amount:.2f}


📱 এখন আপনার {user_states[chat_id]['withdrawal_wallet_name']} অ্যাকাউন্ট নম্বরটি দিন:"""

        

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=back_markup())

        

    except ValueError:

        bot.send_message(chat_id, "❌ Invalid amount. Please enter a valid number.", reply_markup=back_markup())


def handle_withdrawal_account_number(chat_id, text):

    """Handles user's withdrawal account number and submits the request."""

    username = get_username(chat_id)

    user = users.get(username)

    

    wallet_key = user_states[chat_id].get('withdrawal_wallet')

    wallet_name = user_states[chat_id].get('withdrawal_wallet_name')

    amount = user_states[chat_id].get('withdrawal_amount')

    net_amount = user_states[chat_id].get('net_amount')

    account_number = text.strip()

    

    # Deduct amount from user's balance immediately

    user['dollar'] = str(float(user.get('dollar', 0)) - amount)

    

    withdrawal_data = {

        'id': str(uuid.uuid4()),

        'username': username,

        'wallet_key': wallet_key,

        'wallet_name': wallet_name,

        'amount': amount,

        'charge': amount - net_amount,

        'charge_percent': WITHDRAWAL_CHARGE_PERCENT,

        'net_amount': net_amount,

        'account_number': account_number,

        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

        'status': 'pending'

    }

    

    withdrawals.append(withdrawal_data)

    save_data('withdrawals.pkl', withdrawals)

    save_data('users.pkl', users)

    

    if ADMIN_CHAT_ID:

        msg = f"""🆕 New Withdrawal Request #{withdrawal_data['id'][:8]}...

            

**👤 User:** {username}

**💳 Method:** {wallet_name}

**💵 Amount:** {amount:.2f}

**💸 Charge ({WITHDRAWAL_CHARGE_PERCENT}%):** {amount - net_amount:.2f}

**💰 Net Amount:** {net_amount:.2f}

**🔢 Account Number:** `{account_number}`

**📅 Date:** {withdrawal_data['date']}"""

        

        markup = types.InlineKeyboardMarkup()

        markup.add(

            types.InlineKeyboardButton("✅ Approve", callback_data=f"approve_withdrawal_{withdrawal_data['id']}"),

            types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_withdrawal_{withdrawal_data['id']}")

        )

        

        bot.send_message(ADMIN_CHAT_ID, msg, parse_mode='Markdown', reply_markup=markup)

    

    bot.send_message(chat_id, "✅ আপনার উত্তোলনের অনুরোধটি সফলভাবে জমা দেওয়া হয়েছে। অ্যাডমিন এটি পর্যালোচনা করে শীঘ্রই পাঠিয়ে দেবে।", 

                   reply_markup=account_menu())

    user_states[chat_id] = {'step': 'logged_in', 'username': username}


def handle_user_withdrawal_history(chat_id):

    """Displays the withdrawal history for the logged-in user."""

    username = get_username(chat_id)

    if not username:

        bot.send_message(chat_id, "❌ Please login first to view withdrawal history.", reply_markup=create_main_menu())

        return


    user_withdrawals = [w for w in withdrawals if w.get('username') == username]

    

    if not user_withdrawals:

        bot.send_message(chat_id, "ℹ️ আপনার কোনো উত্তোলনের হিস্টরি নেই।", reply_markup=account_menu())

        return

    

    msg = "📊 আপনার উত্তোলনের হিস্টরি:\n\n"

    user_withdrawals.sort(key=lambda x: datetime.strptime(x['date'], "%Y-%m-%d %H:%M:%S"), reverse=True)


    for w in user_withdrawals:

        status_emoji = "⏳" if w.get('status') == 'pending' else \

                       "✅" if w.get('status') == 'approved' else \

                       "❌" if w.get('status') == 'rejected' else "❓"

        

        msg += f"""---

**📅 তারিখ:** {w.get('date', 'N/A')}

**💵 পরিমাণ:** {w.get('amount', 0):.2f} (Net: {w.get('net_amount', 0):.2f})

**💳 পদ্ধতি:** {w.get('wallet_name', 'Unknown')}

**স্ট্যাটাস:** {status_emoji} {w.get('status', 'N/A').capitalize()}

"""

    

    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=account_menu())

    user_states[chat_id]['step'] = 'user_withdrawal_history'



# New Promotion & Earn Features Handlers


def handle_promotions_earn_start(chat_id):

    """Starts the Promotions & Earn menu."""

    if not is_logged_in(chat_id):

        bot.send_message(chat_id, "❌ Please login first.", reply_markup=create_main_menu())

        return

    user_states[chat_id]['step'] = 'promotions_earn_menu'

    bot.send_message(chat_id, "✨ Promotions & Earn Features:", reply_markup=promotions_earn_menu())


def handle_promote_link_start(chat_id):

    """Starts the 'Promote Your Link' process."""

    username = get_username(chat_id)

    if not username:

        bot.send_message(chat_id, "❌ Please login first.", reply_markup=create_main_menu())

        return

    

    user_states[chat_id] = {'step': 'promote_title_description', 'username': username,

                            'promotion_data': {

                                'owner_username': username,

                                'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

                                'visit_duration': DEFAULT_VISIT_DURATION_SECONDS,

                                'screenshots_required': 2,

                                'current_visits': 0,

                                'approved_visits': 0,

                                'status': 'active'

                            }}

    bot.send_message(chat_id, "আপনার লিংকের জন্য একটি টাইটেল বা ডিসক্রিপশন দিন:", reply_markup=back_markup())


def handle_promote_title_description(chat_id, text):

    """Handles the title/description for the promotion."""

    user_states[chat_id]['promotion_data']['title_description'] = text

    user_states[chat_id]['step'] = 'promote_link_url'

    bot.send_message(chat_id, "আপনি যে সাইটটি ভিজিট করাতে চান, সেটির সম্পূর্ণ লিংক দিন (যেমন: https://example.com):", reply_markup=back_markup())


def handle_promote_link_url(chat_id, text):

    """Handles the URL for the promotion."""

    if not (text.startswith('http://') or text.startswith('https://')):

        bot.send_message(chat_id, "❌ অনুগ্রহ করে একটি বৈধ URL দিন যা http:// অথবা https:// দিয়ে শুরু হয়।", reply_markup=back_markup())

        return


    user_states[chat_id]['promotion_data']['link_url'] = text

    user_states[chat_id]['step'] = 'promote_visits_count'

    bot.send_message(chat_id, f"কতজন ভিজিটর চান (Min: {MIN_VISITS}, Max: {MAX_VISITS})?\n\nপ্রতি 1000 ভিজিটে: ${COST_PER_1000_VISITS_DOLLAR:.2f} এবং {COST_PER_1000_VISITS_DIAMOND} ডায়মন্ড কাটা হবে।", reply_markup=promote_visits_menu())


def handle_promote_visits_count(chat_id, text):

    """Handles the number of visits for the promotion and deducts balance."""

    try:

        visits_count = int(text)

        if not (MIN_VISITS <= visits_count <= MAX_VISITS):

            bot.send_message(chat_id, f"❌ ভিজিটের সংখ্যা {MIN_VISITS} থেকে {MAX_VISITS} এর মধ্যে হতে হবে।", reply_markup=promote_visits_menu())

            return

        

        username = get_username(chat_id)

        user = users.get(username)


        num_thousands = visits_count / 1000

        required_dollar = num_thousands * COST_PER_1000_VISITS_DOLLAR

        required_diamond = num_thousands * COST_PER_1000_VISITS_DIAMOND


        if float(user.get('dollar', 0)) < required_dollar or float(user.get('diamond', 0)) < required_diamond:

            bot.send_message(chat_id, f"❌ আপনার পর্যাপ্ত ব্যালেন্স নেই। এই প্রমোশনের জন্য আপনার ${required_dollar:.2f} ডলার এবং {required_diamond} ডায়মন্ড প্রয়োজন।", reply_markup=promotions_earn_menu())

            user_states[chat_id]['step'] = 'promotions_earn_menu'

            return


        user['dollar'] = str(float(user['dollar']) - required_dollar)

        user['diamond'] = str(float(user['diamond']) - required_diamond)

        

        user_states[chat_id]['promotion_data']['target_visits'] = visits_count

        user_states[chat_id]['promotion_data']['cost_dollar'] = required_dollar

        user_states[chat_id]['promotion_data']['cost_diamond'] = required_diamond

        user_states[chat_id]['promotion_data']['id'] = str(uuid.uuid4())


        promotions.append(user_states[chat_id]['promotion_data'])

        save_data('promotions.pkl', promotions)

        save_data('users.pkl', users)


        bot.send_message(chat_id, f"✅ আপনার প্রমোশন সফলভাবে সাবমিট করা হয়েছে!\n"

                                f"কাটা হয়েছে: ${required_dollar:.2f} ডলার এবং {required_diamond} ডায়মন্ড।", 

                                reply_markup=promotions_earn_menu())

        user_states[chat_id] = {'step': 'promotions_earn_menu', 'username': username}


    except ValueError:

        bot.send_message(chat_id, "❌ অনুগ্রহ করে একটি সঠিক সংখ্যা দিন।", reply_markup=promote_visits_menu())


# Visit & Earn related handlers

def handle_visit_earn_start(chat_id):

    """Displays available promotions for users to visit and earn."""

    available_promotions = [p for p in promotions if p['status'] == 'active' and p['approved_visits'] < p['target_visits'] and p['owner_username'] != get_username(chat_id)]

    

    if not available_promotions:

        bot.send_message(chat_id, "এই মুহূর্তে কোনো ভিজিট করার টাস্ক নেই।", reply_markup=promotions_earn_menu())

        return

    

    markup = types.InlineKeyboardMarkup(row_width=1)

    msg = "💰 ভিজিট করুন এবং আয় করুন:\n\n"

    

    for promo in available_promotions:

        promo_id = promo['id']

        title = promo.get('title_description', 'No Title')

        date = datetime.strptime(promo['date'], "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y")

        

        user_username = get_username(chat_id)

        if any(t['promotion_id'] == promo_id and t['visitor_username'] == user_username for t in tasks):

            continue


        msg += f"**🔗 {title}**\n"

        msg += f"📅 তারিখ: {date}\n"

        msg += f"💵 আয়: ${DOLLAR_PER_VISIT:.3f} এবং {DIAMOND_PER_VISIT} ডায়মন্ড\n"

        msg += "---\n"

        markup.add(types.InlineKeyboardButton(f"🔗 ভিজিট করুন: {title[:20]}...", callback_data=f"visit_promo_{promo_id}"))


    if not markup.keyboard:

        bot.send_message(chat_id, "এই মুহূর্তে আপনার জন্য কোনো নতুন টাস্ক নেই।", reply_markup=promotions_earn_menu())

        return


    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=markup)

    user_states[chat_id]['step'] = 'view_promotion_details'


def start_screenshot_submission(chat_id, promotion):

    """Sends a message to the user allowing them to submit the first screenshot after the timer."""

    current_state = user_states.get(chat_id, {}).get('step')

    if current_state == 'awaiting_visit':

        user_states[chat_id]['step'] = 'awaiting_screenshot_1'

        bot.send_message(chat_id, 

                         "✅ সময় শেষ! আপনি এখন প্রথম স্ক্রিনশট জমা দিতে পারেন।",

                         reply_markup=back_markup())

    else:

        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('visit_promo_'))

def handle_visit_promo_callback(call):

    chat_id = call.message.chat.id

    promo_id = call.data.split('visit_promo_')[1]

    

    promotion_to_visit = next((p for p in promotions if p['id'] == promo_id), None)

    

    if not promotion_to_visit:

        bot.answer_callback_query(call.id, "❌ এই প্রমোশনটি আর উপলব্ধ নেই।")

        try:

            bot.delete_message(chat_id, call.message.message_id)

        except Exception:

            pass

        handle_visit_earn_start(chat_id)

        return

    

    user_username = get_username(chat_id)

    if any(t['promotion_id'] == promo_id and t['visitor_username'] == user_username and t['status'] != 'rejected' for t in tasks):

        bot.answer_callback_query(call.id, "আপনি ইতিমধ্যেই এই টাস্কটি সম্পন্ন করেছেন অথবা এটি অনুমোদনের অপেক্ষায় আছে।")

        try:

            bot.delete_message(chat_id, call.message.message_id)

        except Exception:

            pass

        handle_visit_earn_start(chat_id)

        return

    

    visit_duration = promotion_to_visit.get('visit_duration', DEFAULT_VISIT_DURATION_SECONDS)

    

    user_states[chat_id]['current_task'] = {

        'promotion_id': promo_id,

        'link_url': promotion_to_visit['link_url'],

        'visit_duration': visit_duration,

        'screenshots_required': promotion_to_visit['screenshots_required']

    }

    user_states[chat_id]['step'] = 'awaiting_visit'

    

    bot.answer_callback_query(call.id, "লিংক ভিজিট করার জন্য প্রস্তুত!")

    bot.send_message(chat_id, 

                     f"🌐 অনুগ্রহ করে এই লিংকে ভিজিট করুন: \n`{promotion_to_visit['link_url']}`\n\n"

                     f"**⌛️ {visit_duration} সেকেন্ড** অপেক্ষা করুন।\n"

                     f"সময় শেষ হওয়ার আগে স্ক্রিনশট জমা দিলে টাস্ক রিজেক্ট করা হবে।", 

                     parse_mode='Markdown',

                     reply_markup=back_markup())


    timer = threading.Timer(visit_duration, start_screenshot_submission, args=[chat_id, promotion_to_visit])

    timer.start()


@bot.message_handler(content_types=['photo'], func=lambda message: user_states.get(message.chat.id, {}).get('step') in ['awaiting_screenshot_1', 'awaiting_screenshot_2'])

def handle_submit_screenshot(message):

    chat_id = message.chat.id

    username = get_username(chat_id)


    if not username:

        bot.send_message(chat_id, "❌ Please login first.", reply_markup=create_main_menu())

        return


    current_state = user_states.get(chat_id, {}).get('step')

    

    if current_state == 'awaiting_visit':

        bot.send_message(chat_id, "❌ অনুগ্রহ করে অপেক্ষা করুন! সময় শেষ হলে আপনি স্ক্রিনশট দিতে পারবেন।")

        return

    

    if 'current_task' not in user_states[chat_id]:

        bot.send_message(chat_id, "❌ কোনো চলমান টাস্ক খুঁজে পাওয়া যায়নি। অনুগ্রহ করে আবার শুরু করুন।", reply_markup=promotions_earn_menu())

        user_states[chat_id]['step'] = 'promotions_earn_menu'

        return


    file_id = message.photo[-1].file_id


    if current_state == 'awaiting_screenshot_1':

        user_states[chat_id]['current_task']['screenshot_1_file_id'] = file_id

        user_states[chat_id]['step'] = 'awaiting_screenshot_2'

        bot.send_message(chat_id, "✅ প্রথম স্ক্রিনশট পাওয়া গেছে! এখন দ্বিতীয় স্ক্রিনশট পাঠান।", reply_markup=back_markup())

    

    elif current_state == 'awaiting_screenshot_2':

        if 'screenshot_1_file_id' not in user_states[chat_id]['current_task']:

            bot.send_message(chat_id, "❌ প্রথম স্ক্রিনশট অনুপস্থিত। অনুগ্রহ করে আবার শুরু করুন।", reply_markup=promotions_earn_menu())

            user_states[chat_id]['step'] = 'promotions_earn_menu'

            return

            

        user_states[chat_id]['current_task']['screenshot_2_file_id'] = file_id


        task_data = {

            'id': str(uuid.uuid4()),

            'promotion_id': user_states[chat_id]['current_task']['promotion_id'],

            'visitor_username': username,

            'submission_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

            'screenshot_1_file_id': user_states[chat_id]['current_task']['screenshot_1_file_id'],

            'screenshot_2_file_id': user_states[chat_id]['current_task']['screenshot_2_file_id'],

            'status': 'pending'

        }

        

        tasks.append(task_data)

        save_data('tasks.pkl', tasks)

        

        bot.send_message(chat_id, "✅ স্ক্রিনশট জমা দেওয়া হয়েছে! আপনার টাস্ক পর্যালোচনার জন্য পাঠানো হয়েছে।", reply_markup=promotions_earn_menu())

        user_states[chat_id] = {'step': 'promotions_earn_menu', 'username': username}


        promotion_owner_username = next((p['owner_username'] for p in promotions if p['id'] == task_data['promotion_id']), None)

        if promotion_owner_username:

            owner_chat_id = next((cid for cid, state in user_states.items() 

                                  if state.get('username') == promotion_owner_username), None)

            if owner_chat_id:

                bot.send_message(owner_chat_id, f"🔔 আপনার একটি প্রমোশন (ID: {task_data['promotion_id'][:8]}...) এর জন্য একটি নতুন টাস্ক জমা পড়েছে। 'Promote History' তে চেক করুন।", parse_mode='Markdown')


# Promote History handlers

def handle_promote_history_start(chat_id):

    """Displays the user's submitted promotions and their status."""

    username = get_username(chat_id)

    if not username:

        bot.send_message(chat_id, "❌ Please login first.", reply_markup=create_main_menu())

        return

    

    user_promotions = [p for p in promotions if p['owner_username'] == username]

    

    if not user_promotions:

        bot.send_message(chat_id, "আপনার কোনো প্রমোট করা লিংক নেই।", reply_markup=promotions_earn_menu())

        return

    

    msg = "📜 আপনার প্রমোশন হিস্টরি:\n\n"

    markup = types.InlineKeyboardMarkup(row_width=1)


    for promo in user_promotions:

        promo_id = promo['id']

        title = promo.get('title_description', 'No Title')

        pending_tasks_count = len([t for t in tasks if t['promotion_id'] == promo_id and t['status'] == 'pending'])

        approved_tasks_count = promo.get('approved_visits', 0)

        

        msg += f"**🔗 {title}**\n"

        msg += f"📅 তারিখ: {datetime.strptime(promo['date'], '%Y-%m-%d %H:%M:%S').strftime('%d %b %Y')}\n"

        msg += f"🎯 টার্গেট ভিজিট: {promo['target_visits']}\n"

        msg += f"✅ সম্পন্ন হয়েছে: {approved_tasks_count}\n"

        msg += f"⏳ পেন্ডিং স্ক্রিনশট: {pending_tasks_count}\n"

        msg += f"---"

        

        markup.add(types.InlineKeyboardButton(f"👁️ টাস্ক দেখুন: {title[:20]}...", callback_data=f"view_promo_tasks_{promo_id}"))


    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=markup)

    user_states[chat_id]['step'] = 'view_promotion_tasks'


@bot.callback_query_handler(func=lambda call: call.data.startswith('view_promo_tasks_'))

def handle_view_promo_tasks_callback(call):

    chat_id = call.message.chat.id

    promo_id = call.data.split('view_promo_tasks_')[1]

    

    promotion = next((p for p in promotions if p['id'] == promo_id), None)

    if not promotion:

        bot.answer_callback_query(call.id, "প্রমোশনটি খুঁজে পাওয়া যায়নি।")

        return


    pending_tasks = [t for t in tasks if t['promotion_id'] == promo_id and t['status'] == 'pending']

    

    if not pending_tasks:

        bot.send_message(chat_id, "এই প্রমোশনের জন্য কোনো পেন্ডিং স্ক্রিনশট নেই।", reply_markup=promotions_earn_menu())

        user_states[chat_id]['step'] = 'promotions_earn_menu'

        return

    

    user_states[chat_id]['current_promotion_for_review'] = promo_id

    

    msg = f"**🔗 {promotion.get('title_description', 'N/A')}** - পেন্ডিং টাস্ক:\n\n"

    

    approve_all_markup = types.InlineKeyboardMarkup()

    approve_all_markup.add(types.InlineKeyboardButton("✅ Approve All Pending Tasks", callback_data=f"approve_all_tasks_{promo_id}"))


    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=approve_all_markup)


    for task_item in pending_tasks:

        visitor_username = task_item['visitor_username']

        submission_date = datetime.strptime(task_item['submission_date'], "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y %H:%M")


        bot.send_photo(chat_id, task_item['screenshot_1_file_id'], caption="স্ক্রিনশট ১")

        bot.send_photo(chat_id, task_item['screenshot_2_file_id'], caption="স্ক্রিনশট ২")

        

        task_msg = f"""**👤 ভিজিটর:** {visitor_username}

**📅 জমা দেওয়ার তারিখ:** {submission_date}

"""

        markup = types.InlineKeyboardMarkup()

        markup.add(

            types.InlineKeyboardButton("✅ Approve Task", callback_data=f"approve_task_{task_item['id']}"),

            types.InlineKeyboardButton("❌ Reject Task", callback_data=f"reject_task_{task_item['id']}")

        )

        bot.send_message(chat_id, task_msg, parse_mode='Markdown', reply_markup=markup)

    

    bot.answer_callback_query(call.id, f"পেন্ডিং টাস্ক লোড হচ্ছে...")


@bot.callback_query_handler(func=lambda call: call.data.startswith('approve_task_') or call.data.startswith('reject_task_') or call.data.startswith('approve_all_tasks_'))

def handle_task_approval_callback(call):

    chat_id = call.message.chat.id

    

    if call.data.startswith('approve_all_tasks_'):

        promo_id = call.data.split('approve_all_tasks_')[1]

        

        promotion = next((p for p in promotions if p['id'] == promo_id), None)

        if not promotion:

            bot.answer_callback_query(call.id, "প্রমোশনটি খুঁজে পাওয়া যায়নি।")

            return

        

        tasks_to_approve = [t for t in tasks if t['promotion_id'] == promo_id and t['status'] == 'pending']

        

        if not tasks_to_approve:

            bot.answer_callback_query(call.id, "এই প্রমোশনের জন্য কোনো পেন্ডিং টাস্ক নেই।")

            return


        approved_count = 0

        for task_item in tasks_to_approve:

            visitor_username = task_item['visitor_username']

            visitor_user = users.get(visitor_username)

            

            if visitor_user:

                visitor_user['dollar'] = str(float(visitor_user.get('dollar', 0)) + DOLLAR_PER_VISIT)

                visitor_user['diamond'] = str(float(visitor_user.get('diamond', 0)) + DIAMOND_PER_VISIT)

                save_data('users.pkl', users)

                

                task_item['status'] = 'approved'

                promotion['approved_visits'] = promotion.get('approved_visits', 0) + 1

                approved_count += 1

                

                visitor_chat_id = next((cid for cid, state in user_states.items() 

                                       if state.get('username') == visitor_username), None)

                if visitor_chat_id:

                    bot.send_message(visitor_chat_id, 

                                     f"🎉 আপনার টাস্ক (প্রমোশন: {promotion.get('title_description', 'N/A')[:20]}...) অ্যাপ্রুভ করা হয়েছে! "

                                     f"আপনার অ্যাকাউন্টে ${DOLLAR_PER_VISIT:.3f} ডলার এবং {DIAMOND_PER_VISIT} ডায়মন্ড যোগ হয়েছে।")

        

        save_data('tasks.pkl', tasks)

        save_data('promotions.pkl', promotions)

        

        bot.edit_message_text(

            chat_id=chat_id,

            message_id=call.message.message_id,

            text=f"✅ সফলভাবে {approved_count}টি টাস্ক অ্যাপ্রুভ করা হয়েছে!",

            reply_markup=None

        )

        bot.answer_callback_query(call.id, f"সফলভাবে {approved_count}টি টাস্ক অ্যাপ্রুভ করা হয়েছে।")

        

        handle_promote_history_start(chat_id)


    elif call.data.startswith('approve_task_') or call.data.startswith('reject_task_'):

        task_id = call.data.split('_')[-1]

        action = call.data.split('_')[0]

        

        task_item = next((t for t in tasks if t['id'] == task_id), None)

        

        if not task_item:

            bot.answer_callback_query(call.id, "টাস্কটি খুঁজে পাওয়া যায়নি বা ইতিমধ্যেই প্রসেস করা হয়েছে।")

            try:

                bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)

            except Exception as e:

                print(f"Error removing inline markup: {e}")

            return

        

        if task_item['status'] != 'pending':

            bot.answer_callback_query(call.id, f"এই টাস্কটি ইতিমধ্যেই {task_item['status']} করা হয়েছে।")

            try:

                bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)

            except Exception as e:

                print(f"Error removing inline markup: {e}")

            return


        promotion = next((p for p in promotions if p['id'] == task_item['promotion_id']), None)

        if not promotion:

            bot.answer_callback_query(call.id, "সংশ্লিষ্ট প্রমোশনটি খুঁজে পাওয়া যায়নি।")

            return


        visitor_username = task_item['visitor_username']

        visitor_user = users.get(visitor_username)


        if action == 'approve':

            if visitor_user:

                visitor_user['dollar'] = str(float(visitor_user.get('dollar', 0)) + DOLLAR_PER_VISIT)

                visitor_user['diamond'] = str(float(visitor_user.get('diamond', 0)) + DIAMOND_PER_VISIT)

                save_data('users.pkl', users)

                

                task_item['status'] = 'approved'

                promotion['approved_visits'] = promotion.get('approved_visits', 0) + 1

                save_data('promotions.pkl', promotions)

                

                visitor_chat_id = next((cid for cid, state in user_states.items() 

                                       if state.get('username') == visitor_username), None)

                if visitor_chat_id:

                    bot.send_message(visitor_chat_id, 

                                     f"🎉 আপনার টাস্ক (প্রমোশন: {promotion.get('title_description', 'N/A')[:20]}...) অ্যাপ্রুভ করা হয়েছে! "

                                     f"আপনার অ্যাকাউন্টে ${DOLLAR_PER_VISIT:.3f} ডলার এবং {DIAMOND_PER_VISIT} ডায়মন্ড যোগ হয়েছে।")

                

                bot.answer_callback_query(call.id, "টাস্ক অ্যাপ্রুভ করা হয়েছে।")

                try:

                    bot.edit_message_text(

                        chat_id=chat_id,

                        message_id=call.message.message_id,

                        text=f"✅ অ্যাপ্রুভ করা হয়েছে:\n\n" + call.message.text,

                        parse_mode='Markdown',

                        reply_markup=None

                    )

                except Exception as e:

                    print(f"Error editing message after approval: {e}")

            else:

                bot.answer_callback_query(call.id, "ভিজিটর ব্যবহারকারী খুঁজে পাওয়া যায়নি।")

        

        elif action == 'reject':

            task_item['status'] = 'rejected'

            visitor_chat_id = next((cid for cid, state in user_states.items() 

                                   if state.get('username') == visitor_username), None)

            if visitor_chat_id:

                bot.send_message(visitor_chat_id, 

                                 f"❌ আপনার টাস্ক (প্রমোশন: {promotion.get('title_description', 'N/A')[:20]}...) রিজেক্ট করা হয়েছে। "

                                 "দয়া করে সঠিক স্ক্রিনশট জমা দিন।")

            

            bot.answer_callback_query(call.id, "টাস্ক রিজেক্ট করা হয়েছে।")

            try:

                bot.edit_message_text(

                    chat_id=chat_id,

                    message_id=call.message.message_id,

                    text=f"❌ রিজেক্ট করা হয়েছে:\n\n" + call.message.text,

                    parse_mode='Markdown',

                    reply_markup=None

                )

            except Exception as e:

                print(f"Error editing message after rejection: {e}")

        

        save_data('tasks.pkl', tasks)



# New: My Tasks button handler

def handle_my_tasks_start(chat_id):

    """Displays the user's completed tasks and their status."""

    username = get_username(chat_id)

    if not username:

        bot.send_message(chat_id, "❌ Please login first.", reply_markup=create_main_menu())

        return

    

    user_tasks = [t for t in tasks if t['visitor_username'] == username]

    

    if not user_tasks:

        bot.send_message(chat_id, "আপনি এখনো কোনো কাজ করেননি। 💰 Visit & Earn থেকে কাজ শুরু করুন।", reply_markup=promotions_earn_menu())

        return

    

    msg = "🎛️ আপনার করা কাজগুলো:\n\n"

    user_tasks.sort(key=lambda x: datetime.strptime(x['submission_date'], "%Y-%m-%d %H:%M:%S"), reverse=True)


    for t in user_tasks:

        promotion = next((p for p in promotions if p['id'] == t['promotion_id']), None)

        

        if not promotion:

            continue

            

        status_emoji = "⏳" if t['status'] == 'pending' else \

                       "✅" if t['status'] == 'approved' else \

                       "❌" if t['status'] == 'rejected' else "❓"

        

        msg += f"""---

**🔗 কাজ:** {promotion.get('title_description', 'N/A')[:30]}...

**💰 আয়:** ${DOLLAR_PER_VISIT:.3f} ডলার, {DIAMOND_PER_VISIT} ডায়মন্ড

**স্ট্যাটাস:** {status_emoji} {t.get('status', 'N/A').capitalize()}

**📅 জমা দিয়েছেন:** {datetime.strptime(t['submission_date'], "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y %H:%M")}

"""

    

    bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=promotions_earn_menu())

    user_states[chat_id]['step'] = 'my_tasks_menu'


# --- User Registration (Sign Up) ---

def handle_signup_start(chat_id):

    """Starts the user registration process."""

    user_states[chat_id] = {'step': 'signup_name'}

    bot.send_message(chat_id, "📝 Enter your full name:", reply_markup=back_markup())


def handle_signup_name(chat_id, text):

    """Handles user's full name input during signup."""

    user_states[chat_id]['name'] = text

    user_states[chat_id]['step'] = 'signup_username'

    bot.send_message(chat_id, "✏️ Choose a username:", reply_markup=back_markup())


def handle_signup_username(chat_id, text):

    """Handles user's username input during signup and checks for uniqueness."""

    if text in users:

        bot.send_message(chat_id, "⚠️ Username already exists. Try another:")

    else:

        user_states[chat_id]['username'] = text

        user_states[chat_id]['step'] = 'signup_email'

        bot.send_message(chat_id, "📧 Enter your email:", reply_markup=back_markup())


def handle_signup_email(chat_id, text):

    """Handles user's email input during signup."""

    user_states[chat_id]['email'] = text

    user_states[chat_id]['step'] = 'signup_password'

    bot.send_message(chat_id, "🔑 Choose a password:", reply_markup=back_markup())


def handle_signup_password(chat_id, text, current_user):

    """Handles user's password input, creates the new user, and completes signup."""

    info = user_states[chat_id]

    users[info['username']] = {

        'name': info['name'],

        'username': info['username'],

        'email': info['email'],

        'password': text,

        'dollar': '0.00000',

        'diamond': '0.00',

        'last_active': True

    }

    save_data('users.pkl', users)

    bot.send_message(chat_id, "✅ Registration successful! Please login now.", 

                   reply_markup=create_main_menu(current_user == ADMIN_USERNAME))

    reset_user_state(chat_id)


# --- User Login ---

def handle_login_start(chat_id):

    """Starts the user login process."""

    user_states[chat_id] = {'step': 'login_username'}

    bot.send_message(chat_id, "👤 Enter your username:", reply_markup=back_markup())


def handle_login_username(chat_id, text):

    """Handles user's username input during login."""

    if text in users:

        user_states[chat_id]['login_username'] = text

        user_states[chat_id]['step'] = 'login_password'

        bot.send_message(chat_id, "🔒 Enter your password:", reply_markup=back_markup())

    else:

        bot.send_message(chat_id, "❌ Username not found. Try again:")


def handle_login_password(chat_id, text, current_user):

    """Handles user's password input, logs in the user, or indicates incorrect password."""

    uname = user_states[chat_id]['login_username']

    if users.get(uname, {}).get('password') == text:

        users[uname]['last_active'] = True

        save_data('users.pkl', users)

        user_states[chat_id] = {'step': 'logged_in', 'username': uname}

        bot.send_message(chat_id, f"🎉 Welcome back, {uname}!", reply_markup=account_menu())

    else:

        bot.send_message(chat_id, "❌ Incorrect password. Try again:")


# --- Logged-in User Actions ---

def handle_logged_in_user(chat_id, text, current_user):

    """Handles actions for a logged-in user."""

    uname = get_username(chat_id)

    user = users.get(uname, {})

    

    if not user:

        bot.send_message(chat_id, "❌ User data not found. Please login again.", 

                       reply_markup=create_main_menu(current_user == ADMIN_USERNAME))

        reset_user_state(chat_id)

        return


    if text == '💰 Dollar Balance':

        bot.send_message(chat_id, f"💵 Your Dollar Balance: {float(user.get('dollar', '0.00000')):.5f}",

                       reply_markup=account_menu())


    elif text == '💎 Diamond Balance':

        bot.send_message(chat_id, f"💎 Your Diamond Balance: {float(user.get('diamond', '0.00')):.2f}",

                       reply_markup=account_menu())

    

    elif text == '📥 Deposit':

        handle_deposit_start(chat_id)


    elif text == '📤 Withdraw':

        handle_withdrawal_start(chat_id)


    elif text == '📊 Deposit History':

        handle_user_deposit_history(chat_id)

    

    elif text == '📊 Withdrawal History':

        handle_user_withdrawal_history(chat_id)

    

    elif text == '⚙️ Promotions & Earn':

        handle_promotions_earn_start(chat_id)


    elif text == '👤 Account Info':

        msg = f"""📝 Account Details:

**👤 Name:** {user.get('name', 'N/A')}

**🔖 Username:** {user.get('username', 'N/A')}

**📧 Email:** {user.get('email', 'N/A')}

**💰 Dollar:** {float(user.get('dollar', '0.00000')):.5f}

**💎 Diamond:** {float(user.get('diamond', '0.00')):.2f}"""

        bot.send_message(chat_id, msg, parse_mode='Markdown', reply_markup=account_menu())


    else:

        bot.send_message(chat_id, "❌ Invalid option selected", reply_markup=account_menu())


# --- Callback Handler (Inline Keyboard Button Clicks) ---

@bot.callback_query_handler(func=lambda call: True)

def handle_callback(call):

    """Handles all incoming callback queries from inline keyboard buttons."""

    if call.data.startswith('approve_deposit_') or call.data.startswith('reject_deposit_'):

        try:

            deposit_id = call.data.split('_deposit_')[1]

            action = call.data.split('_')[0]

            

            deposit = next((d for d in deposits if d.get('id') == deposit_id), None)

            

            if not deposit:

                bot.answer_callback_query(call.id, "Deposit not found or already processed.")

                try:

                    bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)

                except Exception as e:

                    print(f"Error removing inline markup: {e}")

                return

            

            if deposit['status'] != 'pending':

                bot.answer_callback_query(call.id, f"This deposit has already been {deposit['status']}.")

                try:

                    bot.edit_message_text(

                        chat_id=call.message.chat.id,

                        message_id=call.message.message_id,

                        text=f"**Status:** {deposit['status'].capitalize()}\n\n{call.message.text}",

                        parse_mode='Markdown',

                        reply_markup=None

                    )

                except Exception as e:

                    print(f"Error editing message for already processed deposit: {e}")

                return


            if action == 'approve':

                user = users.get(deposit['username'])

                if user:

                    current_dollar = float(user.get('dollar', '0.00000'))

                    user['dollar'] = str(current_dollar + float(deposit.get('net_amount', 0)))

                    save_data('users.pkl', users)

                    

                    deposit['status'] = 'approved'

                    save_data('deposits.pkl', deposits)

                    

                    user_chat_id = next((cid for cid, state in user_states.items() 

                                       if state.get('username') == deposit['username']), None)

                    if user_chat_id:

                        charge_amount = deposit.get('charge', 0)

                        charge_percent = deposit.get('charge_percent', DEPOSIT_CHARGE_PERCENT)

                        msg = f"""✅ Your deposit has been approved!

                        

**💵 Amount:** {deposit.get('amount', 0):.2f}

**💸 Charge ({charge_percent}%):** {charge_amount:.2f}

**💰 Net Amount:** {deposit.get('net_amount', 0):.2f}

**🆕 New Balance:** {float(user['dollar']):.5f}"""

                        bot.send_message(user_chat_id, msg, parse_mode='Markdown')

                    

                    bot.answer_callback_query(call.id, "Deposit approved successfully.")

                    try:

                        bot.edit_message_text(

                            chat_id=call.message.chat.id,

                            message_id=call.message.message_id,

                            text=f"✅ Approved by admin\n\n{call.message.text}",

                            reply_markup=None

                        )

                    except Exception as e:

                        print(f"Error editing message after approval: {e}")

            else:

                deposit['status'] = 'rejected'

                save_data('deposits.pkl', deposits)

                

                user_chat_id = next((cid for cid, state in user_states.items() 

                                   if state.get('username') == deposit['username']), None)

                if user_chat_id:

                    bot.send_message(

                        user_chat_id, 

                        f"❌ Your deposit of {deposit.get('amount', 0):.2f} has been rejected."

                    )

                

                bot.answer_callback_query(call.id, "Deposit rejected.")

                try:

                    bot.edit_message_text(

                        chat_id=call.message.chat.id,

                        message_id=call.message.message_id,

                        text=f"❌ Rejected by admin\n\n{call.message.text}",

                        parse_mode='Markdown',

                        reply_markup=None

                    )

                except Exception as e:

                    print(f"Error editing message after rejection: {e}")

        except Exception as e:

            print(f"Error in approve/reject callback handler: {e}")

            bot.answer_callback_query(call.id, "❌ An error occurred while processing deposit.")


    # New: Handle withdrawal approval/rejection

    elif call.data.startswith('approve_withdrawal_') or call.data.startswith('reject_withdrawal_'):

        try:

            withdrawal_id = call.data.split('_withdrawal_')[1]

            action = call.data.split('_')[0]

            

            withdrawal = next((w for w in withdrawals if w.get('id') == withdrawal_id), None)

            

            if not withdrawal:

                bot.answer_callback_query(call.id, "Withdrawal request not found or already processed.")

                return


            if withdrawal['status'] != 'pending':

                bot.answer_callback_query(call.id, f"This withdrawal has already been {withdrawal['status']}.")

                return


            if action == 'approve':

                withdrawal['status'] = 'approved'

                save_data('withdrawals.pkl', withdrawals)

                

                user_chat_id = next((cid for cid, state in user_states.items() 

                                   if state.get('username') == withdrawal['username']), None)

                if user_chat_id:

                    msg = f"""✅ আপনার উত্তোলনের অনুরোধটি অনুমোদিত হয়েছে!

                    

**💵 উত্তোলনের পরিমাণ:** {withdrawal.get('amount', 0):.2f}

**💰 আপনার অ্যাকাউন্টে পাঠানো হয়েছে:** {withdrawal.get('net_amount', 0):.2f}"""

                    bot.send_message(user_chat_id, msg, parse_mode='Markdown')


                bot.answer_callback_query(call.id, "Withdrawal approved successfully.")

                try:

                    bot.edit_message_text(

                        chat_id=call.message.chat.id,

                        message_id=call.message.message_id,

                        text=f"✅ Approved by admin\n\n{call.message.text}",

                        reply_markup=None

                    )

                except Exception as e:

                    print(f"Error editing message after approval: {e}")

            

            elif action == 'reject':

                user = users.get(withdrawal['username'])

                if user:

                    current_dollar = float(user.get('dollar', '0.00000'))

                    user['dollar'] = str(current_dollar + float(withdrawal.get('amount', 0))) # Refund the amount

                    save_data('users.pkl', users)

                    

                    withdrawal['status'] = 'rejected'

                    save_data('withdrawals.pkl', withdrawals)

                    

                    user_chat_id = next((cid for cid, state in user_states.items() 

                                       if state.get('username') == withdrawal['username']), None)

                    if user_chat_id:

                        msg = f"""❌ দুঃখিত, আপনার উত্তোলনের অনুরোধটি প্রত্যাখ্যান করা হয়েছে।

                        

আপনার উত্তোলনের পরিমাণ **${withdrawal.get('amount', 0):.2f}** ডলার আপনার অ্যাকাউন্টে ফেরত দেওয়া হয়েছে।"""

                        bot.send_message(user_chat_id, msg, parse_mode='Markdown')


                bot.answer_callback_query(call.id, "Withdrawal rejected.")

                try:

                    bot.edit_message_text(

                        chat_id=call.message.chat.id,

                        message_id=call.message.message_id,

                        text=f"❌ Rejected by admin\n\n{call.message.text}",

                        parse_mode='Markdown',

                        reply_markup=None

                    )

                except Exception as e:

                    print(f"Error editing message after rejection: {e}")

        except Exception as e:

            print(f"Error in withdrawal approve/reject callback handler: {e}")

            bot.answer_callback_query(call.id, "❌ An error occurred while processing withdrawal.")

    

    elif call.data.startswith('confirm_delete_trxid_') or call.data == 'cancel_delete_trxid':

        handle_single_deposit_deletion_callback(call)

    

    elif call.data.startswith('visit_promo_'):

        handle_visit_promo_callback(call)


    elif call.data.startswith('view_promo_tasks_'):

        handle_view_promo_tasks_callback(call)


    elif call.data.startswith('approve_task_') or call.data.startswith('reject_task_') or call.data.startswith('approve_all_tasks_'):

        handle_task_approval_callback(call)



# Run the bot

if __name__ == '__main__':

    print("Bot is running...")

    try:

        bot.infinity_polling()

    except Exception as e:

        print(f"Bot stopped due to error: {e}")



