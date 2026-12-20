# Cahier des charges — Plateforme de gestion de la scolarité pour écoles privées

Porteur du projet : AMOUZOU Kodjo · Version 1.2 · 19 décembre 2026 · Statut : brouillon à valider avec les écoles pilotes (nom commercial à définir)

## 1. Contexte et problème

Dans beaucoup d’écoles privées de Lomé et du Togo, les frais de scolarité sont payés en plusieurs tranches, souvent en espèces à la caisse de l’établissement. Le suivi repose sur des cahiers ou des tableurs : reçus écrits à la main, situation d’un élève longue à reconstituer, relances tardives et irrégulières, erreurs de caisse. Il en résulte des impayés importants, une trésorerie difficile à piloter et beaucoup de temps administratif perdu.

Ces constats sont des hypothèses de départ issues de sources commerciales. Ils doivent être confirmés lors des entretiens avec les directeurs (voir la planification, section 12).

Les solutions existantes sont soit du sur-mesure coûteux (plusieurs millions de FCFA), soit des logiciels génériques mal adaptés aux frais et aux bulletins togolais, soit des produits internationaux chers et sans mobile money. L’opportunité est un outil léger, abordable, pensé pour le téléphone, WhatsApp et le mobile money, destiné aux petites et moyennes écoles.

## 2. Objectifs et indicateurs de succès

**Objectif général.** Permettre à une école privée de savoir à tout moment qui a payé quoi, d’émettre des reçus fiables et de relancer les parents en quelques clics, pour réduire les impayés et le temps administratif.

**Objectifs mesurables du pilote (un trimestre) :**

- 100 % des paiements enregistrés avec un reçu numéroté.
- La liste des impayés à jour disponible en un clic, par classe et par ancienneté.
- Une réduction du taux d’impayés par rapport au trimestre précédent, la cible étant fixée avec chaque école.
- Au moins 2 écoles pilotes actives et au moins 1 accord de prix payant à la fin du pilote.

**Indicateurs suivis :** taux de recouvrement (encaissé / attendu), délai moyen de paiement, nombre de relances envoyées, utilisation hebdomadaire par le caissier, satisfaction du directeur.

## 3. Périmètre

- **Phase 1 (MVP)** : écoles, utilisateurs et rôles, structure scolaire, élèves et parents, frais et échéanciers, encaissements et reçus, impayés et relances manuelles, tableau de bord, exports.
- **Phase 2** : paiement mobile money via un agrégateur agréé, portail parents, relances automatiques, PWA.
- **Phase 3** : notes et bulletins, présences.
- **Hors périmètre** : comptabilité générale complète, paie du personnel, plateforme de cours en ligne, application mobile native, multilingue.

## 4. Utilisateurs et rôles

- **Super-administrateur plateforme** (le porteur du projet) : crée les écoles, assure le support, ne voit pas les données financières sans autorisation de l’école.
- **Directeur ou promoteur** : accès complet à son école, configuration des frais, validation des annulations, tableaux de bord.
- **Comptable ou caissier** : enregistre les paiements, émet les reçus, clôture la caisse, envoie les relances.
- **Secrétaire** : gère classes, élèves et parents ; consultation limitée des montants.
- **Enseignant** (phase 3) : saisie des notes de ses classes.
- **Parent** (phase 2) : consulte la situation de ses enfants, paie, télécharge les reçus.

Chaque droit est vérifié côté serveur, jamais seulement dans l’interface.

## 5. Exigences fonctionnelles — Phase 1 (MVP)

### F1. Authentification, rôles et multi-écoles

- F1.1 Connexion par e-mail ou téléphone et mot de passe, jetons d’accès courts et jetons de rafraîchissement, déconnexion.
- F1.2 Contrôle d’accès par rôle sur chaque route de l’API.
- F1.3 Multi-écoles : chaque donnée est rattachée à une école, chaque utilisateur appartient à une école, isolation stricte entre écoles.
- F1.4 Réinitialisation du mot de passe (par e-mail ou par le directeur).
- F1.5 Journal d’audit des actions sensibles (connexion, paiement, annulation, modification de frais, export).

