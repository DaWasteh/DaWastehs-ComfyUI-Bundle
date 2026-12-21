# Beispiele zu allen Workflows

Interaktive Übersicht mit Suche, Zoom, Vergleichen und Kopier-Buttons: **<https://dawasteh.github.io/DaWastehs-ComfyUI-Bundle/>** (lokal: `examples/index.html` öffnen).

Stand **v1.4.2** (114 Workflows in 28 Kategorien, konsolidiert als übersichtliche RODENT-Kombiworkflows mit Lazy-Schaltern).

## Text to Image

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_4B_BF16-Text-to-Image](Text%20to%20Image/FLUX2_Klein_4B_BF16-Text-to-Image/README.md)<br>FLUX.2 Klein 4B (BF16) · Distilled (4 Steps) & Base (CFG) (Kombi) | Text → Bild | 12 |
| [FLUX2_Klein_9B_KV_FP8-Text-to-Image](Text%20to%20Image/FLUX2_Klein_9B_KV_FP8-Text-to-Image/README.md)<br>FLUX.2 Klein 9B KV (FP8) · Direkt & Qwen3.5-Prompt-Enhancer (Kombi) | Text → Bild | 12 |
| [Ideogram_4_6_INT8-Text-to-Image](Text%20to%20Image/Ideogram_4_6_INT8-Text-to-Image/README.md)<br>Ideogram 4.6 Dev (INT8) · Text → Bild + Magic Prompt | Text → Bild | 0 |
| [Krea2_Turbo_FP8-Text-to-Image](Text%20to%20Image/Krea2_Turbo_FP8-Text-to-Image/README.md)<br>Krea 2 Turbo (FP8) · 1-Pass, Extra-Pass & 2K-Enhancer (Kombi) | Text → Bild | 12 |
| [Ming_Image_0_2_Design_INT8-Text-to-Image+RGBA](Text%20to%20Image/Ming_Image_0_2_Design_INT8-Text-to-Image%2BRGBA/README.md)<br>Ming Image 0.2 Design (INT8) · Text → Design & Transparentes RGBA (Kombi) | Text → Bild + Bild (RGBA) | 0 |
| [Qwen_Image_2_1_BF16-Text-to-Image](Text%20to%20Image/Qwen_Image_2_1_BF16-Text-to-Image/README.md)<br>Qwen Image 2.1 (BF16) · Text → Bild | Text → Bild | 8 |
| [ZImage_BF16-Text-to-Image](Text%20to%20Image/ZImage_BF16-Text-to-Image/README.md)<br>Z-Image (BF16) · Turbo & Base (Kombi) | Text → Bild | 12 |

## Image Editing

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_9B_KV_FP8-Multi-Image-Edit](Image%20Editing/FLUX2_Klein_9B_KV_FP8-Multi-Image-Edit/README.md)<br>FLUX.2 Klein 9B KV (FP8) · Multi-Image-Edit 1–4 Bilder + Enhancer (Kombi) | Bild + Text → Bild | 2 |
| [FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image](Image%20Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image/README.md)<br>FLUX.2 Klein 9B KV (FP8) · Pixaroma Canvas Studio (Paint · Composer · 3D) | Skizze + Text → Bild | 1 |
| [Ideogram_4_6_INT8-Image-Edit](Image%20Editing/Ideogram_4_6_INT8-Image-Edit/README.md)<br>Ideogram 4.6 Dev (INT8) · Bildbearbeitung + Snapback & 2. Referenz | Bild + Text → Bild | 0 |
| [Ming_Image_0_2_Design_INT8-Image-Edit](Image%20Editing/Ming_Image_0_2_Design_INT8-Image-Edit/README.md)<br>Ming Image 0.2 Design (INT8) · Design & Typografie bearbeiten | Bild + Text → Bild | 0 |
| [Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle](Image%20Editing/Qwen_Image_2_1_BF16%2BAnyAngle-Image-to-Camera-Angle/README.md)<br>Qwen Image 2.1 + AnyAngle · Studio T8 & Guide-Bild (Kombi) | Bild → Bild | 1 |
| [Qwen_Image_2_1_BF16+AnyAngle_LoRA+TripoSplat-Image-to-4-Camera-Angles](Image%20Editing/Qwen_Image_2_1_BF16%2BAnyAngle_LoRA%2BTripoSplat-Image-to-4-Camera-Angles/README.md)<br>Qwen Image 2.1 + AnyAngle · vier Kamerawinkel aus einem Bild | Bild → Bilder | 3 |
| [Qwen_Image_2_1_BF16-Background-Remover](Image%20Editing/Qwen_Image_2_1_BF16-Background-Remover/README.md)<br>Qwen Image 2.1 · Hintergrund entfernen | Bild → Bild (RGBA) | 1 |
| [Qwen_Image_2_1_BF16-Multi-Image-Edit](Image%20Editing/Qwen_Image_2_1_BF16-Multi-Image-Edit/README.md)<br>Qwen Image 2.1 · mehrere Bilder bearbeiten | Bild + Text → Bild | 1 |

