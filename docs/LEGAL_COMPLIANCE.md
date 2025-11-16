# ⚖️ Conformité Légale - Editorial AI Agent

## Vue d'ensemble

Ce document détaille comment l'**Editorial AI Agent** respecte les lois sur le droit d'auteur, le RGPD et les bonnes pratiques éthiques du web scraping.

## 🎯 Principes fondamentaux

### 1. **Respect strict du droit d'auteur**
   - ✅ Aucune copie de contenu
   - ✅ Génération de contenu **original uniquement**
   - ✅ Vérification anti-plagiat automatique
   - ✅ Traçabilité complète des sources d'inspiration

### 2. **RGPD (Règlement Général sur la Protection des Données)**
   - ✅ **100% local** - Aucune donnée envoyée au cloud
   - ✅ Données sous **votre contrôle exclusif**
   - ✅ Rétention limitée (90 jours par défaut, configurable)
   - ✅ Pas de collecte de données personnelles

### 3. **Scraping éthique**
   - ✅ Respect obligatoire de **robots.txt**
   - ✅ **Rate limiting** pour éviter la surcharge
   - ✅ User-agent identifiable
   - ✅ Scraping uniquement du contenu public

---

## 📜 Conformité robots.txt

### Fonctionnement

Le module `RobotsChecker` vérifie **systématiquement** robots.txt avant tout scraping :

```python
from backend.src.scraping.robots_checker import RobotsChecker

checker = RobotsChecker(user_agent="EditorialBot/1.0")

# Vérification obligatoire
if checker.can_fetch("https://example.com/article"):
    # Scraping autorisé
    scrape_article()
else:
    # Scraping refusé - respecter le choix du site
    log_denied_access()
```

### Configuration

**Variables d'environnement** :

```bash
# .env
RESPECT_ROBOTS_TXT=true  # ⚠️ NE JAMAIS METTRE À false
USER_AGENT=EditorialBot/1.0 (Research; +https://votre-site.com/bot)
```

### Cache robots.txt

- **TTL** : 24 heures par défaut
- **Mise à jour** : Automatique après expiration
- **Fail-safe** : En cas d'erreur, l'accès est **refusé** par sécurité

### Crawl-delay

Le système respecte automatiquement le `Crawl-delay` spécifié dans robots.txt :

```python
# Récupération automatique du crawl-delay
crawl_delay = checker.get_crawl_delay("https://example.com")

# Application du délai (minimum 1 seconde)
rate_limiter.wait_if_needed(domain, crawl_delay=crawl_delay)
```

---

## ⏱️ Rate Limiting

### Paramètres par défaut

```python
# backend/src/scraping/rate_limiter.py
RATE_LIMIT_MIN_DELAY = 1.0  # 1 seconde minimum entre requêtes
MAX_CONCURRENT = 1          # 1 requête à la fois par domaine
```

### Configuration

```bash
# .env
RATE_LIMIT_MIN_DELAY=1.0  # secondes (minimum recommandé : 1.0)
SCRAPING_TIMEOUT=30        # timeout par requête
```

### Comportement

1. **Minimum 1 seconde** entre chaque requête vers un même domaine
2. Respect du `Crawl-delay` de robots.txt (prioritaire sur MIN_DELAY)
3. **Exponential backoff** en cas d'erreur (2s, 4s, 8s, 16s)
4. Logging de toutes les requêtes pour audit

---

## 🚫 Détection anti-plagiat

### Seuil de similarité

Par défaut : **30% maximum** de similarité avec toute source

```bash
# .env
ORIGINALITY_THRESHOLD=0.3  # 30% similarité max
```

### Méthode de vérification

1. **Embeddings sémantiques** (all-MiniLM-L6-v2)
2. **Cosine similarity** sur les 2000 premiers caractères
3. Comparaison avec **toutes les sources** utilisées
4. **Rejet automatique** si > seuil

