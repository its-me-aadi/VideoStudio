# VideoCreationProject

A local, multi-account video creation and publishing platform. Each account has its own configuration, stories, Instagram credentials, and YouTube OAuth token. The same Python pipeline can generate a video and publish it to the account's enabled platforms.

The project is designed to run locally on Windows. Video generation uses the existing Python/FFmpeg/Piper pipeline, with Ollama available for local story-writing where configured.

## Quick start

Run these commands from the project root with your virtual environment activated.

```powershell
# Check account configuration and platform credentials
python -m studio.accounts

# Generate one video
python run.py generate myth_lantern thor

# Publish an already-generated video to all enabled platforms
python run.py publish myth_lantern thor

# One command: generate, then publish to all enabled platforms
make release ACCOUNT=myth_lantern STORY=thor
```

If GNU Make is not installed, use the equivalent Python commands shown in [COMMANDS.txt](COMMANDS.txt).

> `publish` is for an existing rendered video. `release` is the convenience workflow that runs generation first and then publishing.

## Project architecture

```text
VideoCreationProject/
│
├── accounts/
│   ├── myth_lantern.json
│   └── roblox_tales.json
│
├── secrets/                         # Gitignored; never commit credentials
│   ├── myth_lantern/
│   │   ├── instagram.env
│   │   └── youtube_token.json
│   └── roblox_tales/
│       ├── instagram.env
│       └── youtube_token.json
│
├── plans/
│   └── week-YYYY-MM-DD.json
│
├── stories/
│   ├── myth_lantern/
│   │   ├── thor.py
│   │   └── ...
│   └── roblox_tales/
│       └── ...
│
├── videos/
│   ├── myth_lantern/
│   └── roblox_tales/
│
├── tmp/                             # Temporary render files
│
├── studio/
│   ├── accounts.py                  # Account config, credentials, story loading
│   ├── planner.py                   # Weekly plan validation/loading
│   ├── writer.py                    # Story generation and story-file output
│   ├── llm.py                       # Local LLM/provider integration
│   ├── frames.py                    # Scene/frame rendering
│   ├── tts.py                       # Text-to-speech
│   ├── video.py                     # FFmpeg clip assembly and audio
│   ├── jobs.py                      # Job manifests and safe retry tracking
│   └── upload/
│       ├── instagram.py             # Instagram Reels upload
│       └── youtube.py               # YouTube upload
│
├── tests/
├── run.py                           # Main CLI
├── Makefile                         # Shortcuts for common workflows
├── COMMANDS.txt                     # Command reference
├── .env.example
├── .gitignore
└── requirements.txt
```

`legacy/` may contain archived files kept for reference. It is not part of the active architecture and should not be imported by the current application. `channels.py` is not required: account configuration is loaded through `studio/accounts.py` from `accounts/<account_id>.json`.

## Account-based design

The account ID selects the configuration, credentials, stories, and output directory. There is no implicit default account.

### Account configuration

Each account has one JSON file under `accounts/`. For example:

```json
{
  "id": "myth_lantern",
  "name": "Myth Lantern",
  "niche": "Greek and world mythology",
  "tone": "Dramatic, simple words, hook in the first line",
  "language": "en",
  "voice": "en_US-amy-medium",
  "content": {
    "hashtags": ["#mythology", "#GreekMythology", "#Shorts"],
    "youtube_tags": ["mythology", "greek mythology", "mythological stories"]
  },
  "platforms": {
    "youtube": {
      "enabled": true,
      "privacy": "public",
      "category": "entertainment"
    },
    "instagram": {
      "enabled": true
    }
  }
}
```

Use the actual schema supported by the current `studio/accounts.py` and account JSON files as the source of truth if it differs from this illustrative example.

### Credentials

Keep credentials in the account-specific `secrets/` directory:

`secrets/<account_id>/instagram.env`
```env
IG_ACCESS_TOKEN=...
IG_USER_ID=...
IG_GRAPH_HOST=graph.facebook.com
IG_API_VERSION=v25.0
```

`secrets/<account_id>/youtube_token.json` contains the OAuth token for that YouTube channel.

The application must load only the selected account's credentials. Do not put real tokens in Python files, the account JSON, README, command files, or source control. Do not add a shared-token fallback. Keep `secrets/` ignored by Git.

## Main workflows

### Generate a video

```powershell
python run.py generate myth_lantern thor
```

Dry render:

```powershell
python run.py generate myth_lantern thor --dry
```

Dry runs are for local verification and should not be uploaded.

### Publish to both enabled platforms

```powershell
python run.py publish myth_lantern thor
```

The publish operation uses the account's enabled platform settings. Instagram and YouTube are tracked independently in the job manifest. If one platform succeeds and the other fails, rerunning the publish command should retry only the platform that is not marked complete.

### Upload to one platform

```powershell
python run.py upload myth_lantern thor --platform instagram
python run.py upload myth_lantern thor --platform youtube
```