## Image Inpainting

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_9B_KV_FP8-Image+Mask-Inpaint](Image%20Inpainting/FLUX2_Klein_9B_KV_FP8-Image%2BMask-Inpaint/README.md)<br>FLUX.2 Klein 9B KV (FP8) · MaskEditor & Pixaroma-Paint Inpainting (Kombi) | Bild + Maske + Text → Bild | 1 |
| [Qwen_Image_2_1_BF16-Image+Mask-Inpaint](Image%20Inpainting/Qwen_Image_2_1_BF16-Image%2BMask-Inpaint/README.md)<br>Qwen Image 2.1 (BF16) · Inpainting Standard & LanPaint (Kombi) | Bild + Maske + Text → Bild | 3 |

## Image Outpainting

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_9B_KV_FP8-Image-Outpaint-Custom-Ratio](Image%20Outpainting/FLUX2_Klein_9B_KV_FP8-Image-Outpaint-Custom-Ratio/README.md)<br>FLUX.2 Klein 9B · Bild erweitern (Outpainting) | Bild → Bild | 2 |

## Image Fusion

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [Krea2_Turbo_FP8-Three-Images-to-Image-Fusion](Image%20Fusion/Krea2_Turbo_FP8-Three-Images-to-Image-Fusion/README.md)<br>Krea 2 Turbo · drei Referenzen verschmelzen | Bild + Text → Bild | 1 |

## Image Upscaling

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [NMKD_Siax_4x+Bicubic-Image-Upscale](Image%20Upscaling/NMKD_Siax_4x%2BBicubic-Image-Upscale/README.md)<br>NMKD Siax 4× + Bicubic · Bild-Upscaling (Kombi) | Bild → Bild | 1 |
| [ZImage_Turbo_BF16+NMKD_Siax-Image-Tiled-Upscale](Image%20Upscaling/ZImage_Turbo_BF16%2BNMKD_Siax-Image-Tiled-Upscale/README.md)<br>Z-Image Turbo · Kachel-Upscale | Bild → Bild | 1 |

## Image Utilities

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [BiRefNet_V2+RMBG3_INT8-Background-Remover](Image%20Utilities/BiRefNet_V2%2BRMBG3_INT8-Background-Remover/README.md)<br>BiRefNet v2 + RMBG 3.0 (INT8) · Hintergrund entfernen (Kombi) | Bild + Text → Bild (RGBA) | 0 |
| [Image-Blend](Image%20Utilities/Image-Blend/README.md)<br>Bilder überblenden | Bild → Bild | 1 |
| [Image-Combiner](Image%20Utilities/Image-Combiner/README.md)<br>Image Combiner · RMBG-2.0 & BiRefNet v2 (Kombi) | Bild → Bild | 1 |
| [Image-Compare](Image%20Utilities/Image-Compare/README.md)<br>Bilder vergleichen | Bild → Vergleich | 1 |
| [Image-Filters](Image%20Utilities/Image-Filters/README.md)<br>Image Filters · Filterkette & Katalog (Kombi) | Bild → Bild | 1 |
| [Image-Scale](Image%20Utilities/Image-Scale/README.md)<br>Bild skalieren | Bild → Bilder | 1 |
| [Image-Stitch](Image%20Utilities/Image-Stitch/README.md)<br>Bilder aneinanderfügen | Bild → Bild | 1 |
| [Image-Transformation](Image%20Utilities/Image-Transformation/README.md)<br>Bild transformieren | Bild → Bild | 1 |
| [LaMa-Image+Mask-Object-Remover](Image%20Utilities/LaMa-Image%2BMask-Object-Remover/README.md)<br>LaMa · Objekt entfernen | Bild + Maske → Bild | 1 |
| [Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers](Image%20Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers/README.md)<br>Ming Image 0.2 Design-Layer (INT8) · Bild → RGBA-Ebenen & 2D-Rigging | Bild + Text → Ebenen (RGBA) | 0 |

