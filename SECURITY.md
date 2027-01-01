# Local use and privacy

Run the Flask app on loopback with debug mode disabled. The development server, in-memory sessions, single worker slot and local media decoder are intended for trusted local use. Avoid untrusted files and public deployment. Leave YOGA_CORS_ORIGINS unset unless a separate trusted origin needs access.

## Where data goes

- The slider demo uses synthetic points and writes no history.
- Browser session tokens live in local storage. Log out before leaving a shared device.
- SQLite retains account data, password hashes, filenames, internal paths, assessment statistics, feedback and logs. Use a private directory and protect backups. A Docker volume persists after container removal.
- The upload worker normally removes originals on success and failure. Check the upload directory after crashes or if YOGA_KEEP_UPLOADS was enabled. Old archives are separate.
- Local rules make no model request. Optional visual feedback can send a selected image and statistics to the configured service even if scoring subsequently falls back to rules. Obtain consent first and check the service retention terms.

## Reporting a security issue

Use GitHub private vulnerability reporting if enabled, or a private contact published by the maintainer. If neither is available, request a private channel without disclosing details. Do not post tokens, recordings, database files or sensitive logs in public issues.