```python
from backend.src.llm.article_generator import ArticleGenerator

generator = ArticleGenerator(originality_threshold=0.3)

# Génération avec vérification
article = generator.generate_article(
    topic="L'IA dans le marketing",
    competitor_insights=[...]  # Sources
)

# article['originality_score'] >= 0.7 (70% original minimum)
```

### Action si similarité trop élevée

1. **Première génération** : Similarité > 30% → **Réécriture automatique**
2. **Après réécriture** : Similarité toujours > 30% → **Rejet avec alerte**
3. **Logs de conformité** : Enregistrement dans `ComplianceLog`

---

## 📋 Traçabilité et audit

### Logs de conformité

Chaque article généré enregistre :

```python
ComplianceLog:
  - check_type: 'plagiarism' | 'robots_txt' | 'gdpr'
  - status: 'passed' | 'warning' | 'failed'
  - similarity_scores: {source_url: score}
  - source_urls: [liste des sources]
  - timestamp: datetime
```

### Source Tracking

Le module `SourceTracker` maintient un audit trail complet :

```python
from backend.src.legal.source_tracker import SourceTracker

tracker = SourceTracker()

# Enregistrement de l'usage de sources
tracker.record_source_usage(
    generated_article_id=123,
    generated_article_title="Mon article",
    sources=[...],
    similarity_scores={url: score}
)

# Export audit trail (JSON)
audit = tracker.export_audit_trail(output_file="data/logs/audit.json")
```

### Métadonnées de conformité

Chaque article stocke :

```python
Article:
  - content_hash: SHA-256 du contenu (unicité)
  - source_type: 'scraped' | 'generated'
  - scraped_at: datetime (pour GDPR retention)
  - metadata: {
      verification_timestamp,
      max_similarity,
      compliance_status
    }
```

---

## 🔒 RGPD - Protection des données

### Principe : 100% Local

**Aucune donnée n'est envoyée vers des services cloud** :

- ✅ LLM local (Mistral/LLaMA)
- ✅ Embeddings locaux
- ✅ Base de données locale (SQLite)
- ✅ Tous les modèles stockés localement

### Rétention des données

**Par défaut : 90 jours** pour les articles scrapés

```bash
# .env
DATA_RETENTION_DAYS=90
GDPR_ENABLED=true
```

**Nettoyage automatique** :

```python
# Celery task quotidienne
@celery.task
def cleanup_old_data():
    cutoff_date = datetime.now() - timedelta(days=90)
    Article.query.filter(
        Article.scraped_at < cutoff_date,
        Article.source_type == 'scraped'
    ).delete()
```

### Données personnelles

Le système **NE COLLECTE PAS** de données personnelles :

- ❌ Pas d'emails
- ❌ Pas de noms
- ❌ Pas d'adresses IP des utilisateurs
- ❌ Pas de cookies tiers

**Vérification PII (Personally Identifiable Information)** :

```python
from backend.src.legal.compliance_checker import ComplianceChecker

checker = ComplianceChecker()
result = checker.check_gdpr_compliance(
    article_content="...",
    sources=[...]
)

# Détection de patterns suspects : @email, tel:, SSN, etc.
```

### Droits GDPR

En tant qu'utilisateur du système :

- **Droit d'accès** : Toutes vos données sont en local (data/)
- **Droit de suppression** : Supprimez data/ ou exécutez `cleanup_old_data()`
- **Droit de portabilité** : Export JSON/CSV disponible
- **Droit d'opposition** : Désactivez le scraping (SCRAPING_ENABLED=false)

---

## ✅ Checklist de conformité

Avant chaque déploiement :

### Configuration obligatoire

- [ ] `RESPECT_ROBOTS_TXT=true` dans .env
- [ ] `GDPR_ENABLED=true` dans .env
- [ ] `RATE_LIMIT_MIN_DELAY >= 1.0` (1 seconde minimum)
- [ ] `ORIGINALITY_THRESHOLD <= 0.3` (30% max similarité)
- [ ] User-agent identifiable configuré

### Tests de conformité

