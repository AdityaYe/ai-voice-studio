# AI Voice Studio

AI Voice Studio is a full-stack voiceover and subtitle processing application that integrates local Text-to-Speech and translation models into a complete dubbing workflow.

The application allows users to upload subtitle files, translate subtitle segments, generate speech using different TTS engines, review generated audio at the segment level, and combine generated segments into a final synchronized audio file.

The project focuses on building the application, backend processing, and orchestration workflow around existing AI models rather than training custom machine learning models.

## Features

- Upload and parse SRT and VTT subtitle files
- Translate subtitle segments using NLLB-200 or local Ollama models
- Generate speech using VibeVoice and Qwen3-TTS
- Support multiple TTS engines through a shared provider architecture
- Generate audio for individual subtitle segments
- Review and regenerate specific audio segments
- Group subtitle segments using punctuation
- Align generated speech with subtitle timestamps
- Export combined WAV or MP3 audio
- Create multi-speaker voiceovers from scripts
- Assign voices to individual speakers
- Store voiceover jobs and generation progress
- Manage reusable reference voices
- Display generation progress using Server-Sent Events
- Select CUDA, Apple MPS, or CPU execution based on available hardware

## Tech Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Vitest
- React Testing Library

### Backend

- Python
- FastAPI
- Pydantic
- SQLite
- REST APIs
- Asynchronous task processing

### AI and Audio Integration

- VibeVoice
- Qwen3-TTS
- NLLB-200
- Ollama
- FFmpeg
- SoX

## Application Workflow

### Subtitle Workflow

1. Upload an SRT or VTT subtitle file.
2. Parse the subtitle file into timed segments.
3. Optionally group subtitle segments using punctuation.
4. Translate subtitle segments using the selected translation engine.
5. Select a TTS model and voice.
6. Generate audio for subtitle segments.
7. Review or regenerate individual segments.
8. Align generated audio using subtitle timestamps.
9. Export the final WAV or MP3 voiceover.

### Script Workflow

1. Enter a script containing speaker labels.
2. Parse the script into speaker and dialogue entries.
3. Assign voices to individual speakers.
4. Select a supported TTS model.
5. Generate speech for each script line.
6. Combine the generated audio into the final output.

## Architecture

The application uses a React frontend and FastAPI backend.

```text
React Frontend
      |
      | REST API / Server-Sent Events
      |
FastAPI Backend
      |
      +-- API Routers
      |
      +-- Subtitle and Script Parser
      |
      +-- Translation Engine
      |
      +-- TTS Provider Layer
      |       |
      |       +-- VibeVoice Provider
      |       |
      |       +-- Qwen3-TTS Provider
      |
      +-- Background Task Queue
      |
      +-- Audio Alignment
      |
      +-- SQLite Persistence
```

### Multi-Model TTS Provider

The backend uses a provider-based architecture for speech generation.

A shared TTS provider interface defines the speech generation operations used by the application. VibeVoice and Qwen3-TTS are handled through separate provider implementations.

`MultiModelProvider` acts as the orchestration layer and routes generation requests to the appropriate provider based on the selected model.

Providers are initialized when required and maintained by execution device. This allows the application to manage separate model instances for CPU or GPU execution.

The provider layer also keeps model-specific generation logic separated from the rest of the application workflow.

### Background Task Processing

Audio generation can be a long-running operation, especially when processing large subtitle files or running TTS models locally.

Generation requests are handled through a background task queue. Tasks are added to the queue and processed by a worker started with the FastAPI application.

The frontend receives task progress through Server-Sent Events. This allows generation progress, task state, and processing logs to update while the generation task is running.

### Translation Workflow

The application supports two translation paths.

NLLB-200 is used as an internal offline translation engine for supported language pairs.

Local Ollama models can also be used for prompt-based translation.

Subtitle segments can be translated in batches. The translated text is merged back into the existing subtitle segment structure while preserving timing information and the original text.

### Job Persistence

Voiceover jobs are stored using SQLite.

