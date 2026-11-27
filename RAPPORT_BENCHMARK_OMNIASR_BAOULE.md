# Rapport de benchmarking des modèles OmniASR en baoulé

> **Statut du rapport.** Les résultats ci-dessous portent sur le split `validation`. Ce split a servi à la sélection des checkpoints Tree AI Lab : il ne constitue pas une évaluation indépendante. L'évaluation finale sur le split `test`, jamais vu par les modèles, est en cours. Ses résultats seront rangés dans `benchmarks_results/test/` (voir section 13).

## 1. Objet du rapport

Ce rapport présente les résultats du benchmark réalisé sur plusieurs modèles de la famille OmniASR de Meta ainsi que sur les deux modèles CTC fine-tunés par Tree AI Lab.

L'objectif est de comparer factuellement :

- la qualité des transcriptions en baoulé ;
- la vitesse d'inférence ;
- la mémoire GPU observée pendant l'inférence ;
- la taille des modèles ;
- la stabilité des résultats selon les locuteurs.

Ce document ne formule pas de recommandation sur le choix d'un modèle pour une application particulière.

## 2. Modèles concernés

### 2.1 Modèles ASR évalués

Sept modèles disposant d'une sortie de transcription directe ont été exécutés :

| Identifiant du benchmark | Famille | Modèle ou checkpoint |
|---|---|---|
| `omniASR_CTC_300M` | CTC | `omniASR_CTC_300M` |
| `omniASR_CTC_1B` | CTC | `omniASR_CTC_1B` |
| `omniASR_CTC_3B` | CTC | `omniASR_CTC_3B` |
| `omniASR_LLM_300M` | LLM-ASR | `omniASR_LLM_300M` |
| `omniASR_LLM_1B` | LLM-ASR | `omniASR_LLM_1B` |
| `tree_baoule_1000` | CTC fine-tuné | `Tree-AI-lab/omniASR-CTC-300M-baoule-1000steps` |
| `tree_baoule_ctc1b_h200` | CTC fine-tuné | `Tree-AI-lab/omniasr-ctc-1b-baoule` |

Les deux checkpoints Tree AI Lab proviennent d'un fine-tuning sur la configuration baoulé `bau_tts` de WaxalNLP :

- `tree_baoule_1000` : fine-tuning de `omniASR_CTC_300M`, 1 000 pas ;
- `tree_baoule_ctc1b_h200` : fine-tuning de `omniASR_CTC_1B` sur les audios de 120 s au plus, sur 1 × NVIDIA H200 (Brev), checkpoint du pas 1 400, converti au format Hugging Face `Wav2Vec2ForCTC`. Pendant son entraînement, `validation` a servi à la sélection du checkpoint (arrêt anticipé), jamais à l'entraînement ; `test` n'a pas été vu.

Les cinq modèles Meta ont été évalués directement, sans adaptation supplémentaire dans ce benchmark.

### 2.2 Modèles W2V non évalués directement

Les modèles suivants figurent dans l'inventaire, mais ne produisent pas directement une transcription :

- `omniASR_W2V_300M` ;
- `omniASR_W2V_1B` ;
- `omniASR_W2V_3B`.

Ce sont des encodeurs autosupervisés. Une tête de reconnaissance, par exemple une projection CTC, doit être entraînée avant de pouvoir calculer leur WER ou leur CER. Ils ne figurent donc pas dans le classement des résultats ASR directs.

## 3. Données et protocole

### 3.1 Jeu de données

| Élément | Valeur |
|---|---|
| Dataset | `google/WaxalNLP` |
| Configuration | `bau_tts` |
| Split | `validation` |
| Révision figée | `5f4d8ca24f2b9d168b2ee545f1febaaff4b40580` |
| Exemples présents dans le split | 122 |
| Durée totale du split | environ 1,483 h |
| Durée maximale acceptée par le benchmark | 39,5 s |
| Exemples effectivement évalués | 94 |
| Durée effectivement évaluée | environ 0,315 h, soit 18 min 55 s |
| Exemples exclus pour incompatibilité de durée | 28 |
| Durée cumulée des exemples exclus | environ 1,168 h, soit 70 min 04 s |

Les 94 exemples retenus étaient tous audibles selon le seuil utilisé par le notebook. Ils sont répartis entre quatre locuteurs :

