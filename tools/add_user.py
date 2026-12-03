"""Create or reset a local Vaultwise account without putting a password on the command line."""

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vaultwise.access import add_user  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("users_file", type=Path)
parser.add_argument("username")
parser.add_argument("--admin", action="store_true")
args = parser.parse_args()
password = getpass.getpass("Password: ")
if len(password) < 12:
    raise SystemExit("Use at least 12 characters")
add_user(args.users_file, args.username, password, args.admin)
print(f"Saved account {args.username}")
