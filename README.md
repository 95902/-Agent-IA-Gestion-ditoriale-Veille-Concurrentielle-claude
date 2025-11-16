# 🤖 Agent IA Gestion Éditoriale & Veille Concurrentielle

> Agent intelligent 100% local pour la stratégie éditoriale et l'analyse concurrentielle

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)

## 🎯 Vue d'ensemble

Agent IA local complet pour automatiser votre stratégie éditoriale tout en respectant strictement le RGPD et les droits d'auteur.

### Fonctionnalités principales

✅ **Analyse de votre site** - Extrait automatiquement votre style éditorial et vos thématiques
✅ **Veille concurrentielle** - Surveille et analyse les contenus de vos concurrents
✅ **Scraping éthique** - Respect strict de robots.txt et rate limiting
✅ **Détection de tendances** - Identifie les sujets émergents dans votre industrie
✅ **Génération d'articles** - Crée des articles originaux avec LLM local (Mistral/LLaMA)
✅ **Génération d'images** - Illustrations avec Stable Diffusion (optionnel)
✅ **Validation humaine** - Workflow d'approbation obligatoire avant publication
✅ **Conformité légale** - Vérification automatique anti-plagiat et traçabilité
✅ **100% Local** - Aucune dépendance cloud, données sous votre contrôle

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (React)                        │
│                 Dashboard + Validation UI                   │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST API
┌──────────────────────┴──────────────────────────────────────┐
│                    BACKEND (FastAPI)                        │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Scraping    │  │     NLP      │  │  Analysis    │     │
│  │  • Client    │  │  • Embeddings│  │  • Trends    │     │
│  │  • Competitors│ │  • Keywords  │  │  • Insights  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │     LLM      │  │    Legal     │  │  Publishing  │     │
│  │  • Generation│  │  • Compliance│  │  • WordPress │     │
│  │  • Rewriting │  │  • GDPR      │  │  • Markdown  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────────────┐
│                 ORCHESTRATION (n8n)                         │
│  • Daily scraping  • Trend analysis  • Auto-suggestions    │
└─────────────────────────────────────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────────────┐
│              STORAGE & MODELS (Local)                       │
│  • SQLite DB  • LLM Models  • Embeddings  • Images         │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 Démarrage rapide

### Prérequis

- **Docker** & **Docker Compose** (recommandé)
- **OU** Python 3.11+, Node.js 20+, Redis
- **Espace disque** : ~10-15 GB pour les modèles IA
- **RAM** : Minimum 8 GB, recommandé 16 GB
- **GPU** (optionnel) : Pour génération d'images plus rapide

### Installation (avec Docker)

```bash
# 1. Cloner le repository
git clone <repo-url>
cd editorial-ai-agent

# 2. Copier et configurer l'environnement
cp .env.example .env
# Éditer .env avec vos paramètres (site client, etc.)

# 3. Télécharger les modèles IA (4-8 GB)
./scripts/download_models.sh

# 4. Initialiser la base de données
./scripts/setup_database.sh

# 5. Démarrer tous les services
./scripts/start_services.sh
```

### Accès aux services

- **API Backend** : http://localhost:8000
- **API Documentation** : http://localhost:8000/api/docs
- **Frontend Dashboard** : http://localhost:5173
- **n8n Workflows** : http://localhost:5678 (admin/changeme)

## 📖 Documentation

