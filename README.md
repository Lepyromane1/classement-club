# 🏆 Classement Club | Brawl Stars

Un projet Python permettant de suivre automatiquement les statistiques d'un club Brawl Stars et de partager les résultats sur Discord.

## 📋 Présentation

**Classement Club** est un outil conçu pour faciliter le suivi et la gestion d'un club Brawl Stars.

Il permet notamment de consulter les classements, de suivre la progression des joueurs et d'obtenir différentes informations utiles sur le club.

## ✨ Fonctionnalités

### 🏆 Classement du club
- Consultation du classement des membres.
- Suivi des trophées des joueurs.
- Comparaison des performances.

### 📈 Progression des joueurs
- Suivi des trophées gagnés en 24 heures.
- Comparaison avec les données précédentes.
- Identification des joueurs ayant le plus progressé.

### 👥 Gestion des membres
- Comparaison des membres du club Brawl Stars avec ceux du serveur Discord.
- Identification des joueurs présents ou absents du serveur.
- Aide à la gestion de la communauté.

### 🗺️ Rotation des cartes
- Consultation des rotations de cartes.
- Informations sur les événements du jeu.

### 🤖 Intégration Discord
- Affichage des informations sous forme de messages intégrés (embeds).
- Publication des classements.
- Présentation claire des statistiques.

### 🔄 Automatisation
- Exécution automatique grâce à GitHub Actions.
- Actualisation des données.
- Suivi régulier sans intervention manuelle.

## 🛠️ Technologies utilisées

- 🐍 **Python** : traitement des données.
- 🎮 **Brawl Stars API** : récupération des statistiques.
- 💬 **Discord** : affichage des résultats.
- ⚙️ **GitHub Actions** : automatisation des scripts.
- 📦 **JSON** : stockage des données de référence.

## 📁 Structure du projet

```text
classement-club/
│
├── .github/workflows/   # Automatisation GitHub Actions
│
├── baseline.json        # Données de référence
├── classement.yml       # Configuration YAML
│
├── membres.py           # Comparaison des membres
├── progression.py       # Progression des trophées
├── rotation.py          # Rotation des cartes
├── update.py            # Mise à jour des classements
│
├── requirements.txt     # Dépendances Python
└── README.md            # Documentation
```

## 🚀 Installation

### 1. Cloner le dépôt

```bash
git clone https://github.com/Lepyromane1/classement-club.git
cd classement-club
```

### 2. Installer Python

Python 3 est nécessaire pour exécuter les scripts.

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Configurer le projet

Configurer les identifiants et paramètres nécessaires aux services Brawl Stars et Discord selon les scripts utilisés.

⚠️ Ne jamais publier de clé API ou de webhook privé dans le dépôt.

### 5. Exécuter un script

Par exemple :

```bash
python update.py
```

## 📖 Tutoriel d'utilisation

Consultez le [tutoriel d'utilisation](docs/tutoriel.md) pour configurer Discord
et GitHub Actions, lancer une première mise à jour et résoudre les problèmes
courants.

## ⚙️ Automatisation avec GitHub Actions

Le projet utilise GitHub Actions pour automatiser certaines tâches.

Cela permet notamment :

- De mettre à jour les statistiques.
- De suivre régulièrement les trophées.
- De publier les informations sur Discord.
- De limiter les interventions manuelles.

## 🎯 Objectifs du projet

Ce projet a pour objectif de :

- Simplifier la gestion d'un club Brawl Stars.
- Faciliter le suivi des performances.
- Centraliser les informations importantes.
- Automatiser la publication des statistiques.
- Améliorer l'organisation de la communauté Discord.

## 🔗 Liens utiles

- [Dépôt GitHub](https://github.com/Lepyromane1/classement-club/tree/main)
- https://supercell.com/en/games/brawlstars/
- https://developer.brawlstars.com/

## 👨‍💻 Auteur

Développé par **Lepyromane1**.

⭐ Si ce projet vous plaît, n'hésitez pas à laisser une étoile sur GitHub !

---

*Projet communautaire non officiel, non affilié à Supercell.*
