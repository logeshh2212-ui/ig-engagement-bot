import argparse
import shutil
import sys
from pathlib import Path
from .config import PROFILES_DIR, MAX_ACCOUNTS
from .db import add_account, list_accounts, get_account, update_note, remove_account
from .browser import open_account

def build_parser():
    parser = argparse.ArgumentParser(
        prog="ig-manager",
        description="Manage your own Instagram business-account browser profiles."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Register an account")
    add.add_argument("--name", required=True, help="Friendly account label")
    add.add_argument("--username", required=True, help="Instagram username")

    sub.add_parser("list", help="List registered accounts")

    open_cmd = sub.add_parser("open", help="Open an account's isolated browser profile")
    open_cmd.add_argument("--username", required=True)
    open_cmd.add_argument("--url", default="https://www.instagram.com/",
                          help="Optional Instagram URL to open")

    note = sub.add_parser("note", help="Update account notes")
    note.add_argument("--username", required=True)
    note.add_argument("--text", required=True)

    remove = sub.add_parser("remove", help="Remove account metadata (optionally delete its local profile)")
    remove.add_argument("--username", required=True)
    remove.add_argument("--delete-profile", action="store_true",
                        help="Also delete the local browser profile after confirmation")
    return parser

def main():
    args = build_parser().parse_args()
    try:
        if args.command == "add":
            add_account(args.name, args.username)
            print(f"Added @{args.username.lstrip('@')} ({args.name}).")
        elif args.command == "list":
            rows = list_accounts()
            if not rows:
                print("No accounts registered yet. Use: ig-manager add --name NAME --username USERNAME")
                return
            print(f"Registered accounts: {len(rows)}/{MAX_ACCOUNTS}\n")
            for i, row in enumerate(rows, 1):
                note = f" — {row['notes']}" if row["notes"] else ""
                print(f"{i:02}. @{row['username']:<25} {row['name']}{note}")
        elif args.command == "open":
            account = get_account(args.username)
            open_account(account["username"], args.url)
        elif args.command == "note":
            update_note(args.username, args.text)
            print(f"Updated notes for @{args.username.lstrip('@')}.")
        elif args.command == "remove":
            account = get_account(args.username)
            confirm = input(
                f"Remove @{account['username']} from this manager? "
                "This does not delete the Instagram account. [y/N]: "
            ).strip().lower()
            if confirm != "y":
                print("Cancelled.")
                return
            remove_account(args.username)
            if args.delete_profile:
                profile = PROFILES_DIR / account["username"].lower()
                if profile.exists():
                    shutil.rmtree(profile)
                    print("Local browser profile deleted.")
            print(f"Removed @{account['username']} from the manager.")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
