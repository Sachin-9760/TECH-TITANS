"""Reset a user's password (for a forgotten admin password).

Usage:  python reset_password.py you@company.com
The new password is typed in the terminal and never shown or stored in plain text.
"""
import getpass
import sys

import db

if len(sys.argv) != 2:
    sys.exit("Usage: python reset_password.py user@email.com")
email = sys.argv[1].strip().lower()
if db.q("SELECT 1 FROM users WHERE email=?", (email,)).empty:
    sys.exit(f"No user with email {email}")
pw = getpass.getpass("New password (min 8 chars): ")
if len(pw) < 8:
    sys.exit("Password must be at least 8 characters.")
if pw != getpass.getpass("Confirm password: "):
    sys.exit("Passwords do not match.")
db.run("UPDATE users SET pw=?, active=1 WHERE email=?", (db.hash_pw(pw), email))
print("Password updated. You can sign in now.")