| Locuteur | Nombre d'exemples évalués |
|---|---:|
| JH | 24 |
| JK | 13 |
| KK | 31 |
| RK | 26 |
| **Total** | **94** |

Les sept systèmes ont été évalués sur exactement les mêmes identifiants et les mêmes transcriptions de référence. La signature SHA-256 calculée sur l'ensemble ordonné des références est identique dans les sept fichiers de prédictions, et le fichier d'audit du dataset est identique dans les trois dossiers d'exécution.

### 3.2 Normalisation et calcul des erreurs

Le texte de référence et la prédiction sont normalisés avant le calcul des métriques. Les mesures principales sont calculées au niveau du corpus, en additionnant toutes les erreurs avant de diviser par le nombre total d'unités de référence.

Le taux d'erreur sur les mots est défini par :

```text
WER = (substitutions + suppressions + insertions) / nombre de mots de référence
```

Le CER applique le même principe au niveau des caractères.

Des intervalles de confiance à 95 % sont fournis dans les résumés du benchmark. Le présent rapport complète cette information par une comparaison bootstrap appariée : les mêmes énoncés sont rééchantillonnés simultanément pour les deux modèles comparés.

### 3.3 Mesures de performance

- Le temps d'inférence correspond au traitement des 94 fichiers compatibles.
- Le RTF, ou *Real-Time Factor*, est le temps de calcul divisé par la durée audio. Une valeur inférieure à 1 indique une exécution plus rapide que le temps réel.
- La mémoire GPU correspond au pic observé pendant l'exécution du benchmark.
- Le temps de chargement est mesuré séparément. Il peut inclure le téléchargement, la mise en cache et l'initialisation ; il ne constitue donc pas une comparaison aussi contrôlée que le temps d'inférence.

## 4. Résultats globaux

Le tableau est ordonné selon le WER croissant.

| Rang WER | Modèle | WER | IC 95 % du WER | CER | IC 95 % du CER | RTF | Temps d'inférence | Pic GPU | Paramètres |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `tree_baoule_ctc1b_h200` | **31,58 %** | 27,94–35,45 % | **10,31 %** | 8,77–12,15 % | 0,0112 | 12,68 s | 2,33 Gio | 975,1 M |
| 2 | `tree_baoule_1000` | 35,83 % | 32,81–39,10 % | 11,86 % | 10,34–13,68 % | 0,0071 | 8,11 s | 1,10 Gio | 325,5 M |
| 3 | `omniASR_LLM_1B` | 59,66 % | 55,84–63,30 % | 20,68 % | 18,93–22,72 % | 0,1400 | 158,95 s | 5,13 Gio | 2,276 Md |
| 4 | `omniASR_LLM_300M` | 60,55 % | 57,16–63,81 % | 21,42 % | 19,71–23,26 % | 0,1307 | 148,43 s | 3,92 Gio | 1,628 Md |
| 5 | `omniASR_CTC_1B` | 67,60 % | 63,81–71,53 % | 23,86 % | 21,77–26,18 % | 0,0106 | 12,03 s | 2,69 Gio | 975,1 M |
| 6 | `omniASR_CTC_3B` | 75,35 % | 72,38–78,35 % | 25,90 % | 24,00–27,99 % | 0,0269 | 30,50 s | 6,65 Gio | 3,080 Md |
| 7 | `omniASR_CTC_300M` | 75,98 % | 72,66–78,89 % | 25,54 % | 23,66–27,69 % | 0,0075 | 8,51 s | 1,47 Gio | 325,5 M |

Le classement selon le CER est presque identique. La seule inversion concerne les deux derniers modèles : `omniASR_CTC_300M` présente un CER légèrement inférieur à celui de `omniASR_CTC_3B`, malgré un WER légèrement supérieur.

Le nombre de paramètres indiqué pour les modèles LLM correspond au système complet chargé pour l'inférence. Il est donc supérieur au nombre suggéré par leur suffixe `300M` ou `1B`, qui désigne leur configuration d'encodeur.

## 5. Analyse des écarts

### 5.1 Checkpoint Tree AI Lab 300M et modèle CTC-300M d'origine