### F2. Structure scolaire

- F2.1 Année scolaire (par exemple 2026-2027) avec ses périodes (trimestres ou semestres).
- F2.2 Niveaux ou cycles, puis classes avec effectif.
- F2.3 Clôture d’année et ouverture de la suivante, avec reprise des soldes impayés éventuels.

### F3. Élèves et parents

- F3.1 Fiche élève : matricule généré, nom, prénoms, date de naissance, sexe, classe, statut (inscrit, transféré, abandon).
- F3.2 Parents ou tuteurs : nom, téléphone (avec indicateur WhatsApp), e-mail facultatif, lien de parenté. Un parent peut être lié à plusieurs élèves (fratrie).
- F3.3 Import CSV des élèves avec prévisualisation et rapport d’erreurs ligne par ligne.
- F3.4 Recherche rapide par nom, matricule ou téléphone.

### F4. Frais et échéanciers

- F4.1 Types de frais : inscription, scolarité, examen, cantine, transport, tenue, autres.
- F4.2 Barème par niveau ou classe et par année scolaire.
- F4.3 Plan de paiement : nombre de tranches, montants et dates d’échéance.
- F4.4 Remises et bourses (montant ou pourcentage), remise fratrie, motif obligatoire.
- F4.5 Génération automatique de l’échéancier de chaque élève à l’inscription, et recalcul en cas de changement de classe ou de remise, sans jamais modifier les paiements déjà faits.

### F5. Encaissements et reçus

- F5.1 Enregistrer un paiement : élève, montant, date, moyen (espèces, mobile money avec référence de transaction saisie, virement, chèque), nom du payeur.
- F5.2 Imputation automatique sur l’échéance impayée la plus ancienne, modifiable avant validation. Paiements partiels et avances acceptés.
- F5.3 Reçu PDF imprimable (format A5), avec en-tête de l’école, numéro séquentiel par école et par année, détail du paiement, solde restant et QR code de vérification.
- F5.4 Partage du reçu au parent (lien ou PDF via WhatsApp).
- F5.5 Annulation d’un paiement par écriture d’annulation motivée, demandée par le caissier et validée par le directeur. Aucune suppression.
- F5.6 Clôture de caisse journalière : totaux par moyen de paiement, écart constaté, validation.

### F6. Impayés et relances

- F6.1 Liste des impayés filtrable (classe, niveau, ancienneté, montant) et triable.
- F6.2 Situation d’un élève : total dû, total payé, solde, échéances en retard, historique des paiements et des relances.
- F6.3 Modèles de messages personnalisables avec variables : nom du parent, nom de l’élève, montant dû, date d’échéance, nom de l’école.
- F6.4 Relance en un clic. En phase 1 : ouverture d’un lien WhatsApp prérempli et texte SMS à copier. L’envoi automatique vient en phase 2.
- F6.5 Relances groupées sur une sélection d’élèves, avec file de suivi (à envoyer, envoyé).
- F6.6 Historique des relances par élève et enregistrement des promesses de paiement (date et montant), avec rappel au caissier à la date promise.

### F7. Tableaux de bord et exports

- F7.1 Tableau de bord du directeur : attendu, encaissé et impayé ; taux de recouvrement par classe et par niveau ; encaissements du jour, de la semaine et du mois ; plus gros impayés.
- F7.2 Exports PDF, Excel et CSV : journal des encaissements, état des impayés, situation par élève.

### F8. Configuration de l’école

- F8.1 Profil de l’école : nom, logo, adresse, téléphones, texte d’en-tête des reçus.
- F8.2 Gestion des utilisateurs de l’école et de leurs rôles.
- F8.3 Gestion des modèles de messages.

## 6. Phases 2 et 3

**Phase 2**

