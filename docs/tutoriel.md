# Tutoriel d'utilisation

Ce projet publie automatiquement des informations sur un club Brawl Stars dans
des salons Discord. Il n'y a pas de site web ni de commande à lancer pour
l'utilisation courante : GitHub Actions exécute les scripts et met à jour les
messages Discord.

## Ce qui est publié

Le workflow **Classement club** exécute quatre scripts :

| Script | Résultat | Secret du salon |
| --- | --- | --- |
| `update.py` | Classement des membres, trophées, activité et rang du club | `CHANNEL_ID` |
| `membres.py` | Comparaison des membres du serveur Discord et du club | `REPORT_CHANNEL_ID` |
| `progression.py` | Gains de trophées de la journée | `PROGRESS_CHANNEL_ID` |
| `rotation.py` | Événements en cours et à venir | `EVENTS_CHANNEL_ID` |

Les messages sont actualisés toutes les 10 minutes. Lors d'un premier passage,
le script crée le message ; les passages suivants mettent à jour le message du
bot correspondant. La progression quotidienne est calculée depuis le premier
passage après minuit, heure de Paris.

## 1. Préparer les accès

Avant de lancer le workflow, il faut :

- Une clé API Brawl Stars créée sur le [portail développeur Supercell](https://developer.brawlstars.com/).
- Un bot Discord ajouté au serveur concerné.
- Les identifiants du club, du serveur Discord et des salons où publier.

Donnez au bot accès aux salons concernés avec les permissions **Voir le salon**,
**Envoyer des messages**, **Lire l'historique des messages** et **Intégrer des
liens**. Pour le rapport de comparaison, activez également l'intention
privilégiée **Server Members Intent** dans le portail développeur Discord et
assurez-vous que le bot peut accéder à la liste des membres du serveur.

Pour trouver un identifiant Discord, activez le **Mode développeur** dans
Discord, puis faites un clic droit sur le serveur ou le salon et choisissez
**Copier l'identifiant**.

## 2. Ajouter les secrets GitHub

Dans le dépôt, ouvrez **Settings → Secrets and variables → Actions → New
repository secret**. Ajoutez les secrets suivants :

| Nom | Valeur |
| --- | --- |
| `DISCORD_TOKEN` | Jeton du bot Discord — jamais son secret d'application |
| `BRAWL_API_KEY` | Clé API Brawl Stars |
| `CLUB_TAG` | Tag du club Brawl Stars |
| `CHANNEL_ID` | Identifiant du salon de classement |
| `GUILD_ID` | Identifiant du serveur Discord |
| `REPORT_CHANNEL_ID` | Salon du rapport membres/club |
| `PROGRESS_CHANNEL_ID` | Salon de progression quotidienne |
| `EVENTS_CHANNEL_ID` | Salon de rotation des événements |

Le tag peut être saisi avec ou sans `#`. `API_BASE` est facultatif et n'est
nécessaire que si vous utilisez une adresse API personnalisée.

Les scripts publient dans les quatre salons : configurez tous les secrets
ci-dessus avant d'activer le workflow, même si certains salons sont identiques.
Ne mettez jamais de jeton ou de clé API dans un fichier du dépôt.

## 3. Activer et lancer l'automatisation

1. Vérifiez que le workflow **Classement club** apparaît dans l'onglet **Actions**.
2. Si les actions sont désactivées pour le dépôt, activez-les dans **Settings → Actions → General**.
3. Ouvrez **Actions → Classement club → Run workflow** pour lancer un premier passage manuellement.
4. Consultez l'exécution et vérifiez que les quatre messages apparaissent dans Discord.

Après le premier lancement, le workflow se déclenche automatiquement toutes les
10 minutes. GitHub Actions peut décaler les exécutions planifiées en période de
forte charge. Le workflow doit pouvoir écrire dans le dépôt afin d'enregistrer
`baseline.json`, utilisé pour le calcul de progression.

## Exécuter les scripts localement

Python 3.12 est utilisé par le workflow. Depuis le dossier du projet, installez
les dépendances :

```bash
python -m pip install -r requirements.txt
```

Définissez dans votre environnement les mêmes secrets que ci-dessus, puis lancez
le script souhaité :

```bash
python update.py
python membres.py
python progression.py
python rotation.py
```

Ne partagez pas les valeurs des secrets et ne les ajoutez pas au dépôt. Les
scripts ont besoin des variables propres à leur fonction : par exemple,
`update.py` requiert `DISCORD_TOKEN`, `BRAWL_API_KEY`, `CLUB_TAG` et
`CHANNEL_ID`.

## Dépannage

- **`401` ou `403` de l'API Brawl Stars** : vérifiez `BRAWL_API_KEY` et le tag du
  club, ainsi que la validité de la clé.
- **`401` ou `403` de Discord** : vérifiez `DISCORD_TOKEN`, l'accès du bot au
  serveur, ses permissions et, pour le rapport des membres, l'intention
  **Server Members Intent**.
- **Un message ne se publie pas** : vérifiez l'identifiant du salon correspondant
  et que le bot peut y lire l'historique et envoyer des messages.
- **La comparaison des membres échoue** : vérifiez `GUILD_ID`, l'intention
  privilégiée et l'accès du bot à la liste des membres.
- **Le workflow échoue** : ouvrez l'exécution concernée dans **Actions** et
  consultez les journaux de l'étape en erreur. Les étapes suivantes sont tentées
  même si une étape précédente échoue ; vérifiez chacune de leurs erreurs.

Pour corriger les correspondances de pseudos du rapport, vous pouvez ajouter un
fichier `aliases.json` associant les identifiants Discord aux tags des joueurs
Brawl Stars. Les valeurs sont des chaînes :

```json
{
  "IDENTIFIANT_DISCORD": "#TAG_JOUEUR"
}
```