## Text to Video

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [LTX25_22B_INT8-Text-to-Video](Text%20to%20Video/LTX25_22B_INT8-Text-to-Video/README.md)<br>LTX-2.5 22B (INT8) · Text → Video mit Ton | Text → Video + Audio | 1 |
| [WAN22_14B_FP8+LightX2V-Text-to-Video](Text%20to%20Video/WAN22_14B_FP8%2BLightX2V-Text-to-Video/README.md)<br>WAN 2.2 14B (FP8) · Text → Video | Text → Video | 1 |

## Text+Image to Video

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [LTX25_22B_INT8-Image-or-First+Last-Frame-to-Video](Text%2BImage%20to%20Video/LTX25_22B_INT8-Image-or-First%2BLast-Frame-to-Video/README.md)<br>LTX-2.5 22B (INT8) · Image-to-Video & First+Last-Frame (Kombi) | Bild + Text → Video + Audio | 1 |
| [WAN22_I2V_14B_FP8+LightX2V-Text+Image-to-Video](Text%2BImage%20to%20Video/WAN22_I2V_14B_FP8%2BLightX2V-Text%2BImage-to-Video/README.md)<br>WAN 2.2 I2V 14B (FP8) + LightX2V · Bild + Text → Video | Bild + Text → Video | 3 |
| [WAN22_TI2V_5B_FP16-Text+Image-to-Video](Text%2BImage%20to%20Video/WAN22_TI2V_5B_FP16-Text%2BImage-to-Video/README.md)<br>WAN 2.2 TI2V 5B (FP16) · Bild + Text → Video | Bild + Text → Video | 1 |

## Reference to Video

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [MiniMax_FastH3_INT8-Song+Lyrics-to-Music-Video](Reference%20to%20Video/MiniMax_FastH3_INT8-Song%2BLyrics-to-Music-Video/README.md)<br>MiniMax FastH3 · Song → Musikvideo (One-Click) | Song + Songtext + Text → Video | 1 |
| [MiniMax_H3_FL2VA_INT8-First+Last-Frame-to-Video](Reference%20to%20Video/MiniMax_H3_FL2VA_INT8-First%2BLast-Frame-to-Video/README.md)<br>MiniMax H3 FL2VA (INT8) · erstes + letztes Bild → Video mit Ton | Bild + Text → Video + Audio | 1 |
| [MiniMax_H3_Ref2VA_INT8-All-References-to-Video](Reference%20to%20Video/MiniMax_H3_Ref2VA_INT8-All-References-to-Video/README.md)<br>MiniMax H3 Ref2VA (INT8) · alle Referenzen → Video | Bild + Video + Audio + Text → Video + Audio | 1 |
| [MiniMax_H3_Ref2VA_INT8-Image+Audio-to-Video](Reference%20to%20Video/MiniMax_H3_Ref2VA_INT8-Image%2BAudio-to-Video/README.md)<br>MiniMax H3 Ref2VA (INT8) · Bild + Audio → sprechendes Video | Bild + Audio + Text → Video | 1 |
| [MiniMax_H3_Ref2VA_INT8-Image+Video-to-Video](Reference%20to%20Video/MiniMax_H3_Ref2VA_INT8-Image%2BVideo-to-Video/README.md)<br>MiniMax H3 Ref2VA (INT8) · Bild + Video → Video (Ton neu / Original) | Bild + Video + Text → Video + Audio | 1 |

## Audio to Video

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_4B_BF16+Gemma4_E4B-Audio-to-AudioReact-Video](Audio%20to%20Video/FLUX2_Klein_4B_BF16%2BGemma4_E4B-Audio-to-AudioReact-Video/README.md)<br>FLUX.2 Klein 4B + Gemma 4 · Audio → Audio-React-Video | Audio → Prompt + Video | 1 |
| [Pixaroma-Image+Audio-to-AudioReact-Video](Audio%20to%20Video/Pixaroma-Image%2BAudio-to-AudioReact-Video/README.md)<br>Pixaroma · Bild + Audio → Audio-React-Video | Bild + Audio → Video | 1 |

## Controlled Video

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [WAN22_Fun_Control_5B_BF16-Image+Control-Video-to-Video](Controlled%20Video/WAN22_Fun_Control_5B_BF16-Image%2BControl-Video-to-Video/README.md)<br>WAN 2.2 Fun Control 5B (BF16) · Referenzbild + Steuervideo → Video | Bild + Video + Text → Video | 1 |