- P2.1 Paiement mobile money via un agrégateur agréé (T-Money, Flooz) : lien de paiement, confirmation par notification serveur (webhook), rapprochement automatique, reçu généré automatiquement. Les frais de passerelle sont configurables : à la charge de l’école ou du parent. La plateforme ne conserve jamais les fonds des parents.
- P2.2 Portail parents, utilisable sur téléphone : situation, échéances, paiement, reçus.
- P2.3 Relances automatiques planifiées (avant l’échéance, le jour même, après un retard) par WhatsApp Business ou SMS, avec limite d’un message automatique par parent et par jour.
- P2.4 Application web installable (PWA), consultation possible avec une connexion faible ou coupée.

**Phase 3**

- P3.1 Notes et bulletins : matières, coefficients, évaluations, moyennes, rangs, appréciations, bulletins PDF trimestriels au modèle utilisé au Togo, saisie par les enseignants, verrouillage par période.
- P3.2 Présences et absences, communication aux parents.

## 7. Règles de gestion

- RG1 Les montants sont des entiers en FCFA, stockés comme tels. Aucun nombre à virgule pour l’argent.
- RG2 Un reçu est immuable. La numérotation est séquentielle, sans trou, par école et par année.
- RG3 Solde = total dû (après remises) moins total payé. Un solde négatif est une avance.
- RG4 Une échéance est en retard si sa date est dépassée et que son solde est supérieur à zéro.
- RG5 Imputation par défaut sur l’échéance la plus ancienne.
- RG6 Aucune suppression physique des paiements, reçus et élèves : annulation et archivage logiques seulement.
- RG7 Toute modification financière est journalisée : qui, quand, valeur avant et après.
- RG8 Après clôture d’une période, toute modification rétroactive exige l’autorisation du directeur.
- RG9 Le caissier ne peut pas annuler seul un paiement : il demande, le directeur valide.
- RG10 Les données d’une école ne sont jamais visibles par une autre.
- RG11 Une relance reste modifiable avant envoi, et un parent ne reçoit pas plus d’une relance automatique par jour.
- RG12 Toute création de paiement est idempotente : un double clic ou une requête répétée ne crée pas deux paiements.

## 8. Modèle de données (entités principales)

Toutes les tables métier portent un identifiant d’école (school\_id), indexé.

- Phase 1 : School, User, AcademicYear, Term, Level, Classroom, Student, Guardian, StudentGuardian, FeeType, FeeSchedule, Discount, StudentFee (échéance), Payment, PaymentAllocation, Receipt, CashClosing, ReminderTemplate, ReminderLog, PaymentPromise, AuditLog.
- Phase 2 : OnlinePayment (transaction de l’agrégateur), NotificationQueue.
- Phase 3 : Subject, Assessment, Grade, ReportCard.

Relations clés : un élève a plusieurs échéances ; un paiement est réparti sur une ou plusieurs échéances (PaymentAllocation) ; un paiement produit un reçu ; un parent peut être lié à plusieurs élèves.

## 9. Architecture technique

- **Frontend** : React avec Vite en JavaScript (sans TypeScript), React Router, TailwindCSS et DaisyUI, TanStack Query pour les données du serveur, ESLint et Prettier. Conception mobile d’abord, interface simple et gros boutons pour un caissier non technicien.
- **Backend** : FastAPI (Python 3.12), Pydantic v2, SQLAlchemy 2 et Alembic, PostgreSQL. Redis et un worker pour les tâches de fond à partir de la phase 2.
- **Authentification** : jetons JWT d’accès courts et jetons de rafraîchissement, mots de passe hachés avec Argon2.
- **API** : REST sous /api/v1, documentation OpenAPI automatique, pagination, format d’erreur uniforme, clé d’idempotence pour les paiements.
- **PDF** : génération des reçus côté serveur (ReportLab), à la demande et sans stockage sur le disque du serveur.
- **Intégrations** : liens WhatsApp en phase 1 ; agrégateur de paiement agréé et API WhatsApp ou SMS en phase 2 ; Brevo par API HTTPS pour les e-mails en production et Mailpit en développement, Cloudflare R2 pour les fichiers, Cloudinary en option pour des images publiques.
- **Déploiement** : Cloudflare Pages pour le frontend, Render (Docker) pour l’API, Neon pour PostgreSQL, Cloudflare R2 pour les fichiers et les sauvegardes, Brevo pour les e-mails ; Docker Compose en local, intégration continue avec GitHub Actions (lint et tests), HTTPS. Détails à la section 16.
- **Méthode** : backend complet d’abord, puis frontend aligné sur la documentation OpenAPI.