Les deux systèmes possèdent le même nombre de paramètres, mais leurs mesures diffèrent fortement après adaptation au baoulé :

| Comparaison | Écart absolu | Réduction relative de l'erreur |
|---|---:|---:|
| WER : 75,98 % vers 35,83 % | −40,15 points | 52,8 % |
| CER : 25,54 % vers 11,86 % | −13,68 points | 53,6 % |

Cette comparaison mesure l'écart observé entre le checkpoint Meta direct et le checkpoint Tree AI Lab fine-tuné. Elle ne permet pas, à elle seule, de séparer l'effet du fine-tuning de celui de la proximité entre les données d'entraînement et de validation.

### 5.2 Checkpoint Tree AI Lab 1B et modèle CTC-1B d'origine

La même comparaison, pour l'encodeur 1B, donne :

| Comparaison | Écart absolu | Réduction relative de l'erreur |
|---|---:|---:|
| WER : 67,60 % vers 31,58 % | −36,02 points | 53,3 % |
| CER : 23,86 % vers 10,31 % | −13,55 points | 56,8 % |

La comparaison bootstrap appariée situe l'écart de WER `tree_baoule_ctc1b_h200 − omniASR_CTC_1B` entre environ −41,1 et −31,3 points. Les deux systèmes ont la même architecture et un temps d'inférence comparable (12,68 s contre 12,03 s). Les mêmes réserves qu'en 5.1 s'appliquent.

### 5.3 Checkpoints Tree AI Lab 1B et 300M

`tree_baoule_ctc1b_h200` obtient un WER inférieur de 4,26 points (réduction relative de 11,9 %) et un CER inférieur de 1,55 point (réduction relative de 13,1 %) à ceux de `tree_baoule_1000`.

La comparaison bootstrap appariée donne, pour `ctc1b_h200 − tree_baoule_1000`, un écart de WER compris approximativement entre −6,6 et −2,0 points : l'écart est cohérent sur l'échantillon évalué. Énoncé par énoncé, le checkpoint 1B obtient un WER inférieur sur 47 énoncés, égal sur 26 et supérieur sur 21.

Les intervalles de confiance non appariés des deux modèles se chevauchent (27,94–35,45 % et 32,81–39,10 %). C'est l'appariement sur les mêmes énoncés qui permet d'établir l'écart.

Cette comparaison n'isole pas l'effet de la taille de l'encodeur. Les deux checkpoints diffèrent aussi par le nombre de pas d'entraînement (1 400 contre 1 000), la durée maximale des audios d'entraînement et le matériel utilisé.

### 5.4 LLM-1B et LLM-300M

Le WER du LLM-1B est inférieur de 0,89 point à celui du LLM-300M. Les intervalles de confiance se chevauchent largement.

La comparaison bootstrap appariée donne, pour `LLM-1B − LLM-300M`, un écart moyen de −0,87 point de WER et un intervalle à 95 % allant approximativement de −3,86 à +2,10 points. Sur cet échantillon, l'ordre entre ces deux modèles n'est donc pas statistiquement établi.

### 5.5 Modèles CTC de Meta

`omniASR_CTC_1B` obtient un WER inférieur de 8,38 points à celui de `omniASR_CTC_300M`. La comparaison bootstrap appariée situe cet écart entre environ −11,59 et −4,89 points ; l'écart est donc cohérent sur l'échantillon évalué.

En revanche, l'écart de WER entre `omniASR_CTC_3B` et `omniASR_CTC_300M` n'est que de 0,63 point. Son intervalle bootstrap apparié va approximativement de −3,65 à +2,28 points. L'ordre entre ces deux modèles n'est pas statistiquement établi sur les 94 énoncés.

La taille du modèle n'est donc pas associée à une amélioration monotone dans ces résultats zéro-shot : le CTC-1B obtient un WER inférieur à ceux du CTC-300M et du CTC-3B.

## 6. Résultats par locuteur

Chaque cellule contient `WER / CER`.