## Character Animation

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [WAN21_SCAIL2_14B_FP8-Character-Animation+Replacement](Character%20Animation/WAN21_SCAIL2_14B_FP8-Character-Animation%2BReplacement/README.md)<br>WAN 2.1 SCAIL2 (FP8) · Animation, Replacement & DPO-Langvideo (Kombi) | Bild + Video + Text → Video | 1 |
| [WanAnimate2_14B_INT8-Image+Video-to-Video-Motion-Transfer](Character%20Animation/WanAnimate2_14B_INT8-Image%2BVideo-to-Video-Motion-Transfer/README.md)<br>Wan Animate 2 14B (INT8) · Bewegung auf Figur übertragen | Bild + Video + Text → Video | 1 |

## Talking Video

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [WAN21_InfiniteTalk_14B_FP8-Images+Voices-to-Talking-Video](Talking%20Video/WAN21_InfiniteTalk_14B_FP8-Images%2BVoices-to-Talking-Video/README.md)<br>WAN 2.1 InfiniteTalk 14B (FP8) · Bild + zwei Stimmen → Gespräch | Bild + Maske + Audio → Video | 1 |

## Video Upscaling

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [MiniMax_FastH3_INT8-Video-Upscale](Video%20Upscaling/MiniMax_FastH3_INT8-Video-Upscale/README.md)<br>MiniMax FastH3 (INT8) · Video-Upscale Latent & Ultimate-Kacheln (Kombi) | Video → Video | 1 |
| [RelayVSR_INT8-Video-Upscale-2x-4x](Video%20Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x/README.md)<br>RelayVSR (INT8) · Video-Upscale 2× & 4× (Kombi) | Video → Video | 0 |
| [SeedVR2_3B_INT8-Video-Upscale](Video%20Upscaling/SeedVR2_3B_INT8-Video-Upscale/README.md)<br>SeedVR2 3B (INT8) · Video-Upscale | Video → Video | 1 |
| [WAN22_T2V_14B_LowNoise_FP8-Video-Upscale](Video%20Upscaling/WAN22_T2V_14B_LowNoise_FP8-Video-Upscale/README.md)<br>WAN 2.2 T2V 14B Low-Noise (FP8) · Video-Upscale | Video → Video | 1 |

## Video to Audio

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [MMAudio_Large_FP32-Video-to-Audio](Video%20to%20Audio/MMAudio_Large_FP32-Video-to-Audio/README.md)<br>MMAudio Large (FP32) · Video → passender Ton | Video + Text → Audio + Video | 1 |

## Music Generation

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [ACE_Music_V1_Flash_INT8-Tags+Lyrics-to-Song](Music%20Generation/ACE_Music_V1_Flash_INT8-Tags%2BLyrics-to-Song/README.md)<br>ACE Music V1 Flash (INT8) · Tags + Lyrics → Song (Kombi) | Tags + Songtext → Song | 0 |
| [ACE_Step1_5_XL_SFT_BF16-Tags+Lyrics-to-Song](Music%20Generation/ACE_Step1_5_XL_SFT_BF16-Tags%2BLyrics-to-Song/README.md)<br>ACE-Step 1.5 XL SFT (BF16) · Direkt, Auto-Songwriter, LoRA & Referenz (Kombi) | Tags + Songtext → Song | 2 |
| [HeartMuLa_3B_HappyNewYear-Tags+Lyrics-to-Song](Music%20Generation/HeartMuLa_3B_HappyNewYear-Tags%2BLyrics-to-Song/README.md)<br>HeartMuLa 3B · Direkt & Auto-Songwriter (Gemma 4 / Qwen3.5) (Kombi) | Tags + Songtext → Song | 1 |
| [MiniMax_Music3_FP32-Tags+Lyrics-to-Song](Music%20Generation/MiniMax_Music3_FP32-Tags%2BLyrics-to-Song/README.md)<br>MiniMax Music 3 (FP32) · Beschreibung + Songtext → Song | Text + Songtext → Song | 1 |
| [StableAudio3_Medium_INT8-Text-or-Image-to-Audio](Music%20Generation/StableAudio3_Medium_INT8-Text-or-Image-to-Audio/README.md)<br>Stable Audio 3 Medium (INT8) · Text, Musik, SFX & Bild-zu-Musik (Kombi) | Text → Audio | 2 |
| [YuE2_3B_BF16+LoRA-PRIVATE-Tags+Lyrics-to-Song](Music%20Generation/YuE2_3B_BF16%2BLoRA-PRIVATE-Tags%2BLyrics-to-Song/README.md)<br>YuE2 3B (BF16) + Stil-LoRA · Song (privat) | Tags + Songtext → Song | 0 |
| [YuE2_3B_INT8-PRIVATE-Tags-ABC-Cover-to-Song](Music%20Generation/YuE2_3B_INT8-PRIVATE-Tags-ABC-Cover-to-Song/README.md)<br>YuE2 3B (INT8, Privat) · Tags, ABC-Noten & Cover-Song (Kombi) | Tags + Songtext → Song | 0 |

