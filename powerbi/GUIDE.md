# Guide Power BI — Plant Growth Monitoring

Connexion **uniquement** à **AWS RDS MySQL** (`iot_db`).  
Le dashboard React ne parle **jamais** à RDS : il passe par FastAPI / MariaDB locale.

**Ne jamais publier, coller ou committer le mot de passe RDS.** Il vit dans `.env` (copie de `.env.example`). Le fichier `.pbix` n’est pas versionné (voir `.gitignore`).

---

## 0. Prérequis

1. Power BI Desktop installé (Windows).
2. Schéma et vues déjà créés sur RDS :
   ```bash
   # Depuis le PC, avec les variables du .env — pas d’identifiants en dur
   mysql -h "$RDS_HOST" -P "${RDS_PORT:-3306}" -u "$RDS_USER" -p"$RDS_PASSWORD" \
     < database/schema.sql
   mysql -h "$RDS_HOST" -P "${RDS_PORT:-3306}" -u "$RDS_USER" -p"$RDS_PASSWORD" \
     iot_db < database/views_powerbi.sql
   ```
   Sur RDS : **ne pas** exécuter le bloc `CREATE USER` / `GRANT` de `schema.sql` (compte `iot` du TP = MariaDB du Pi seulement). L’utilisateur RDS est `RDS_USER` dans `.env`.
3. Groupe de sécurité AWS : le port **3306** ouvert **vers l’IP publique de votre PC** (pas `0.0.0.0/0` si vous pouvez l’éviter).
4. Des lignes dans `mesures` (lancer l’acquisition sur le Pi). Sans données, les visuels restent vides — c’est normal.

Endpoint, utilisateur et mot de passe : **uniquement** `RDS_HOST`, `RDS_USER`, `RDS_PASSWORD` dans `.env`. Aucune valeur réelle n’est écrite dans ce dépôt.

---

## 1. Obtenir les données

1. Power BI Desktop → **Accueil** → **Obtenir les données** → **Plus…**
2. Choisir **MySQL database** (base de données MySQL). Si le connecteur manque : installer [MySQL Connector/NET](https://dev.mysql.com/downloads/connector/net/) puis redémarrer Power BI.
3. Renseigner :
   - **Serveur** : valeur de `RDS_HOST` (ex. `xxxxx.xxxxx.rds.amazonaws.com`). Port 3306 par défaut ; sinon `hôte:3306`.
   - **Base de données** : `iot_db`
   - **Mode** : **Import** recommandé pour la démo (visuels rapides). **DirectQuery** si vous voulez du live sans rafraîchir (plus lent).
4. **OK** → authentification **Base de données** :
   - Utilisateur = `RDS_USER`
   - Mot de passe = `RDS_PASSWORD`
   - Ne pas cocher « mot de passe chiffré dans le fichier » de façon à le partager : **ne pas publier** ce rapport avec le mot de passe.
5. Dans le Navigateur, cocher :
   - `mesures` (obligatoire)
   - `alertes` (page Alertes + mesure Nb Alertes 24h)
   - `plantes` (optionnel, slicer nom de plante)
   - vues : `v_kpi`, `v_mesures_heure`, `v_confort`, `v_alertes_jour`
6. **Charger** (ou **Transformer** si vous voulez typer `datee` en Date/heure).

Vérifier les types :

| Colonne | Type |
|---------|------|
| `datee`, `generated_at`, `periode`, `derniere_mesure` | Date/heure |
| `temperature`, `humidity`, `valeur`, `temp_*`, `hum_*`, `pct_confort` | Nombre décimal |
| `plante_id`, `horizon_hours`, `nb_*` | Nombre entier |

Relation conseillée : `plantes[id]` 1—* `mesures[plante_id]` (et idem `alertes`).

---

## 2. Créer les mesures DAX

1. Vue **Données** ou **Rapport** → table `mesures` → **Nouvelle mesure**.
2. Copier-coller les formules de [`dax_mesures.txt`](dax_mesures.txt).

Mesures attendues :

| Mesure | Rôle |
|--------|------|
| **Temp Moyenne**, **Hum Moyenne**, **Nb Mesures** | TP |
| **Temp Min**, **Temp Max**, **Hum Min**, **Hum Max** | Extrêmes |
| **% Temps Confort** | % de lignes dans 18–26 °C et 40–60 % HR (format **pourcentage**) |
| **Nb Alertes 24h** | Compte `alertes` sur les dernières 24 h |
| **Score Confort** | 0–100 (100 = dans la plage) |

Lignes de référence (constantes) : **Seuil Temp Min/Max** (18 / 26), **Seuil Hum Min/Max** (40 / 60).

---

## 3. Pages à construire

### Page 1 — Vue d’ensemble

- **Cartes** : Temp Moyenne, Hum Moyenne, Nb Mesures, Score Confort, Nb Alertes 24h, Dernière Mesure.
- **Jauge** humidité : valeur = **Hum Moyenne** (ou **Dernière Hum**), min **0**, max **100**. Zones : 0–40 trop sec, 40–60 OK, 60–100 trop humide (formatage conditionnel).
- **Jauge** optionnelle Score Confort : 0–100, cible 80.
- **Slicer** sur `mesures[datee]` (relative : derniers 7 jours / 24 h) pour filtrer tout le rapport.
- Fond / titres en **français**.

### Page 2 — Courbes température et humidité

- Visuel **Graphique en courbes** (ou double axe) :
  - Axe X : `mesures[datee]` (ou `v_mesures_heure[periode]` si beaucoup de points).
  - Axe Y : moyenne de `temperature` et/ou mesure **Temp Moyenne**.
- **Lignes de référence** constantes : **18** et **26**.
- Second graphique (ou second axe) pour l’humidité, lignes **40** et **60**.
- Titre : « Température et humidité dans le temps ».

### Page 3 — Nuage humidité vs température

- **Nuage de points** :
  - X = `mesures[temperature]`
  - Y = `mesures[humidity]`
  - Légende optionnelle : `plantes[nom]` ou heure.
- Faire apparaître le **rectangle de confort** (18–26 × 40–60) via lignes de constante ou un visuel de forme. Les points hors rectangle = hors plage.

### Page 4 — Alertes

- Table ou matrice : `alertes[datee]`, `alertes[type]`, `alertes[message]`, `alertes[valeur]`.
- Graphique en barres : `v_alertes_jour[nb_alertes]` par `jour`, empilé par `type`.
- Cartes : **Nb Alertes 24h**, **Nb Alertes Temp 24h**, **Nb Alertes Hum 24h**.

---

## 4. Rafraîchir et démo

- **Accueil** → **Actualiser** avant de montrer au jury (mode Import).
- En DirectQuery, les visuels relisent RDS à chaque interaction (besoin réseau stable).
- Le Pi continue d’écrire dans RDS en best-effort : si Internet tombe, le dashboard web (MariaDB locale) reste la source de vérité.

---

## 5. Sécurité — mot de passe RDS

| À faire | À ne pas faire |
|---------|----------------|
| Lire `RDS_*` dans `.env` | Coller le mot de passe dans ce guide, un commit, un screenshot, un PDF |
| Credentials Power BI = « source de données » locale | Publier l’app Power BI Service avec RDS ouvert au monde |
| Fermer le 3306 RDS après la démo | Versionner un `.pbix` contenant les identifiants |
| `.gitignore` ignore déjà `powerbi/*.pbix` | Envoyer `.env` sur WhatsApp / Discord |

Si le rapport doit tourner sur un autre PC : **Fichier → Options → Sources de données** et resaisir les credentials, jamais un mot de passe dans un fichier du dépôt.
