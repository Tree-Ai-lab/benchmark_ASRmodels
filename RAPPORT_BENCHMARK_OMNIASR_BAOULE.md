# Rapport de benchmarking des modèles OmniASR en baoulé

> **Statut du rapport.** Le rapport couvre deux évaluations menées avec le même protocole :
>
> - sections 3 à 11 : le split `validation`, qui a servi à la sélection des checkpoints Tree AI Lab et ne constitue donc pas une évaluation indépendante ;
> - section 13 : le split `test`, jamais vu par les modèles, qui fournit la **mesure finale**. La conclusion d'ensemble figure en section 14.
>
> Sur `test`, `tree_baoule_ctc1b_h200` obtient le WER le plus faible (36,76 %), suivi de `tree_baoule_1000` (39,91 %). Le meilleur modèle Meta, `omniASR_LLM_300M`, obtient 60,73 %.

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

## 11. Conclusion factuelle sur `validation`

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

Les résultats sur `test` sont regroupés dans `benchmarks_results/test/`, avec un sous-dossier par modèle :

- `benchmarks_results/test/benchmark_summary_all_models.csv` : tableau consolidé des sept modèles ;
- `benchmarks_results/test/<modèle>/` : `predictions__<modèle>__test__n92.csv`, `summary__<modèle>__test__n92.json`, `dataset_audit__test.csv` et `model_inventory.csv`.

Le fichier d'audit `dataset_audit__test.csv` est identique dans les sept sous-dossiers.

## 13. Évaluation finale sur le split `test`

Le split `test` de `bau_tts`, à la même révision, n'a servi ni à l'entraînement ni à la sélection des checkpoints Tree AI Lab. Il a été évalué avec exactement le même protocole que `validation` : même normalisation, même durée maximale de 39,5 s, même seuil de silence, mêmes sept modèles et même pipeline d'inférence.

### 13.1 Données évaluées

| Élément | Valeur |
|---|---|
| Split | `test` |
| Révision figée | `5f4d8ca24f2b9d168b2ee545f1febaaff4b40580` |
| Exemples présents dans le split | 122 |
| Durée totale du split | environ 1,596 h |
| Exemples effectivement évalués | 92, tous audibles |
| Durée effectivement évaluée | environ 0,290 h, soit 17 min 26 s |
| Exemples exclus pour incompatibilité de durée | 30, de 40,6 s à 624 s |
| Durée cumulée des exemples exclus | environ 1,306 h, soit 78 min 21 s (81,8 % de la durée du split) |

| Locuteur | Nombre d'exemples évalués |
|---|---:|
| JH | 26 |
| JK | 15 |
| KK | 23 |
| RK | 28 |
| **Total** | **92** |

Les sept systèmes ont été évalués sur les mêmes 92 identifiants et les mêmes références : la signature calculée sur l'ensemble ordonné des références est identique dans les sept fichiers de prédictions.

### 13.2 Résultats globaux

| Rang WER | Modèle | WER | IC 95 % du WER | CER | IC 95 % du CER | RTF | Temps d'inférence | Pic GPU |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `tree_baoule_ctc1b_h200` | **36,76 %** | 29,92–45,06 % | **14,89 %** | 8,99–24,81 % | 0,0105 | 11,01 s | 2,32 Gio |
| 2 | `tree_baoule_1000` | 39,91 % | 33,27–47,85 % | 16,17 % | 10,27–25,98 % | 0,0055 | 5,74 s | 1,11 Gio |
| 3 | `omniASR_LLM_300M` | 60,73 % | 55,04–66,92 % | 25,68 % | 20,00–34,48 % | 0,1326 | 138,68 s | 3,91 Gio |
| 4 | `omniASR_LLM_1B` | 62,98 % | 57,53–68,83 % | 26,08 % | 20,17–34,81 % | 0,1394 | 145,80 s | 5,13 Gio |
| 5 | `omniASR_CTC_1B` | 74,04 % | 68,34–79,20 % | 28,03 % | 22,29–36,72 % | 0,0111 | 11,60 s | 2,69 Gio |
| 6 | `omniASR_CTC_300M` | 76,93 % | 71,46–81,72 % | 29,65 % | 23,82–38,27 % | 0,0073 | 7,61 s | 1,47 Gio |
| 7 | `omniASR_CTC_3B` | 76,99 % | 73,00–80,86 % | 30,63 % | 25,13–39,38 % | 0,0248 | 25,93 s | 6,65 Gio |