| Modèle | JH, n=24 | JK, n=13 | KK, n=31 | RK, n=26 |
|---|---:|---:|---:|---:|
| `tree_baoule_ctc1b_h200` | 39,2 / 14,7 % | 38,6 / 13,3 % | 28,0 / 7,6 % | 25,1 / 8,0 % |
| `tree_baoule_1000` | 40,2 / 15,3 % | 41,1 / 15,4 % | 34,1 / 9,1 % | 30,9 / 9,9 % |
| `omniASR_LLM_1B` | 63,7 / 27,1 % | 63,6 / 22,6 % | 59,7 / 17,3 % | 54,0 / 18,5 % |
| `omniASR_LLM_300M` | 60,1 / 25,4 % | 64,2 / 25,2 % | 63,9 / 19,1 % | 54,5 / 18,4 % |
| `omniASR_CTC_1B` | 75,6 / 32,6 % | 70,7 / 27,2 % | 63,9 / 18,3 % | 63,9 / 21,5 % |
| `omniASR_CTC_3B` | 78,8 / 32,8 % | 80,1 / 29,7 % | 74,8 / 21,3 % | 70,2 / 23,3 % |
| `omniASR_CTC_300M` | 74,3 / 30,5 % | 81,6 / 29,6 % | 72,2 / 20,2 % | 77,4 / 25,0 % |

Les niveaux d'erreur varient selon le locuteur pour tous les systèmes. Le checkpoint `tree_baoule_ctc1b_h200` présente le WER le plus faible pour chacun des quatre locuteurs. Son avance sur `tree_baoule_1000` est plus marquée pour KK et RK (environ −6 points de WER) que pour JH et JK (−1 à −2,5 points).

Les écarts peuvent refléter plusieurs facteurs non isolés par ce benchmark : voix, débit, accent, contenu des phrases, durée ou conditions d'enregistrement. Le nombre d'exemples par locuteur étant limité et déséquilibré, ces résultats décrivent l'échantillon sans permettre une généralisation à l'ensemble des locuteurs baoulé.

## 7. Nature des erreurs de mots

| Modèle | Substitutions | Suppressions | Insertions | Part S / D / I | Transcriptions exactes |
|---|---:|---:|---:|---:|---:|
| `tree_baoule_ctc1b_h200` | 376 | 68 | 53 | 75,7 / 13,7 / 10,7 % | 9/94 |
| `tree_baoule_1000` | 432 | 70 | 62 | 76,6 / 12,4 / 11,0 % | 6/94 |
| `omniASR_LLM_1B` | 731 | 77 | 131 | 77,8 / 8,2 / 14,0 % | 1/94 |
| `omniASR_LLM_300M` | 728 | 69 | 156 | 76,4 / 7,2 / 16,4 % | 3/94 |
| `omniASR_CTC_1B` | 787 | 248 | 29 | 74,0 / 23,3 / 2,7 % | 0/94 |
| `omniASR_CTC_3B` | 839 | 330 | 17 | 70,7 / 27,8 / 1,4 % | 0/94 |
| `omniASR_CTC_300M` | 767 | 412 | 17 | 64,1 / 34,4 / 1,4 % | 0/94 |

Les substitutions constituent la catégorie majoritaire pour tous les systèmes. Les modèles CTC Meta présentent proportionnellement davantage de suppressions et très peu d'insertions. Les deux modèles LLM présentent moins de suppressions, mais davantage d'insertions. Les deux checkpoints Tree AI Lab ont une répartition très proche ; le gain du checkpoint 1B vient surtout d'une baisse des substitutions (376 contre 432).

Certaines différences portent sur les frontières entre les mots, les apostrophes ou des variantes orthographiques proches. Ces différences peuvent augmenter fortement le WER tout en ayant un effet plus limité sur le CER. Le WER et le CER doivent par conséquent être interprétés ensemble.

Aucun des modèles ne produit de transcription vide sur les 94 exemples.

## 8. Comparaisons appariées avec les checkpoints Tree AI Lab

Pour chaque énoncé, le WER individuel du checkpoint Tree AI Lab est comparé à celui de l'autre modèle. Une victoire signifie que son WER est inférieur sur cet énoncé.

### 8.1 `tree_baoule_1000`

| Modèle comparé | Victoires Tree | Égalités | Défaites Tree |
|---|---:|---:|---:|
| `omniASR_LLM_1B` | 82 | 8 | 4 |
| `omniASR_LLM_300M` | 79 | 8 | 7 |
| `omniASR_CTC_1B` | 88 | 4 | 2 |
| `omniASR_CTC_3B` | 91 | 3 | 0 |
| `omniASR_CTC_300M` | 91 | 2 | 1 |