## Voice Design

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [MOSS_TTS_V1_5_BF16-Text+Voice-to-Speech](Voice%20Design/MOSS_TTS_V1_5_BF16-Text%2BVoice-to-Speech/README.md)<br>MOSS-TTS v1.5 (BF16) · Voice Clone & Sprach-Fortsetzung (Kombi) | Text + Audio → Sprache | 1 |
| [Qwen3_TTS_0_6B_Base+LoRA-Text-to-Speech-Live](Voice%20Design/Qwen3_TTS_0_6B_Base%2BLoRA-Text-to-Speech-Live/README.md)<br>Qwen3-TTS 0.6B + Voice-LoRA · Text → eigene Stimme (live) | Text → Sprache | 0 |
| [Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech](Voice%20Design/Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech/README.md)<br>Qwen3-TTS 1.7B Base · Voice Clone, Gespeicherte Stimme & Profil (Kombi) | Audio + Text → Sprache | 1 |
| [Qwen3_TTS_1_7B_Base_BF16-Voices+Script-to-Dialogue](Voice%20Design/Qwen3_TTS_1_7B_Base_BF16-Voices%2BScript-to-Dialogue/README.md)<br>Qwen3-TTS 1.7B Base (BF16) · Dialog mit gespeicherten Stimmen | Stimme + Text → Sprache | 1 |
| [Qwen3_TTS_1_7B_CustomVoice_BF16-Text-to-Speech](Voice%20Design/Qwen3_TTS_1_7B_CustomVoice_BF16-Text-to-Speech/README.md)<br>Qwen3-TTS 1.7B CustomVoice (BF16) · Text → Sprache mit fertiger Stimme | Text → Sprache | 2 |
| [Qwen3_TTS_1_7B_VoiceDesign_BF16-Description+Text-to-Speech](Voice%20Design/Qwen3_TTS_1_7B_VoiceDesign_BF16-Description%2BText-to-Speech/README.md)<br>Qwen3-TTS 1.7B VoiceDesign · Beschreibung → Sprache & Stimmprofil (Kombi) | Text → Sprache | 2 |
| [Qwen3_TTS_1_7B_VoiceDesign_BF16-Descriptions+Script-to-Dialogue](Voice%20Design/Qwen3_TTS_1_7B_VoiceDesign_BF16-Descriptions%2BScript-to-Dialogue/README.md)<br>Qwen3-TTS 1.7B VoiceDesign (BF16) · zwei beschriebene Stimmen → Dialog | Text → Sprache | 1 |
| [RVC_DirectML-Microphone-to-Voice-Swap-Live](Voice%20Design/RVC_DirectML-Microphone-to-Voice-Swap-Live/README.md)<br>RVC (DirectML) · Mikrofon → andere Stimme (live) | Mikrofon → Sprache | 0 |

## Vocal Separation

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [MelBandRoFormer_FP16-Song-to-Vocals+Instrumental](Vocal%20Separation/MelBandRoFormer_FP16-Song-to-Vocals%2BInstrumental/README.md)<br>MelBand-RoFormer (FP16) · Song → Gesang + Instrumental | Song → Audio | 1 |

## Audio to Image

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_4B_BF16+Gemma4_E4B-Audio-to-Image](Audio%20to%20Image/FLUX2_Klein_4B_BF16%2BGemma4_E4B-Audio-to-Image/README.md)<br>FLUX.2 Klein 4B + Gemma 4 · Audio → Bild | Audio → Prompt + Bild | 1 |

## Image to 3D-Mesh

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [Hunyuan3D_2_1_FP16-Image-to-Mesh](Image%20to%203D-Mesh/Hunyuan3D_2_1_FP16-Image-to-Mesh/README.md)<br>Hunyuan3D 2.1 (FP16) · Bild → 3D-Mesh | Bild → 3D-Modell | 1 |
| [Mira_Scene+TRELLIS2_INT8-Image-to-3D-Scene](Image%20to%203D-Mesh/Mira_Scene%2BTRELLIS2_INT8-Image-to-3D-Scene/README.md)<br>Mira-Scene + TRELLIS 2 (INT8) · 3D-Szene & Layout-Vorschau (Kombi) | Bild + Text → 3D-Szene | 1 |

