start-welcome-greeting = Hello, { $name }!
start-returning-greeting = Welcome back, { $name }!
start-welcome-tagline = Send @username — get their stories.
start-welcome-supported-heading = Supported:
start-welcome-supported-items =
    • @username
    • Story link
    • Profile link
    • Forwarded story
start-welcome-login-line = Private stories require a connected Telegram session.

start-welcome =
    Hello, { $name }!
    Send @username — get their stories.

    Send:
    • @username

    Also supported:
    • Story link
    • Profile link
    • Forwarded story

    Private stories need a connected session. Tap Access private stories below.

start-returning =
    Welcome back, { $name }!
    Send @username or a link to download a story.

help-text =
    Story Fetch — download and watch Telegram stories.

    Commands:
    /start — welcome screen
    /help — this message
    /story @username — download the latest story
    /watch @username — auto-receive new stories from a user
    /watched — list active watches
    /login — connect your Telegram session
    /logout — disconnect session
    /language — choose language

    Send @username, a story link, profile link, or forward a story.

story-download-started = Fetching story, please wait...
story-download-failed = Could not fetch story: { $reason }

progressive-first-download =
    Story saved.

    Watch this account and get new stories automatically.
    Need higher limits? Premium plans available.

premium-cta-text =
    Premium unlocks unlimited downloads and watch.

    Plans coming soon — stay tuned via Updates.

story-usage = Usage: /story @username or send a story link in chat.

watch-hint =
    Watch — auto-receive new stories when someone posts.

    Usage: /watch @username

watch-started = Now watching { $target } — new stories will be sent here.
watch-failed = Could not start watch: { $reason }
watch-usage = Usage: /watch @username

watched-empty = You are not watching anyone yet. Use /watch @username
watched-list =
    Active watches:
    { $list }

language-prompt = Choose language
language-set-toast = Language updated
language-set = Language changed to { $locale }.
callback-stale-toast = This button is outdated — send /start to refresh.

login-start = Send your phone number to connect your session.
login-contact-received = Verification code sent to { $phone }. Enter the code from Telegram below.
login-code-invalid = Invalid code. Please try again.
login-code-expired = ❌ That code has expired. Send /login to get a new one.
login-phone-invalid = ❌ That phone number looks invalid. Send /login to try again.
login-flood-wait = ⏳ Too many attempts — please wait { $reason } seconds, then send /login again.
login-password-required = Two-step password required. Send your password.
login-password-invalid = ❌ Incorrect password. Please try again.
login-success = Session connected successfully!
login-failed = Login failed. Please send /login to try again.
login-already-active = You already have an active session. Send /logout first.

logout-start = Disconnecting session...
logout-success = Session disconnected successfully.
logout-no-session = No active session found.

command-start = Start
command-help = Help
command-story = Download story
command-watch = Watch user stories
command-watched = List watches
command-login = Connect session
command-logout = Disconnect session
command-language = Language

button-access-private-stories = Access private stories
button-download-private-stories = Access private stories
button-watch-account = Watch this account
button-premium = Premium
button-watch = Watch
button-help = Help
button-language = Language
button-settings = Settings
button-account = Account
button-sessions = Sessions
button-watches = Watches
button-notifications = Notifications
button-support = Support
button-back = Back
button-downloads = Downloads
button-billing = Billing
button-referrals = Referrals
button-usage = Usage
button-privacy = Privacy
button-timezone = Timezone
button-service-status = Service Status
button-plans = Plans
button-activity = Activity
button-data = Data
button-add-session = Connect Telegram account
button-remove-session = Remove session
button-reconnect-session = Reconnect
session-remove-confirm-button = Remove
session-remove-cancel-button = Cancel
button-updates = Updates
button-join-channel = Join channel

channel-gate-blocked =
    To download or watch stories, join the required channel(s) below, then try again.
button-language-uz = O'zbekcha
button-language-ru = Русский
button-language-en = English
language-native-name = English
language-current-prefix = Current:
settings-title = Settings
account-title = Account
account-field-username = Username
account-field-plan = Plan
account-field-status = Status
account-field-session = Session
account-field-member-since = Member since
account-id-prefix = ID:
account-username-missing = —
account-plan-free = Free
account-plan-premium = Premium
account-status-active = Active
account-status-channel-gate-blocked = Channel gate blocked
account-status-premium-expired = Premium expired
account-session-connected = Connected
account-session-not-connected = Not connected

sessions-title = Sessions
sessions-list-empty-heading = Private stories are supported too.
sessions-list-empty-tagline = Connect your Telegram account to access:
sessions-list-empty-items =
    • Close Friends stories
    • Contacts-only stories
    • Selected audience stories
sessions-list-intro = Tap a session to see details.
sessions-list-item = Session #{ $index } — { $status }
session-detail-title = Session #{ $index }
session-field-status = Status
session-field-risk-tier = Risk tier
session-field-capabilities = Capabilities
session-field-health-score = Health score
session-field-success-rate = Success rate
session-field-created-at = Created
session-field-last-used = Last active
session-field-cooldown-until = Cooldown until
session-field-value-never = Never
session-field-value-none = None
session-status-active = Active
session-status-cooldown = Cooldown
session-status-disabled = Disabled
session-status-invalid = Invalid — needs reconnect
session-risk-tier-trusted = Trusted
session-risk-tier-normal = Normal
session-risk-tier-quarantine = Quarantine
session-not-found = Session not found.
session-remove-confirm-title = Remove this session?
session-remove-confirm-text = Removing session #{ $index } disconnects it — you'll need to log in again to reconnect.
session-remove-success = Session removed.
session-remove-failed = Couldn't remove that session — it may already be gone.
session-reconnect-prompt = Let's reconnect this session — share your contact below.
session-add-prompt = Let's connect a new session — share your contact below.

settings-account-text =
    Account

    Account details panel is coming soon.
settings-sessions-text =
    Sessions

    Session management panel is coming soon.
settings-watches-text =
    Watches

    Watches management panel is coming soon.
settings-premium-text =
    Premium

    Premium plans panel is coming soon.
settings-notifications-text =
    Notifications
    
    Notification preferences panel is coming soon.
settings-downloads-text =
    Downloads

    Downloads panel is coming soon.
settings-billing-text =
    Billing

    Billing panel is coming soon.
settings-referrals-text =
    Referrals

    Referrals panel is coming soon.
settings-usage-text =
    Usage

    Usage panel is coming soon.
settings-privacy-text =
    Privacy

    Privacy panel is coming soon.
settings-timezone-text =
    Timezone

    Timezone panel is coming soon.
settings-service-status-text =
    Service Status

    Service Status panel is coming soon.
settings-plans-text =
    Plans

    Plans panel is coming soon.
settings-activity-text =
    Activity

    Activity panel is coming soon.
settings-data-management-text =
    Data

    Data management panel is coming soon.
button-login = Login
button-logout = Disconnect session
button-share-contact = Share contact

contact-required = Please share your phone number as a contact.

button-support-faq = FAQ
button-support-telegram = Telegram support
button-support-ticket = Ticket

support-title = Support
support-telegram-text =
    Telegram support — contact the admins:
    { $admins }
support-telegram-no-admins = (No support admins configured)

support-ticket-subject-prompt = Send a short subject for your ticket.
support-ticket-details-prompt = Now send the details (what happened, links, etc.).
support-ticket-sent-confirm = Ticket sent! We'll get back to you soon.
