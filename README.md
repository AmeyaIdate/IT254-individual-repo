[it254_individual_readme.md](https://github.com/user-attachments/files/35751773/it254_individual_readme.md)
# IT 254 Automated Waste Sorter (`IT254-5Guys-proj`)

An edge-AI waste classification and sorting system built on a **Raspberry Pi 5** using **Liquid AI** vision-language models. This document details the full engineering lifecycle of the project—bridging the initial cloud-API/servo prototype with the final locally hosted web dashboard, outlining the 3-team division of labor, and logging all real-world testing, troubleshooting, and bug fixes.

---

## 1. Project Overview & Architecture Evolution (The Bridge)

Designed under a strict **$2.00 project budget**, the goal of `IT254-5Guys-proj` is to visually inspect waste items and classify them into actionable disposal categories (`TRASH`, `RECYCLE`, or `UNSURE`) using a Raspberry Pi 5.

The project evolved across two distinct phases that directly informed one another:

### Phase 1: Infrastructure & Headless Prototype (`/opt/waste-sorter/`)
* **Objective:** Establish secure remote collaboration for 5 group members, standardize the Python 3.13 environment, prove out OpenCV image preprocessing, validate structured JSON output from Liquid AI (`lfm3-vl-2b`), and build GPIO 18 servo diverter control (`gpiozero` + `rpi-lgpio`).
* **Deliverable:** A self-contained, resilient CLI pipeline (`waste_sorter.py`) with automatic camera and GPIO simulation fallbacks so teammates could test logic without physical hardware attached.

### Phase 2: Live Edge Dashboard (`~/pi-camera-studio`)
* **Objective:** Move AI inference **100% on-device** to eliminate API costs and network latency, and replace terminal-only execution with an interactive web interface and audio feedback for live demos.
* **Deliverable:** A dual-process Raspberry Pi 5 application pairing Liquid AI's lightweight **`LFM2.5-VL-450M`** model (running locally via `llama.cpp`) with a live FFmpeg camera streaming dashboard (`app.py`) and Piper text-to-speech playback through a USB speaker.

### Why the Pivot Happened (The Engineering Bridge)
1. **Zero Ongoing API Cost & `404` Gateway Wall:** During Phase 1 testing, diagnostic `curl` probes revealed that the hosted endpoint (`api.liquid.ai/v1/models`) routed to the Next.js web console rather than an inference gateway. Transitioning to a quantized local model (`LFM2.5-VL-450M` on `llama.cpp`) bypassed cloud routing issues entirely and kept the project within its $2.00 budget.
2. **Demo Usability:** While `waste_sorter.py` validated the core preprocessing, JSON schema, and actuator logic, wrapping the vision pipeline in a browser-based dashboard (`pi-camera-studio`) allowed multiple viewers on laptops and phones to watch the live feed, trigger classifications on demand, inspect the exact analyzed snapshot, and hear results spoken aloud.

---

## 2. How the System Runs Today (End-to-End Architecture)

Two concurrent services run on the Raspberry Pi 5: the **local `llama.cpp` AI server** and the **Python camera/website server (`app.py`)**. Video streams continuously while AI inference runs on demand.

```text
[USB Camera] ──► [FFmpeg Stream] ──► [Python Web Server (app.py)] ──► [Up to 6 Live Viewers]
                                                 │
                                     (User clicks "Analyze frame")
                                                 │
                                                 ▼
                                   [Snapshot Capture & Resize]
                                                 │
                                                 ▼
                           [Local llama.cpp Server (LFM2.5-VL-450M)]
                                                 │
                                                 ▼
                       [trash_detection.py: Parse JSON + Label Toggle]
                                                 │
                         ┌───────────────────────┴───────────────────────┐
                         ▼                                               ▼
         [Web Dashboard Results Panel]                     [Piper TTS ──► USB Speaker]
       (Object, Classification, Reason)                      ("Read result aloud")
```

### Step-by-Step Execution Flow
1. **Live Video Capture:** FFmpeg captures video from the USB camera and feeds the Python server, which broadcasts the stream to up to six simultaneous viewers.
2. **On-Demand Trigger:** A user clicks **Analyze frame** in the web dashboard (desktop or mobile).
3. **Frame Preprocessing:** The backend grabs a single current frame and downscales it to keep local inference fast.
4. **Local Vision Inference:** The resized snapshot is sent to the local Liquid AI (`LFM2.5-VL-450M`) server, which returns a structured response containing `object`, `classification`, and `reason`.
5. **Post-Processing & Display:** `trash_detection.py` cleans the output (applying the `SWAP_TRASH_LABELS` correction if enabled) and displays the verdict alongside the exact snapshot analyzed.
6. **Audio Feedback:** Users can click **Read result aloud** (or type custom messages) to synthesize speech via Piper TTS and play it through the Pi's USB speaker.

---

## 3. Team Roles & Responsibilities (3-Team Split)

To organize development and presentation, the project is divided into three functional leads:

| Team | Role & Focus | What They Accomplished |
| :--- | :--- | :--- |
| **1. AI Model Lead** | Deployed Liquid AI's `LFM2.5-VL-450M` model and vision projector on `llama.cpp`; designed sorting prompts and validated physical test items. | Connected a pretrained vision-language model to the waste-sorting task without training from scratch, returning structured `object`, `TRASH`/`RECYCLE`/`UNSURE`, and `reason` outputs. |
| **2. Website & UI Lead** | Built the web dashboard, live camera player, fullscreen/data-saver controls, snapshot viewer, results panel, speech box, and mobile layout. | Transformed terminal-based scripts into an accessible, multi-device web dashboard that shows analysis progress and pairs every verdict with its exact captured frame. |
| **3. Hardware & Backend Lead** | Configured Pi 5 networking/hardware, USB camera + FFmpeg streaming, backend frame resizing, Piper TTS + USB speaker routing, and GPIO 18 servo prototyping. | Integrated all physical devices and software layers—handling multi-viewer video streaming, background model requests, audio playback, and actuator fail-safes. |

---

## 4. Infrastructure, Networking & Security Setup

* **Tailscale Overlay Network:** All 5 group members connect to the Raspberry Pi 5 securely over Tailscale (`fiveguys@<PI_TAILSCALE_IP>`) for SSH administration, SCP file transfers, and remote dashboard access without router port forwarding.
* **GitHub Deploy Key (Credential Hygiene):** To avoid storing personal GitHub passwords or Personal Access Tokens on a shared machine, an isolated Ed25519 SSH deploy key (`~/.ssh/waste_sorter_deploy`) was generated on the Pi and scoped strictly to `IT254-5Guys-proj` via `~/.ssh/config`.
* **Environment & Secret Isolation:** API keys and local settings are excluded from version control via `.gitignore` and managed through local `.env` files (mode `600`) using `.env.example` as a safe template.
* **PEP 668 Virtual Environment:** The Phase 1 Python environment was provisioned with `python3 -m venv --system-site-packages venv` so pip-installed libraries (`openai`, `opencv-python`, `gpiozero`, `rpi-lgpio`, `python-dotenv`, `pillow`, `numpy`) coexist cleanly with system-compiled `libcamera` packages.

---

## 5. Engineering Log: Testing, Troubleshooting & Bug Fixes

### Infrastructure & Phase 1 Prototype Fixes
1. **SSH Login Mismatch (`Permission denied (publickey,password)`):**
   * *Cause:* Running `ssh <IP>` defaulted to local macOS usernames (`ameyaidate`) or `pi`, neither of which existed on the imaged Pi.
   * *Fix:* Authenticated using the Pi's provisioned `fiveguys` account over Tailscale.
2. **Private Repository Authentication Without Exposing Personal Credentials:**
   * *Cause:* Cloning over HTTPS prompted for a GitHub username/password on a shared device.
   * *Fix:* Canceled the HTTPS prompt (`Ctrl+C`), generated a repository-scoped Ed25519 deploy key on the Pi, registered it in GitHub Deploy Keys, and cloned over SSH (`git@github.com:AmeyaIdate/IT254-5Guys-proj.git`).
3. **OpenCV Matrix Instantiation Crash (`AttributeError: type object 'Mat' has no attribute 'zeros'`):**
   * *Cause:* Initial synthetic test-frame code in `waste_sorter.py` used C++-style `cv2.Mat.zeros(...)`, which does not exist in Python's `opencv-python` bindings.
   * *Fix:* Replaced it with NumPy array initialization (`np.full` / `np.zeros(..., dtype=np.uint8)`), resolving the crash.
4. **Hosted Liquid AI `404` Endpoint Diagnosis:**
   * *Cause:* API calls to `https://api.liquid.ai/v1` returned HTTP `404`.
   * *Fix:* Used `curl` to inspect the raw response, which revealed Next.js HTML for `console.liquid.ai` rather than an inference API. This directly motivated moving to local `llama.cpp` inference on the Pi 5.
5. **Headless Hardware Fallbacks:**
   * *Cause:* Running `waste_sorter.py` without a wired camera or servo caused runtime errors or software PWM warnings.
   * *Fix:* Wrapped `gpiozero.Servo` (`LGPIOFactory`) and `cv2.VideoCapture(0)` in graceful fallback handlers that log simulated servo angles and generate a synthetic plastic bottle test frame when hardware is absent.

### Phase 2 Live Dashboard Testing & Label-Reversal Fixes
6. **Inverted `TRASH` / `RECYCLE` Predictions:**
   * *Cause:* During live physical testing, the local `LFM2.5-VL-450M` model consistently inverted recyclable and trash items.
   * *Fix:* Patched `trash_detection.py` (automatically saving a `trash_detection.py.before-label-fix` backup) to introduce an environment-controlled post-processing switch (`SWAP_TRASH_LABELS=1`). When enabled, `TRASH` and `RECYCLE` are swapped after inference while `UNSURE` remains untouched, preserving `raw_classification` and `raw_reason` for debugging.
7. **Custom Sorting Rules / `E-WASTE` Iteration & Rollback:**
   * *Test Items Evaluated:* Clean paper (`RECYCLE`), empty plastic water bottle (`RECYCLE`), chip bag/wrapper (`TRASH`), Sour Patch bag & loose candy/food (`TRASH`), golf club (`TRASH`), and headphones (`E-WASTE`).
   * *Outcome:* After deploying a prompt update with these custom rules and disabling the swap flag (`SWAP_TRASH_LABELS=0`), the team opted to roll back to the previous stable build (`pi-camera-studio.zip`) running with `SWAP_TRASH_LABELS=1` to maintain predictable demo behavior.

---

## 6. Repository Structure, Quickstart & Future Work

### Key Files Across Both Phases
* **Phase 1 Prototype (`/opt/waste-sorter/` & GitHub Repo):**
  * `waste_sorter.py` — Standalone OpenCV + Liquid AI + GPIO 18 servo pipeline (`--image` and `--loop` modes).
  * `requirements.txt` — Python dependencies for the standalone pipeline.
  * `.env.example` — Credential template (`LIQUID_API_KEY`, `LIQUID_BASE_URL`).
  * `.gitignore` — Ignores `.env`, `venv/`, `__pycache__/`, logs, and test images.
* **Phase 2 Live Dashboard (`~/pi-camera-studio/`):**
  * `app.py` — Web server, FFmpeg camera stream manager, and Piper TTS audio controller.
  * `trash_detection.py` — Local `llama.cpp` client, JSON parser, and `SWAP_TRASH_LABELS` post-processing logic.

### Quickstart Commands

**Running the Live Dashboard (`~/pi-camera-studio`):**
```bash
# Keep the local llama.cpp AI server running in Terminal 1.
# In Terminal 2, start the web dashboard with the label-reversal fix enabled:
cd ~/pi-camera-studio
SWAP_TRASH_LABELS=1 python3 app.py

# To disable the label reversal and use raw model output:
SWAP_TRASH_LABELS=0 python3 app.py
```

**Running the Standalone Servo/CLI Prototype (`/opt/waste-sorter`):**
```bash
cd /opt/waste-sorter
source venv/bin/activate

# Single pass (camera or synthetic bottle fallback)
python waste_sorter.py

# Classify a specific image file
python waste_sorter.py --image sample.jpg

# Continuous 5-second sorting loop
python waste_sorter.py --loop
```

### Known Limitations & Next Steps
* **Post-Processing vs. Retraining:** `SWAP_TRASH_LABELS=1` is a temporary output-mapping correction; it does not retrain `LFM2.5-VL-450M` or improve underlying object recognition.
* **Hardware Unification:** Wire the GPIO 18 servo diverter logic from `waste_sorter.py` directly into `app.py` so clicking **Analyze frame** physically actuates the sorting chute.
* **Prompt & Category Expansion:** Refine the local system prompt to eliminate the need for `SWAP_TRASH_LABELS=1` and re-introduce `E-WASTE` and `COMPOST` categories once validated against test items.
