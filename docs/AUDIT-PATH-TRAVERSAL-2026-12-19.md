# Audit path traversal du 19/12/2026

Périmètre : CWE-22, CWE-23, CWE-36. Dépôt jarvis-edition-studio, branche de base `claude/new-session-5q7mk1`.
Méthode : lecture du code, règle Semgrep maison, fixtures, tests pytest et Node existants plus un test de non-régression.

## Pile

Python (scripts d'export et de génération), tableau de bord JavaScript navigateur dans `web/` avec client Supabase, SQL dans `sql/` et `supabase/migrations/`. Aucune Edge Function dans le dépôt. Aucun serveur HTTP.

## Cartographie

| Entrée | Source du chemin | Contrôle | Verdict |
| --- | --- | --- | --- |
| `scripts/export_book.py`, nom des fichiers `.md`, `.docx`, `.pdf` | Titre du livre lu dans le JSON d'export (donnée importée) | `clean_filename` : NFKD, minuscules, ASCII, `[^a-z0-9_-]` remplacé par `-`, 64 caractères, repli `livre`. Le point et la barre sont supprimés | Sûr, nom neutralisé. Test de non-régression ajouté |
| `scripts/export_book.py`, `--out` et chemin du snapshot | Arguments de ligne de commande | Choisis par l'opérateur | Non exposé à un tiers |
| `scripts/claude_generate.py`, `chapitre-NN-<tâche>.md` | `--chapter` entier, `--task` limité par `choices=TASKS` | Type et liste fermée | Sûr, script d'opérateur |
| `web/app.js`, `download(name, obj)` | Titre du livre via `safeFile` (`web/util.js`) | `safeFile` garde `[A-Za-z0-9_-]`, 64 caractères. Le navigateur assainit aussi `a.download` | Sûr, côté navigateur |
| `web/vendor/supabase.js` | Bundle tiers | Exclu de la lecture, hors périmètre | Non examiné |
| `sql/`, `supabase/migrations/` | SQL uniquement | Aucun accès fichier ni Storage | Sans objet |

## Vulnérabilités confirmées

0.

## Correctifs

Aucun correctif de code. Ajout de `tests/test_path_safety.py` : 10 titres hostiles (`../`, antislash, chemin absolu, lecteur Windows, `..`, vide, octet nul) contre `clean_filename`, puis contrôle que la cible reste dans le dossier de sortie.

## Garde-fou ajouté

- `.semgrep/path-traversal.yml` : règle taint Python `request-input-to-filesystem-path`. Elle vise les entrées de requête HTTP, absentes ici aujourd'hui. Elle garde le dépôt si un serveur est ajouté plus tard.
- `sys.argv` n'est pas une source : les scripts sont lancés par l'opérateur.
- `.semgrep/tests/path-traversal.py` : cas `ruleid` et `ok`.
- Job CI `semgrep` dans `.github/workflows/ci.yml` : `p/secrets --error`, `semgrep --test`, scan maison `--error` sur `scripts/`.
- Pas de règle JavaScript : `web/app.js` ne lit aucun fichier et ne touche pas à un Storage.
- `.semgrep` n'est pas atteint par `pytest tests`, ni par un lint (aucun configuré).

## Tests réellement exécutés

- `python -m pytest tests -q` (Python 3.13 local, la CI utilise 3.12) : 35 passés, 1 ignoré (test SQL qui demande Postgres).
- `node --check web/app.js`, `node --check web/util.js`, `node --test tests/js/util.test.mjs` : 3 passés, 0 échec.
- `semgrep --test --metrics=off --config .semgrep/path-traversal.yml .semgrep/tests/path-traversal.py` : tous les tests passent.
- `semgrep scan --metrics=off --config=.semgrep/path-traversal.yml --error scripts/` : 0 finding, code de sortie 0.
- `p/secrets` : non exécuté en local, `semgrep.dev` est bloqué par le proxy de l'environnement. Il tournera en CI.

## Risques résiduels

- Le chemin `--out` et le snapshot sont libres. Si une automatisation les alimente avec une valeur externe, il faudra une racine autorisée.
- Le nom de fichier d'export est neutralisé, mais deux titres différents peuvent donner le même nom et s'écraser. Ce n'est pas un problème de traversée.
- `web/vendor/supabase.js` n'a pas été relu.
- La règle ne prouve pas l'absence de faille. Elle signale les flux directs connus.