## Game Development

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material](Game%20Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material/README.md)<br>Comfy Tatami + MiniMax H3 Image (INT8) · Nahtloses 2K-PBR-Material (Kombi) | Bild + Text → Textur | 0 |
| [FLUX2_Klein_4B_BF16-Text-to-PS1-Texture](Game%20Development/FLUX2_Klein_4B_BF16-Text-to-PS1-Texture/README.md)<br>FLUX.2 Klein 4B · Text → PS1-Textur | Text → Bild | 2 |
| [Hunyuan3D_2_1_FP16-Image-to-LowPoly-Mesh-Godot](Game%20Development/Hunyuan3D_2_1_FP16-Image-to-LowPoly-Mesh-Godot/README.md)<br>Hunyuan3D 2.1 (FP16) · Bild → Low-Poly-Meshes für Godot | Bild → 3D-Modell | 1 |
| [Pixal3D_INT8-Image-to-PBR-Mesh+Collision-Godot](Game%20Development/Pixal3D_INT8-Image-to-PBR-Mesh%2BCollision-Godot/README.md)<br>Pixal3D (INT8) · Basis- & PBR-Mesh + Collision für Godot (Kombi) | Bild → 3D-Modell | 1 |
| [Pixal3D_MultiView_INT8-4-Views-to-PBR-Mesh+Collision](Game%20Development/Pixal3D_MultiView_INT8-4-Views-to-PBR-Mesh%2BCollision/README.md)<br>Pixal3D MultiView (INT8) · vier Ansichten → PBR-Mesh + Kollision | Bilder → 3D-Modell | 1 |
| [TRELLIS2_INT8-Image-to-PBR-Mesh+Collision](Game%20Development/TRELLIS2_INT8-Image-to-PBR-Mesh%2BCollision/README.md)<br>TRELLIS 2 (INT8) · Basis- & PBR-Mesh + Collision (Kombi) | Bild → 3D-Modell | 1 |

## Pose & Depth

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [DepthAnything3_Large_FP32-Image-or-Video-to-Depth](Pose%20%26%20Depth/DepthAnything3_Large_FP32-Image-or-Video-to-Depth/README.md)<br>Depth Anything 3 Large · Einzelbild & Video → Tiefenkarte (Kombi) | Bild → Tiefenkarte | 1 |
| [SDPose_WholeBody_FP16-Image-or-Video-to-Pose](Pose%20%26%20Depth/SDPose_WholeBody_FP16-Image-or-Video-to-Pose/README.md)<br>SDPose WholeBody (FP16) · Einzelbild & Video → Pose (Kombi) | Bild → Pose | 1 |

## Prompt Enhancer

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [LLM_Gemma4_E4B_FP8-Multimodal-to-Prompt](Prompt%20Enhancer/LLM_Gemma4_E4B_FP8-Multimodal-to-Prompt/README.md)<br>Gemma 4 E4B (FP8) · Multimodal-Prompt-Studio (Text · Bild · Video · Audio) | Text → Prompt | 2 |
| [LLM_Qwen3_5_4B_BF16-Idea-to-MiniMax-H3-or-Music3-Prompt](Prompt%20Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-MiniMax-H3-or-Music3-Prompt/README.md)<br>Qwen3.5 4B (BF16) · MiniMax H3 & Music 3 Prompt-Generator (Kombi) | Text → Prompt | 1 |
| [LLM_Qwen3_5_4B_BF16-Text-or-Image-to-Prompt](Prompt%20Enhancer/LLM_Qwen3_5_4B_BF16-Text-or-Image-to-Prompt/README.md)<br>Qwen3.5 4B (BF16) · Text- oder Bild-zu-Prompt (Kombi) | Text → Prompt | 2 |
| [LLM_Qwen3_8_27B_IQ4_XS-Draft-to-Image-Prompt](Prompt%20Enhancer/LLM_Qwen3_8_27B_IQ4_XS-Draft-to-Image-Prompt/README.md)<br>Qwen3.8 27B (IQ4_XS) · Entwurf → fertiger Bild-Prompt | Text → Prompt | 5 |