Le classement selon le CER est identique au classement selon le WER. Les intervalles de confiance du CER sont nettement plus larges que sur `validation` ; la section 13.7 en donne la cause.

### 13.3 Analyse des écarts

**Checkpoints Tree AI Lab et modèles Meta d'origine.** Le fine-tuning réduit l'erreur d'environ moitié pour les deux tailles d'encodeur :

| Comparaison | WER | Réduction relative | CER | Réduction relative | Écart de WER apparié (IC 95 %) |
|---|---:|---:|---:|---:|---:|
| `omniASR_CTC_1B` → `tree_baoule_ctc1b_h200` | 74,04 → 36,76 % | 50,4 % | 28,03 → 14,89 % | 46,9 % | −37,28 pts (−43,5 à −31,5) |
| `omniASR_CTC_300M` → `tree_baoule_1000` | 76,93 → 39,91 % | 48,1 % | 29,65 → 16,17 % | 45,5 % | −37,02 pts (−42,9 à −31,4) |

**Checkpoints Tree AI Lab 1B et 300M.** `tree_baoule_ctc1b_h200` obtient un WER inférieur de 3,15 points (réduction relative de 7,9 %) et un CER inférieur de 1,28 point à ceux de `tree_baoule_1000`. L'intervalle bootstrap apparié de l'écart de WER va approximativement de −5,3 à −0,9 points : l'écart est établi sur l'échantillon, mais il est plus faible que sur `validation` (−4,26 points). Énoncé par énoncé, le checkpoint 1B obtient un WER inférieur sur 41 énoncés, égal sur 29 et supérieur sur 22. Comme en 5.3, cette comparaison n'isole pas l'effet de la taille de l'encodeur.

**Checkpoints Tree AI Lab et meilleur modèle Meta.** Sur `test`, le meilleur modèle Meta est `omniASR_LLM_300M`. L'écart apparié de WER est d'environ −23,97 points pour `tree_baoule_ctc1b_h200` (IC 95 % : −28,3 à −19,8) et −20,82 points pour `tree_baoule_1000` (IC 95 % : −24,6 à −17,0).

**LLM-1B et LLM-300M.** L'ordre est inversé par rapport à `validation` : le LLM-300M obtient un WER inférieur de 2,25 points. L'intervalle apparié de `LLM-1B − LLM-300M` va approximativement de −0,7 à +5,3 points. Sur les deux splits, l'ordre entre ces deux modèles n'est donc pas statistiquement établi.

**Modèles CTC de Meta.** Le CTC-1B reste le meilleur des trois, mais son écart avec le CTC-300M (−2,89 points, IC apparié de −5,9 à +0,3) n'est plus établi sur `test`, alors qu'il l'était sur `validation`. Le CTC-3B et le CTC-300M restent indiscernables (+0,06 point, IC de −3,2 à +3,3).

### 13.4 Résultats par locuteur

Chaque cellule contient `WER / CER`.

| Modèle | JH, n=26 | JK, n=15 | KK, n=23 | RK, n=28 |
|---|---:|---:|---:|---:|
| `tree_baoule_ctc1b_h200` | 38,9 / 10,6 % | 48,9 / 30,6 % | 32,0 / 9,5 % | 30,6 / 10,3 % |
| `tree_baoule_1000` | 43,7 / 13,1 % | 54,0 / 32,3 % | 30,8 / 9,1 % | 34,1 / 11,5 % |
| `omniASR_LLM_300M` | 62,9 / 22,6 % | 66,4 / 40,0 % | 53,5 / 19,5 % | 60,2 / 21,7 % |
| `omniASR_LLM_1B` | 59,3 / 21,0 % | 68,7 / 38,6 % | 54,1 / 18,4 % | 67,0 / 25,4 % |
| `omniASR_CTC_1B` | 80,8 / 28,2 % | 78,4 / 41,2 % | 63,7 / 18,5 % | 73,3 / 24,7 % |
| `omniASR_CTC_300M` | 71,3 / 24,8 % | 86,2 / 44,7 % | 65,9 / 19,6 % | 81,2 / 28,6 % |
| `omniASR_CTC_3B` | 78,1 / 29,1 % | 84,2 / 45,7 % | 71,6 / 22,0 % | 75,0 / 26,6 % |

`tree_baoule_ctc1b_h200` obtient le WER le plus faible pour JH, JK et RK. Pour KK, `tree_baoule_1000` obtient un WER légèrement inférieur (30,8 % contre 32,0 %). Les scores élevés de tous les modèles pour JK s'expliquent en grande partie par l'énoncé anormal décrit en 13.7.

