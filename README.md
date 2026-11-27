# Benchmark OmniASR pour le baoulé

Ce dossier compare les modèles OmniASR demandés sur une partition fixe de
`google/WaxalNLP`, configuration `bau_tts`.

Le notebook principal est `benchmark_omniasr_baoule.ipynb`. Il s'appuie sur
`benchmark_core.py` pour garder les calculs de métriques testables et faciles à
relire.

## Protocole

- `validation` sert aux comparaisons, au choix du modèle et aux futures
  expériences few-shot.
- `test` est gelé. Il ne doit être exécuté qu'après avoir arrêté les choix de
  modèle, de normalisation et de décodage.
- Les références et prédictions utilisent exactement la même normalisation.
- Les résultats incluent WER, CER, insertions, suppressions, substitutions,
  débit temps réel, temps total et pic de mémoire GPU.
- Deux vues sont conservées : tous les exemples compatibles et les exemples
  audibles. Aucun fichier silencieux n'est supprimé sans laisser de trace.
- Une prédiction par exemple est écrite dans `results/` afin de permettre un
  audit qualitatif.

Le corpus `bau_tts` est de la parole lue et ses quatre identifiants de locuteurs
se retrouvent dans les différents splits. Les scores obtenus mesurent donc le
domaine Waxal, pas encore la robustesse conversationnelle de Kouman AI.

## Modèles

Évaluation ASR directe :

- `omniASR_CTC_300M`
- `omniASR_CTC_1B`
- `omniASR_CTC_3B`
- `omniASR_LLM_300M`, conditionné par `bci_Latn`
- `omniASR_LLM_1B`, conditionné par `bci_Latn`
- `Tree-AI-lab/omniASR-CTC-300M-baoule-1000steps`
- `Tree-AI-lab/omniasr-ctc-1b-baoule` (`tree_baoule_ctc1b_h200`) : `omniASR_CTC_1B`
  fine-tuné sur Waxal `bau_tts` (audios ≤ 120 s, 1 × NVIDIA H200 sur Brev),
  converti en `Wav2Vec2ForCTC`. Son entraînement a utilisé les splits Waxal
  d'origine à la même révision : `validation` a servi à la sélection du
  checkpoint (arrêt anticipé), jamais à l'entraînement ; `test` n'a pas été vu.

Les modèles `omniASR_W2V_{300M,1B,3B}` sont inclus dans l'inventaire, mais pas
dans le classement WER direct. Ce sont des encodeurs SSL sans tête CTC et sans
tokenizer de sortie : ils ne peuvent pas transcrire seuls. Leur comparaison
équitable demandera une seconde expérience, avec la même tête CTC baoulé, les
mêmes données et le même budget d'entraînement pour chaque encodeur.

Le temps d'entraînement ne peut pas être déduit honnêtement du temps
d'inférence. Il sera estimé lors de cette seconde phase par un court run de
calibration identique pour chaque encodeur (mêmes secondes audio par update,
même précision et même GPU).

Les modèles LLM listés ne sont pas des modèles few-shot par contexte. Ils
acceptent une condition de langue. Dans OmniASR, le few-shot audio-texte est
réservé à `omniASR_LLM_7B_ZS`, qui ne fait pas partie de la liste demandée.

## Exécution

Le notebook est conçu pour Kaggle avec GPU et Internet. Commencer avec
`RUN_MODELS = ["omniASR_CTC_300M"]`, puis exécuter un modèle par session si la
place disque ou la VRAM est limitée. Les résultats CSV peuvent ensuite être
fusionnés par le notebook.

La cellule d'installation choisit la roue binaire `fairseq2` correspondant
exactement au couple PyTorch/CUDA de Kaggle. Elle installe ensuite OmniASR avec
`--no-deps` afin d'éviter la compilation inutile de `kenlm`, qui n'est pas
utilisé par le pipeline de ce benchmark. Après cette cellule, redémarrer le
kernel puis reprendre à la configuration.

Si l'image Kaggle fournit PyTorch 2.10, la cellule installe automatiquement la
combinaison PyTorch 2.8.0 / torchaudio 2.8.0 / torchvision 0.23.0 compatible,
puis impose un redémarrage du kernel.

L'inférence des checkpoints Hugging Face Tree AI Lab utilise directement
`Wav2Vec2Processor` et `Wav2Vec2ForCTC`. Elle ne passe pas par
`transformers.pipeline()`, ce qui évite que Transformers tente de charger une
version résiduelle et incompatible de `torchcodec` dans Kaggle.

Pour un premier passage, utiliser `SPLIT = "validation"`. Ne basculer vers
`SPLIT = "test"` qu'une fois la procédure définitivement verrouillée.

## Sorties

Les résultats sont rangés par split pour ne jamais mélanger sélection et score
final. Dans Kaggle, le notebook écrit dans `/kaggle/working/benchmark_results/<split>/`
et `save_run` refuse d'écrire un run dans le dossier d'un autre split.

```
benchmarks_results/
├── validation/                         # sélection de modèle (déjà exécuté, 7 modèles)
│   ├── benchmark_summary_all_models.csv  # tableau consolidé des 7 modèles
│   ├── CTC300_to3B_and_LLM300M/
│   ├── LLM1B_and_treebaouleASR300M/
│   └── tree_baoule_ctc1b_h200/
└── test/                               # score final, split jamais vu par les modèles (7 modèles)
    ├── benchmark_summary_all_models.csv  # tableau consolidé des 7 modèles
    └── <modèle>/                         # un sous-dossier par modèle
```

Avant chaque session Kaggle, vider `/kaggle/working/benchmark_results/` :
sinon le zip embarque aussi les runs des sessions précédentes.

Chaque dossier de run contient :

- `predictions__<modèle>__<split>__n<exemples>.csv`
- `summary__<modèle>__<split>__n<exemples>.json`
- `benchmark_summary.csv`
- `dataset_audit__<split>.csv`
