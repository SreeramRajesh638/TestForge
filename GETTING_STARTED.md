# Getting started with TestForge (Windows)

TestForge reads a Python file and writes **pytest tests** for it automatically. A team of
AI agents plans, writes, runs and repairs the tests. Then it plants small bugs in your
code ("mutants") and checks which ones the tests catch, and keeps improving the tests
until they catch enough of them.

This guide is the short, practical version. The full technical description (architecture,
experiments, benchmark) is in [README.md](README.md).

## 1. Install (once)

1. Install **Python 3.10 or newer** from https://www.python.org/downloads/ and tick
   **"Add Python to PATH"** on the installer's first screen.
2. Download this project: on GitHub click **Code → Download ZIP** and unzip it, or run
   `git clone https://github.com/SreeramRajesh638/TestForge.git`.
3. Double-click **`setup_windows.bat`**. It creates a private Python environment (`.venv`),
   installs everything, and runs TestForge's own tests. This takes a few minutes.

## 2. Choose an AI backend

| Backend | Cost | What you need | Quality |
|---|---|---|---|
| **Mock** | free | nothing (offline, no AI) | baseline: records what the code does now |
| **Ollama** | free | Ollama installed on your PC (below) | good, runs on your own GPU |
| **Groq** | free tier | a free key from https://console.groq.com | very good (large model) |
| **Claude** | paid | a key from https://console.anthropic.com | best |

### Free local AI with Ollama

1. Install Ollama from https://ollama.com/download.
2. Download the default model (about 4.7 GB):

   ```
   ollama pull qwen2.5-coder:7b
   ```

The default model is `qwen2.5-coder:7b`. On a 4 GB graphics card (e.g. GTX 1650)
TestForge automatically gives it a 4096-token context so it fits; with a larger
context the model produced garbage on such cards. For faster but weaker tests use
`qwen2.5-coder:3b` (about 1.9 GB) instead.

### Groq or Claude keys

Save the key **alone on one line** in a text file in the project folder:

- Groq: `groq_key.txt`
- Claude: `anthropic_key.txt`

The easiest way to create the file:

```
notepad D:\path\to\TestForge\groq_key.txt
```

Paste the key, press Ctrl+S, close Notepad. These files are git-ignored, so they are
never uploaded to GitHub. (If you save with File → Save As, set "Save as type" to
**All files**, otherwise Windows may name it `groq_key.txt.txt`.)

## 3. Generate tests

### With the dashboard (easiest)

1. Double-click **`run_dashboard.bat`**. The dashboard opens in your browser
   (port 8080, or the next free port).
2. Paste your Python code, or pick an example.
3. Choose the backend (e.g. **Ollama**). Leave Model empty for the default.
4. Click **Generate tests** and watch the agents work.

### From the command line

From the project folder:

```
.venv\Scripts\python.exe -u -m testforge generate path\to\your_module.py --llm ollama
```

Other backends: `--llm mock`, `--llm groq`, `--llm claude`. Another Ollama model:
`--model qwen2.5-coder:3b`.

The results go to the `generated_tests` folder (change it with `--out`):

- `test_your_module.py`: the generated pytest tests
- `report_your_module.json`: the numbers for every round

## 4. What happens during a run

| Step | What it does |
|---|---|
| Analyze | Reads your module: functions, branches, exceptions, boundary values |
| Plan | AI designs test cases: normal, boundary and error cases |
| Write | AI writes the pytest file |
| Execute | Runs the tests and measures line and branch coverage |
| Fix | AI repairs failing tests; tests that still fail are removed |
| Mutate | Plants small bugs in your code and checks which ones the tests catch |
| Refine | AI writes extra tests for the bugs that were not caught (up to 3 rounds) |

A run stops when the target score is reached (default 90%), when it stops improving,
or after the last refine round. With Ollama on a GTX 1650 a small module takes about
10 to 20 minutes.

## 5. Reading the results

- **Tests passing**: every test in the final file passes; failing ones were removed.
- **Line / branch coverage**: how much of your code the tests run.
- **Mutation score**: the share of planted bugs the tests catch. This is the most
  important number: high coverage with a low mutation score means the tests run the
  code but do not check its results well.

The AI may mark some planted bugs as **"equivalent"** (changes that cannot alter the
behaviour); those are left out of the score. Small models sometimes mark real bugs as
equivalent, which makes the score look better than it is. Check the report, and
always read the generated tests before relying on them.

Example, `examples/calculator.py` with Ollama on a GTX 1650:

| Model | Tests | Line / branch coverage | Planted bugs caught | Time |
|---|---|---|---|---|
| `qwen2.5-coder:3b` | 43 | 97% / 95% | 33 of 48 (69%) | about 10 min |
| `qwen2.5-coder:7b` | 35 | 100% / 100% | 44 of 48 (92%) | about 16 min |

## 6. Tips

- One self-contained `.py` file of functions or classes works best.
- Code that uses the network, databases, files or keyboard input is hard to test
  automatically.
- **TestForge runs the code you give it.** Only use it on code you trust.

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| Setup says "Python was not found" | Install Python from python.org with "Add Python to PATH" ticked. (Setup skips the Microsoft Store placeholder `python.exe`.) |
| `Ollama error 500: CUDA error: an illegal memory access` | Ollama's GPU state broke, often after sleep. Right-click the Ollama icon in the taskbar tray → **Quit Ollama**, then start Ollama again. |
| `Cannot reach Ollama` | Start the Ollama app. |
| `Ollama model ... is not downloaded` | Run the `ollama pull` command shown in the message. |
| The model writes nonsense (`billed billed billed…`) | The context window is too large for your GPU. Use `--num-ctx 4096`. |
| A run ends with "no runnable tests" | The local model had a bad run; run it again. Small models give different answers between runs. |
| Groq or Claude says the key was rejected | Check the key file has only the key on one line and is named exactly `groq_key.txt` / `anthropic_key.txt`. |

## 8. Run TestForge's own tests

```
.venv\Scripts\python.exe -m pytest -q
```

This takes about 13 minutes on a laptop.
