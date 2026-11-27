from __future__ import annotations

import gc
import io
import json
import math
import re
import time
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np


APOSTROPHES = str.maketrans({
    "’": "'",
    "‘": "'",
    "ʼ": "'",
    "ʹ": "'",
    "`": "'",
    "´": "'",
})


def normalize_baoule(text: str) -> str:
    """Normalisation commune aux références et aux hypothèses.

    Elle conserve les lettres et marques Unicode du baoulé, unifie les variantes
    d'apostrophe, supprime la ponctuation non prononcée et normalise les espaces.
    """
    text = unicodedata.normalize("NFC", str(text)).translate(APOSTROPHES).lower()
    chars: list[str] = []
    for char in text:
        category = unicodedata.category(char)
        if char == "'" or char.isspace() or category[0] in {"L", "M", "N"}:
            chars.append(char)
        else:
            chars.append(" ")
    return " ".join("".join(chars).split())


def _levenshtein_ops(reference: Sequence[str], hypothesis: Sequence[str]) -> dict[str, int]:
    """Retourne hits/substitutions/deletions/insertions par programmation dynamique."""
    n, m = len(reference), len(hypothesis)
    cost = np.zeros((n + 1, m + 1), dtype=np.int32)
    back = np.zeros((n + 1, m + 1), dtype=np.int8)
    cost[:, 0] = np.arange(n + 1)
    cost[0, :] = np.arange(m + 1)
    back[1:, 0] = 2  # deletion
    back[0, 1:] = 3  # insertion

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if reference[i - 1] == hypothesis[j - 1]:
                cost[i, j] = cost[i - 1, j - 1]
                back[i, j] = 0  # hit
            else:
                candidates = (
                    cost[i - 1, j - 1] + 1,
                    cost[i - 1, j] + 1,
                    cost[i, j - 1] + 1,
                )
                op = int(np.argmin(candidates)) + 1
                cost[i, j] = candidates[op - 1]
                back[i, j] = op

    hits = substitutions = deletions = insertions = 0
    i, j = n, m
    while i or j:
        op = int(back[i, j])
        if op == 0:
            hits += 1
            i -= 1
            j -= 1
        elif op == 1:
            substitutions += 1
            i -= 1
            j -= 1
        elif op == 2:
            deletions += 1
            i -= 1
        else:
            insertions += 1
            j -= 1
    return {
        "hits": hits,
        "substitutions": substitutions,
        "deletions": deletions,
        "insertions": insertions,
        "reference_units": n,
    }


def error_counts(reference: str, hypothesis: str, unit: str = "word") -> dict[str, int]:
    if unit == "word":
        ref_units, hyp_units = reference.split(), hypothesis.split()
    elif unit == "character":
        ref_units, hyp_units = list(reference), list(hypothesis)
    else:
        raise ValueError("unit doit valoir 'word' ou 'character'")
    return _levenshtein_ops(ref_units, hyp_units)


def _rate_from_rows(rows: Iterable[dict[str, Any]], prefix: str) -> float:
    rows = list(rows)
    errors = sum(
        int(row[f"{prefix}_substitutions"])
        + int(row[f"{prefix}_deletions"])
        + int(row[f"{prefix}_insertions"])
        for row in rows
    )
    units = sum(int(row[f"{prefix}_reference_units"]) for row in rows)
    return errors / max(units, 1)


def bootstrap_rate_ci(
    rows: list[dict[str, Any]],
    prefix: str,
    *,
    samples: int = 2000,
    seed: int = 42,
) -> tuple[float, float]:
    if not rows:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    rates = np.empty(samples, dtype=np.float64)
    for index in range(samples):
        selected = rng.integers(0, len(rows), size=len(rows))
        rates[index] = _rate_from_rows((rows[i] for i in selected), prefix)
    return tuple(np.quantile(rates, [0.025, 0.975]).tolist())


def audio_stats(waveform: np.ndarray) -> tuple[float, float, float]:
    waveform = np.asarray(waveform, dtype=np.float32).reshape(-1)
    if waveform.size == 0:
        return 0.0, float("-inf"), float("-inf")
    peak = float(np.max(np.abs(waveform)))
    rms = float(np.sqrt(np.mean(np.square(waveform), dtype=np.float64)))
    peak_dbfs = 20 * math.log10(max(peak, 1e-12))
    rms_dbfs = 20 * math.log10(max(rms, 1e-12))
    return peak, peak_dbfs, rms_dbfs


