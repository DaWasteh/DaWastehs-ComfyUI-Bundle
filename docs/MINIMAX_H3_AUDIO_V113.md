# MiniMax H3 · Audio-Analyse und Fix (v1.1.3)

Dokumentation der Ursache und Behebung blecherner/robotischer Stimmen in den MiniMax-H3-Workflows (FL2VA, Ref2VA, Music Video).

## Ursache

Beim früheren Einbau des 8-Schritt-Turbo-LoRA (`tools/integrate_h3_turbo_lora.py`) wurden drei Einstellungen gegenüber der offiziellen ComfyUI-Vorlage verändert:

1. **`MiniMaxH3SigmaShift.shift_audio = 4.0` statt `3.0`:** Der Core-Default an allen drei Stellen (`nodes_minimax_h3.py`, `supported_models.py`, `ldm/minimax/model.py`) ist `3.0`. Da Video und Audio gepackt über `audio_scale = shift_video / shift_audio` auf derselben Sigma-Achse laufen, verschiebt `4.0` den gesamten adaLN-Zeitschritt des Audiostroms und verändert Klangfarbe und Stimmcharakteristik.
2. **`euler` / `beta` statt `res_multistep` / `simple`:** Beide Sampler führen gleich viele Modellauswertungen aus; `res_multistep` (2. Ordnung) liefert bei 8 Schritten höhere Genauigkeit ohne Mehrkosten.
3. **`SpectrumApplyMiniMaxH3` standardmäßig aktiv:** Spectrum prognostiziert den gepackten Video+Audio-Zustand und ersetzt Audio-Zeilen auf Prognoseschritten ohne volle Transformer-Auswertung (selbst `audio_blend_weight = 0.0` interpoliert nur linear). Upstream warnt bei Wenig-Schritt-Turbo-LoRAs vor Spectrum.

## Lösung (`v1.1.3`)

`tools/upgrade_v113.py` stellt in allen 6 betroffenen Workflows die Hersteller-Defaults wieder her (`tools/integrate_h3_turbo_lora.py` wurde entsprechend angepasst):

| Parameter | Vorher | Seit v1.1.3 (Hersteller-Default) |
|---|---|---|
| `shift_audio` | `4.0` | **`3.0`** |
| Sampler | `euler` | **`res_multistep`** |
| Scheduler | `beta` | **`simple`** |
| `SpectrumApplyMiniMaxH3` | aktiv | **Bypass** (Opt-in für Geschwindigkeit) |
| Turbo-LoRA / Schritte | aktiv / 8 | unverändert aktiv / 8 |

## Ausgeschlossene Ursachen

- **8-Schritt-Turbo-LoRA:** Kontrollierter Vergleich (identischer Seed, Prompt und Eingaben; 8 Schritte mit Turbo-LoRA vs. 20 Schritte ohne) klang beidseitig sauber; die LoRA patcht alle 208 Module des gemeinsamen Audio+Video-Trunks.
- **Dual-GPU-Platzierung & `MiniMaxH3SigmaShift(12.0, 3.0)`:** Kontrollierter Dreiervergleich ergab per SHA-256 **bitidentische PCM-Audiodaten** zum offiziellen Single-GPU-Graphen.
- **Bild-Vorverarbeitung (`PixaromaResizeCrop`):** Notwendiger Schutzmechanismus, da `MiniMaxH3ImageToVideo` intern `crop="disabled"` nutzt und unpassende Seitenverhältnisse verzerren würde.
- **Seitenverhältnis (16:9 vs. 9:16):** Hörvergleich mit identischen Eingaben zeigte keine Verschlechterung im 16:9-Querformat. Da MiniMax H3 bild-konditioniert ist, beeinflussen Referenzbild und Seed die resultierende Stimmfarbe direkt.

## Optional: Spectrum wieder aktivieren

Um den schnelleren, weniger originalgetreuen Pfad bewusst zu testen, im Workflow den Bypass auf `SpectrumApplyMiniMaxH3` aufheben (`Strg+B`).

## Methodik-Hinweis für künftige Audio-Vergleiche

Objektive Rauschboden-Kennzahlen (HF-Abstand 4–8 kHz) streuen bei MiniMax H3 allein über den Seed um **±7 dB** und sind zwischen verschiedenen Denoising-Trajektorien nicht aussagekräftig. Belastbar sind nur **bitidentische PCM-Vergleiche** (No-op-Nachweis) oder direkte **Hörvergleiche** bei identischen Eingaben und identischem Seed.