## Prompt Tools

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [Pixaroma-Find-and-Replace+ZImage](Prompt%20Tools/Pixaroma-Find-and-Replace%2BZImage/README.md)<br>Pixaroma · Suchen/Ersetzen + Z-Image | Text → Bild | 1 |
| [Pixaroma-Prompt-Multi](Prompt%20Tools/Pixaroma-Prompt-Multi/README.md)<br>Pixaroma Prompt Multi · Liste & Warteschlange (Kombi) | Text → Text | 1 |
| [Pixaroma-Prompt-Pack](Prompt%20Tools/Pixaroma-Prompt-Pack/README.md)<br>Pixaroma Prompt Pack · Zeile & Absatz (Kombi) | Text → Text | 1 |
| [Pixaroma-Prompt-Stack](Prompt%20Tools/Pixaroma-Prompt-Stack/README.md)<br>Pixaroma · Prompt-Stapel | Text → Text | 1 |
| [Pixaroma-Read-Prompt-From-Image](Prompt%20Tools/Pixaroma-Read-Prompt-From-Image/README.md)<br>Pixaroma · Prompt aus PNG lesen | Bild → Text | 1 |
| [Pixaroma-Text-Overlay](Prompt%20Tools/Pixaroma-Text-Overlay/README.md)<br>Pixaroma · Text über Bild | Bild → Bild | 1 |
| [Pixaroma-XY-Plot+ZImage](Prompt%20Tools/Pixaroma-XY-Plot%2BZImage/README.md)<br>Pixaroma · XY-Plot + Z-Image | Text → Bild | 1 |

## Batch Processing

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [FLUX2_Klein_9B_KV_FP8-Folder-to-Images-Batch-Edit](Batch%20Processing/FLUX2_Klein_9B_KV_FP8-Folder-to-Images-Batch-Edit/README.md)<br>FLUX.2 Klein 9B · Ordner stapelweise bearbeiten | Ordner + Text → Bilder | 1 |
| [Folder-to-Cropped-Images](Batch%20Processing/Folder-to-Cropped-Images/README.md)<br>Ordner laden und zuschneiden | Ordner → Bilder | 1 |

## Live Avatar

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [LiveAvatar-02-RMBG-Transparency](Live%20Avatar/LiveAvatar-02-RMBG-Transparency/README.md)<br>Live Avatar 02 · RMBG · Avatar freistellen | Bild → Bild (RGBA) | 1 |
| [LiveAvatar-03-LivePortrait-Webcam-Spout-OBS](Live%20Avatar/LiveAvatar-03-LivePortrait-Webcam-Spout-OBS/README.md)<br>Live Avatar 03 · LivePortrait · Webcam → Spout/OBS | Bild + Webcam → Live-Video | 0 |
| [LiveAvatar-04-LivePortrait-Webcam-Spout-OBS+Qwen3TTS-Voice-LoRA](Live%20Avatar/LiveAvatar-04-LivePortrait-Webcam-Spout-OBS%2BQwen3TTS-Voice-LoRA/README.md)<br>Live Avatar 04 · LivePortrait + Qwen3-TTS-LoRA | Bild + Webcam + Text → Live-Video + Sprache | 0 |
| [LiveAvatar-05-LivePortrait-Continuous-Spout-OBS](Live%20Avatar/LiveAvatar-05-LivePortrait-Continuous-Spout-OBS/README.md)<br>Live Avatar 05 · LivePortrait dauerhaft → Spout/OBS | Bild + Webcam → Live-Video | 0 |
| [LiveAvatar-06-VRM-Full-Body-Hand-Face+Live-Mic](Live%20Avatar/LiveAvatar-06-VRM-Full-Body-Hand-Face%2BLive-Mic/README.md)<br>Live Avatar 06 · VRM-Ganzkörper mit Händen, Gesicht und Mikro | Webcam + Mikrofon → Live-Video | 0 |
| [LiveAvatar-07-AI-Webcam-Character-Swap-Experimental](Live%20Avatar/LiveAvatar-07-AI-Webcam-Character-Swap-Experimental/README.md)<br>Live Avatar 07 · SD1.5 LCM · Webcam → KI-Figur (experimentell) | Webcam + Bild → Live-Video | 0 |
| [LiveAvatar-08-Local-VRM-Texture-Creator-Realistic+Stylized](Live%20Avatar/LiveAvatar-08-Local-VRM-Texture-Creator-Realistic%2BStylized/README.md)<br>Live Avatar 08 · lokale VRM-Textur erstellen | Bild → Textur | 0 |
| [LiveAvatar-09-Meshy-AutoRig-to-VRM-Candidate-Optional-Cloud](Live%20Avatar/LiveAvatar-09-Meshy-AutoRig-to-VRM-Candidate-Optional-Cloud/README.md)<br>Live Avatar 09 · Meshy Auto-Rig → VRM (Cloud) | Bild → 3D-Modell | 0 |
| [LiveAvatar-11-AI-Webcam-Character-Swap-Cached-OpenPose](Live%20Avatar/LiveAvatar-11-AI-Webcam-Character-Swap-Cached-OpenPose/README.md)<br>Live Avatar 11 · Webcam → KI-Figur mit OpenPose-Cache | Webcam + Bild → Live-Video | 0 |
| [LiveAvatar-12-I-DirectML-Face-Clone-Bakeoff](Live%20Avatar/LiveAvatar-12-I-DirectML-Face-Clone-Bakeoff/README.md)<br>Live Avatar 12-I · DirectML-Gesichtsklon-Vergleich | – → Text | 0 |
| [LiveAvatar-12-II-LivePortrait-Quality-Mode](Live%20Avatar/LiveAvatar-12-II-LivePortrait-Quality-Mode/README.md)<br>Live Avatar 12-II · LivePortrait-Qualitätsmodus | Bild + Webcam → Live-Video | 0 |
| [LiveAvatar-12-III-Reliable-VRM-Mode](Live%20Avatar/LiveAvatar-12-III-Reliable-VRM-Mode/README.md)<br>Live Avatar 12-III · zuverlässiger VRM-Modus | Webcam → Live-Video | 0 |
| [LiveAvatar-13-Synthetic-Character-Sheet](Live%20Avatar/LiveAvatar-13-Synthetic-Character-Sheet/README.md)<br>Live Avatar 13 · Qwen Image Edit 2511 · Charakterblatt | Bild → Bilder | 1 |
| [LiveAvatar-14-Local-Hunyuan3D-Multiview-Mesh-Unrigged](Live%20Avatar/LiveAvatar-14-Local-Hunyuan3D-Multiview-Mesh-Unrigged/README.md)<br>Live Avatar 14 · Hunyuan3D · vier Ansichten → Mesh | Bilder → 3D-Modell | 1 |
| [LiveAvatar-15-Local-High-Realism-VRM](Live%20Avatar/LiveAvatar-15-Local-High-Realism-VRM/README.md)<br>Live Avatar 15 · Hunyuan3D · Ganzkörperfoto → Mesh | Bild → 3D-Modell | 1 |
| [LiveAvatar-16-Live-Face-Swap-DirectML-Spout-OBS](Live%20Avatar/LiveAvatar-16-Live-Face-Swap-DirectML-Spout-OBS/README.md)<br>Live Avatar 16 · Live-Face-Swap (DirectML) → Spout/OBS | Bild + Webcam → Live-Video | 0 |
| [LiveAvatar-17-Live-Person-Swap-Matting-Voice-DirectML-Spout-OBS](Live%20Avatar/LiveAvatar-17-Live-Person-Swap-Matting-Voice-DirectML-Spout-OBS/README.md)<br>Live Avatar 17 · Live-Person-Swap + Stimme | Bild + Webcam + Mikrofon → Live-Video | 0 |