Each job can store:

- Original subtitle filename
- Original subtitle segments
- Modified or translated segments
- Selected voice
- Selected TTS model
- Generation language
- Grouping configuration
- Job notes
- Job status
- Generated audio reference
- Creation and update timestamps

This allows voiceover workflows to be saved and retrieved through the job archive.

### Subtitle and Script Parsing

SRT and VTT subtitle files are converted into a shared subtitle segment structure containing:

- Segment index
- Start timestamp
- End timestamp
- Subtitle text

The application can also parse scripts containing speaker labels and dialogue.

For example:

```text
Speaker 1: Welcome to the demonstration.
Speaker 2: This script uses multiple voices.
```

The parser converts these lines into speaker and dialogue entries that can be processed by the TTS workflow.

### Subtitle Grouping

Subtitle files often split a sentence across multiple subtitle segments.

The application can group consecutive subtitle segments until sentence-ending punctuation is detected.

The grouped segment keeps the start time of the first subtitle and the end time of the last subtitle in the group.

This provides larger text segments for speech generation while preserving the overall subtitle timing range.

### Audio Alignment

Generated audio segments are associated with subtitle timing information.

The alignment layer places each generated segment according to its subtitle start and end timestamps.

The generated segments are then combined into a final audio output.

The final output can be exported as WAV or MP3.

### Job Archive

Generated voiceover jobs can be stored and retrieved through the job archive.

The archive allows the application to preserve subtitle data, translated segments, model selection, voice selection, and generation status.

Existing jobs can be reopened and used to continue the voiceover workflow.

## Project Structure

```text
ai-voice-studio/
├── backend/
│   ├── api/
│   │   └── routers/
│   │       ├── generation.py
│   │       ├── jobs.py
│   │       ├── system.py
│   │       ├── tasks.py
│   │       ├── translation.py
│   │       └── voices.py
│   │
│   ├── core/
│   │   ├── tts/
│   │   │   ├── base.py
│   │   │   ├── qwen_provider.py
│   │   │   └── vibe_provider.py
│   │   ├── aligner.py
│   │   ├── audio_storage.py
│   │   ├── config.py
│   │   ├── device_utils.py
│   │   ├── gpu_manager.py
│   │   ├── parser.py
│   │   ├── queue_manager.py
│   │   ├── translator.py
│   │   ├── tts_provider.py
│   │   └── vram_config.py
│   │
│   ├── db/
│   │   ├── database.py
│   │   └── models.py
│   │
│   ├── scripts/
│   ├── tests/
│   ├── vendors/
│   └── main.py
│
├── frontend/
│   └── src/
│       ├── components/
│       ├── context/
│       ├── features/
│       ├── hooks/
│       ├── services/
│       ├── test/
│       ├── types/
│       └── utils/
│
├── data/
├── docs/
├── install.bat
├── install.sh
├── start.bat
├── start.sh
└── run_tests.py
```

## Backend API Structure

The FastAPI backend separates application functionality into dedicated routers.

### Generation API

Handles speech generation workflows and communication with the TTS provider layer.

### Jobs API

Handles voiceover job creation, retrieval, updates, status changes, deletion, subtitle export, and final audio generation.

### Tasks API

Handles background task state and progress communication.

### Translation API

Handles individual subtitle translation, batch translation, subtitle file translation, NLLB model discovery, and Ollama integration.

### Voices API

Handles reusable voice data and voice management workflows.

### System API

Provides application and hardware-related system information used by the frontend.

## Installation

### Requirements

Before installing the application, make sure the following tools are available:

- Python 3.10 or newer
- Node.js 18 or newer
- npm
- FFmpeg
- SoX for supported voice cloning workflows
- Git

An NVIDIA GPU is recommended for faster local TTS inference.

CPU execution may be available for supported workflows but will be significantly slower for large models.

## Clone the Repository

```bash
git clone https://github.com/AdityaYe/ai-voice-studio.git
cd ai-voice-studio
```

## Windows Installation

Run the installation script from the project root:

```powershell
.\install.bat
```

The installer prepares the Python environment, installs backend dependencies, installs frontend dependencies, and provides access to the model downloader.

After installation, start the application with:

```powershell
.\start.bat
```

The launcher starts the backend and frontend servers.

## Linux / macOS Installation

Make the installation script executable:

```bash
chmod +x install.sh
```

Run:

```bash
./install.sh
```

Start the application with:

```bash
./start.sh
```

## Manual Backend Setup

Create a Python virtual environment:

```bash
python -m venv venv
```

### Windows

Activate the environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Install backend dependencies:

```powershell
pip install -r backend\requirements.txt
```

Start the FastAPI backend:

```powershell
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Linux / macOS

Activate the environment:

```bash
source venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

Start the FastAPI backend:

```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

The backend runs at:

```text
http://127.0.0.1:8000
```

## Manual Frontend Setup

Open a separate terminal and move to the frontend directory:

```bash
cd frontend
```

Install frontend dependencies:

```bash
npm install
```

Start the Vite development server:

```bash
npm run dev
```

Open the local URL displayed by Vite in the browser.

The default development URL is typically:

```text
http://localhost:5173
```

## Model Setup

TTS and translation model weights are not stored in the Git repository.

Models must be downloaded locally before using the related generation features.

### Windows

Run:

```powershell
.\venv\Scripts\python.exe backend\scripts\download_model.py
```

### Linux / macOS

Run:

```bash
./venv/bin/python backend/scripts/download_model.py
```

The model downloader supports the configured VibeVoice, Qwen3-TTS, and NLLB model integrations.

Available model options may include:

- VibeVoice Realtime
- VibeVoice 1.5B
- VibeVoice 7B
- Qwen3-TTS Base
- Qwen3-TTS CustomVoice
- Qwen3-TTS VoiceDesign
- Qwen3-TTS Tokenizer
- NLLB-200 Distilled 600M

Downloaded model weights are stored locally and are excluded from Git.

## Configuration

Application settings are stored in:

```text
data/settings.json
```

The configuration contains settings for:

- FFmpeg
- FFprobe
- SoX
- Audio formats
- Audio sample rates
- UI preferences
- TTS batch overrides
- Multi-GPU configuration

External tools should be available through the system PATH or configured appropriately for the local environment.

## Testing

The repository contains backend and frontend tests.

### Run All Tests

From the project root:

```bash
python run_tests.py
```

### Backend Tests

```bash
cd backend
python -m pytest tests -v
```

Backend tests cover areas including:

- Subtitle parsing
- Audio alignment
- API behavior
- Voice APIs
- TTS provider routing
- Queue processing
- GPU management
- VRAM configuration
- Translation
- Speaker limits

### Frontend Tests

```bash
cd frontend
npm run test -- --run
```

Frontend tests use Vitest and React Testing Library.

### Frontend Production Build

```bash
cd frontend
npm run build
```

### Frontend Lint

```bash
cd frontend
npm run lint
```

## Third-Party Model Integrations

AI Voice Studio integrates existing open-source AI models and runtimes.

The underlying VibeVoice, Qwen3-TTS, and NLLB models were not developed or trained as part of this project.

The application work focuses on integrating these technologies into a full-stack voiceover workflow.

The application layer includes:

- FastAPI backend architecture
- React and TypeScript frontend workflows
- Multi-model TTS provider orchestration
- Subtitle and script parsing
- Translation workflows
- Background task processing
- Generation progress communication
- Audio segment storage
- Timestamp-based audio alignment
- Voice management
- Job persistence
- Subtitle export
- Final audio generation

Model usage and redistribution remain subject to the licenses and terms of the respective model providers and upstream projects.

## License

The original application code in this repository is provided under the MIT License.

This project integrates third-party models, libraries, and source components, including VibeVoice and Qwen3-TTS. These components remain subject to their respective upstream licenses and terms.

See the `LICENSE` file and the licensing information of the respective upstream projects for details.