## 10. Exigences non fonctionnelles

- **Performance** : pages utilisables en connexion 3G, listes paginées, réponses de l’API inférieures à 500 ms pour les opérations courantes.
- **Disponibilité** : cible de 99 % en pilote, restauration d’une sauvegarde testée au moins une fois avant le pilote.
- **Sécurité** : contrôle d’accès par rôle, isolation par école testée automatiquement, limitation du nombre de tentatives de connexion, validation stricte des entrées, secrets hors du dépôt de code, journal d’audit.
- **Données personnelles** : les données d’élèves mineurs sont collectées au minimum nécessaire, avec accès restreint, export et suppression possibles à la demande de l’école. La conformité à la loi togolaise sur la protection des données personnelles (formalités éventuelles auprès de l’autorité compétente) est à faire confirmer par un juriste avant la mise en production.
- **Ergonomie** : interface entièrement en français, parcours d’encaissement en moins de 30 secondes, messages d’erreur compréhensibles, charte graphique et mise en page décrites à la section 17.
- **Qualité** : tests automatiques obligatoires sur les règles financières (échéancier, imputation, solde, numérotation des reçus, annulation) et sur l’isolation entre écoles.
- **Observabilité** : journaux structurés et alerte en cas d’erreur serveur.

## 11. Modèle économique (hypothèses à valider)

- Abonnement par élève actif et par an, avec un pilote gratuit ou à tarif réduit pendant un trimestre. Un éditeur local cite une fourchette de 1 000 à 3 000 FCFA par élève et par an pour ce type de logiciel ; cette donnée sert de point de départ et sera testée auprès d’au moins 5 directeurs.
- Frais de passerelle de paiement mobile (de l’ordre de 1 à 2 % par transaction selon les sources consultées) répercutés au parent ou pris en charge par l’école, selon sa politique.
- Option possible plus tard : frais de mise en route pour l’import des données.
- Coûts d’exploitation du pilote : nom de domaine, instance Render payante, éventuellement Neon et Brevo payants. Cloudflare Pages et R2 restent dans leurs offres gratuites. Les montants sont à vérifier sur les pages de tarifs à la date du lancement.

## 12. Planification (indicative)

- **Semaine 1 — validation terrain** : 8 à 10 entretiens avec des directeurs (5 au minimum), choix de 2 écoles pilotes, lancement des démarches avec un agrégateur de paiement.
- **Semaine 2 — version manuelle** : échéanciers dans un tableur, reçus et relances faits à la main, pour mesurer le temps gagné et les impayés récupérés.
- **Semaines 3 et 4 — MVP-0** : élèves, échéancier, paiement, reçu PDF (F1 à F5). Ensuite MVP-1 : impayés, relances, tableau de bord, exports (F6 à F8). Le MVP complet peut déborder sur la semaine 5 ou 6 ; l’ordre de priorité est F3, F4, F5, puis F6.
- **Pilote** : mise en production dans 2 écoles selon la section 16 (instance API payante, sauvegardes testées), bilan chiffré, premier accord de prix.
- **Mois 2 et 3** : phase 2, selon les retours du pilote et la signature avec l’agrégateur.
- **Ensuite** : phase 3 (notes et bulletins), après confirmation de la demande.

## 13. Critères d’acceptation du MVP