def prepare_waxal_records(
    *,
    split: str,
    revision: str | None = None,
    max_examples: int | None = None,
    max_audio_seconds: float = 39.5,
    silence_peak_threshold: float = 0.005,
) -> tuple[list[dict[str, Any]], pd.DataFrame]:
    """Charge Waxal et retourne les entrées compatibles avec le pipeline Meta."""
    import pandas as pd
    import soundfile as sf
    import torch
    import torchaudio
    from datasets import Audio, load_dataset

    kwargs = {"revision": revision} if revision else {}
    dataset = load_dataset("google/WaxalNLP", "bau_tts", split=split, **kwargs)
    # Décodage explicite pour ne pas dépendre de torchcodec/FFmpeg dans Kaggle.
    dataset = dataset.cast_column("audio", Audio(decode=False))
    if max_examples is not None:
        dataset = dataset.select(range(min(max_examples, len(dataset))))

    records: list[dict[str, Any]] = []
    audit_rows: list[dict[str, Any]] = []
    for row_index, item in enumerate(dataset):
        audio = item["audio"]
        if audio.get("bytes") is not None:
            waveform, sampling_rate = sf.read(
                io.BytesIO(audio["bytes"]), dtype="float32", always_2d=True
            )
        elif audio.get("path"):
            waveform, sampling_rate = sf.read(
                audio["path"], dtype="float32", always_2d=True
            )
        else:
            raise ValueError(f"Audio sans octets ni chemin à la ligne {row_index}")
        waveform = np.asarray(waveform, dtype=np.float32).mean(axis=1)
        waveform = np.ascontiguousarray(waveform.reshape(-1), dtype=np.float32)
        sampling_rate = int(sampling_rate)
        if sampling_rate != 16_000:
            waveform = torchaudio.functional.resample(
                torch.from_numpy(waveform), sampling_rate, 16_000
            ).numpy()
            waveform = np.ascontiguousarray(waveform, dtype=np.float32)
            sampling_rate = 16_000
        duration = waveform.size / sampling_rate
        peak, peak_dbfs, rms_dbfs = audio_stats(waveform)
        normalized_reference = normalize_baoule(item["text"])
        compatible = (
            0.1 <= duration <= max_audio_seconds
            and np.isfinite(waveform).all()
            and bool(normalized_reference)
        )
        audible = peak >= silence_peak_threshold
        identifier = str(item.get("id", row_index))
        audit = {
            "row_index": row_index,
            "id": identifier,
            "speaker_id": str(item.get("speaker_id", "")),
            "duration_seconds": duration,
            "peak": peak,
            "peak_dbfs": peak_dbfs,
            "rms_dbfs": rms_dbfs,
            "is_compatible": compatible,
            "is_audible": audible,
            "reference_raw": str(item["text"]),
            "reference_normalized": normalized_reference,
        }
        audit_rows.append(audit)
        if compatible:
            records.append({
                **audit,
                "audio": {"waveform": waveform, "sample_rate": sampling_rate},
            })
    return records, pd.DataFrame(audit_rows)


@dataclass
class ModelSpec:
    key: str
    family: str
    model_card: str
    parameters: int
    fp32_gib: float
    published_inference_vram_gib: float | None
    published_rtf: float | None
    direct_asr: bool = True
    language_conditioning: bool = False
    notes: str = ""


MODEL_SPECS: dict[str, ModelSpec] = {
    "omniASR_W2V_300M": ModelSpec("omniASR_W2V_300M", "w2v", "omniASR_W2V_300M", 317_390_592, 1.2, None, None, False, notes="Encodeur SSL : tête CTC requise"),
    "omniASR_W2V_1B": ModelSpec("omniASR_W2V_1B", "w2v", "omniASR_W2V_1B", 965_514_752, 3.6, None, None, False, notes="Encodeur SSL : tête CTC requise"),
    "omniASR_W2V_3B": ModelSpec("omniASR_W2V_3B", "w2v", "omniASR_W2V_3B", 3_064_124_672, 12.0, None, None, False, notes="Encodeur SSL : tête CTC requise"),
    "omniASR_CTC_300M": ModelSpec("omniASR_CTC_300M", "ctc", "omniASR_CTC_300M", 325_494_996, 1.3, 2.0, 0.001),
    "omniASR_CTC_1B": ModelSpec("omniASR_CTC_1B", "ctc", "omniASR_CTC_1B", 975_065_300, 3.7, 3.0, 0.002),
    "omniASR_CTC_3B": ModelSpec("omniASR_CTC_3B", "ctc", "omniASR_CTC_3B", 3_080_423_636, 12.0, 8.0, 0.003),
    "omniASR_LLM_300M": ModelSpec("omniASR_LLM_300M", "llm", "omniASR_LLM_300M", 1_627_603_584, 6.1, 5.0, 0.090, language_conditioning=True),
    "omniASR_LLM_1B": ModelSpec("omniASR_LLM_1B", "llm", "omniASR_LLM_1B", 2_275_710_592, 8.5, 6.0, 0.091, language_conditioning=True),
    "tree_baoule_1000": ModelSpec(
        "tree_baoule_1000",
        "hf_ctc",
        "Tree-AI-lab/omniASR-CTC-300M-baoule-1000steps",
        325_494_996,
        1.3,
        2.0,
        None,
        notes="Checkpoint Tree AI Lab fine-tuné sur Waxal bau_tts",
    ),
    "tree_baoule_ctc1b_h200": ModelSpec(
        "tree_baoule_ctc1b_h200",
        "hf_ctc",
        "Tree-AI-lab/omniasr-ctc-1b-baoule",
        975_065_300,
        3.7,
        3.0,
        None,
        notes="omniASR_CTC_1B fine-tuné sur Waxal bau_tts (≤ 120 s, 1 × H200 Brev), pas 1400",
    ),
}


