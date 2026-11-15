"""
nikiforos_i18n.py: Greek / English for every *.nikiforos.vip app.

Put a copy next to each Flask app (auth_flask.py, personal_ai_flask.py) and add two lines:

    import nikiforos_i18n
    nikiforos_i18n.init_app(app)

How it works
  * The language lives in session["language"] ("el" or "en"). The session cookie is set on
    .nikiforos.vip, so every subdomain sees the same value.
  * The flags in the corner of every page link to the current page with ?lang=en / ?lang=el.
    A before_request hook stores the choice and redirects back to the clean URL, so this works
    on any GET page and needs no new route (nothing to add to public_endpoints).
  * session.clear() on log out would forget the choice, so it is also kept in a small
    "nik_lang" cookie on .nikiforos.vip and copied back into the session on the next request.
  * With no choice yet, the browser's Accept-Language decides (Greek if it doesn't say).
  * English messages from your Flask code go in EL below, so they show in Greek on the Greek site.
  * Templates write Greek and wrap it in t():  {{ t("Καλώς ήρθες.") }}
    In Greek t() returns the text unchanged; in English it looks it up in EN below.
    Flash messages go through t() when they're shown, so the flash("...") calls in your
    Flask code can stay in Greek. A Greek string missing from EN is simply shown in Greek.
  * JavaScript gets the same table as window.nikI18n and translates with T("...").

To translate a new message, add a line to EN:  "Greek text": "English text",
"""
import re
from urllib.parse import urlencode

from flask import request, session, redirect, current_app

LANGS = ("el", "en")
DEFAULT = "el"
COOKIE = "nik_lang"
COOKIE_MAX_AGE = 60 * 60 * 24 * 365 * 2   # two years


