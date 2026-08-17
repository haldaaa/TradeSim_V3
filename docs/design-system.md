# Charte visuelle — thème « Registre »

> Adopté le **2026-08-03** (v1.9.0), en remplacement du thème « Vitamines ».
> Tout est dans un seul fichier : `app/web/static/css/style.css`.
> Les valeurs vivent dans des variables CSS (`:root`) — changer une couleur ou une
> police se fait à un seul endroit.

## L'idée

Un **serif pour les titres et surtout pour les chiffres** : les montants prennent
l'allure d'un livre de comptes, et deviennent comparables d'une ligne à l'autre.
Une **sans-serif pour l'interface**, une **chasse fixe pour tout ce qui est technique**
(paramètres, chemins de fichiers, numéros de tick). Des encres sourdes plutôt que des
couleurs vives.

## Polices

Aucune police n'est téléchargée : le site s'appuie sur des piles disponibles partout,
donc rien à installer, aucun appel réseau, et un rendu correct hors ligne.

| Variable | Rôle | Pile |
|---|---|---|
| `--font-display` | Titres, marque, **tous les chiffres** | Source Serif 4 → Georgia → serif |
| `--font-ui` | Texte d'interface, libellés, boutons | Public Sans → system-ui |
| `--font-mono` | Paramètres, fichiers, ticks | JetBrains Mono → ui-monospace → Consolas |
| `--font-numeric` | Alias de `--font-display` | — |

Georgia assure le repli et tient très bien le rôle. Installer Source Serif 4, Public Sans
et JetBrains Mono améliore le rendu **sans rien changer d'autre** : les piles les
prendront automatiquement.

## Le code couleur par type de mot

C'est le cœur de la charte. TradeSim a un vocabulaire qui revient partout — journal,
règles, configuration, métriques. **Un type de mot = une couleur, la même sur tout le
site.** Une classe CSS suffit à l'appliquer.

| Type de mot | Classe | Couleur | Traitement | Exemple |
|---|---|---|---|---|
| Entreprise | `.w-company` | `#1D4E4A` vert profond | gras | Éden Commerce |
| Fournisseur | `.w-supplier` | `#7A5A1E` bronze | gras | Atlas Solutions |
| Produit | `.w-product` | `#1C1A17` encre | gras | Café, Smartphone |
| Catégorie | `.w-category` | `#46566B` ardoise | gras | Alimentation |
| Montant, quantité | `.w-amount` / `.w-number` | `#1C1A17` encre | **serif**, chiffres alignés | 1 040,00 € · 13× |
| Alerte, événement, faillite | `.w-alert` | `#8C2F1B` oxblood | gras | Embargo, faillite |
| Repère temporel | `.w-tick` | `#A8A096` discret | chasse fixe | #47 |
| Paramètre technique | `.w-param`, `<code>` | fond `#F2EFE7`, texte `#5A5348` | chasse fixe, pastille | `company_operating_cost` |
| Exemple, confirmation | `.w-ok` | fond `#EAF0E9`, texte `#2C4A2E` | pastille | « ≈ 6 entreprises sur 10 » |

**Règle d'usage : ces couleurs ne servent jamais à décorer.** Si un élément n'est pas
l'un de ces types, il reste en encre, en gris atténué, ou sans couleur. C'est ce qui
garantit qu'une couleur veut toujours dire quelque chose.

`<code>` reçoit automatiquement le traitement « paramètre technique » : écrire un nom de
réglage dans la documentation d'une page suffit, sans classe à ajouter.

### Un nom cliquable garde sa couleur

Depuis les fiches d'entité (1.11.0), la plupart de ces mots sont des liens. **Un lien ne
change ni de couleur ni de graisse** : il reste vert s'il désigne une entreprise, bronze
s'il désigne un fournisseur. Il ne se signale que par le soulignement au survol et par
un contour au focus clavier.

La raison est la même que pour le reste de la charte : si le bleu de lien s'invitait, la
teinte cesserait d'indiquer le type de mot pour indiquer « c'est cliquable » — une
information que le survol donne déjà. Deux règles de couleur concurrentes, et le code
couleur ne veut plus rien dire.

Les mots sans page — le marché client, abstrait par construction, ou une entreprise
supprimée à l'arrêt d'une partie — restent en gris atténué. Aucun lien mort.

### Les courbes empruntent le même code couleur

Une courbe n'invente pas de palette : le prix d'achat est tracé en bronze (`--w-supplier`)
parce qu'il vient d'un fournisseur, le prix de vente en vert (`--w-company`) parce qu'il
vient d'une entreprise. La légende n'est là que pour lever le doute — la couleur a déjà
dit de quoi on parle, comme dans le reste du site.

Le reste du dessin est muet : grille en `--line-soft`, ligne du zéro en `--hairline`
pointillée, étiquettes en `--faint` et en chasse fixe. Rien de coloré qui ne porte de sens.

## Surfaces et encres

| Variable | Valeur | Usage |
|---|---|---|
| `--ground` | `#FCFBF8` | Fond de page, champs de saisie |
| `--panel` | `#FFFFFF` | Cartes |
| `--ink` | `#1C1A17` | Texte principal |
| `--muted` | `#6E675C` | Texte secondaire, descriptions |
| `--faint` | `#A8A096` | Texte tertiaire |
| `--hairline` | `#EAE6DD` | Bordures |
| `--line-soft` | `#F2EFE7` | Séparateurs internes |

Les états de la simulation (`--run-*`, `--pause-*`, `--stop-*`, `--idle-*`) reprennent la
même famille sourde : vert d'eau, sable, terre cuite, grège.

## Ce que le thème ne fait pas encore

Dans le **journal**, les noms d'entreprises et de produits ne sont pas encore colorisés :
les messages sont stockés en texte libre dans la table `simulation_logs`, donc le
navigateur ne sait pas où commence un nom de fournisseur. Les colorer demanderait soit
des messages structurés côté serveur, soit une analyse du texte côté client — les deux
ajoutent de la complexité pour un gain esthétique. À reprendre si le besoin se confirme.

En revanche, ce qui est **déjà structuré** est colorisé : numéros de tick, alertes,
paramètres, chiffres, exemples.

## Mise en cache

La feuille de style est servie avec un numéro de version (`style.css?v=1.9.0`), lu depuis
`app/version.py`. **Sans cela, un changement de style reste invisible** pour qui a déjà
visité le site — c'est exactement ce qui s'est produit le 2026-08-03. Penser à faire
évoluer `APP_VERSION` en même temps que le CHANGELOG.
