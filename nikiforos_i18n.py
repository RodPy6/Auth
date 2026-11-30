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
    # Shorties: protected links, the password page, the list
    "Ξεκλειδώθηκε": "Unlocked",
    "Ο κωδικός του προστατευμένου συνδέσμου": "The password of your protected link",
    "Εμφανίζεται μόνο τώρα. Αν φύγεις από τη σελίδα, δεν θα τον ξαναδείς.": "It is shown only now. If you leave this page you will not see it again.",
    "Ο κωδικός αντιγράφηκε.": "Password copied.",
    "Σύνδεσμος και κωδικός αντιγράφηκαν.": "Link and password copied.",
    "Αντιγραφή συνδέσμου και κωδικού μαζί": "Copy link and password together",
    "Όνομα συνδέσμου": "Link name",
    "Δώσε του ένα όνομα": "Give it a name",
    "Προστασία με κωδικό": "Protect with a password",
    "Όποιος ανοίγει τον σύνδεσμο θα πρέπει να γράψει κωδικό. Θα τον δεις μία φορά, μόλις φτιαχτεί.": "Anyone opening the link must type a password. You will see it once, right after the link is made.",
    "Πόσες προσπάθειες": "How many tries",
    "Μετά από τόσους λάθος κωδικούς ο σύνδεσμος διαγράφεται.": "After that many wrong passwords the link is deleted.",
    "Απεριόριστες": "Unlimited",
    "Λιγότερες": "Fewer",
    "Περισσότερες": "More",
    "Η διαγραφή απέτυχε. Δοκίμασε ξανά.": "Could not delete it. Try again.",
    "Αναζήτηση στους συνδέσμους": "Search your links",
    "προσπάθειες": "tries",
    "με κωδικό": "password",
    "Κανένας σύνδεσμος δεν ταιριάζει.": "No link matches.",
    "Προστατευμένος σύνδεσμος": "Protected link",
    "Ο σύνδεσμος": "The link",
    "ανοίγει μόνο με τον κωδικό του. Ζήτησέ τον από όποιον σου τον έστειλε.": "opens only with its password. Ask whoever sent it to you.",
    "Κωδικός συνδέσμου": "Link password",
    "Ξεκλείδωσε": "Unlock",
    "Οι προσπάθειες μπορεί να είναι μετρημένες: μετά από αρκετούς λάθος κωδικούς ο σύνδεσμος διαγράφεται.": "Tries may be limited: after enough wrong passwords the link is deleted.",
    # Niki.4Ø4.OS: welcome screen, message tools, search
    "Αντιγραφή": "Copy",
    "Αντιγράφηκε": "Copied",
    "Σκέφτεται": "Thinking",
    "κώδικας": "code",
    "Αναζήτηση": "Search",
    "Αναζήτηση στις συζητήσεις": "Search conversations",
    "Καμία συζήτηση με αυτό το όνομα.": "No conversation with that name.",
    "Καλημέρα": "Good morning",
    "Καλησπέρα": "Good evening",
    "Γεια σου": "Hello",
    "Εξήγησέ μου με απλά λόγια: ": "Explain this to me in simple words: ",
    "Εξήγησέ μου κάτι": "Explain something",
    "με απλά λόγια": "in simple words",
    "Γράψε μου ένα email για ": "Write me an email about ",
    "Γράψε για μένα": "Write for me",
    "email, μήνυμα, κείμενο": "email, message, text",
    "Βοήθησέ με με αυτόν τον κώδικα:": "Help me with this code:",
    "Βοήθεια με κώδικα": "Help with code",
    "bug, ιδέα, έλεγχος": "bug, idea, review",
    "Δώσε μου ιδέες για ": "Give me ideas for ",
    "Δώσε μου ιδέες": "Give me ideas",
    "σχέδια, ονόματα, λύσεις": "plans, names, solutions",
    "Στο τελευταίο μήνυμα": "Jump to the latest message",
    # admin dashboard: status, tiles, dock, filters, preview
    "Υπηρεσίες εκτός λειτουργίας:": "Services down:",
    "Ένα monitor δεν απαντά.": "A monitor is not answering.",
    "Όλες οι υπηρεσίες λειτουργούν.": "All services are up.",
    "Αυτόματη ανανέωση κάθε 20 δευτερόλεπτα": "Refresh automatically every 20 seconds",
    "μόλις τώρα": "just now",
    "δευτ. πριν": "sec ago",
    "λεπτά πριν": "min ago",
    "Υγεία υπηρεσιών": "Service health",
    "Τίποτα υπό έλεγχο": "Nothing being watched",
    "Υπηρεσίες": "Services",
    "Ενεργό θέμα": "Active theme",
    "Άλλαξέ το": "Change it",
    "Ενότητες": "Sections",
    "Θέματα": "Themes",
    "Φίλτρο": "Filter",
    "Όλες": "All",
    "Εκτός": "Down",
    "Καμία με αυτό το φίλτρο.": "None with this filter.",
    "Προεπισκόπηση": "Preview",
    # home: greeting and the caption under the wheel
    "Οι κωδικοί ταιριάζουν": "The passwords match",
    "Καλώς ήρθες": "Welcome",
    "Άνοιγμα": "Open",
    # home page: weather, fact, VPN tip
    "Ολοκλήρωσε πρώτα τον έλεγχο.": "Complete the check first.",
    'Laptop με τον κώδικα του Niki.4Ø4.OS': 'Laptop showing the Niki.4Ø4.OS code',
    'Το σχέδιο γίνεται Python. Εδώ το Niki.4Ø4.OS, την ώρα που μαθαίνει να μιλά με το Gemini και να συνοψίζει τις παλιές συζητήσεις.': 'The plan becomes Python. Here is Niki.4Ø4.OS, while it learns to talk to Gemini and sum up past conversations.',
    'Το AI chatbot που θα σου λύσει όλες τις απορίες για την ιστοσελίδα και τον developer της.': 'The AI chatbot that answers all your questions about this site and its developer.',
    'Ανέβασε τα αρχεία σου στο cloud τώρα για πρόσβαση από οποιαδήποτε συσκευή.': 'Upload your files to the cloud now and reach them from any device.',
    'Δες αν το email σου έχει διαρρεύσει, ποιες θύρες του δικτύου σου είναι ανοιχτές και ποιες συσκευές είναι εκτεθειμένες.': 'Check whether your email has leaked, which ports on your network are open and which devices are exposed.',
    'Συμφωνώ να σταλούν η διεύθυνση IP μου και το email μου σε υπηρεσίες τρίτων (Shodan InternetDB, proxycheck.io, XposedOrNot) για να γίνει ο έλεγχος.': "I agree that my IP address and my email are sent to third-party services (Shodan InternetDB, proxycheck.io, XposedOrNot) for the check.",
    "Σύντομα διαθέσιμο": "Available soon",
    'Δες αν το email σου έχει διαρρεύσει, ποιες θύρες του δικτύου σου είναι ανοιχτές και ποιες συσκευές φαίνονται.': 'Check whether your email has leaked, which ports on your network are open and which devices can be seen.',
    'Δες το logo': 'See the logo',
    'Το email σου': 'Your email',
    'Δεν βρέθηκε σε καμία διαρροή': 'Not found in any breach',
    'Βρέθηκε σε 1 διαρροή δεδομένων': 'Found in 1 data breach',
    'Βρέθηκε σε %d διαρροές δεδομένων': 'Found in %d data breaches',
    'Σε κάποιες από αυτές οι κωδικοί σπάνε εύκολα. Άλλαξε τον κωδικό σου όπου τον ξαναχρησιμοποιείς.': 'In some of them the passwords are easy to crack. Change your password wherever you reuse it.',
    'Δες και τις υπόλοιπες %d': 'Show the other %d',
    'Εγγραφές που διέρρευσαν': 'Records leaked',
    'Κωδικοί': 'Passwords',
    'σε απλό κείμενο': 'in plain text',
    'σπάνε εύκολα': 'easy to crack',
    'σπάνε δύσκολα': 'hard to crack',
    'άγνωστο': 'unknown',
    'Τι διέρρευσε': 'What leaked',
    'Ημερομηνία': 'Date',
    'Εγγραφές': 'Records',
    'Κλάδος': 'Industry',
    'Επιβεβαιωμένη': 'Verified',
    'Ευαίσθητη': 'Sensitive',
    'Ναι': 'Yes',
    'Όχι': 'No',
    'Πηγή': 'Source',
    "Κόντυνε μακριούς συνδέσμους, κλείδωσέ τους με κωδικό αν θες, και κράτα τους όλους σε ένα σημείο.": "Shorten long links, lock them with a password if you like, and keep them all in one place.",
    "Δίκτυο, καιρός και άλλα": "Network, weather and more",
    "Το δίκτυό σου": "Your network",
    "Χρησιμοποιείς VPN": "You're using a VPN",
    "Ανοιχτές θύρες": "Open ports",
    "Λογισμικό": "Software",
    "Hostnames": "Hostnames",
    "Γνωστά κενά ασφαλείας": "Known vulnerabilities",
    "Αφού χρησιμοποιείς VPN, ο καιρός είναι της τοποθεσίας του VPN server σου.": "Since you're using a VPN, this is the weather where your VPN server is.",
    "Αυτός είναι ο καιρός της πραγματικής σου τοποθεσίας. Αν τα δεδομένα είναι αρκετά ακριβή, μάλλον πρέπει να χρησιμοποιήσεις VPN.": "This is the weather at your actual location. If the data is accurate enough, you should probably use a VPN.",
    "Αίσθηση": "Feels like",
    "Υγρασία": "Humidity",
    "Βροχή": "Rain",
    "Σελήνη": "Moon",
    "Άχρηστη γνώση": "Useless fact",
    "Καιρός": "Weather",
    "Δεν φαίνεται να χρησιμοποιείς VPN": "You don't seem to be using a VPN",
    "Δεν ξέρω αν χρησιμοποιείς VPN": "I can't tell if you're using a VPN",
    "Η διεύθυνση IP σου φαίνεται σε κάθε site που ανοίγεις. Ένα VPN την κρύβει.": "Every site you open can see your IP address. A VPN hides it.",
    "Δεν μπόρεσα να το ελέγξω. Αν δεν έχεις, σκέψου να βάλεις ένα.": "I couldn't check. If you don't have one, consider getting one.",
    "Τι φαίνεται από το δίκτυό σου": "What your network shows",
    # the site's 404 page (personalserver404.html)
    "Πάτα τη χιονόμπαλα.": "Tap the snow globe.",
    "Πάτα οπουδήποτε για πυροτεχνήματα.": "Tap anywhere for fireworks.",
    "Εντολή": "Command",
    "Αυτή η σελίδα δεν υπάρχει.": "This page does not exist.",
    "Έψαξα παντού. Ίσως η διεύθυνση γράφτηκε λάθος, ίσως η σελίδα μετακόμισε.": "I looked everywhere. The address may be mistyped, or the page may have moved.",
    "Στην αρχική": "Go to the start",
    # home: the song player
    "Μουσική": "Music",
    "Αναπαραγωγή": "Play",
    "Παύση": "Pause",
    "Οι εφαρμογές ανοίγουν σε νέα καρτέλα για να συνεχίσει η μουσική": "Apps open in a new tab so the music keeps playing",
    # landing page: the scroll story under the hero
    "Δύο monitors ρωτούν κάθε υπηρεσία κάθε 5 δευτερόλεπτα αν είναι ζωντανή. Αν κάποια πέσει, ή ξανασηκωθεί, μου έρχεται iMessage.": "Two monitors ask every service every 5 seconds whether it is alive. If one goes down, or comes back, I get an iMessage.",
    "Έλεγχος": "Control",
    "Ποιος επιτρέπεται και τι αλλάζει": "Who is allowed, and what changes",
    "Μόνο το Auth ξέρει ποιος είσαι: ο πίνακας ελέγχου και τα monitors το ρωτούν πριν κάνουν οτιδήποτε. Και όταν σβήνεται ένας λογαριασμός, φεύγουν μαζί οι συνομιλίες και οι σύνδεσμοί του.": "Only Auth knows who you are: the control panel and the monitors ask it before doing anything. And when an account is deleted, its chats and links go with it.",
    "Σύνδεση, AI, σύνδεσμοι και διαχείριση τρέχουν χωριστά, με μία κοινή σύνδεση χρήστη, και κρατούν τα δεδομένα τους σε δικές τους βάσεις.": "Sign-in, AI, links and admin run separately, share one login, and keep their data in their own databases.",
    "Διάγραμμα": "Diagram",
    "Πώς φτιάχνεται": "How it's built",
    "Κύλησε κάτω": "Scroll down",
    "Δες πώς φτιάχνεται": "See how it's built",
    "Από το τετράδιο στον server": "From the notebook to the server",
    "Χαρτί": "Paper",
    "Πρώτα στο τετράδιο": "First in the notebook",
    "Κάθε εφαρμογή ξεκινά με στυλό: η ροή, οι έλεγχοι και τα ονόματα μπαίνουν στο χαρτί πριν γραφτεί γραμμή κώδικα.": "Every app starts with a pen: the flow, the checks and the names go on paper before a line of code is written.",
    "Κώδικας": "Code",
    "Μετά στον κώδικα": "Then into code",
    "Το σχέδιο γίνεται Python. Εδώ το Nefos Cloud, την ώρα που μαθαίνει να ελέγχει τα αρχεία που ανεβαίνουν.": "The sketch becomes Python. Here is Nefos Cloud, learning to check the files that get uploaded.",
    "Αρχιτεκτονική": "Architecture",
    "Μικρές υπηρεσίες, η καθεμία με τη δουλειά της": "Small services, each with one job",
    "Σύνδεση, AI, σύνδεσμοι και διαχείριση τρέχουν χωριστά και κρατούν τα δεδομένα τους σε δικές τους βάσεις.": "Sign-in, AI, links and admin run separately and keep their data in their own databases.",
    "Επίβλεψη": "Monitoring",
    "Πάντα υπό έλεγχο": "Always watched",
    "Το uptime monitor ρωτά κάθε υπηρεσία αν είναι ζωντανή και κρατά ιστορικό.": "The uptime monitor asks every service whether it is alive, and keeps a history.",
    "Ολόκληρη η εικόνα": "The whole picture",
    "Πώς δένουν όλα": "How it all connects",
    "Από τον browser μέχρι τις βάσεις: ποιος μιλά με ποιον.": "From the browser down to the databases: who talks to whom.",
    "Σημειώσεις σχεδιασμού σε τετράδιο": "Design notes in a notebook",
    "Laptop με τον κώδικα του Nefos Cloud": "Laptop showing the Nefos Cloud code",
    "Διάγραμμα: οι υπηρεσίες και οι βάσεις τους": "Diagram: the services and their databases",
    "Διάγραμμα: οι έλεγχοι του uptime monitor": "Diagram: the uptime monitor's checks",
    "Διάγραμμα: ολόκληρη η αρχιτεκτονική": "Diagram: the full architecture",
    "Άνοιγμα σε πλήρες μέγεθος": "Open full size",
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
    "Θα σταλεί ένας κωδικός επιβεβαίωσης σε αυτή τη διεύθυνση email.": "A verification code will be sent to this email address.",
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
    "Σύντομα": "Coming soon",
    # ---- admin: monitoring ----
    "Παρακολούθηση": "Monitoring",
    "Τοπικό": "Local",
    "Απομακρυσμένο": "Remote",
    "σε λειτουργία": "online",
    "εκτός": "offline",
    "σε παύση": "paused",
    "Σε λειτουργία": "Online",
    "Εκτός λειτουργίας": "Offline",
    "Σε παύση": "Paused",
    "Συνέχεια ελέγχων": "Resume checks",
    "Παύση ελέγχων": "Pause checks",
    "Σταμάτα την παρακολούθηση": "Stop monitoring",
    "Διεύθυνση υπηρεσίας": "Service address",
    "Σε ποιο monitor": "Which monitor",
    "Δεν μπόρεσα να μιλήσω με αυτό το monitor.": "Couldn't reach this monitor.",
    "Δεν παρακολουθείται καμία υπηρεσία ακόμα.": "No services monitored yet.",
    "Γράψε μια πλήρη διεύθυνση, π.χ. https://nikiforos.vip": "Enter a full address, e.g. https://nikiforos.vip",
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
    'Στο Shorties': 'Go to Shorties',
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
    "Χριστούγεννα: κόκκινο, χρυσό και χιόνι.": "Christmas: red, gold and snow.",
    "Πρωτοχρονιά: χρυσό, μπλε και λάμψεις.": "New Year: gold, blue and sparkles.",
    "Ενεργό θέμα:": "Active theme:",
    "Διάλεξε θέμα για όλο το nikiforos.vip.": "Pick a theme for all of nikiforos.vip.",
    "Διαθέσιμα θέματα": "Available themes",
    "ενεργό": "active",
    "Δεν υπάρχουν θέματα στη βάση ακόμα.": "No themes in the database yet.",
    "Η αλλαγή θέματος χρειάζεται τη route change_active_theme.": "Changing the theme needs the change_active_theme route.",
    "Για να γίνει ενεργό ένα θέμα χρειάζεται η route change_theme.": "Making a theme active needs the change_theme route.",
    "Το θέμα προστέθηκε:": "Theme added:",
    "Το θέμα διαγράφηκε:": "Theme deleted:",
    "Υπάρχει ήδη θέμα με αυτό το όνομα.": "A theme with this name already exists.",
    "Διαγραφή θέματος": "Delete theme",
    "Νέο θέμα": "New theme",
    "Νέο θέμα, π.χ. vice": "New theme, e.g. vice",
    "Προσθήκη": "Add",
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
    "Είμαι πραγματικά": "I'm really",
    "λυπημένος": "sad",
    "Λυπάμαι, αλλά το σύστημα δεν κατάφερε να επικοινωνήσει με τις εξωτερικές υπηρεσίες που χρειάζονται για τον έλεγχο. Δοκίμασε ξανά σε λίγο.": "Sorry, but the system failed to communicate with the external services needed for the scan. Please try again in a little while.",
    # BreachScaner (the_detective)
    '%d διαρροές': '%d breaches',
    '1 διαρροή': '1 breach',
    'VPN ενεργό': 'VPN on',
    'Χωρίς VPN': 'No VPN',
    'Δοκίμασε ξανά σε λίγο.': 'Try again in a little while.',
    'Εκτεθειμένες υπηρεσίες': 'Exposed services',
    'Η διεύθυνση IP και το email σου στάλθηκαν μόνο στις υπηρεσίες του ελέγχου.': 'Your IP address and email were sent only to the services that run the check.',
    'Η διεύθυνση IP σου είναι η πραγματική. Ένα VPN την κρύβει από τις ιστοσελίδες και τους σαρωτές.': 'This is your real IP address. A VPN hides it from websites and scanners.',
    'Η σύνδεσή σου': 'Your connection',
    'Καμία διαρροή': 'No breaches',
    'Λογαριασμοί': 'Accounts',
    'Λογαριασμοί που επηρεάστηκαν': 'Accounts affected',
    'Μία από τις υπηρεσίες ελέγχου δεν απάντησε, οπότε ο έλεγχος δεν ολοκληρώθηκε. Δεν φταις εσύ. Δοκίμασε ξανά σε λίγο.': "One of the check services didn't answer, so the check didn't finish. It's not your fault. Try again in a little while.",
    'Νέος έλεγχος': 'Scan again',
    'Ο έλεγχος δεν έφερε αποτελέσματα αυτή τη φορά.': 'The check came back empty this time.',
    'Ο ντετέκτιβ σκόνταψε': 'The detective tripped',
    'Οι υπηρεσίες ελέγχου δεν απάντησαν': "The check services didn't answer",
    'Τίποτα εκτεθειμένο': 'Nothing exposed',
    'Τι βλέπει το internet για τη σύνδεσή σου και αν το email σου έχει διαρρεύσει.': 'What the internet sees of your connection, and whether your email has leaked.',
    "Γράψ' τον παρακάτω.": 'Enter it below.',
    'Επιβεβαίωση email': 'Verify email',
}

