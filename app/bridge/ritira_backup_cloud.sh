#!/bin/bash
# Ritira da CUORE online l'ultimo backup cifrato di Finance, lo ripristina in un database nuovo e lo mette al posto
# della copia che il Mac legge (cuore_cerca). Parte da LaunchAgent alle 8:00 e alle 20:00.
# Le chiavi del token `mac-backup` stanno nel Portachiavi (cuore.access.mac-backup.id / .secret): mai stampate.
# Uscita: solo giorni ed esiti. Il vecchio database non si cancella: va in <cartella>/db-prima.
set -euo pipefail
export PATH=/usr/local/bin:/usr/bin:/bin

URL="https://cuore.<sottodominio>.workers.dev"
BASE="$HOME/Library/Application Support/CUORE/backup-cloud"          # fuori da iCloud
DB="$HOME/Library/Application Support/Cloud/finance/db/cloud-finance.sqlite3"
CLOUD="$HOME/Developer/cuore/cloud"
ORA=$(date +%Y-%m-%d_%H%M)

kc() { security find-generic-password -a cuore -s "$1" -w; }
export CF_ACCESS_CLIENT_ID="$(kc cuore.access.mac-backup.id)"
export CF_ACCESS_CLIENT_SECRET="$(kc cuore.access.mac-backup.secret)"

DEST="$BASE/$ORA"
mkdir -p "$DEST" && chmod 700 "$BASE" "$DEST"
cd "$CLOUD"
node scripts/ritira-backup.ts --url "$URL" --cartella "$DEST" > "$DEST/esito.json"

NUOVO=$(ls "$DEST"/*.ripristino.sqlite)
[ -s "$NUOVO" ] || { echo "ritiro fermato: database ripristinato assente"; exit 1; }

# vecchio database da parte (una volta sola il primo, poi si sovrascrive solo la copia di appoggio)
mkdir -p "$BASE/db-prima"
for f in "$DB"-shm "$DB"-wal; do [ -e "$f" ] && mv -f "$f" "$BASE/db-prima/"; done
[ -e "$BASE/db-prima/cloud-finance.sqlite3.primo" ] || cp -p "$DB" "$BASE/db-prima/cloud-finance.sqlite3.primo"
cp "$NUOVO" "$DB.nuovo" && chmod 600 "$DB.nuovo" && mv -f "$DB.nuovo" "$DB"

# tiene solo le ultime 6 cartelle di ritiro (le più vecchie vanno nel Cestino)
ls -1d "$BASE"/20* | sort | awk '{a[NR]=$0} END{for(i=1;i<=NR-6;i++)print a[i]}' | while read -r v; do osascript -e "tell application \"Finder\" to delete POSIX file \"$v\"" >/dev/null; done || true
echo "$ORA ok: $(python3 -I -c "import json,sys;d=json.load(open(sys.argv[1]));print('giorno',d.get('giorno'),'integrita',d.get('integrityCheck'))" "$DEST/esito.json")"