# --------------------------------------------------------------------------------------------
# Greek -> English. Keys are the exact Greek text used in templates, JS and flash() calls.
# --------------------------------------------------------------------------------------------
EN = {
    # ---- shared ----
    "Ο developer": "The developer",
    "Κλείσιμο": "Close",
    "Εμφάνιση κωδικού": "Show password",
    "Απόκρυψη κωδικού": "Hide password",
    "Γλώσσα": "Language",
    "Ελληνικά": "Ελληνικά",
    "English": "English",
    "Ο Νικηφόρος στον καναπέ με τη γάτα του, με θέα την πόλη στο ηλιοβασίλεμα":
        "Nikiforos on the sofa with his cat, looking out over the city at sunset",
    "Κόλλησες κάπου; Γράψε μου στο": "Stuck somewhere? Email me at",
    "Γράψε μου στο": "Email me at",
    "Μπες στις εφαρμογές": "Go to the apps",
    "Βήμα": "Step",
    "από": "of",
    "Συνέχεια": "Continue",
    "Άκυρο": "Cancel",
    "Αλλαγή": "Change",
    "Κωδικός από το email": "Code from the email",
    "Άλλο email": "Different email",

    # ---- page titles ----
    "Σύνδεση · nikiforos.vip": "Log in · nikiforos.vip",
    "Επιβεβαίωση email · nikiforos.vip": "Verify email · nikiforos.vip",
    "Username · nikiforos.vip": "Username · nikiforos.vip",
    "Κωδικός · nikiforos.vip": "Password · nikiforos.vip",
    "Ανάκτηση κωδικού · nikiforos.vip": "Password recovery · nikiforos.vip",
    "Νέος κωδικός · nikiforos.vip": "New password · nikiforos.vip",
    "Αρχική · nikiforos.vip": "Home · nikiforos.vip",

    # ---- log in / sign up / recover (nikiforos_auth.html) ----
    "Καλώς ήρθες.": "Welcome.",
    "Συνδέσου για να μπεις στις εφαρμογές του nikiforos.vip.": "Log in to use the nikiforos.vip apps.",
    "Λογαριασμός": "Account",
    "Σύνδεση": "Log in",
    "Εγγραφή": "Sign up",
    "Ανάκτηση": "Recover",
    "Username ή email": "Username or email",
    "Κωδικός": "Password",
    "Ξέχασες τον κωδικό;": "Forgot your password?",
    "Ανάκτηση κωδικού": "Recover password",
    "Θα σου στείλω έναν κωδικό για να επιβεβαιώσεις ότι το email είναι δικό σου.":
        "I'll send you a code to confirm the email is yours.",
    "Email του λογαριασμού": "Account email",
    "Αν υπάρχει λογαριασμός με αυτό το email, θα λάβεις κωδικό ανάκτησης.":
        "If an account uses this email, you'll get a recovery code.",
    "Στείλε μου κωδικό": "Send me a code",

    # ---- verify email ----
    "Έλεγξε το email σου.": "Check your email.",
    "Σου έστειλα έναν κωδικό": "I sent you a code",
    "στο": "to",
    "Γράψ' τον παρακάτω για να συνεχίσεις.": "Enter it below to continue.",
    "Επιβεβαίωση": "Confirm",          # verify-email button and the confirm-password label
    "Στείλε νέο κωδικό": "Send a new code",
    "Δεν το βλέπεις; Κοίτα και στα ανεπιθύμητα (spam). Αν πάλι δεν ήρθε:":
        "Can't see it? Check your spam folder too. If it still hasn't arrived:",

    # ---- username / password registration ----
    "Διάλεξε username.": "Choose a username.",
    "Με αυτό θα συνδέεσαι (ή με το email σου).": "You'll log in with this (or with your email).",
    "Ένας κωδικός ακόμα.": "One more thing: a password.",
    "Σχεδόν έτοιμο,": "Almost done,",
    "Σχεδόν έτοιμο.": "Almost done.",
    "Διάλεξε κωδικό για τον λογαριασμό σου.": "Choose a password for your account.",
    "Ξανά ο κωδικός": "Password again",
    "Δημιουργία λογαριασμού": "Create account",
    "Επόμενο": "Next",

    # ---- recovery ----
    "Είσαι εσύ;": "Is it you?",
    "Αν το email ανήκει σε λογαριασμό, σου έστειλα κωδικό ανάκτησης. Γράψ' τον παρακάτω.":
        "If the email belongs to an account, I sent you a recovery code. Enter it below.",
    "Πίσω στη σύνδεση": "Back to log in",
    "Δεν ήρθε τίποτα; Κοίτα στα ανεπιθύμητα (spam) ή γράψε μου στο":
        "Nothing arrived? Check your spam folder or email me at",
    "Νέος κωδικός.": "New password.",
    "Διάλεξε έναν καινούριο κωδικό": "Choose a new password",
    "για το": "for",
    "Νέος κωδικός": "New password",
    "Ξανά ο νέος κωδικός": "New password again",
    "Αλλαγή κωδικού": "Change password",

    # ---- home ----
    "Εφαρμογές": "Apps",
    "Προηγούμενη εφαρμογή": "Previous app",
    "Επόμενη εφαρμογή": "Next app",
    "Ο προσωπικός σου βοηθός. Θυμάται ποιος είσαι και τις παλιές σας συζητήσεις.":
        "Your personal assistant. It remembers who you are and your past conversations.",
    "Ιδιωτικά μηνύματα με τους δικούς σου ανθρώπους.": "Private messages with your own people.",
    "Τα αρχεία σου, στο δικό σου cloud.": "Your files, in your own cloud.",
    "Πίσω": "Back",
    "Αλλαγή username": "Change username",
    "Διάλεξε νέο όνομα χρήστη.": "Pick a new username.",
    "Όρισε νέο κωδικό πρόσβασης.": "Set a new password.",
    "Αποσύνδεση": "Log out",
    "Έξοδος από όλες τις εφαρμογές.": "Sign out of every app.",
    "Διαγραφή λογαριασμού": "Delete account",
    "Διαγραφή λογαριασμού;": "Delete account?",
    "Οριστικά. Δεν αναιρείται.": "Permanent. Can't be undone.",
    "Νέο username": "New username",
    "Γράψε ένα username.": "Type a username.",
    # ---- URL shortener ----
    'Αυτός ο σύνδεσμος δεν υπάρχει.': "This link doesn't exist.",
    'δεν οδηγεί πουθενά. Ίσως γράφτηκε λάθος ή ίσως διαγράφηκε.': "doesn't lead anywhere. Maybe it was mistyped, or it was deleted.",
    'Στο URL shortener': 'Go to URL shortener',
    'Κόντυνε μακριούς συνδέσμους και κράτα τους όλους σε ένα σημείο.': 'Shorten long links and keep them all in one place.',
    'Κόντυνε έναν σύνδεσμο': 'Shorten a link',
    'Μακρύς σύνδεσμος': 'Long link',
    'Επικόλλησε έναν μακρύ σύνδεσμο…': 'Paste a long link…',
    'Κόντυνέ τον': 'Shorten it',
    'Οι σύνδεσμοί σου': 'Your links',
    'Αντιγραφή': 'Copy',
    'Αντιγράφηκε': 'Copied',
    'Σίγουρα;': 'Sure?',
    'Δεν έχεις κοντύνει ακόμα κανέναν σύνδεσμο. Ο πρώτος θα εμφανιστεί εδώ.': "You haven't shortened any links yet. Your first one will show up here.",
    'Ο σύνδεσμος αντιγράφηκε.': 'Link copied.',
    'Δεν μπόρεσα να τον αντιγράψω. Κράτα πατημένο τον σύνδεσμο για αντιγραφή.': "Couldn't copy it. Press and hold the link to copy it.",
    'Ο σύνδεσμος δημιουργήθηκε.': 'Link created.',
    'Ο σύνδεσμος διαγράφηκε.': 'Link deleted.',
    'Το αίτημα απέτυχε': 'Request failed',
    'Το αίτημα απέτυχε.': 'Request failed.',
    'Δεν μπόρεσα να βρω πού οδηγεί ο σύνδεσμος': "I couldn't look up where the link",
    'αυτή τη στιγμή. Συνήθως περνάει σε λίγα δευτερόλεπτα.': 'goes right now. It usually clears up in a few seconds.',
    'Δοκίμασε ξανά': 'Try again',
    'Κάτι πήγε στραβά.🥸': 'Something went wrong.🥸',
    'Αλλαγή email': 'Change email',
    'Θα σου στείλω κωδικό στο νέο email.': "I'll send a code to the new email.",
    'Νέο email': 'New email',
    'Στείλε κωδικό': 'Send code',
    'Αλλαγή email · nikiforos.vip': 'Change email · nikiforos.vip',
    'Σου έστειλα κωδικό στο': 'I sent a code to',
    'Αυτό δεν μοιάζει με email.': "That doesn't look like an email.",
    'Αποτυχία αλλαγής email. Δοκίμασε ξανά.': "Couldn't change the email. Try again.",
    'Το email σου άλλαξε.': 'Your email has changed.',
    'Αυτό το username χρησιμοποιείται ήδη.': 'This username is already taken.',
    "Ο λογαριασμός σου και ό,τι έχεις αποθηκεύσει θα διαγραφούν οριστικά. Αυτό δεν αναιρείται.":
        "Your account and everything you've saved will be deleted for good. This can't be undone.",
    "Ναι, διάγραψέ τον": "Yes, delete it",

    # ---- Personal AI ----
    "Το AI μπορεί να κάνει λάθη,": "AI can make mistakes",
    "ακόμα κι αν ο developer του δεν κάνει ποτέ.": "even if his developer never does.",
    "Συζητήσεις": "Conversations",
    "Κλείσιμο μενού": "Close menu",
    "Νέα συζήτηση": "New conversation",
    "Προηγούμενες": "Previous",
    "Δεν υπάρχουν ακόμα συζητήσεις.": "No conversations yet.",
    "Διαγραφή": "Delete",
    "Πες μου για σένα": "Tell me about yourself",
    "Όλες οι εφαρμογές": "All apps",
    "Συνέχεια συζήτησης": "Continuing conversation",
    "Μηνύματα": "Messages",
    "Τι σκέφτεσαι": "What's on your mind",
    "Ρώτα ό,τι θες.": "Ask me anything.",
    "Αν μου πεις λίγα πράγματα για σένα, οι απαντήσεις θα σου ταιριάζουν καλύτερα.":
        "If you tell me a bit about yourself, the answers will fit you better.",
    "Μήνυμα": "Message",
    "Γράψε ένα μήνυμα…": "Write a message…",
    "Αποστολή": "Send",
    "Enter για αποστολή · Shift + Enter για νέα γραμμή": "Enter to send · Shift + Enter for a new line",
    "Το AI τα χρησιμοποιεί σε κάθε συζήτηση.": "The AI uses this in every conversation.",
    "Πώς να σε λέω;": "What should I call you?",
    "Για σένα": "About you",
    "Τι δουλειά κάνεις, τι σε ενδιαφέρει, πώς θες να σου απαντάω…":
        "What you do, what you're into, how you'd like me to answer…",
    "Αποθήκευση": "Save",
    "Μενού": "Menu",
    # personal_ai.js
    "Εσύ": "You",
    "Νικηφόρος": "Nikiforos",
    "Ο Νικηφόρος γράφει": "Nikiforos is typing",
    "Η σύνδεση χάθηκε ή έληξε. Ανανέωσε τη σελίδα.": "You've been signed out or the session expired. Refresh the page.",
    "Κάτι πήγε στραβά. Δοκίμασε ξανά.": "Something went wrong. Try again.",
    "Διαγραφή;": "Delete?",
    "Πάτα ξανά για επιβεβαίωση:": "Click again to confirm:",
    "Η συζήτηση διαγράφηκε.": "Conversation deleted.",
    "Αποθηκεύτηκε. Θα το θυμάμαι.": "Saved. I'll remember that.",
    # personal_ai_flask.py responses shown as toasts
    "Το αρχείο δε μπορεί να διαγραφεί.": "That conversation can't be deleted.",
    "Το αρχείο διαγράφηκε επιτυχώς.": "Conversation deleted.",
    "Αποτυχία διαγραφής από τη βάση δεδομένων.": "Couldn't delete it from the database.",

    # ---- flash() messages in auth_flask.py ----
    "Αυτό το email χρησιμοποιείται ήδη.": "That email is already in use.",
    "Μη έγκυρη διεύθυνση email.": "That isn't a valid email address.",
    "Ο κωδικός έληξε. Στάλθηκε νέος.": "The code expired. A new one is on its way.",
    "Λάθος κλειδί επιβεβαίωσης διεύθυνσης email.": "Wrong email verification code.",
    "Το username που πληκτρολογήσατε δεν είναι διαθέσιμο.": "That username isn't available.",
    "Οι κωδικοί δεν ταιριάζουν.": "The passwords don't match.",
    "Οι κωδικοί δεν ταιριάζουν": "The passwords don't match.",
    "Αποτυχία εγγραφής. Δοκίμασε ξανά.": "Sign-up failed. Try again.",
    "Ο λογαριασμός σου δημιουργήθηκε. Μπορείς να συνδεθείς.": "Your account is ready. You can log in now.",
    "Λάθος κλειδί ανάκτησης κωδικού.": "Wrong password recovery code.",
    "Αποτυχία αλλαγής κωδικού. Δοκίμασε ξανά.": "Couldn't change the password. Try again.",
    "Ο κωδικός σου άλλαξε.": "Your password has been changed.",
    "Ο κωδικός σου άλλαξε. Μπορείς να συνδεθείς.": "Your password has been changed. You can log in now.",
    "Υποβάλλατε υπερβολικές λανθασμένες προσπάθειες. Δοκιμάστε ξανά σε 10 λεπτά.":
        "Too many failed attempts. Try again in 10 minutes.",
    "Αποτυχία αλλαγής username. Δοκίμασε ξανά.": "Couldn't change the username. Try again.",
    "Το username σου άλλαξε.": "Your username has been changed.",
    "Ο λογαριασμός σου διαγράφηκε.😢": "Your account has been deleted.😢",
    "Κάτι πήγε στραβά🥸": "Something went wrong🥸",
    "Καλώς όρισες!👋🏻": "Welcome!👋🏻",
    "Καλώς όρισες μέγα δημιουργέ!👋🏻": "Welcome, great creator!👋🏻",
    "Ο λογαριασμός σου διαγράφηκε.": "Your account has been deleted.",
    # ---- 403 invitation page (TreyTaylor403.html) ----
    "403 — απαγορεύεται η πρόσβαση · nikiforos.vip": "403 — access denied · nikiforos.vip",
    "Η πρόσβαση απορρίφθηκε.": "Access denied.",
    "Ήσουν κοντά, αλλά ο server σού αρνήθηκε την πρόσβαση.": "You were too close, but the server denied access.",
    "Μάλλον δεν ανήκεις εδώ.": "You probably don't belong here.",
    "Κωδικός πρόσκλησης": "Invitation password",
    "Είσοδος": "Enter",
    "Δοκίμασε μια δικαιολογία": "Try an excuse to grant access",
    "Η πρόσβαση επιτράπηκε.": "Access granted.",
    # ---- admin dashboard (admin_dashboard.html, admin.js) ----
    "Admin · nikiforos.vip": "Admin · nikiforos.vip",
    "Πίνακας ελέγχου": "Dashboard",
    "Οι αλλαγές εφαρμόζονται απευθείας στην ιστοσελίδα.": "Changes go live on the website right away.",
    "Αυτή η σελίδα χρειάζεται JavaScript για να αποθηκεύει αλλαγές.": "This page needs JavaScript to save changes.",
    "Χρήστες": "Users",
    "εγγεγραμμένοι": "registered",
    "Μέτρησέ τους": "Count them",
    "Ανανέωση": "Refresh",
    "Θέμα": "Theme",
    "Το λογότυπο, η προεπιλογή.": "The logo look, the default.",
    "Ενεργό θέμα από τη βάση.": "Active theme, from the database.",
    "Θέμα από τη βάση.": "A theme from the database.",
    "Vice City: ροζ και χρυσό.": "Vice City: pink and gold.",
    "Ενεργό θέμα:": "Active theme:",
    "Διάλεξε θέμα για όλο το nikiforos.vip.": "Pick a theme for all of nikiforos.vip.",
    "Διαθέσιμα θέματα": "Available themes",
    "ενεργό": "active",
    "Δεν υπάρχουν θέματα στη βάση ακόμα.": "No themes in the database yet.",
    "Η αλλαγή θέματος χρειάζεται τη route change_active_theme.": "Changing the theme needs the change_active_theme route.",
    "Άνοιγμα": "Open",
    "Οι αποθηκευμένες τιμές δεν φορτώθηκαν, γι' αυτό τα πεδία είναι κενά.":
        "The saved values weren't loaded, so the fields are empty.",
    "Κείμενο": "Text",
    "Το GitHub αποθηκεύτηκε.": "GitHub saved.",
    "Το GitHub διαγράφηκε.": "GitHub erased.",
    "Το email αποθηκεύτηκε.": "Email saved.",
    "Το email διαγράφηκε.": "Email erased.",
    "Το κείμενο αποθηκεύτηκε.": "Text saved.",
    "Το κείμενο διαγράφηκε.": "Text erased.",
    "Δεν αποθηκεύτηκε": "Not saved",
    "Αποθηκευμένο": "Saved",
    "Κενό": "Empty",
    # Add the messages your sign_up.register_password() returns here, e.g.
    # "Ο κωδικός πρέπει να έχει τουλάχιστον 8 χαρακτήρες.": "The password needs at least 8 characters.",
}

