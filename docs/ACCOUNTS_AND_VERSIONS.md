# Accounts, versions and OCR

Vaultwise can run for one trusted local user with its original configuration. To enable account-level private document access, create a users file outside the repository and set `VAULTWISE_USERS_FILE` to its absolute path before starting the app.

```bash
python tools/add_user.py /secure/path/users.json admin --admin
python tools/add_user.py /secure/path/users.json alice
export VAULTWISE_USERS_FILE=/secure/path/users.json
```

In Windows PowerShell, use `python tools/add_user.py C:\vaultwise-data\users.json admin --admin` and then set `$env:VAULTWISE_USERS_FILE = 'C:\vaultwise-data\users.json'` in the terminal that starts Vaultwise. Restart the application after adding or changing an account.

The command prompts for a password and stores a salted PBKDF2 hash. Use HTTPS or an SSH tunnel when connecting from another computer because the dashboard sends Basic credentials with each request. The demo policy corpus remains available to every signed-in account. A user can view, search, update and delete their own uploads. Admins can inspect all uploads and run reindex. Files uploaded before account mode was enabled are available to admins only. Store `users.json`, `owners.json`, uploads and the version archive together in a backed-up private directory.

When account mode is enabled, account ownership and the admin role control document changes. The older `VAULTWISE_ADMIN_KEY` setting applies only to the single-user setup.

In Docker, create the first account in the persistent app volume before starting the application with account mode enabled.

```bash
docker compose build app
docker compose run --rm --no-deps app python tools/add_user.py /data/users.json admin --admin
VAULTWISE_USERS_FILE=/data/users.json docker compose up -d
```

Use the same `VAULTWISE_USERS_FILE` setting for later restarts. The dashboard prompts for account credentials on the first protected request.

To revise an uploaded document, click **Update** beside it and choose a replacement file or paste new text. Vaultwise archives the previous text and reindexes the current version. **View** has a version selector for reading earlier text. Deleting a document removes its archived versions. Existing uploads begin at version 1.

PDFs with no extractable text are rendered locally and passed to Tesseract OCR, up to 25 pages. The Docker image installs Tesseract. For a manual install, add the Tesseract executable to your system path. Check OCR output before relying on retrieved answers, especially for tables, small print and poor scans.