La différence appariée de WER entre `tree_baoule_1000` et `omniASR_LLM_1B` est d'environ −23,85 points, avec un intervalle bootstrap à 95 % allant approximativement de −27,75 à −20,12 points.

### 8.2 `tree_baoule_ctc1b_h200`

| Modèle comparé | Victoires Tree 1B | Égalités | Défaites Tree 1B | Écart de WER apparié (IC 95 %) |
|---|---:|---:|---:|---:|
| `tree_baoule_1000` | 47 | 26 | 21 | −4,26 pts (−6,6 à −2,0) |
| `omniASR_LLM_1B` | 82 | 9 | 3 | −28,08 pts (−32,3 à −24,2) |
| `omniASR_LLM_300M` | 76 | 13 | 5 | −28,97 pts (−33,0 à −25,1) |
| `omniASR_CTC_1B` | 89 | 3 | 2 | −36,02 pts (−41,1 à −31,3) |
| `omniASR_CTC_3B` | 92 | 2 | 0 | −43,77 pts (−47,7 à −40,1) |
| `omniASR_CTC_300M` | 92 | 1 | 1 | −44,41 pts (−48,8 à −40,0) |

Tous les intervalles appariés excluent zéro. Les intervalles ont été calculés avec 2 000 rééchantillonnages bootstrap appariés des 94 énoncés.

## 9. Vitesse et ressources

| Modèle | Vitesse approximative par rapport au temps réel | Pic GPU mesuré | Taille théorique des poids FP32 |
|---|---:|---:|---:|
| `tree_baoule_1000` | 140× | 1,10 Gio | 1,3 Gio |
| `omniASR_CTC_300M` | 133× | 1,47 Gio | 1,3 Gio |
| `omniASR_CTC_1B` | 94× | 2,69 Gio | 3,7 Gio |
| `tree_baoule_ctc1b_h200` | 90× | 2,33 Gio | 3,7 Gio |
| `omniASR_CTC_3B` | 37× | 6,65 Gio | 12,0 Gio |
| `omniASR_LLM_300M` | 7,6× | 3,92 Gio | 6,1 Gio |
| `omniASR_LLM_1B` | 7,1× | 5,13 Gio | 8,5 Gio |

Tous les modèles ont fonctionné plus vite que le temps réel sur le matériel utilisé. Les modèles CTC traitent le même corpus beaucoup plus rapidement que les modèles LLM dans cette exécution. Le checkpoint `tree_baoule_ctc1b_h200` est environ 1,6 fois plus lent que `tree_baoule_1000` et utilise environ deux fois plus de mémoire GPU, tout en restant environ 12 fois plus rapide que les modèles LLM.

Les pics mémoire ne sont pas parfaitement indépendants de l'implémentation : les checkpoints Tree AI Lab sont chargés au format Hugging Face, tandis que les modèles Meta directs utilisent le pipeline fairseq2/Omnilingual ASR. Ils décrivent les pipelines exécutés, et non uniquement l'architecture abstraite des modèles. Les trois dossiers d'exécution proviennent en outre de sessions Kaggle distinctes : les mesures de vitesse entre dossiers sont indicatives.

## 10. Limites de l'évaluation

### 10.1 Split de validation

Le benchmark porte sur `validation` et non sur un split de test indépendant. Ce split a également participé à la sélection du checkpoint des deux modèles Tree AI Lab pendant le fine-tuning. Leurs résultats peuvent donc être plus favorables que ceux qui seraient observés sur des données entièrement indépendantes. L'évaluation sur le split `test` (section 13) vise à lever cette limite.

### 10.2 Taille et durée de l'échantillon

Le corpus évalué ne contient que 94 fichiers, pour environ 18 min 55 s d'audio. Les intervalles de confiance sont relativement larges et plusieurs écarts entre modèles ne sont pas statistiquement établis.

### 10.3 Exclusion des audios longs

Les fichiers supérieurs à 39,5 secondes ont été exclus afin de respecter les contraintes d'entrée des pipelines. Cela retire 28 fichiers sur 122, mais environ 79 % de la durée audio du split. Les résultats caractérisent donc principalement la transcription d'énoncés courts ; ils ne mesurent pas directement la qualité sur des enregistrements longs ou découpés en segments.

