- titres parfois en majuscules (perte d'info)
- pas de grammaire d'incertitude (date + probablement par exemple)
- pouvoir distinguer pas d'auteur/auteur oublié (trouver une grammaire pour "pas d'auteur"), pas de vide ?
- utilisation de chevrons <> pour les abbr : bof
- Mickey ??? semble y avoir des éléments qui ne devraient pas être là
- Pas toujours de titre ! choix discutable
- Doublons ? ex: 
- Nom propres LONDON $LONDRES, HashTag
- Autorité indexation ?


Bonjour,

Merci beaucoup Claire.

La livraison des données à la BnF est aussi l'occasion de normaliser/nettoyer notre base de données : ainsi c'est à l'issu d'une phase de normalisation de nos données que nous verserons les données de Gaia, d'une qualité acceptable, à la Base Patrimoine.

J'ai commencé à travailler sur une première mouture de données à verser avec le méthodique 410. Vous trouverez en pièce jointe les données et, pour information, les specs des traitements appliqués -- notamment : l'ajout automatique des éditeurs, auteurs manquants; ajout de mots-matière, la normalisation d'une grammaire des lacunes ou vides informationnels. 

Ces choix ne sont pas tous neutres et je propose que nous organisons, prochainement, une discussion avec le service pour ajuster des choix de normalisation sur les fonds bibliographiques afin d'harmoniser notre base, au regard des limitations logicielles actuelles. Cela n'est pas urgent mais ce projet de versement est l'occasion de clarifier les pratiques et la forme des données.


> 162120	8[1641	Essai de monographie de Nanteuil-le-Haudouin	
> 1097859	8[1641/A	Essai de monographie de Nanteuil-le-Haudouin	"Reproduction de l'édition originale de 1914.
> Nanteuil-le-Haudouin est une commune du département de l'Oise."

```
┌─────────────────────────┐
│ Référence Gaia          │
│ (titre, auteur, date…)  │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Normalisation des titres│
│ - lower, unidecode      │
│ - strip ponctuation     │
│ - concat titre+ST si ST │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Pour chaque notice BnF  │
│ - concat title + ST     │
│ - normalisation idem    │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Calcul score titre      │
│ token_set_ratio + ratio │
│ → score_titre (0-1)     │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Bonus secondaires       │
│ - Auteur : +0.10 / -0.05│
│ - Date   : +0.05 / -0.10│
│ - Lieu   : +0.05        │
│ - Mots-matière : +0.03  │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Score final             │
│ score_final = min(1.0,  │
│ score_titre + bonus…)   │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Choix de la meilleure   │
│ notice BnF              │
│ - score_final ≥ seuil   │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ Export Excel            │
│ - ligne complète        │
│ - couleurs selon score  │
└─────────────────────────┘
```