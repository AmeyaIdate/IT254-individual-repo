[it254_individual_readme (1).md](https://github.com/user-attachments/files/35823349/it254_individual_readme.1.md)
# IT 254 Individual Project README — Automated Waste Sorter (`IT254-5Guys-proj`)

This document outlines my individual engineering contributions to the **IT 254 Automated Waste Sorter** project on a **Raspberry Pi 5**. My work focused on establishing the remote development infrastructure over Tailscale, building and debugging the core Python/Liquid AI vision and servo-control pipeline (`/opt/waste-sorter/`), diagnosing cloud API limitations to bridge the project to local on-device inference, and testing/patching the live `pi-camera-studio` classification dashboard.

---

## 1. Summary of My Individual Contributions

* **Remote Pi 5 & GitHub Infrastructure:** Initialized the `IT254-5Guys-proj` repository, configured Tailscale SSH access to the Raspberry Pi 5, and secured repository cloning using an isolated Ed25519 GitHub Deploy Key so no personal credentials were exposed on the shared device.
* **Python Environment & Secret Management:** Provisioned `/opt/waste-sorter/` with a PEP 668-compliant Python 3.13 virtual environment (`--system-site-packages`), installed the computer vision and GPIO stack, and enforced secret hygiene using `.gitignore` and `.env` templates.
* **Core Vision & Hardware Pipeline (`waste_sorter.py`):** Built a resilient Python pipeline integrating OpenCV frame preprocessing, Liquid AI (`lfm3-vl-2b`) structured JSON classification, GPIO 18 servo diverter actuation (`gpiozero` + `rpi-lgpio`), and headless simulation fallbacks.
* **API Diagnostics & Bridge to Local Edge AI:** Diagnosed a `404` routing issue on the hosted Liquid AI endpoint, which—combined with our \$2.00 project budget—directly motivated pivoting to local `llama.cpp` inference (`LFM2.5-VL-450M`) inside `~/pi-camera-studio`.
* **Live Testing, Label-Swap Patching & Rollback:** Tested physical waste items against the live local model, implemented a reversible `SWAP_TRASH_LABELS=1` post-processing fix in `trash_detection.py`, evaluated custom sorting rules (`E-WASTE`), and managed a clean rollback to the stable demo build.

---

## 2. How My Work Bridges Both Phases of the Project

The system evolved from a headless CLI/hardware prototype into a live local web dashboard:

1. **Phase 1 — Foundation & Prototype (`/opt/waste-sorter/waste_sorter.py`):**
   * Proved out the remote Tailscale workflow, OpenCV `512x512` JPEG frame downscaling, base64 encoding, structured JSON prompting, and GPIO 18 servo actuation (`recycling`, `landfill`, `compost`).
   * Built automatic fallbacks so the script runs cleanly even when a physical camera or servo is not wired up (generating a synthetic plastic bottle test frame and logging simulated servo angles).
2. **Phase 2 — Live Edge Dashboard (`~/pi-camera-studio`):**
   * Replaced the hosted cloud API with Liquid AI's quantized **`LFM2.5-VL-450M`** running locally on the Pi 5 via `llama.cpp`, eliminating API costs and network latency.
   * Paired the local inference backend (`trash_detection.py`) with a live FFmpeg camera stream (`app.py`) and Piper text-to-speech playback through a USB speaker.

```
[Phase 1: /opt/waste-sorter/]                   [Phase 2: ~/pi-camera-studio/]
Tailscale + Deploy Key + Python venv   ──────►  Shared Pi 5 Infrastructure
OpenCV Resize + JSON Schema Design     ──────►  Local LFM2.5-VL-450M (llama.cpp)
Hosted API 404 Diagnosis ($2 Budget)   ──────►  100% On-Device Edge Inference
GPIO 18 Servo & Simulation Fallbacks   ──────►  Web Dashboard + Piper TTS + Label Patch
```

---

## 3. Testing, Troubleshooting & Bug-Fix Log

A major part of my individual work involved diagnosing and resolving real-world hardware, networking, and model issues on the Raspberry Pi 5:

| Issue Encountered | Root Cause | Resolution |
| :--- | :--- | :--- |
| **SSH `Permission denied (publickey,password)`** | Default `ssh <IP>` attempted login with local macOS (`ameyaidate`) or `pi` usernames that did not exist on the Pi. | Identified and connected via the Pi's configured `fiveguys` account over Tailscale (`fiveguys@100.75.141.48`). |
| **Private Repo Auth on Shared Pi** | Cloning via HTTPS prompted for personal GitHub credentials, creating a security risk on a shared machine. | Backed out of HTTPS, generated a repo-scoped Ed25519 SSH deploy key (`~/.ssh/waste_sorter_deploy`), configured `~/.ssh/config`, and cloned via SSH. |
| **OpenCV `AttributeError: 'Mat' has no attribute 'zeros'`** | Initial synthetic test-frame code in `waste_sorter.py` used C++-style `cv2.Mat.zeros(...)`, which is invalid in `opencv-python`. | Replaced with NumPy array initialization (`np.zeros` / `np.full(..., dtype=np.uint8)`), resolving the crash. |
| **Hosted Liquid AI `404` Error** | Requests to `https://api.liquid.ai/v1/models` returned HTTP `404`. | Ran `curl` diagnostics and confirmed the URL returned Next.js HTML for `console.liquid.ai` instead of an API gateway—validating the shift to local `llama.cpp` inference. |
| **Headless Hardware & PWM Warnings** | Running `waste_sorter.py` without a connected camera or servo caused runtime failures and `PWMSoftwareFallback` warnings. | Added `try/except` hardware detection around `gpiozero.Servo` (`LGPIOFactory`) and `cv2.VideoCapture(0)` with synthetic frame and simulated servo fallbacks. |
| **Inverted `TRASH` / `RECYCLE` Predictions** | Live object testing showed `LFM2.5-VL-450M` consistently flipping recyclable and trash items. | Patched `trash_detection.py` (saving a `.before-label-fix` backup) to add the `SWAP_TRASH_LABELS=1` toggle, flipping `TRASH`/`RECYCLE` post-inference while leaving `UNSURE` intact. |
| **Custom Rules / `E-WASTE` Prompt Rollback** | Tested custom rules on physical items (clean paper, plastic water bottle, chip bag, Sour Patch bag/candy, golf club, headphones) with `SWAP_TRASH_LABELS=0`. | Rolled back cleanly to the previous stable `pi-camera-studio` build running `SWAP_TRASH_LABELS=1` to preserve reliable demo behavior. |

---

## 4. Key Files I Built & Maintained

* **`waste_sorter.py`** — Standalone OpenCV + Liquid AI + GPIO 18 servo pipeline supporting single-pass, `--image <path>`, and continuous `--loop` modes, with full headless simulation fallbacks.
* **`apply_label_swap_patch.py`** — Automated Python patch script that safely injects the `SWAP_TRASH_LABELS` post-processing switch into `trash_detection.py` while creating a `.before-label-fix` backup.
* **`requirements.txt`** — Python dependencies (`openai`, `pillow`, `opencv-python`, `numpy`, `python-dotenv`, `gpiozero`, `rpi-lgpio`).
* **`.env.example` & `.gitignore`** — Safe credential template and Git ignore rules to ensure API keys, virtual environments, and test images are never committed.

---

## 5. Quickstart Commands

### Running the Standalone Prototype (`/opt/waste-sorter`)
```bash
cd /opt/waste-sorter
source venv/bin/activate

# Single pass (uses camera or falls back to synthetic bottle frame)
python waste_sorter.py

# Classify a specific image file
python waste_sorter.py --image sample.jpg

# Continuous 5-second sorting loop
python waste_sorter.py --loop
```

### Running the Live Dashboard (`~/pi-camera-studio`)
```bash
# With the local llama.cpp AI server running in Terminal 1:
cd ~/pi-camera-studio

# Start dashboard with the label-reversal fix enabled
SWAP_TRASH_LABELS=1 python3 app.py

# Or run with raw model output
SWAP_TRASH_LABELS=0 python3 app.py
```

---

## 6. Known Limitations & Next Steps

* **Post-Processing vs. Retraining:** `SWAP_TRASH_LABELS=1` corrects inverted outputs after inference; it does not retrain `LFM2.5-VL-450M`. Future work should refine the system prompt to remove the need for the swap flag.
* **Physical Servo Integration:** Wire the GPIO 18 servo diverter logic from `waste_sorter.py` directly into `app.py` so clicking **Analyze frame** physically actuates the sorting chute.