def model_inventory() -> pd.DataFrame:
    import pandas as pd

    return pd.DataFrame(asdict(spec) for spec in MODEL_SPECS.values())


def run_meta_model(
    spec: ModelSpec,
    records: list[dict[str, Any]],
    *,
    batch_size: int = 1,
    language: str = "bci_Latn",
    dtype_name: str = "float16",
) -> tuple[list[str], dict[str, float]]:
    import torch
    from omnilingual_asr.models.inference.pipeline import ASRInferencePipeline

    if not spec.direct_asr or spec.family not in {"ctc", "llm"}:
        raise ValueError(f"{spec.key} n'est pas un modèle ASR directement décodable")
    dtype = getattr(torch, dtype_name)
    if not torch.cuda.is_available() and dtype in {torch.float16, torch.bfloat16}:
        dtype = torch.float32
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    load_start = time.perf_counter()
    pipeline = ASRInferencePipeline(spec.model_card, device=device, dtype=dtype)
    load_seconds = time.perf_counter() - load_start
    inputs = [row["audio"] for row in records]
    lang = [language] * len(inputs) if spec.language_conditioning else None
    infer_start = time.perf_counter()
    predictions = pipeline.transcribe(inputs, lang=lang, batch_size=batch_size)
    inference_seconds = time.perf_counter() - infer_start
    peak_gpu_gib = (
        torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0.0
    )
    del pipeline
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return predictions, {
        "load_seconds": load_seconds,
        "inference_seconds": inference_seconds,
        "peak_gpu_gib": peak_gpu_gib,
    }


def run_hf_ctc_model(
    spec: ModelSpec,
    records: list[dict[str, Any]],
    *,
    batch_size: int = 1,
) -> tuple[list[str], dict[str, float]]:
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    # Ne pas utiliser transformers.pipeline() ici. Les versions récentes de
    # Transformers tentent d'importer torchcodec dès qu'il est installé, même
    # quand l'entrée est déjà un tableau NumPy. Kaggle peut conserver une roue
    # torchcodec incompatible après le passage de PyTorch 2.10 à 2.8.
    load_start = time.perf_counter()
    processor = Wav2Vec2Processor.from_pretrained(spec.model_card)
    model = Wav2Vec2ForCTC.from_pretrained(
        spec.model_card,
        dtype=dtype,
    )
    model.to(device)
    model.eval()
    load_seconds = time.perf_counter() - load_start

    infer_start = time.perf_counter()
    predictions: list[str] = []
    with torch.inference_mode():
        for start in range(0, len(records), batch_size):
            batch = records[start : start + batch_size]
            sample_rates = {int(row["audio"]["sample_rate"]) for row in batch}
            if sample_rates != {16_000}:
                raise ValueError(f"Fréquences audio inattendues : {sorted(sample_rates)}")

            encoded = processor(
                [row["audio"]["waveform"] for row in batch],
                sampling_rate=16_000,
                padding=True,
                return_attention_mask=True,
                return_tensors="pt",
            )
            input_values = encoded.input_values.to(device=device, dtype=dtype)
            attention_mask = encoded.attention_mask.to(device=device)
            logits = model(
                input_values=input_values,
                attention_mask=attention_mask,
            ).logits
            predicted_ids = torch.argmax(logits, dim=-1)

            # Retirer les pas temporels correspondant au padding avant le
            # décodage. Avec batch_size=1, cette opération est neutre.
            input_lengths = attention_mask.sum(dim=-1)
            output_lengths = model._get_feat_extract_output_lengths(input_lengths)
            for token_ids, output_length in zip(predicted_ids, output_lengths):
                predictions.append(
                    processor.decode(
                        token_ids[: int(output_length.item())].detach().cpu().tolist()
                    )
                )

    inference_seconds = time.perf_counter() - infer_start
    peak_gpu_gib = (
        torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0.0
    )
    del model, processor
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return predictions, {
        "load_seconds": load_seconds,
        "inference_seconds": inference_seconds,
        "peak_gpu_gib": peak_gpu_gib,
    }