### 13.5 Nature des erreurs de mots

| Modèle | Substitutions | Suppressions | Insertions | Part S / D / I | Transcriptions exactes |
|---|---:|---:|---:|---:|---:|
| `tree_baoule_ctc1b_h200` | 388 | 141 | 43 | 67,8 / 24,7 / 7,5 % | 7/92 |
| `tree_baoule_1000` | 424 | 148 | 49 | 68,3 / 23,8 / 7,9 % | 8/92 |
| `omniASR_LLM_300M` | 678 | 155 | 112 | 71,7 / 16,4 / 11,9 % | 0/92 |
| `omniASR_LLM_1B` | 691 | 166 | 123 | 70,5 / 16,9 / 12,6 % | 0/92 |
| `omniASR_CTC_1B` | 803 | 320 | 29 | 69,7 / 27,8 / 2,5 % | 0/92 |
| `omniASR_CTC_300M` | 732 | 457 | 8 | 61,2 / 38,2 / 0,7 % | 0/92 |
| `omniASR_CTC_3B` | 799 | 382 | 17 | 66,7 / 31,9 / 1,4 % | 0/92 |

Les tendances observées sur `validation` se retrouvent : les modèles CTC Meta suppriment davantage de mots et en insèrent peu ; les LLM insèrent davantage. La part des suppressions est plus élevée qu'en validation pour tous les modèles, en partie à cause de l'énoncé décrit en 13.7, où environ 90 mots de référence ne sont pas prononcés dans l'audio. Aucun modèle ne produit de transcription vide.

### 13.6 Comparaisons appariées avec les checkpoints Tree AI Lab

| Modèle comparé | `tree_baoule_1000` V / É / D | `tree_baoule_ctc1b_h200` V / É / D | Écart de WER apparié de `ctc1b_h200` (IC 95 %) |
|---|---:|---:|---:|
| `tree_baoule_1000` | — | 41 / 29 / 22 | −3,15 pts (−5,3 à −0,9) |
| `omniASR_LLM_300M` | 79 / 8 / 5 | 80 / 6 / 6 | −23,97 pts (−28,3 à −19,8) |
| `omniASR_LLM_1B` | 79 / 6 / 7 | 79 / 9 / 4 | −26,22 pts (−31,6 à −21,3) |
| `omniASR_CTC_1B` | 87 / 3 / 2 | 85 / 5 / 2 | −37,28 pts (−43,5 à −31,5) |
| `omniASR_CTC_300M` | 82 / 6 / 4 | 83 / 7 / 2 | −40,17 pts (−46,3 à −34,2) |
| `omniASR_CTC_3B` | 86 / 4 / 2 | 86 / 4 / 2 | −40,23 pts (−45,3 à −34,8) |

V / É / D : nombre d'énoncés où le checkpoint Tree AI Lab obtient un WER inférieur, égal ou supérieur. Tous les intervalles appariés excluent zéro.

### 13.7 Énoncé anormal et analyse de sensibilité

L'énoncé `bau_JK_JK_BCI_1_49` (locuteur JK) dure 8,0 s, mais sa référence contient 100 mots et 433 caractères, soit 54 caractères par seconde. Sur les deux splits, la médiane est d'environ 5,5 caractères par seconde et aucun autre énoncé ne dépasse 15,2. L'audio ne contient manifestement que le début du texte de référence. Tous les modèles transcrivent correctement ce début, puis s'arrêtent : chacun accumule entre 379 et 391 erreurs de caractères sur cet énoncé. Pour `tree_baoule_ctc1b_h200`, cet énoncé représente à lui seul 37 % des erreurs de caractères du split.

Aucun énoncé comparable n'a été détecté dans `validation`. Conformément au protocole, cet énoncé reste inclus dans les résultats officiels des sections 13.2 à 13.6. Le tableau suivant indique, à titre de sensibilité uniquement, les résultats obtenus sans lui (91 énoncés) :