# The other way round: flash() messages your Flask code writes in English, shown in Greek when the
# site is in Greek. The invitation messages from /state are left out on purpose: they stay English.
EL = {
    "Your protected short URL has been created. This password will be displayed only once.": "Ο προστατευμένος σύνδεσμος δημιουργήθηκε. Ο κωδικός εμφανίζεται μόνο μία φορά.",
    "Wrong password.⛔️": "Λάθος κωδικός.⛔️",
    "This short URL doesn't exist any more.": "Αυτός ο σύνδεσμος δεν υπάρχει πια.",
    "attempts must be positive number or unlimited.": "Οι προσπάθειες πρέπει να είναι θετικός αριθμός ή απεριόριστες.",
    "Attempts should be a positive number or left blank.": "Οι προσπάθειες πρέπει να είναι θετικός αριθμός ή κενό.",
    "Non existent URL provided": "Αυτός ο σύνδεσμος δεν υπάρχει.",
    "URL is required": "Γράψε έναν σύνδεσμο.",
    "Prohibited characters in URL": "Ο σύνδεσμος έχει χαρακτήρες που δεν επιτρέπονται.",
    "Invalid port": "Μη έγκυρη θύρα.",
    "Prohibited port in URL": "Η θύρα του συνδέσμου δεν επιτρέπεται.",
    "URL must have http:// or https://": "Ο σύνδεσμος πρέπει να ξεκινά με http:// ή https://",
    "URL must have host": "Ο σύνδεσμος δεν έχει διεύθυνση.",
    "Invalid domain": "Μη έγκυρο domain.",
    "Prohibited host in URL": "Αυτή η διεύθυνση δεν επιτρέπεται.",
    "Invalid domain in URL": "Μη έγκυρο domain στον σύνδεσμο.",
    "Prohibited scheme in URL": "Επιτρέπονται μόνο σύνδεσμοι http και https.",
    "Username and password are not allowed in URL": "Δεν επιτρέπονται όνομα χρήστη και κωδικός μέσα στον σύνδεσμο.",
    "Prohibited IP address": "Αυτή η διεύθυνση IP δεν επιτρέπεται.",
    "Request failed.": "Το αίτημα απέτυχε.",
    "If there is an account with this email a verification code has been sent.":
        "Αν υπάρχει λογαριασμός με αυτό το email, στάλθηκε κωδικός επαλήθευσης.",
    # admin_superpowers_flask.py
    "Not authorized for this action.": "Δεν έχεις δικαίωμα γι' αυτή την ενέργεια.",
    "This account no longer exists.": "Αυτός ο λογαριασμός δεν υπάρχει πια.",
    "Failed to fetch registered user count.": "Δεν μπόρεσα να μετρήσω τους χρήστες.",
    "Could not reach the monitor.": "Δεν μπόρεσα να μιλήσω με το monitor.",
    "Access Denied.": "Δεν επιτρέπεται η πρόσβαση.",
    # unimportant_feature.py (the home page cards)
    "Please complete the verification.": "Ολοκλήρωσε τον έλεγχο ασφαλείας.",
    'Your email address is not listed in over 11.7 billion breached records': 'Το email σου δεν υπάρχει σε πάνω από 11,7 δισεκατομμύρια εγγραφές από διαρροές.',
    'Email addresses': 'Διευθύνσεις email',
    'Passwords': 'Κωδικοί',
    'Password hints': 'Υποδείξεις κωδικών',
    'Usernames': 'Ονόματα χρήστη',
    'Names': 'Ονόματα',
    'Phone numbers': 'Τηλέφωνα',
    'IP addresses': 'Διευθύνσεις IP',
    'Dates of birth': 'Ημερομηνίες γέννησης',
    'Genders': 'Φύλο',
    'Geographic locations': 'Τοποθεσίες',
    'Physical addresses': 'Διευθύνσεις κατοικίας',
    'Social media profiles': 'Προφίλ social media',
    'Job titles': 'Θέσεις εργασίας',
    'Employers': 'Εργοδότες',
    'Website activity': 'Δραστηριότητα σε site',
    'Credit cards': 'Πιστωτικές κάρτες',
    'Spoken languages': 'Γλώσσες',
    "Great! It seems you are using vpn. That's why I could not scan your network.": "Τέλεια! Φαίνεται ότι χρησιμοποιείς VPN. Γι' αυτό δεν μπόρεσα να σαρώσω το δίκτυό σου.",
    'Great! It seems you are using vpn.': 'Τέλεια! Φαίνεται ότι χρησιμοποιείς VPN.',
    'It seems there are no open ports in your network.': 'Δεν φαίνεται να υπάρχουν ανοιχτές θύρες στο δίκτυό σου.',
    'Operating systems running on your network not found.': 'Δεν βρέθηκαν λειτουργικά συστήματα στο δίκτυό σου.',
    'No hostnames linked to your network.': 'Κανένα hostname δεν συνδέεται με το δίκτυό σου.',
    'Did not find known vulnerability. New ones are created by hackers daily.': 'Δεν βρέθηκε γνωστό κενό ασφαλείας. Νέα δημιουργούνται από hackers καθημερινά.',
    'Keep in mind that security in the internet is important and fragile.': 'Να θυμάσαι ότι η ασφάλεια στο internet είναι σημαντική και εύθραυστη.',
    'These mass scans across the web take place once a week, so the current data are probably outdated.': 'Αυτές οι μαζικές σαρώσεις του internet γίνονται μία φορά την εβδομάδα, οπότε τα στοιχεία ενδεχομένως να μην είναι πρόσφατα.',
    'These mass scans across the web take place once a week, so the current data may be outdated.': 'Αυτές οι μαζικές σαρώσεις του internet γίνονται μία φορά την εβδομάδα, οπότε τα στοιχεία ενδεχομένως να μην είναι πρόσφατα.',
    'Clear sky': 'Αίθριος',
    'Mainly clear': 'Κυρίως αίθριος',
    'Partly cloudy': 'Λίγα σύννεφα',
    'Overcast': 'Συννεφιά',
    'Fog': 'Ομίχλη',
    'Depositing rime fog': 'Παγωμένη ομίχλη',
    'Light drizzle': 'Ελαφρύ ψιχάλισμα',
    'Moderate drizzle': 'Ψιχάλισμα',
    'Dense drizzle': 'Πυκνό ψιχάλισμα',
    'Light freezing drizzle': 'Ελαφρύ παγωμένο ψιχάλισμα',
    'Dense freezing drizzle': 'Πυκνό παγωμένο ψιχάλισμα',
    'Slight rain': 'Ψιλή βροχή',
    'Moderate rain': 'Βροχή',
    'Heavy rain': 'Δυνατή βροχή',
    'Light freezing rain': 'Ελαφριά παγωμένη βροχή',
    'Heavy freezing rain': 'Δυνατή παγωμένη βροχή',
    'Slight snowfall': 'Ελαφριά χιονόπτωση',
    'Moderate snowfall': 'Χιονόπτωση',
    'Heavy snowfall': 'Πυκνή χιονόπτωση',
    'Snow grains': 'Χιονόκοκκοι',
    'Slight rain showers': 'Ελαφριές μπόρες',
    'Moderate rain showers': 'Μπόρες',
    'Violent rain showers': 'Ισχυρές μπόρες',
    'Slight snow showers': 'Ελαφριές χιονοπτώσεις',
    'Heavy snow showers': 'Έντονες χιονοπτώσεις',
    'Thunderstorm': 'Καταιγίδα',
    'Thunderstorm with slight hail': 'Καταιγίδα με λίγο χαλάζι',
    'Thunderstorm with heavy hail': 'Καταιγίδα με πολύ χαλάζι',
    'Unknown weather': 'Άγνωστος καιρός',
    'New moon 🌑': 'Νέα σελήνη 🌑',
    'Waxing crescent 🌒': 'Αύξων μηνίσκος 🌒',
    'First quarter 🌓': 'Πρώτο τέταρτο 🌓',
    'Waxing gibbous 🌔': 'Αύξουσα σελήνη 🌔',
    'Full moon 🌕': 'Πανσέληνος 🌕',
    'Waning gibbous 🌖': 'Φθίνουσα σελήνη 🌖',
    'Last quarter 🌗': 'Τελευταίο τέταρτο 🌗',
    'Waning crescent 🌘': 'Φθίνων μηνίσκος 🌘',
    # BreachScaner (api_calls.py)
    'You’re connected over IPv6. Internet scanners like Shodan mostly cover IPv4, so there’s nothing to check.': 'Είσαι συνδεδεμένος μέσω IPv6. Οι σαρωτές του internet, όπως το Shodan, καλύπτουν κυρίως IPv4, οπότε δεν υπάρχει κάτι να ελεγχθεί.',
    # auth_flask.py flashes, XposedOrNot data types and industries
    'Passwords do not match.': 'Οι κωδικοί δεν ταιριάζουν.',
    'Invalid or expired token': 'Ο κωδικός είναι λάθος ή έχει λήξει.',
    'Account deletion failed.': 'Η διαγραφή του λογαριασμού απέτυχε.',
    'Chatbot data deletion failed.': 'Η διαγραφή των δεδομένων του chatbot απέτυχε.',
    'URL shortener data deletion failed.': 'Η διαγραφή των δεδομένων του Shorties απέτυχε.',
    'Your account has been deleted.😢': 'Ο λογαριασμός σου διαγράφηκε.😢',
    'Security questions and answers': 'Ερωτήσεις και απαντήσεις ασφαλείας',
    'Partial credit card data': 'Μέρος στοιχείων κάρτας',
    'Purchases': 'Αγορές',
    'Device information': 'Στοιχεία συσκευής',
    'Browser user agent details': 'Στοιχεία browser',
    'Education levels': 'Επίπεδο εκπαίδευσης',
    'Salutations': 'Προσφωνήσεις',
    'Account balances': 'Υπόλοιπα λογαριασμών',
    'Auth tokens': 'Tokens σύνδεσης',
    'Private messages': 'Ιδιωτικά μηνύματα',
    'Government issued IDs': 'Ταυτότητες',
    'Income levels': 'Εισοδήματα',
    'Marital statuses': 'Οικογενειακή κατάσταση',
    'Nationalities': 'Εθνικότητες',
    'Religions': 'Θρησκεύματα',
    'Ethnicities': 'Εθνοτική καταγωγή',
    'Sexual orientations': 'Σεξουαλικός προσανατολισμός',
    'Avatars': 'Avatars',
    'Time zones': 'Ζώνες ώρας',
    'Bank account numbers': 'Αριθμοί τραπεζικών λογαριασμών',
    'Credit card CVV': 'CVV καρτών',
    'Historical passwords': 'Παλιοί κωδικοί',
    'Payment histories': 'Ιστορικό πληρωμών',
    'Passport numbers': 'Αριθμοί διαβατηρίων',
    'Profile photos': 'Φωτογραφίες προφίλ',
    'Relationship statuses': 'Κατάσταση σχέσης',
    'Vehicle details': 'Στοιχεία οχημάτων',
    'Website URLs': 'Διευθύνσεις site',
    'Customer feedback': 'Σχόλια πελατών',
    'Email messages': 'Μηνύματα email',
    "Family members' names": 'Ονόματα μελών οικογένειας',
    'Homepage URLs': 'Αρχικές σελίδες',
    'Instant messenger identities': 'Λογαριασμοί messenger',
    'Occupations': 'Επαγγέλματα',
    'Personal descriptions': 'Προσωπικές περιγραφές',
    'Personal interests': 'Ενδιαφέροντα',
    'Physical attributes': 'Σωματικά χαρακτηριστικά',
    'Races': 'Φυλή',
    'Social connections': 'Κοινωνικές επαφές',
    'Survey results': 'Απαντήσεις ερευνών',
    'Travel habits': 'Ταξιδιωτικές συνήθειες',
    'User statuses': 'Κατάσταση χρήστη',
    'Years of birth': 'Έτη γέννησης',
    'Ages': 'Ηλικίες',
    'Countries': 'Χώρες',
    'Cities': 'Πόλεις',
    'Usernames, Passwords': 'Ονόματα χρήστη, Κωδικοί',
    'Information Technology': 'Τεχνολογία πληροφορικής',
    'Entertainment': 'Ψυχαγωγία',
    'Retail': 'Λιανεμπόριο',
    'Education': 'Εκπαίδευση',
    'Healthcare': 'Υγεία',
    'Health Care': 'Υγεία',
    'Finance': 'Οικονομικά',
    'Financial Services': 'Χρηματοοικονομικές υπηρεσίες',
    'Government': 'Δημόσιο',
    'Gaming': 'Gaming',
    'Social Media': 'Social media',
    'Telecommunications': 'Τηλεπικοινωνίες',
    'Telecom': 'Τηλεπικοινωνίες',
    'Media': 'ΜΜΕ',
    'Marketing': 'Marketing',
    'Travel': 'Ταξίδια',
    'Food': 'Τρόφιμα',
    'Transport': 'Μεταφορές',
    'Transportation': 'Μεταφορές',
    'Energy': 'Ενέργεια',
    'Manufacturing': 'Βιομηχανία',
    'Real Estate': 'Ακίνητα',
    'Legal': 'Νομικά',
    'Non-Profit': 'Μη κερδοσκοπικός',
    'Dating': 'Γνωριμίες',
    'Sports': 'Αθλητισμός',
    'Automotive': 'Αυτοκίνητα',
    'Hospitality': 'Φιλοξενία',
    'Insurance': 'Ασφάλειες',
    'E-commerce': 'Ηλεκτρονικό εμπόριο',
    'Ecommerce': 'Ηλεκτρονικό εμπόριο',
    'Software': 'Λογισμικό',
    'Technology': 'Τεχνολογία',
    'Business Services': 'Υπηρεσίες για επιχειρήσεις',
    'Consumer Services': 'Υπηρεσίες για καταναλωτές',
    'Miscellaneous': 'Διάφορα',
    'Unknown': 'Άγνωστο',
    'Agriculture': 'Γεωργία',
    'Construction': 'Κατασκευές',
    'Pharmaceuticals': 'Φάρμακα',
    'Music': 'Μουσική',
    'Publishing': 'Εκδόσεις',
    'Fashion': 'Μόδα',
}