- Un caissier enregistre un paiement partiel puis complémentaire, et le solde, l’imputation et les reçus sont corrects.
- Les numéros de reçus sont séquentiels, sans doublon ni trou, même en cas de requêtes simultanées.
- L’annulation d’un paiement exige une validation du directeur et laisse une trace complète.
- Un utilisateur d’une école ne peut jamais lire ni modifier les données d’une autre école (test automatique).
- L’import CSV de 300 élèves se fait en moins de 2 minutes avec un rapport d’erreurs clair.
- La liste des impayés par classe s’affiche en moins de 3 secondes pour 1 500 élèves.
- Une relance WhatsApp se prépare en deux clics avec le bon nom, le bon montant et la bonne échéance.
- Les montants affichés sont toujours en FCFA entiers, formatés lisiblement.
- Une sauvegarde peut être restaurée sur un environnement vierge.
- Le déploiement de production fonctionne de bout en bout (frontend, API, base, fichiers, e-mail) et la route de santé répond.
- Un e-mail de réinitialisation de mot de passe est reçu depuis le domaine d’envoi authentifié.
- L’interface s’utilise sur un téléphone de 360 px de large : la barre latérale s’ouvre et se ferme avec les boutons > et <, et les tableaux deviennent des cartes.
- Aucune couleur, police ou icône ne sort de la charte graphique (section 17), et les briques d’interface répétées sont des composants réutilisables.

## 14. Risques et mesures

- **Les écoles n’adoptent pas l’outil** : valider avant de coder, commencer par la caisse et les reçus (gain immédiat), former le caissier sur place.
- **Erreurs financières** : tests automatiques sur les règles de gestion, journal d’audit, aucune suppression.
- **Concurrence du sur-mesure et des logiciels existants** : viser les petites et moyennes écoles, prix accessible, mobile money et WhatsApp comme atouts.
- **Retard de l’agrégateur de paiement** : le MVP fonctionne sans, avec saisie manuelle de la référence mobile money.
- **Fuite de données d’élèves** : accès restreint, chiffrement des sauvegardes, aucun partage avec des tiers.
- **Dépendance à un seul développeur** : documentation du code, dépôt Git propre, déploiement reproductible avec Docker.
- **Coupures de connexion** : interface légère, mode consultation hors ligne en phase 2.
- **API gratuite en veille ou indisponible** : Render gratuit s’arrête après 15 minutes d’inactivité. Mesure : instance payante dès le pilote réel, surveillance de la route de santé.
- **Perte de données** : la restauration instantanée de Neon gratuit est limitée à 6 heures. Mesure : sauvegarde quotidienne chiffrée vers R2 et restauration testée chaque mois.
- **Limites des plans gratuits qui changent** : Mesure : services externes derrière des interfaces (stockage, e-mail) et budget de passage au payant prévu.

## 15. Questions ouvertes

- Nom commercial de la plateforme et nom de domaine.
- Choix de l’agrégateur de paiement et conditions contractuelles.
- Date du passage aux plans payants (Render, Neon, Brevo) pour le pilote réel et budget mensuel associé.
- Calendrier scolaire retenu (trimestres ou semestres) et modèle exact des bulletins.
- Fourchette de prix acceptée par les premiers directeurs.
- Formalités juridiques liées aux données de mineurs au Togo.

## 16. Déploiement et services externes

Le projet repose sur cinq services : Cloudflare Pages pour le frontend, Render pour l’API, Neon pour la base, Cloudflare R2 pour les fichiers et les sauvegardes, Brevo pour les e-mails. Cloudinary reste optionnel, réservé aux images publiques sans donnée sensible. Les plans gratuits suffisent pour développer et faire des démonstrations ; un pilote avec un vrai caissier exige une instance API payante.

### Architecture cible

