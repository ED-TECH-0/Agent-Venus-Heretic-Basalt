# From a 111 GB phone download to a 26.49 GB Basalt model

Our goal was to run the Heretic Max derivative of Agent-Venus on an RTX 5050 Laptop GPU with 8 GB VRAM. The laptop also had an Intel Core i5-13420H, 16 GB RAM and NVMe storage. A POCO X6 Pro with 512 GB storage held the [T1BS BF16 GGUF](https://huggingface.co/T1BS/Agent-Venus-35BA3B-Heretic-max-GGUF). This was a conversion of pretrained weights. The training work belongs to the upstream projects.

## Reading the source in pieces

The original file occupied 111,092,612,512 bytes. Termux served it over SSH through the phone hotspot. On the laptop, a Python reader parsed the GGUF tensor index, combined adjacent ranges and requested them by byte offset and length using dd. The reader could resume partially received ranges. The laptop still received the source data over Wi-Fi, but it did not need room for a second complete BF16 model.

We buffered layers on the SSD, read each layer into RAM, and removed its temporary raw copy after encoding. The converter also processed embeddings and other shared tensors separately.

```mermaid
flowchart LR
  A[BF16 on phone] -->|SSH byte ranges| B[Layer buffer]
  B --> C[CPU preparation]
  C --> D[CUDA trellis search]
  D --> E[Compressed experts]
  E --> F[Basalt pack]
  G[Shared weights and embeddings] --> F
  H[Qwen4 drafting and vision components] --> F
```

## Compressing 10,240 experts

The language model has 40 layers with 256 routed experts per layer. Each expert has gate, up and down matrices. The converter processed 30,720 such matrices. The router selects eight routed experts per layer for each token, alongside shared computation.

We calculated scales, randomized signs and applied 128-wide Hadamard transforms. A custom CUDA kernel searched the STQ PAIR1 trellis for a compressed representation. Python called the compiled library and serialized the results in the layout expected by Basalt.

A RAM buffer kept up to 32 experts in preparation while the GPU worked and another worker packed the last result. Together with the kernel changes, this reduced observed conversion time from roughly 3.05 to 1.32 seconds per expert during the run. The conversion took about five hours. Those timings depend on the competing GPU load.

| Component | Storage |
|---|---|
| Routed experts | Uniform STQ PAIR1 at 2.5 bits per weight |
| Dense projections and output head | INT8 |
| Hyper-connections | FP8 |
| Token embeddings | Q8_0 |
| Per-layer embedding table | IQ4_NL |

The routed expert data went from about 64.42 GB to 10.22 GB. The final file mixes several precisions. No activation-based calibration or adaptive bit allocation was performed. Sampled reconstruction checks quantified numerical similarity only. We did not run the original BF16 model through the same evaluation, so quality retention is unknown.

## Assembling the release

The T1BS source file lacked the draft and vision weights needed for this pack. We used the [Qwen4 community release](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt) for its tokenizer, MTP and DFlash2 drafting components, vision encoder, projector and vision vocabulary. The language weights come from Venus Heretic. Tokenizer and vision behavior may differ from the original release.

The initial text pack occupied 25.57 GB. Adding vision brought the final pack to 26,487,388,219 bytes, about 76.2% smaller than the source. We verified section hashes, ran generation and image checks, and published the model on Hugging Face. The [SHA-256 file](../SHA256SUMS) identifies this exact release.

## How it runs on 8 GB

Basalt keeps active tensors and a cache of experts in VRAM. Pinned host RAM holds more experts when available, and the engine accesses the rest from NVMe. The launcher uses direct SSD reads for the large embedding table. Other GPU applications reduce space for experts and can materially affect performance.

MTP proposes tokens for the main model to verify. It gave the best throughput in our short tests. The long profile uses NVFP4 KV storage and elastic allocation, trading space in the expert cache for more context. A 400,057-token prompt took about 245 seconds to read and generated 256 tokens at 37 tokens/s. The model recovered one planted code. See the [measured results](../venus-400k.csv).

## What this repository reproduces

The [launcher](../run-venus.sh) and [tests](../benchmarks/README.md) support inference and evaluation of the published pack. This guide describes the original conversion. The device-specific conversion workspace, SSH configuration and original weights are excluded. See the [model card and provenance](../README.md) and [notices](../NOTICE) for source credits and limitations.
