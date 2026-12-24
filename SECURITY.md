# Security boundary

Never commit real conversation data, research, private project metadata, credentials, tokens, database snapshots, or operational receipts. Use synthetic fixtures only. Public branches and Actions logs are public disclosures. Store private state in authorized cloud storage. Require owner authorization at the database layer; UI hiding is not authorization. Do not release until negative authorization and browser tests pass.
