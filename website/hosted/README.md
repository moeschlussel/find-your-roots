# Run a private family archive

The full-site starter uses the same family data model and layouts as the offline preview. The server adds real sign-in, a private shared edition, per-account saves, protected files, and an owner review inbox. Start with the fictional example on your own computer.

## Set it up on macOS or Windows

Open the repository root. Install Python 3.11 or later if it is missing.

macOS:
```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r website/hosted/requirements.txt
.venv/bin/python website/hosted/server.py --private-dir "$HOME/FamilyArchiveDemo" install-case website/sample/vale.json
.venv/bin/python website/hosted/server.py --private-dir "$HOME/FamilyArchiveDemo" user demo-owner owner
.venv/bin/python website/hosted/server.py --private-dir "$HOME/FamilyArchiveDemo" serve
```

Windows PowerShell:
```powershell
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r website\hosted\requirements.txt
.venv\Scripts\python website\hosted\server.py --private-dir "$env:USERPROFILE\FamilyArchiveDemo" install-case website\sample\vale.json
.venv\Scripts\python website\hosted\server.py --private-dir "$env:USERPROFILE\FamilyArchiveDemo" user demo-owner owner
.venv\Scripts\python website\hosted\server.py --private-dir "$env:USERPROFILE\FamilyArchiveDemo" serve
```

Open `http://127.0.0.1:8080` and use the password you supplied at the terminal. Create an account with the `user NAME ROLE` command. It prompts for the password. The sample and repository have no preset accounts. Store the data and backups in private locations outside any repository or auto-publishing folder.

| Role | Access |
| --- | --- |
| `reader` | View approved profiles, sources and media. Save items and a starting relative to their own account. |
| `contributor` | Reader access plus submit confirmations, corrections, missing information, answers and attachments. |
| `owner` | Contributor access plus inspect submitted notes and download their attachments, mark reviewed, mark resolved and reopen. |

Each account sees the same approved edition. Keep private research, unapproved media, and living-person details outside that edition. Use `revoke NAME` to disable an account and invalidate its sessions. Issuing a new password through `user` also invalidates prior sessions. Contributor and owner share actions are separate from read-only viewer access.

## Use your own reviewed case

1. Make a new JSON file using the [data model](../DATA.md) and the approved case checkpoint. Ask for the exact audience and confirm which deceased people and evidence are approved.
2. Use `install-case YOUR_PRIVATE_CASE.json` with the same `--private-dir` and server command prefix. The command validates the references and replaces the edition in one write. It preserves existing accounts, notes, media, saved items and review history.
3. For larger documents, use `media SOURCE_ASSET_ID FILE` to import an approved JPEG, PNG, WebP or PDF. Add the ID as `asset` and set `assetType` to `image` or `document` on the corresponding source. Referenced images can be previewed inline. PDFs are downloads. The same `media` command accepts private MP4 tour clips up to 64 MB. Reference the ID as `media` on a tour stop. Image copies are re-encoded without original metadata and are limited to 16 megapixels and 5 MB. Review PDF content and metadata separately.
4. Open the site using each role before inviting family. Verify the direct edition, file and inbox URLs are blocked without the right accounts. Test sign-out, saving items, sending an approved fictional note, and reopening it as owner.

The live site can point to a signed-in profile using a URL such as `/#profile/elin`. Approved materials remain private behind sign-in. This edition has one set of published evidence and no search-engine or public gallery of real people.

## Handle corrections and history

A relative can open a profile, source or question to make a note. The owner sees the exact context, reporter, text, reason, attachments and review state. An inbox state does not change the tree. To apply a correction, check the original source, edit the private case JSON with attribution, install the reviewed revision, verify it, then mark the note resolved.

On the server machine, use `notes --status new`, `notes --status all`, or `notes --id 1` with the same command prefix for a private JSON view. Use `backup PRIVATE_BACKUP_DIRECTORY` before applying changes. It writes the edition and a consistent SQLite copy without active sessions. Keep backups protected. For a restore, copy a verified backup into a new private folder, start a separate instance, and test the case before switching anything over.

## Host for relatives

The starter runs on loopback by default. For a remote edition, use a trusted host with a persistent private volume, an HTTPS reverse proxy, and your own confirmed domain. Keep the Waitress port off the public network. Run `serve --origin https://archive.example.org` with your real origin. Configure the proxy to preserve the domain in the Host header and forward all paths to the loopback application. Set request and rate limits and test signed-out direct URLs again at the production hostname. The server uses secure cookies on HTTPS, same-origin checks on writes, a session CSRF header, and role checks on files and API routes.

Provider setup, invitation delivery, email notifications, malware scanning of PDF attachments, and public deployment are separate. The application does not send messages. Treat PDFs as untrusted downloads. Do not reuse a live household’s data until the host, access policy, backups and intended readers are approved. Review the upload and session controls before internet-facing use. [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [OWASP request forgery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)

## Verify locally

Run `python website/hosted/test_server.py` inside the environment. The tests use invented data and cover role isolation, sign-out, private file downloads, invalid submissions, saved-item isolation, and the owner review audit.