# The other way round: flash() messages your Flask code writes in English, shown in Greek when the
# site is in Greek. The invitation messages from /state are left out on purpose: they stay English.
EL = {
    "Request failed.": "Το αίτημα απέτυχε.",
    "If there is an account with this email a verification code has been sent.":
        "Αν υπάρχει λογαριασμός με αυτό το email, στάλθηκε κωδικός επαλήθευσης.",
    # admin_superpowers_flask.py
    "Not authorized for this action.": "Δεν έχεις δικαίωμα γι' αυτή την ενέργεια.",
    "This account no longer exists.": "Αυτός ο λογαριασμός δεν υπάρχει πια.",
    "Failed to fetch registered user count.": "Δεν μπόρεσα να μετρήσω τους χρήστες.",
}

# English flash() messages with a number in them, shown in Greek on the Greek site. {0} is the number.
EL_PATTERNS = [
    (re.compile(r"^There (?:are|is) (\d+) registered users?\.?$"),
     lambda n: "Υπάρχει 1 εγγεγραμμένος χρήστης." if n == "1" else "Υπάρχουν %s εγγεγραμμένοι χρήστες." % n),
]

# Messages with a number or time in them (f-strings in auth_flask.py). {0} is the captured part.
PATTERNS = [
    (re.compile(r"^Υποβάλλατε υπερβολικές λανθασμένες προσπάθειες\. Δοκιμάστε ξανά σε (.+?)\.?$"),
     "Too many failed attempts. Try again in {0}."),
    (re.compile(r"^Τα στοιχεία που πληκτρολογήσατε είναι λάθος\. Απομένουν (.+?) προσπάθειες\.?$"),
     "Wrong username or password. {0} attempts left."),
]
# Greek time words that can appear inside those captured parts.
WORDS = {"λεπτά": "minutes", "λεπτό": "minute", "δευτερόλεπτα": "seconds", "δευτερόλεπτο": "second",
         "ώρες": "hours", "ώρα": "hour", "και": "and"}