## LoRA Generation

| Workflow | Eingabe → Ausgabe | Beispiele |
|---|---|---:|
| [ACE_Step1_5_XL_SFT_BF16-Songs-to-Voice-LoRA](LoRA%20Generation/ACE_Step1_5_XL_SFT_BF16-Songs-to-Voice-LoRA/README.md)<br>ACE-Step 1.5 XL SFT (BF16) · Songs → Stimmen-LoRA | Songs → LoRA | 0 |
| [FLUX2_Klein_Base_4B_BF16-Images-to-LoRA](LoRA%20Generation/FLUX2_Klein_Base_4B_BF16-Images-to-LoRA/README.md)<br>FLUX.2 Klein Base 4B (BF16) · Bilder → LoRA | Bilder → LoRA | 0 |
| [Qwen3_TTS_0_6B_Base-Recordings-to-Voice-LoRA](LoRA%20Generation/Qwen3_TTS_0_6B_Base-Recordings-to-Voice-LoRA/README.md)<br>Qwen3-TTS 0.6B · Aufnahmen → Stimmen-LoRA | Audio → LoRA | 0 |
| [YuE2_3B_BF16-PRIVATE-Songs-to-Style-LoRA](LoRA%20Generation/YuE2_3B_BF16-PRIVATE-Songs-to-Style-LoRA/README.md)<br>YuE2 3B (BF16) · Songs → Stil-LoRA (privat) | Songs → LoRA | 0 |
| [ZImage_Base_BF16-Images-to-LoRA](LoRA%20Generation/ZImage_Base_BF16-Images-to-LoRA/README.md)<br>Z-Image Base (BF16) · Bilder → LoRA | Bilder → LoRA | 0 |