### Generate and publish in one command

With GNU Make installed:

```powershell
make release ACCOUNT=myth_lantern STORY=thor
```

This runs generation first and publishing second. If the video already exists and you only need to retry or publish it, use `make publish` instead.

### Weekly plans

```powershell
python run.py plan plans/week-2026-12-07.json --date 2026-12-07
```

The planner validates the plan and processes its scheduled items according to the current CLI implementation. Check `COMMANDS.txt` or `python run.py plan --help` for the supported arguments in the installed version.

### Status and recovery

```powershell
python run.py status myth_lantern
python run.py mark myth_lantern thor youtube done
python run.py mark myth_lantern thor instagram done
```

Use `mark` only after checking the relevant platform. It is useful when a video was published before job tracking was introduced, or when a process stopped during an upload and you verified that the post actually succeeded. Do not mark an upload complete based only on an attempted request.

## Job tracking and duplicate-post protection

The job manifest is stored alongside the account's generated video, for example:

```text
videos/<account_id>/<story>.job.json
```

The manifest tracks generation and platform upload states independently. The intended safety rules are:

- A failed upload should not trigger another video render.
- A platform already marked complete should not be published again.
- If Instagram succeeds and YouTube fails, retry only the YouTube upload.
- If a process stops while an upload is marked `uploading`, verify the post on the platform before retrying. Mark it complete if it was published; otherwise follow the recovery procedure implemented by the CLI.
- Do not manually delete or edit a job manifest unless you understand the upload state it records.

## Instagram upload behaviour

The Instagram uploader retains the existing FFmpeg normalization and upload flow:

- Normalize to 1080p first.
- If Meta returns the specific `ProcessingFailedError` during the binary upload, create a fresh container and retry with a 720p-normalized file.
- Use the exact resumable-upload URI returned by Meta.
- Remove temporary normalized files after the attempt.
- Do not automatically retry ambiguous publish outcomes, expired containers, or timeouts in a way that could create duplicate Reels.

Instagram publishing is public according to the connected account's Instagram settings; there is no equivalent to YouTube's private upload option in this workflow. Test with a suitable video before publishing.

## Onboarding a new account

The intended onboarding flow should require configuration and credentials, not changes to core Python code:

1. Copy an existing account JSON file to `accounts/<new_account_id>.json` and update its ID, name, niche, tone, language, voice, content metadata, and enabled platforms.
2. Create `secrets/<new_account_id>/`.
3. Add `instagram.env` if Instagram is enabled.
4. Add `youtube_token.json` for the target YouTube channel. If the project supports first-login OAuth for a new account, authenticate and confirm that the correct channel was selected.
5. Add stories under `stories/<new_account_id>/`.
6. Run `python -m studio.accounts` and verify the account and platform status.
7. Generate a test video before publishing.

A new account should not require editing `channels.py` or adding account-specific branches to the core pipeline.

## Development and tests

Run the offline tests available in the repository. The project has used individual test scripts such as:

```powershell
python tests/test_accounts.py
python tests/test_planner.py
python tests/test_uploaders.py
python tests/test_jobs.py
python tests/test_run.py
python tests/test_writer.py
```

Run only the test files that exist in your checkout. These tests do not replace a real, private/test-account upload check.

## Current integration work to keep in view

The architecture is account-aware, but the project still needs the following capabilities completed and verified before it is a fully automated multi-niche platform:

1. **Renderer selection:** `frames.py` was identified as Thor-oriented. A story/account must select the correct renderer so mythology stories do not accidentally use Thor visuals and Roblox stories use Roblox visuals.
2. **Roblox renderer integration:** bring the existing Roblox frame-generation implementation into the project and connect it through the renderer selection mechanism.
3. **Story writer and LLM:** complete the account-aware `writer.py` and `llm.py` flow, including structured output validation and safe story-file creation. Keep local Ollama as the initial provider if that remains the chosen setup.
4. **Plan-to-publish orchestration:** verify that plan items can generate missing stories, render videos, and publish to the selected account/platforms while preserving per-item status.
5. **End-to-end safety tests:** test partial success, failed uploads, interrupted uploads, reruns, and already-published videos to confirm no duplicate publishing.
6. **Real platform verification:** test Instagram and YouTube separately with the correct account credentials. Offline tests cannot verify Meta processing or YouTube channel selection.

Do not treat an item as complete merely because its module exists. Confirm it is wired into `run.py`, covered by tests, and exercised in a real workflow where appropriate.

## Design principles

- One account ID determines the account configuration and credentials.
- No default account and no shared credential fallback.
- Keep Instagram and YouTube publishing independent.
- Do not rebuild a video just because an upload failed.
- Prefer local generation and local LLM inference; external services should be opt-in and configured explicitly.
- Keep the existing working FFmpeg, TTS, and uploader behaviour unless a change is required and tested.
- Keep secrets, generated videos, temporary files, and archived legacy code out of source control.