# English flash() messages with a number in them, shown in Greek on the Greek site. {0} is the number.
EL_PATTERNS = [
    (re.compile(r"^There (?:are|is) (\d+) registered users?\.?$"),
     lambda n: "Υπάρχει 1 εγγεγραμμένος χρήστης." if n == "1" else "Υπάρχουν %s εγγεγραμμένοι χρήστες." % n),
    # unimportant_feature.py: the network scan, with the visitor's IP address in it
    (re.compile(r"^It seems that your network with IP address (\S+) has these information exposed:$"),
     lambda ip: "Το δίκτυό σου με διεύθυνση IP %s δείχνει αυτές τις πληροφορίες:" % ip),
    (re.compile(r"^Nothing found for IP address: (\S+)$"),
     lambda ip: "Δεν βρέθηκε τίποτα για τη διεύθυνση IP %s." % ip),
    # unimportant_feature.py: the weather message, with the city and its flag in it
    (re.compile(r"^It is hot over in (.+?)\. Leave this and go to the beach\."),
     lambda place: "%s: κάνει ζέστη. Άσ' τα αυτά και πήγαινε στην παραλία.🏖️" % place),
    (re.compile(r"^Warm day in (.+?)\. Stop playing with this and go on a trip\."),
     lambda place: "%s: ζεστή μέρα. Σταμάτα να παίζεις με αυτό και πήγαινε μια εκδρομή.☀️✈️" % place),
    (re.compile(r"^The temperature is ideal in (.+?)\. Go for a walk\."),
     lambda place: "%s: ιδανική θερμοκρασία. Πήγαινε μια βόλτα. Μη χάνεις χρόνο εδώ.🌤️🚶" % place),
    (re.compile(r"^It seems to be cold in (.+?)\. Don't forget your jacket"),
     lambda place: "%s: μάλλον κάνει κρύο. Μην ξεχάσεις το μπουφάν σου όταν φύγεις. Τώρα.🧥🚪" % place),
    (re.compile(r"^It is freezing in (.+?)\. Why don't you freeze"),
     lambda place: "%s: παγωνιά. Γιατί δεν παγώνεις κάπου που αξίζει; Πήγαινε στα βουνά.🥶🏔️" % place),
    # api_calls.py (BreachScaner): nothing found for the visitor's IP
    (re.compile(r"^No exposed services found on your connection IP address: (\S+)$"),
     lambda ip: "Δεν βρέθηκαν εκτεθειμένες υπηρεσίες στη διεύθυνση IP της σύνδεσής σου: %s" % ip),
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