def current_language():
    lang = session.get("language")
    if lang in LANGS:
        return lang
    lang = request.cookies.get(COOKIE)
    if lang in LANGS:
        return lang
    return request.accept_languages.best_match(LANGS) or DEFAULT


def translate(text, lang=None):
    """Greek in, the current language out."""
    if text is None:
        return ""
    lang = lang or current_language()
    text = str(text)
    if lang == "el":
        key = text.strip()
        if key in EL:
            return EL[key]
        for rx, out in EL_PATTERNS:
            m = rx.match(key)
            if m:
                return out(m.group(1))
        return text
    key = text.strip()
    if key in EN:
        return EN[key]
    for rx, out in PATTERNS:
        m = rx.match(key)
        if m:
            part = m.group(1)
            for gr, en in WORDS.items():
                part = re.sub(r"\b%s\b" % gr, en, part)
            return out.format(part)
    return text


def lang_url(lang):
    """The current page with ?lang=<lang>, for the flag links."""
    args = request.args.to_dict(flat=False)
    args["lang"] = [lang]
    return request.path + "?" + urlencode(args, doseq=True)


def init_app(app):
    @app.before_request
    def _nik_language():
        wanted = request.args.get("lang")
        if wanted in LANGS and request.method == "GET":
            session["language"] = wanted
            args = request.args.to_dict(flat=False)
            args.pop("lang", None)
            target = request.path + ("?" + urlencode(args, doseq=True) if args else "")
            resp = redirect(target)
            resp.set_cookie(COOKIE, wanted, max_age=COOKIE_MAX_AGE,
                            domain=app.config.get("SESSION_COOKIE_DOMAIN"),
                            secure=app.config.get("SESSION_COOKIE_SECURE", False),
                            httponly=True, samesite="Lax")
            return resp
        # put the choice back after a session.clear() (log out, account deleted)
        if session.get("language") not in LANGS and request.cookies.get(COOKIE) in LANGS:
            session["language"] = request.cookies.get(COOKIE)
        return None

    @app.context_processor
    def _nik_i18n_context():
        lang = current_language()
        return {
            "lang": lang,
            "t": lambda text: translate(text, lang),
            "lang_url": lang_url,
            "js_strings": EN if lang == "en" else {},
        }

    # also as globals, so macros imported without context ({% from "_macros.html" import ... %}) can use t()
    app.jinja_env.globals["t"] = translate
    app.jinja_env.globals["translate"] = translate
    app.jinja_env.globals["lang_url"] = lang_url
    # lets a template show a feature only when its route exists, e.g. {% if has_endpoint("change_username") %}
    app.jinja_env.globals["has_endpoint"] = lambda name: name in current_app.view_functions
    return app