```bash
# Tests automatisés
pytest backend/tests/test_legal.py

# Tests spécifiques
pytest backend/tests/test_scraping.py::test_robots_compliance
pytest backend/tests/test_scraping.py::test_rate_limiting
pytest backend/tests/test_llm.py::test_originality_check
```

### Vérifications manuelles

- [ ] Vérifier logs de conformité (data/logs/)
- [ ] Audit trail exporté mensuellement
- [ ] Aucune erreur de robots.txt denial
- [ ] Tous les articles générés > 70% originalité

---

## 📝 Workflow de validation

### Validation humaine obligatoire

**Aucune publication automatique** sans validation humaine :

```python
# Statuts de draft
Draft.status:
  - 'draft'      # Généré, en attente review
  - 'review'     # En cours de validation
  - 'approved'   # Approuvé par humain
  - 'rejected'   # Rejeté
  - 'published'  # Publié après approbation
```

### Processus d'approbation

1. **Génération** → Status: `draft`
2. **Vérification anti-plagiat** → ComplianceLog créé
3. **Revue humaine** → Éditeur examine le contenu
4. **Approbation/Rejet** → Status: `approved` ou `rejected`
5. **Publication** → Seulement si `approved`

### API de validation

```python
PATCH /api/drafts/{id}/status
{
  "status": "approved",
  "validated_by": "editor@example.com",
  "notes": "Article validé, prêt à publier"
}
```

---

## ⚠️ Responsabilités de l'utilisateur

L'utilisateur de cet outil s'engage à :

1. **Respecter robots.txt** - Ne jamais désactiver `RESPECT_ROBOTS_TXT`
2. **Éviter la surcharge** - Maintenir rate limiting >= 1 seconde
3. **Générer du contenu original** - Vérifier l'originalité > 70%
4. **Valider humainement** - Toujours relire avant publication
5. **Citer les sources** - Attribution quand pertinent
6. **Respecter les CGU** - Lire les conditions d'utilisation des sites scrapés
7. **Usage éthique** - Ne pas utiliser pour spamming ou manipulation

---

## 📊 Reporting et audit

### Logs disponibles

```
data/logs/
├── app.log                    # Logs applicatifs généraux
├── scraping.log               # Logs de scraping
├── compliance.log             # Logs de conformité
└── audit_trail_YYYYMM.json    # Audit mensuel
```

### Rapport de conformité

```python
from backend.src.legal.compliance_checker import ComplianceChecker

checker = ComplianceChecker()

# Générer rapport
report = checker.generate_compliance_report(check_results)

# Export
with open('data/logs/compliance_report.json', 'w') as f:
    json.dump(report, f, indent=2)
```

---

## 🆘 En cas de problème

### Violation de robots.txt détectée

1. **Arrêter immédiatement** le scraping du site concerné
2. Vérifier les logs : `data/logs/scraping.log`
3. Contacter le webmaster si erreur de votre part
4. Désactiver le concurrent : `competitor.active = False`

### Similarité trop élevée détectée

1. **Ne pas publier** l'article
2. Examiner le ComplianceLog
3. Réécrire manuellement avec formulation différente
4. Re-vérifier l'originalité
5. Archiver version rejetée pour audit

### Données personnelles détectées

1. **Supprimer immédiatement** le contenu
2. Vérifier la source (article scrappé)
3. Ajouter filtres PII supplémentaires
4. Logger l'incident

---

## 📖 Références légales

- **Directive européenne 2019/790** - Droit d'auteur (Art. 3 & 4)
- **RGPD (EU) 2016/679** - Protection des données
- **Robots Exclusion Protocol** - RFC 9309
- **Loi pour une République numérique** (France, 2016)

---

## ✉️ Contact

Pour toute question de conformité :

- **Email** : legal@example.com
- **GitHub Issues** : Questions sur la conformité
- **Documentation** : https://docs.example.com

---

**Dernière mise à jour** : 2025-01-16

**Ce document doit être lu et compris avant toute utilisation du système.**