| Composant | Service | Rôle |
| --- | --- | --- |
| Frontend | Cloudflare Pages | Application React, servie sur le sous-domaine app |
| API | Render (Docker) | FastAPI, sous-domaine api, région Francfort si disponible |
| Base de données | Neon | PostgreSQL 16, même région que l’API |
| Fichiers et sauvegardes | Cloudflare R2 | Deux buckets privés : fichiers et sauvegardes |
| E-mails | Brevo | Envoi par API HTTPS, domaine d’envoi authentifié (SPF, DKIM, DMARC) |
| Images publiques | Cloudinary (optionnel) | Logos d’écoles uniquement |
| DNS et sécurité | Cloudflare | Certificats TLS, sous-domaines app et api |

### Limites des plans gratuits

| Service | Limite du plan gratuit | Conséquence pour le projet |
| --- | --- | --- |
| Render | Arrêt après 15 minutes d’inactivité, réveil d’environ une minute, disque éphémère, ports SMTP bloqués, non prévu pour la production | Instance payante pour le pilote, aucun fichier sur le disque, e-mails par API |
| Neon | 1 Go de stockage, 100 heures de calcul par mois, veille après 5 minutes, restauration instantanée limitée à 6 heures | Suffisant pour les pilotes, sauvegardes quotidiennes à part |
| Brevo | 300 e-mails par jour, mention Brevo dans les messages | Suffisant ; plan Starter pour retirer la mention et le plafond |
| Cloudflare R2 | 10 Go de stockage par mois | Largement suffisant au départ |
| Cloudflare Pages | Bande passante illimitée, 500 builds par mois | Suffisant |
| Cloudinary | 25 crédits par mois, images de 10 Mo au plus | Optionnel |

Ces limites datent de décembre 2026 et sont à revérifier au moment du déploiement.

### Règles d’architecture

- Le disque de l’API est éphémère : les reçus PDF sont générés à la demande et les fichiers envoyés sont stockés uniquement dans R2.
- Les buckets sont privés, avec accès par URL signée de courte durée (10 minutes au plus). Les envois sont validés : PNG ou JPEG, 2 Mo au plus, métadonnées EXIF supprimées.
- Les e-mails partent par l’API de Brevo, pas par SMTP, en tâche de fond. Aucun parcours critique ne dépend d’un e-mail, et l’e-mail d’un parent reste facultatif.
- Le frontend et l’API partagent le même domaine parent (sous-domaines app et api), pour que le cookie de rafraîchissement fonctionne en « même site ».
- La route de santé ne touche pas la base, afin de laisser Neon se mettre en veille.
- Stockage et e-mail passent par des interfaces dédiées, pour changer de fournisseur sans toucher aux règles métier.

### Sauvegardes

- Sauvegarde quotidienne automatique avec GitHub Actions : export de la base, chiffrement, envoi vers un bucket R2 dédié accessible par un jeton limité à ce bucket.
- Rétention : 30 sauvegardes quotidiennes et 12 mensuelles.
- Restauration testée sur une base vierge avant le pilote, puis chaque mois.

### Sécurité et surveillance

- Les secrets sont conservés uniquement dans les tableaux de bord de Render, GitHub et Cloudflare, jamais dans le dépôt. Rotation immédiate en cas de fuite.
- HTTPS partout, CORS limité à l’origine du frontend.
- Aucun compte par défaut : le premier compte est créé par une commande dédiée.
- Une surveillance externe interroge la route de santé toutes les 10 minutes et alerte en cas d’indisponibilité. Les journaux ne contiennent aucune donnée personnelle.

### Procédure de mise en production

1. Créer le projet Neon et noter les chaînes de connexion.
2. Créer les buckets R2 et leurs jetons limités.
3. Authentifier le domaine d’envoi chez Brevo et créer la clé API.
4. Créer le service Render depuis le dépôt, renseigner les variables d’environnement et le sous-domaine api.
5. Créer le projet Cloudflare Pages, renseigner l’adresse de l’API et le sous-domaine app.
6. Créer le premier compte, puis une école de test.
7. Vérifier de bout en bout : connexion, création d’un élève, paiement, reçu PDF, e-mail de test, sauvegarde et restauration.

### Passage au payant

