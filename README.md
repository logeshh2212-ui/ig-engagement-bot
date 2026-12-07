# Instagram Account Manager

A local-first terminal application for organizing up to 20 business Instagram accounts and opening each account in its own persistent browser profile.

## Safety boundaries

This project supports account organization and user-controlled browser access only.
- You sign in manually on Instagram.
- It does not automate likes, follows, comments, shares, story views, or messaging.
- It does not scrape Instagram or collect private account data.
- It does not bypass login challenges, rate limits, or platform safeguards.
- Keep account access limited to accounts you own or are authorized to manage.

## Requirements

- Windows 10/11
- Python 3.11+
- Google Chrome installed (recommended)

## Setup (PowerShell)

```powershell
cd instagram-account-manager
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
playwright install chromium
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Commands

Add an account:
```powershell
ig-manager add --name "Brand Main" --username "brand_main"
```

List accounts:
```powershell
ig-manager list
```

Open an account (sign in manually the first time):
```powershell
ig-manager open --username "brand_main"
```

Open a specific public profile URL in that account's browser session:
```powershell
ig-manager open --username "brand_main" --url "https://www.instagram.com/example/"
```

Update notes:
```powershell
ig-manager note --username "brand_main" --text "Primary company account"
```

Remove account metadata and its local browser profile:
```powershell
ig-manager remove --username "brand_main"
```

The remove command asks for confirmation. Removing the local profile signs that browser profile out locally; it does not delete the Instagram account.

## Data layout

- `data/manager.db`: account labels and notes
- `data/profiles/<username>/`: isolated Playwright browser profile for each account

Treat `data/profiles` as sensitive. Anyone with access to these folders may be able to use the saved browser sessions. Do not upload them, commit them to Git, or share them.

## Notes

- Only one account browser is launched per `open` command.
- Close the browser window to finish the command.
- Browser sessions are stored locally and persist between runs.
- If Chrome is unavailable, Playwright Chromium is used.
