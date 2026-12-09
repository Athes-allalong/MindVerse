# Running MindVerse

You need Python 3.10 to 3.13, Node.js 20 or newer, and a Gemini API key from https://aistudio.google.com/apikey

Keep the inner folder named `tutor`. The code imports itself as `tutor.src.tutor`, so the name matters.

## 1. Backend (first terminal, opened in this `MindVerse` folder)

Windows PowerShell:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r tutor\requirements.txt
    copy tutor\.env.example tutor\.env
    notepad tutor\.env
    python -m uvicorn tutor.src.tutor.api:app --port 8000

macOS or Linux:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r tutor/requirements.txt
    cp tutor/.env.example tutor/.env
    nano tutor/.env
    python -m uvicorn tutor.src.tutor.api:app --port 8000

Put your key in `.env` before starting the last command.

## 2. Frontend (second terminal)

    cd tutor/frontend
    npm install
    npm run dev

Open http://localhost:5173, enter a topic and press Generate.

# Running it in GitHub Codespaces, and getting the numbers for the paper

Drag `MindVerse_runnable.zip` into the Codespaces file list, then in the terminal:

    unzip MindVerse_runnable.zip
    cd MindVerse
    python --version
    pip install -r tutor/requirements.txt
    cp tutor/.env.example tutor/.env
    code tutor/.env

Python must be 3.10 to 3.13. If it is 3.14, run this before the pip line:

    pip install uv && uv venv --seed --python 3.12 && source .venv/bin/activate

Put your Gemini key in `.env` and save. Never commit that file.

Edit TOPICS and RUNS at the top of `run_tests.py` first if you want different ones. Then:

    python run_tests.py check
    python run_tests.py generate
    python run_tests.py grade
    python run_tests.py load
    python run_tests.py report

If a step stops, run the same command again and it continues. Download the `results` folder every day.

After `generate`, two people fill `ratings_rater1.csv` and `ratings_rater2.csv` (scores 1 to 5, then yes or no).
After `grade`, two people fill `labels_person1.csv` and `labels_person2.csv` (yes or no).
They work separately and must not see the ratings key or the AI verdicts. Save as CSV, put the files back in `results`, and run `report` again.

For the API cost row, add the current prices per million tokens from Google's pricing page:

    python run_tests.py report --price-in X --price-out Y

The numbers are in `results/RESULTS.md`.
