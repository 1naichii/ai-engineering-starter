# Run artifacts

Per-task run directories are ignored by Git by default because they may contain large logs or sensitive operational evidence. CI should retain them as access-controlled artifacts.

Never store credentials, raw tokens, or unnecessary personal data here. Redact evidence at collection time.