def score_predictions(
    *,
    spec: ModelSpec,
    split: str,
    records: list[dict[str, Any]],
    predictions: Sequence[str],
    runtime: dict[str, float],
    bootstrap_samples: int = 2000,
    benchmark_config: dict[str, Any] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    import pandas as pd

    if len(records) != len(predictions):
        raise ValueError("Le nombre de prédictions ne correspond pas au nombre d'exemples")

    scored: list[dict[str, Any]] = []
    for row, prediction_raw in zip(records, predictions):
        reference = row["reference_normalized"]
        prediction = normalize_baoule(prediction_raw)
        word = error_counts(reference, prediction, "word")
        character = error_counts(reference, prediction, "character")
        scored.append({
            **{key: value for key, value in row.items() if key != "audio"},
            "model": spec.key,
            "prediction_raw": prediction_raw,
            "prediction_normalized": prediction,
            **{f"word_{key}": value for key, value in word.items()},
            **{f"char_{key}": value for key, value in character.items()},
        })

    total_audio_seconds = sum(float(row["duration_seconds"]) for row in scored)
    measured_rtf = runtime["inference_seconds"] / max(total_audio_seconds, 1e-9)

    def summarize(subset: list[dict[str, Any]], name: str) -> dict[str, Any]:
        wer = _rate_from_rows(subset, "word")
        cer = _rate_from_rows(subset, "char")
        wer_low, wer_high = bootstrap_rate_ci(subset, "word", samples=bootstrap_samples)
        cer_low, cer_high = bootstrap_rate_ci(subset, "char", samples=bootstrap_samples)
        audio_seconds = sum(float(row["duration_seconds"]) for row in subset)
        return {
            "subset": name,
            "examples": len(subset),
            "audio_hours": audio_seconds / 3600,
            "wer": wer,
            "wer_ci95_low": wer_low,
            "wer_ci95_high": wer_high,
            "cer": cer,
            "cer_ci95_low": cer_low,
            "cer_ci95_high": cer_high,
            # L'inférence a été chronométrée sur le lot complet. Le même RTF mesuré
            # est donc reporté pour les différentes vues métriques du lot.
            "rtf": measured_rtf,
        }

    all_rows = scored
    audible_rows = [row for row in scored if row["is_audible"]]
    summaries = [summarize(all_rows, "compatible_all"), summarize(audible_rows, "audible")]
    summary = {
        "model": spec.key,
        "model_card": spec.model_card,
        "family": spec.family,
        "split": split,
        "benchmark_config": benchmark_config or {},
        **runtime,
        "metrics": summaries,
    }
    return pd.DataFrame(scored), summary


def safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "-", value).strip("-")


def save_run(
    predictions: pd.DataFrame,
    summary: dict[str, Any],
    *,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    output_dir = Path(output_dir)
    # Garde-fou : un run ne doit jamais atterrir dans le dossier d'un autre split.
    if output_dir.name in {"validation", "test"} and output_dir.name != summary["split"]:
        raise ValueError(
            f"Split '{summary['split']}' écrit dans le dossier '{output_dir}' : "
            "validation et test doivent rester séparés"
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    num_examples = summary["metrics"][0]["examples"]
    stem = (
        f"{safe_name(summary['model'])}__{safe_name(summary['split'])}"
        f"__n{num_examples}"
    )
    predictions_path = output_dir / f"predictions__{stem}.csv"
    summary_path = output_dir / f"summary__{stem}.json"
    predictions.to_csv(predictions_path, index=False)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return predictions_path, summary_path


def collect_summaries(output_dir: str | Path) -> pd.DataFrame:
    import pandas as pd

    rows: list[dict[str, Any]] = []
    for path in sorted(Path(output_dir).glob("summary__*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        config = payload.get("benchmark_config", {})
        for metrics in payload["metrics"]:
            rows.append({
                "model": payload["model"],
                "model_card": payload["model_card"],
                "family": payload["family"],
                "split": payload["split"],
                "load_seconds": payload["load_seconds"],
                "inference_seconds": payload["inference_seconds"],
                "peak_gpu_gib": payload["peak_gpu_gib"],
                "dataset_revision": config.get("dataset_revision"),
                "max_examples_requested": config.get("max_examples"),
                "max_audio_seconds": config.get("max_audio_seconds"),
                "silence_peak_threshold": config.get("silence_peak_threshold"),
                **metrics,
            })
    return pd.DataFrame(rows)