### 10.4 Domaine des données

Les résultats décrivent la configuration `bau_tts` de WaxalNLP. Ils ne mesurent pas directement la robustesse à d'autres microphones, au bruit, à la parole spontanée, au chevauchement de voix, aux conversations téléphoniques ou à des locuteurs extérieurs au dataset. Les quatre mêmes locuteurs apparaissent dans les différents splits de `bau_tts`.

### 10.5 Comparaison des modèles fine-tunés et des modèles zéro-shot

Les checkpoints Tree AI Lab ont été adaptés à la langue et au corpus étudiés, tandis que les modèles Meta ont été évalués sans fine-tuning additionnel. Le benchmark compare donc les systèmes tels qu'ils sont disponibles, mais ne constitue pas une comparaison contrôlée de leurs capacités après un entraînement identique.

### 10.6 Portée des métriques

Le WER et le CER mesurent la proximité textuelle avec une référence unique. Ils ne mesurent pas directement la conservation du sens, l'intelligibilité pour un humain, la qualité des annotations ni l'effet réel des erreurs sur un système placé en aval de l'ASR.

## 11. Conclusion factuelle

Sur les 94 énoncés courts du split `validation` de WaxalNLP `bau_tts` :

- `tree_baoule_ctc1b_h200` présente les WER et CER les plus faibles, pour l'ensemble du corpus comme pour chacun des quatre locuteurs ;
- son écart avec `tree_baoule_1000` (−4,26 points de WER) est établi par la comparaison appariée, mais il est nettement plus faible que l'écart entre les checkpoints Tree AI Lab et les modèles Meta non adaptés ;
- les modèles LLM-1B et LLM-300M occupent les troisième et quatrième positions selon le WER, sans différence statistiquement établie entre eux ;
- parmi les modèles CTC Meta non adaptés, le CTC-1B présente le WER le plus faible ;
- le CTC-3B ne montre pas d'amélioration établie par rapport au CTC-300M sur cet échantillon ;
- les pipelines CTC sont nettement plus rapides que les pipelines LLM pendant cette exécution ;
- les résultats varient selon les locuteurs ;
- le caractère non indépendant du split de validation, la faible durée évaluée et l'exclusion des audios longs limitent la portée du classement.

Ces résultats constituent une photographie reproductible du benchmark exécuté. Ils ne constituent pas une mesure complète de la généralisation à d'autres domaines ou à des données baoulé indépendantes.

## 12. Fichiers sources du rapport

Les résultats sur `validation` sont regroupés dans `benchmarks_results/validation/`, avec un sous-dossier par session d'exécution :

- `benchmarks_results/validation/benchmark_summary_all_models.csv` : tableau consolidé des sept modèles ;
- `benchmarks_results/validation/CTC300_to3B_and_LLM300M/` : `omniASR_CTC_300M`, `omniASR_CTC_1B`, `omniASR_CTC_3B`, `omniASR_LLM_300M` ;
- `benchmarks_results/validation/LLM1B_and_treebaouleASR300M/` : `omniASR_LLM_1B`, `tree_baoule_1000` ;
- `benchmarks_results/validation/tree_baoule_ctc1b_h200/` : `tree_baoule_ctc1b_h200`.

Chaque sous-dossier contient `benchmark_summary.csv`, `dataset_audit__validation.csv`, `model_inventory.csv`, ainsi qu'un fichier `predictions__*.csv` et un fichier `summary__*.json` par modèle.

## 13. Évaluation sur le split `test`

Le split `test` de `bau_tts`, à la même révision, n'a servi ni à l'entraînement ni à la sélection des checkpoints Tree AI Lab. Il est évalué avec exactement le même protocole que `validation` : même normalisation, même durée maximale de 39,5 s, même seuil de silence et mêmes sept modèles.

Les résultats seront rangés dans `benchmarks_results/test/`, séparément de ceux de `validation`. Ce sont eux qui serviront de mesure finale de la comparaison entre les modèles Tree AI Lab et les modèles Meta. Cette section sera complétée une fois l'exécution terminée.