- [Guide d'installation détaillé](docs/SETUP.md)
- [Conformité légale RGPD](docs/LEGAL_COMPLIANCE.md)
- [Guide des workflows n8n](docs/WORKFLOWS.md)
- [API Reference](http://localhost:8000/api/docs) (après démarrage)

## 🔄 Workflow complet

1. **Analyse initiale**
   - Scraping de votre site client
   - Extraction du style éditorial
   - Identification des thématiques

2. **Veille concurrentielle**
   - Ajout des concurrents à surveiller
   - Scraping quotidien automatique (respecte robots.txt)
   - Analyse des tendances et keywords

3. **Proposition de sujets**
   - Détection de topics émergents
   - Suggestions basées sur gaps concurrentiels
   - Validation manuelle des sujets

4. **Génération de contenu**
   - Rédaction d'article avec LLM local
   - Vérification anti-plagiat automatique
   - Génération d'image (optionnel)

5. **Validation humaine**
   - Relecture et édition du draft
   - Approbation/rejet avec feedback
   - Aucune publication automatique

6. **Publication**
   - Export vers WordPress ou Markdown
   - Traçabilité complète des sources
   - Logs de conformité RGPD

## 🛠️ Stack technique

### Backend
- **FastAPI** - API REST moderne et rapide
- **SQLAlchemy** - ORM pour gestion de données
- **LangChain** - Orchestration LLM
- **llama-cpp-python** - Exécution LLM locale
- **spaCy** - Traitement du langage naturel
- **sentence-transformers** - Embeddings sémantiques
- **Scrapy/BeautifulSoup** - Web scraping
- **Celery** - Tâches asynchrones

### IA & ML (100% Local)
- **Mistral 7B** ou **LLaMA 2/3** - Génération de texte
- **Stable Diffusion 1.5** - Génération d'images (optionnel)
- **all-MiniLM-L6-v2** - Sentence embeddings
- **spaCy fr/en** - Analyse linguistique

### Infrastructure
- **n8n** - Automatisation de workflows
- **Redis** - Cache et file d'attente
- **SQLite** - Base de données (ou PostgreSQL)
- **Docker** - Conteneurisation

### Frontend
- **React + Vite** - Interface utilisateur moderne
- **TanStack Query** - Gestion d'état serveur
- **Tailwind CSS** - Styling

## ⚖️ Conformité légale

Ce projet intègre la conformité légale dès la conception :

### ✅ Respect du droit d'auteur
- Vérification obligatoire de **robots.txt**
- **Rate limiting** pour éviter la surcharge serveurs
- Détection de **plagiat** avec seuil de similarité
- **Traçabilité** complète des sources
- Génération de contenu **original uniquement**

### ✅ RGPD
- **100% local** - Aucune donnée envoyée au cloud
- Rétention de données **limitée** (90 jours par défaut)
- **Logs d'audit** complets
- Pas de données personnelles collectées

### ✅ Utilisation éthique
- **Validation humaine obligatoire** avant publication
- Transparence sur l'usage de l'IA
- Respect des conditions d'utilisation des sites
- Attribution des sources

Voir [LEGAL_COMPLIANCE.md](docs/LEGAL_COMPLIANCE.md) pour plus de détails.

## 📊 Exemples d'utilisation

### Ajouter un concurrent

```python
# Via API
POST /api/competitors
{
  "url": "https://competitor-blog.com",
  "name": "Competitor Blog",
  "priority": "high",
  "domains": ["tech", "ai", "marketing"]
}
```

### Lancer un scraping

```python
POST /api/scrape
{
  "competitor_id": 1,
  "max_articles": 50,
  "days_back": 90
}
```

### Générer un article

```python
POST /api/generate
{
  "topic": "L'IA générative pour les PME",
  "target_length": 1200,
  "use_competitor_insights": true
}
```

## 🔧 Configuration avancée

### Variables d'environnement (.env)

```bash
# Site client
CLIENT_SITE_URL=https://votre-site.com

# LLM
LLM_MODEL_PATH=./models/llm/mistral-7b-instruct.gguf
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=2000

# Scraping
RATE_LIMIT_MIN_DELAY=1.0  # secondes
SCRAPING_TIMEOUT=30

# Conformité
ORIGINALITY_THRESHOLD=0.3  # 30% similarité max
GDPR_ENABLED=true
RESPECT_ROBOTS_TXT=true  # ⚠️ NE PAS DÉSACTIVER
```

Voir [.env.example](.env.example) pour la configuration complète.

## 🐛 Troubleshooting

### Les modèles ne se téléchargent pas
```bash
# Téléchargement manuel
wget https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/main/mistral-7b-instruct-v0.2.Q4_K_M.gguf \
  -P models/llm/
```

### L'API ne démarre pas
```bash
# Vérifier les logs
docker-compose logs api

# Reconstruire les containers
docker-compose up -d --build
```

### Erreur de mémoire (OOM)
- Réduire `LLM_MAX_TOKENS` dans .env
- Utiliser un modèle quantifié plus petit (Q4 au lieu de Q8)
- Augmenter la RAM disponible pour Docker

## 🤝 Contribution

Les contributions sont bienvenues ! Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## 📄 Licence

MIT License - Voir [LICENSE](LICENSE)

## ⚠️ Avertissement

Cet outil doit être utilisé de manière éthique et légale :

- ✅ Respecter les robots.txt
- ✅ Ne pas surcharger les serveurs (rate limiting)
- ✅ Générer du contenu original uniquement
- ✅ Validation humaine obligatoire
- ❌ Pas de plagiat
- ❌ Pas de scraping abusif
- ❌ Pas de publication automatique sans supervision

**L'utilisateur est responsable de l'usage de cet outil.**

## 📞 Support

- **Issues** : [GitHub Issues](https://github.com/your-repo/issues)
- **Documentation** : [Wiki](https://github.com/your-repo/wiki)
- **Email** : support@example.com

---

**Fait avec ❤️ pour une IA éthique et locale**