| Modèle | WER | IC 95 % du WER | CER | IC 95 % du CER |
|---|---:|---:|---:|---:|
| `tree_baoule_ctc1b_h200` | 33,10 % | 29,28–36,94 % | 9,96 % | 8,82–11,15 % |
| `tree_baoule_1000` | 36,33 % | 32,22–40,15 % | 11,29 % | 10,10–12,54 % |
| `omniASR_LLM_300M` | 58,38 % | 54,08–62,82 % | 21,41 % | 19,51–23,35 % |
| `omniASR_LLM_1B` | 60,78 % | 56,50–64,99 % | 21,84 % | 19,69–24,15 % |
| `omniASR_CTC_1B` | 72,46 % | 67,45–76,90 % | 23,85 % | 21,86–25,68 % |
| `omniASR_CTC_300M` | 75,48 % | 70,86–79,80 % | 25,53 % | 23,20–27,88 % |
| `omniASR_CTC_3B` | 75,69 % | 72,23–78,88 % | 26,61 % | 24,60–28,62 % |

Le classement est inchangé. L'écart apparié `ctc1b_h200 − tree_baoule_1000` reste établi (−3,23 points, IC de −5,5 à −0,8). Les intervalles de confiance du CER retrouvent une largeur comparable à celle de `validation`.

### 13.8 Comparaison entre `validation` et `test`

| Modèle | WER validation | WER test | Écart | WER test sans l'énoncé anormal | Écart |
|---|---:|---:|---:|---:|---:|
| `tree_baoule_ctc1b_h200` | 31,58 % | 36,76 % | +5,18 | 33,10 % | +1,52 |
| `tree_baoule_1000` | 35,83 % | 39,91 % | +4,08 | 36,33 % | +0,50 |
| `omniASR_LLM_300M` | 60,55 % | 60,73 % | +0,18 | 58,38 % | −2,17 |
| `omniASR_LLM_1B` | 59,66 % | 62,98 % | +3,32 | 60,78 % | +1,12 |
| `omniASR_CTC_1B` | 67,60 % | 74,04 % | +6,44 | 72,46 % | +4,86 |
| `omniASR_CTC_300M` | 75,98 % | 76,93 % | +0,95 | 75,48 % | −0,50 |
| `omniASR_CTC_3B` | 75,35 % | 76,99 % | +1,64 | 75,69 % | +0,34 |

Tous les modèles ont un WER plus élevé sur `test` que sur `validation`, Tree AI Lab comme Meta. Une fois l'énoncé anormal écarté, la hausse des deux checkpoints Tree AI Lab (+1,5 et +0,5 point) est du même ordre que celle des modèles Meta, qui n'ont jamais vu `validation`. Elle reste aussi inférieure à la largeur des intervalles de confiance. Ces résultats ne montrent donc pas d'avantage marqué obtenu par la sélection des checkpoints sur `validation`. L'échantillon reste toutefois trop petit pour exclure un effet modéré.

Les limites décrites en section 10 s'appliquent aussi à `test`, à l'exception de 10.1 : taille réduite de l'échantillon, exclusion de 81,8 % de la durée audio, domaine `bau_tts` avec les quatre mêmes locuteurs que dans les autres splits, comparaison entre modèles fine-tunés et modèles zéro-shot.

## 14. Conclusion d'ensemble

Sur les 92 énoncés courts du split `test` de WaxalNLP `bau_tts`, jamais vus par les modèles :

- les deux checkpoints Tree AI Lab obtiennent les WER et CER les plus faibles, `tree_baoule_ctc1b_h200` (36,76 % de WER) devant `tree_baoule_1000` (39,91 %) ;
- l'écart entre les deux checkpoints Tree AI Lab (−3,15 points) est établi par la comparaison appariée, mais il est faible au regard de l'écart avec les modèles Meta ;
- par rapport à leur modèle Meta d'origine, les deux checkpoints Tree AI Lab réduisent le WER d'environ 37 points, soit près de la moitié des erreurs ;
- par rapport au meilleur modèle Meta sur ce split (`omniASR_LLM_300M`), l'écart de WER est d'environ −24 points pour `tree_baoule_ctc1b_h200` et −21 points pour `tree_baoule_1000` ;
- l'ordre entre LLM-300M et LLM-1B, comme l'ordre entre les trois modèles CTC Meta, n'est pas statistiquement établi sur ce split ;
- les classements de `validation` et de `test` concordent pour les modèles dont les écarts sont établis ;
- un énoncé du split `test` présente un audio incomplet par rapport à sa référence ; l'écarter ne modifie pas le classement ;
- les checkpoints Tree AI Lab, de type CTC, sont 12 à 25 fois plus rapides que les modèles LLM Meta.

Ces résultats mesurent la transcription d'énoncés courts lus du domaine Waxal `bau_tts`. Ils ne mesurent ni la qualité sur des enregistrements longs, ni la robustesse à la parole spontanée ou à des locuteurs extérieurs au dataset.