- Render : instance payante, qui supprime la mise en veille. Un comparatif tiers indique environ 7 $ par mois, à vérifier sur la page de tarifs.
- Neon : plan Launch, facturé à l’usage, avec mise en veille désactivable.
- Brevo : plan Starter, pour retirer le plafond quotidien et la mention Brevo.

## 17. Charte graphique et interface

L’interface doit rester sobre, lisible sur un téléphone en plein soleil et facile à faire évoluer. Toutes les valeurs de la charte sont définies à un seul endroit du code, dans un fichier de thème : changer une couleur ou une police ne demande jamais de modifier les pages. Le frontend est écrit en JavaScript.

### Typographie

- Police : Quicksand, hébergée avec l’application (aucun chargement depuis un service externe), en graisses 500, 600 et 700.
- Numéros de reçu et références de transaction en police à chasse fixe. Montants alignés avec des chiffres de largeur constante.
- Taille de base : 16 px.

### Couleurs

| Rôle | Couleur | Usage |
| --- | --- | --- |
| Fond de page (blanc cendré) | #F3F4F6 | Fond du corps de l’application |
| Surface | #FFFFFF | Cartes, tableaux, barre latérale |
| Bordure | #E5E7EB | Séparateurs |
| Texte | #1F2937 | Texte principal |
| Texte secondaire | #4B5563 | Libellés et aides |
| Principale | #1D4ED8 (survol #1E40AF) | Boutons principaux, liens, élément actif du menu |
| Succès | #15803D | Payé |
| Attention | #B45309 | Paiement partiel |
| Danger | #B91C1C | Impayé, retard, annulation |
| Information | #0369A1 | Messages d’information |

Un statut n’est jamais signalé par la couleur seule : il porte aussi une icône et un texte (Payé, Partiel, En retard). Le contraste entre le texte et son fond est d’au moins 4,5 pour 1.

### Mise en page et barre latérale

- Toutes les pages connectées partagent la même structure : barre latérale, barre supérieure et zone de contenu sur fond blanc cendré, avec des cartes blanches.
- Sur ordinateur, la barre latérale est ouverte (icônes et libellés) ou réduite (icônes seules avec info-bulle). Elle se bascule avec les boutons < et >, et l’état est mémorisé pour chaque utilisateur.
- Sur téléphone et tablette, la barre latérale est fermée par défaut. Elle s’ouvre en panneau superposé avec > et se ferme avec <, par un toucher sur le fond grisé, par la touche Échap ou après chaque navigation.
- Les boutons mesurent au moins 44 px et portent des libellés d’accessibilité (« Ouvrir le menu », « Réduire le menu »).
- Le menu est défini à un seul endroit (libellé, route, icône, rôles autorisés) : ajouter une page revient à ajouter une entrée.
- Les tableaux se transforment en cartes sur téléphone.

### Icônes

- Bibliothèque Lucide React, seule bibliothèque d’icônes du projet, avec une taille et une épaisseur de trait uniques.
- Pas d’émojis ni d’images générées par IA à la place d’icônes. Une icône sans texte a toujours une info-bulle et un libellé d’accessibilité.

### Composants réutilisables et maintenance

- Toute brique d’interface utilisée plus d’une fois devient un composant réutilisable, à raison d’un composant par fichier.
- Une bibliothèque interne de composants est créée avant les pages métier : boutons, champs de formulaire (dont montant en FCFA et téléphone), cartes, badges de statut, tableaux (et leur version en cartes sur téléphone), pagination, fenêtres modales, confirmations, notifications, états de chargement, état vide et état d’erreur, en-tête de page, structure générale avec barre latérale.
- Une page de démonstration, réservée au développement, présente tous les composants et leurs variantes.
- Le code est organisé par domaine fonctionnel (élèves, frais, paiements, relances, tableau de bord, paramètres), avec des dossiers partagés pour les composants, les hooks et les fonctions utilitaires. Un domaine n’utilise jamais le code interne d’un autre.
- Aucune couleur ni police écrite en dur dans un composant. Les formulaires utilisent une validation commune et des messages d’erreur en français.
