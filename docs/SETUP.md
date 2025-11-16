# 🚀 Guide d'installation - Editorial AI Agent

Ce guide vous accompagne pas à pas dans l'installation et la configuration de l'**Editorial AI Agent**.

## 📋 Table des matières

1. [Prérequis système](#prérequis-système)
2. [Installation avec Docker (Recommandé)](#installation-avec-docker)
3. [Installation manuelle](#installation-manuelle)
4. [Configuration](#configuration)
5. [Vérification de l'installation](#vérification)
6. [Premier usage](#premier-usage)
7. [Troubleshooting](#troubleshooting)

---

## 🖥️ Prérequis système

### Matériel recommandé

| Composant | Minimum | Recommandé | Notes |
|-----------|---------|------------|-------|
| **CPU** | 4 cores | 8 cores | Pour LLM local |
| **RAM** | 8 GB | 16 GB | 32 GB si Stable Diffusion |
| **Stockage** | 20 GB | 50 GB | Modèles + données |
| **GPU** | - | NVIDIA 8GB+ | Optionnel (SD uniquement) |

### Logiciels requis

#### Méthode 1 : Docker (Recommandée)

- **Docker** >= 20.10
- **Docker Compose** >= 2.0
- **Git** >= 2.30

```bash
# Vérifier Docker
docker --version
docker-compose --version
```

#### Méthode 2 : Installation manuelle

- **Python** 3.11 ou 3.12
- **Node.js** >= 20.x
- **Redis** >= 7.x
- **Git** >= 2.30

```bash
# Vérifier versions
python3 --version
node --version
redis-server --version
```

---

## 🐳 Installation avec Docker (Recommandée)

### 1. Cloner le repository

```bash
git clone <votre-repo-url>
cd editorial-ai-agent
```

### 2. Configuration de l'environnement

```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer avec votre éditeur préféré
nano .env  # ou vim, code, etc.
```

**Configuration minimale requise** :

```bash
# .env
CLIENT_SITE_URL=https://votre-site-client.com
LLM_MODEL_PATH=./models/llm/mistral-7b-instruct-v0.2.Q4_K_M.gguf
USER_AGENT=EditorialBot/1.0 (Research; +https://votre-site.com/bot)
```

### 3. Télécharger les modèles IA

```bash
# Rendre le script exécutable (si nécessaire)
chmod +x scripts/download_models.sh

# Télécharger les modèles (~4-8 GB)
./scripts/download_models.sh
```

**Ce script télécharge** :
- ✅ Mistral 7B Instruct (GGUF, ~4 GB)
- ✅ Embeddings all-MiniLM-L6-v2 (~90 MB)
- ✅ spaCy fr/en models (~500 MB)
- ⚙️ Stable Diffusion (optionnel, ~5 GB)

**Durée** : 10-30 min selon connexion

### 4. Initialiser la base de données

```bash
chmod +x scripts/setup_database.sh
./scripts/setup_database.sh
```

**Créé** :
- Base SQLite `data/database/editorial.db`
- Tables : `competitors`, `articles`, `drafts`, `compliance_logs`, etc.

### 5. Démarrer les services

```bash
chmod +x scripts/start_services.sh
./scripts/start_services.sh
```

**Services démarrés** :
- ✅ API Backend (port 8000)
- ✅ Frontend React (port 5173)
- ✅ n8n Workflows (port 5678)
- ✅ Redis (port 6379)
- ✅ Celery Worker

### 6. Vérifier l'installation

Ouvrir dans le navigateur :

- **API Docs** : http://localhost:8000/api/docs
- **Frontend** : http://localhost:5173
- **n8n** : http://localhost:5678 (admin/changeme)

Si tout fonctionne → ✅ **Installation réussie !**

---

## 🔧 Installation manuelle (sans Docker)

### 1. Python Backend

```bash
cd backend

# Créer environnement virtuel
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# OU
venv\Scripts\activate     # Windows

# Installer dépendances
pip install -r requirements.txt

# Télécharger spaCy models
python -m spacy download fr_core_news_lg
python -m spacy download en_core_web_lg
```

### 2. Télécharger modèles IA

```bash
# LLM (Mistral 7B)
mkdir -p ../models/llm
wget "https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/main/mistral-7b-instruct-v0.2.Q4_K_M.gguf" \
  -P ../models/llm/

# Embeddings (auto-téléchargé au premier usage)
mkdir -p ../models/embeddings
```

### 3. Redis

```bash
# Linux (Ubuntu/Debian)
sudo apt-get install redis-server
sudo systemctl start redis

# macOS
brew install redis
brew services start redis

# Windows
# Télécharger depuis https://redis.io/download
```

### 4. Base de données

```bash
# Créer structure
python -c "
from src.database.models import Base
from sqlalchemy import create_engine
engine = create_engine('sqlite:///./data/database/editorial.db')
Base.metadata.create_all(engine)
"
```

### 5. Frontend (optionnel)

```bash
cd ../frontend

# Installer dépendances
npm install

# Lancer dev server
npm run dev
```

### 6. Démarrer les services

**Terminal 1 - Backend API** :
```bash
cd backend
source venv/bin/activate
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Celery Worker** :
```bash
cd backend
source venv/bin/activate
celery -A src.tasks.celery_app worker --loglevel=info
```

**Terminal 3 - Frontend** (optionnel) :
```bash
cd frontend
npm run dev
```

---

## ⚙️ Configuration détaillée

### Variables d'environnement (.env)

#### Application

```bash
APP_NAME=EditorialAIAgent
APP_VERSION=1.0.0
APP_ENV=production  # development | staging | production
DEBUG=false         # true pour développement
```

#### Base de données

```bash
# SQLite (par défaut)
DATABASE_URL=sqlite:///data/database/editorial.db

# OU PostgreSQL (production)
# DATABASE_URL=postgresql://user:password@localhost:5432/editorial
```

#### LLM Local

```bash
LLM_MODEL_PATH=./models/llm/mistral-7b-instruct-v0.2.Q4_K_M.gguf
LLM_MODEL_TYPE=mistral         # mistral | llama
LLM_TEMPERATURE=0.7            # 0.0-1.0 (créativité)
LLM_MAX_TOKENS=2000            # Tokens max par génération
LLM_CONTEXT_WINDOW=4096        # Taille contexte
```

#### Embeddings

```bash
EMBEDDINGS_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDINGS_CACHE_DIR=./models/embeddings
```

#### Stable Diffusion (optionnel)

```bash
SD_MODEL_PATH=./models/stable-diffusion/stable-diffusion-v1-5
SD_DEVICE=cuda                 # cuda | cpu
SD_NUM_INFERENCE_STEPS=50      # Qualité (20-100)
SD_GUIDANCE_SCALE=7.5          # Adhérence au prompt
```

#### Scraping

```bash
USER_AGENT=EditorialBot/1.0 (Research; +https://votre-site.com/bot)
RATE_LIMIT_MIN_DELAY=1.0       # Secondes (minimum 1.0)
SCRAPING_TIMEOUT=30            # Timeout requête (secondes)
SCRAPING_MAX_RETRIES=3         # Tentatives en cas d'échec
```

#### NLP

```bash
SPACY_MODEL_FR=fr_core_news_lg
SPACY_MODEL_EN=en_core_web_lg
ORIGINALITY_THRESHOLD=0.3      # Similarité max (30%)
```

#### Conformité

```bash
GDPR_ENABLED=true              # ⚠️ NE PAS DÉSACTIVER
RESPECT_ROBOTS_TXT=true        # ⚠️ OBLIGATOIRE
DATA_RETENTION_DAYS=90         # Rétention données scrapées
```

#### Site client

```bash
CLIENT_SITE_URL=https://votre-site-client.com
CLIENT_SITE_BLOG_PATH=/blog
```

---

## ✅ Vérification de l'installation

### 1. Health Check API

```bash
curl http://localhost:8000/health
```

**Réponse attendue** :
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2025-01-16T10:30:00"
}
```

### 2. Tester LLM

```bash
cd backend
python -c "
from src.llm.local_llm import LocalLLM
llm = LocalLLM(model_path='../models/llm/mistral-7b-instruct-v0.2.Q4_K_M.gguf')
print(llm.generate('Écris une phrase sur l'IA.', max_tokens=50))
"
```

### 3. Tester embeddings

```bash
python -c "
from src.nlp.embeddings import EmbeddingsManager
em = EmbeddingsManager()
emb = em.encode('Test')
print(f'Embedding dimension: {len(emb)}')
"
```

### 4. Tester base de données

```bash
sqlite3 data/database/editorial.db "SELECT name FROM sqlite_master WHERE type='table';"
```

**Tables attendues** :
- competitors
- articles
- keywords
- topics
- drafts
- compliance_logs
- client_profiles

### 5. Tests automatisés

```bash
cd backend
pytest tests/ -v
```

---

## 🎯 Premier usage

### 1. Accéder à l'interface

Ouvrir http://localhost:8000/api/docs (Swagger UI)

### 2. Analyser votre site client

```bash
# Via API (ou interface web)
POST /api/client/analyze
{
  "site_url": "https://votre-site.com"
}
```

### 3. Ajouter un concurrent

```bash
POST /api/competitors
{
  "url": "https://concurrent-blog.com",
  "name": "Concurrent Blog",
  "priority": "high",
  "domains": ["tech", "ai"]
}
```

### 4. Lancer scraping

```bash
POST /api/scrape
{
  "competitor_id": 1,
  "max_articles": 50,
  "days_back": 90
}
```

### 5. Consulter les tendances

```bash
GET /api/trends?days=30
```

### 6. Générer un article

```bash
POST /api/generate
{
  "topic": "Les avantages de l'IA pour les PME",
  "target_length": 1200
}
```

### 7. Valider et publier

1. Consulter drafts : `GET /api/drafts`
2. Relire le contenu
3. Approuver : `PATCH /api/drafts/{id}/status` → `{"status": "approved"}`
4. Publier : `POST /api/publish/{id}`

---

## 🐛 Troubleshooting

### Problème : Modèles ne se téléchargent pas

**Solution** :

```bash
# Téléchargement manuel Mistral
wget "https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/main/mistral-7b-instruct-v0.2.Q4_K_M.gguf" \
  -P models/llm/

# Vérifier
ls -lh models/llm/
```

### Problème : API ne démarre pas

**Diagnostic** :

```bash
# Voir logs Docker
docker-compose logs api

# OU logs Python
tail -f data/logs/app.log
```

**Solutions courantes** :
- Port 8000 déjà utilisé → Changer `API_PORT` dans .env
- Base de données manquante → `./scripts/setup_database.sh`
- Modèle LLM introuvable → Vérifier `LLM_MODEL_PATH`

### Problème : Erreur de mémoire (OOM)

**Solutions** :

1. **Réduire max_tokens** :
```bash
# .env
LLM_MAX_TOKENS=1000  # au lieu de 2000
```

2. **Utiliser modèle plus petit** :
```bash
# Télécharger Q4 au lieu de Q8
LLM_MODEL_PATH=./models/llm/mistral-7b-instruct-v0.2.Q4_K_M.gguf
```

3. **Augmenter RAM Docker** :
```bash
# Docker Desktop → Settings → Resources → Memory
# Augmenter à 8-12 GB
```

### Problème : Scraping bloqué par robots.txt

**C'est normal !** Le système respecte robots.txt.

**Vérifier** :

```bash
curl https://site-concurrent.com/robots.txt
```

**Solutions** :
- Chercher un autre concurrent
- Contacter le webmaster pour permission
- ⚠️ **NE PAS contourner robots.txt** (illégal)

### Problème : Frontend ne se connecte pas à l'API

**Vérifier CORS** :

```bash
# backend/src/api/main.py
# S'assurer que frontend URL est autorisée
allow_origins=["http://localhost:5173"]
```

**Vérifier variable d'env** :

```bash
# frontend/.env
VITE_API_URL=http://localhost:8000
```

### Problème : n8n workflows ne fonctionnent pas

**Solutions** :

1. Vérifier connexion n8n → API :
```
# n8n → Settings → Credentials
# Ajouter credential HTTP avec URL : http://api:8000
```

2. Réimporter workflows :
```bash
# Copier workflows dans n8n
docker cp n8n/workflows/. editorial-ai-n8n:/home/node/.n8n/workflows/
docker-compose restart n8n
```

---

## 🔄 Mise à jour

### Mettre à jour le code

```bash
git pull origin main
docker-compose up -d --build
```

### Mettre à jour les modèles

```bash
# Télécharger nouvelle version
./scripts/download_models.sh

# Redémarrer services
docker-compose restart
```

### Mettre à jour la base de données

```bash
# Créer backup
cp data/database/editorial.db data/database/editorial.db.backup

# Appliquer migrations (si disponibles)
cd backend
alembic upgrade head
```

---

## 📞 Support

- **Documentation** : [README.md](../README.md)
- **Issues GitHub** : https://github.com/votre-repo/issues
- **Email** : support@example.com

---

## ✅ Checklist de production

Avant déploiement en production :

- [ ] `DEBUG=false` dans .env
- [ ] `APP_ENV=production` dans .env
- [ ] Mots de passe forts (n8n, base de données)
- [ ] Backups automatiques configurés
- [ ] Monitoring actif (logs, metrics)
- [ ] Firewall configuré
- [ ] SSL/TLS pour API (reverse proxy)
- [ ] Documentation conformité RGPD remplie
- [ ] Tests de charge effectués

---

**Dernière mise à jour** : 2025-01-16

**Bon déploiement ! 🚀**
