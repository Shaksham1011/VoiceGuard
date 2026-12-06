# Start Here — VoiceGuard Dashboard Edition

Follow these steps in order. This package does not contain your Git history or `.git` folder.

## 1. Extract and open

1. Download and extract `voiceguard_yubi_problem4_dashboard_final.zip`.
2. In VS Code, choose **File → Open Folder** and select the extracted `voiceguard_upgrade` project folder.
3. Open **Terminal → New Terminal**.

## 2. Create the Python environment (Windows PowerShell)

Use Python 3.12 if installed:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
```

If PowerShell blocks activation for this terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Do not change the machine-wide execution policy.

## 3. Verify the project before GitHub

Run the automated tests:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

Expected: **26 tests, OK**.

Run the one-command sample routine:

```powershell
python -m voiceguard.cli sample_calls.jsonl --workers 4
```

Expected sample behavior: one safe call passes; one intentionally unsafe call fails with a redacted credential finding. A failed sample audit is expected—it demonstrates detection.

## 4. Run and inspect the dashboard

Start the API and dashboard:

```powershell
python -m uvicorn voiceguard.api:app --host 127.0.0.1 --port 8000
```

Open these URLs in your browser:

- Dashboard: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

In the dashboard:
1. Click **Run sample suite** and explain that the examples are synthetic.
2. Click **Load demo transcript**, then **Analyze transcript**.
3. Change the assistant text to `Your password is 123456` and analyze it.
4. Show VG001, the redacted evidence, and the remediation.
5. Open **Policy rules**, **Recent audit activity**, and export the JSON result.

The dashboard's history is in-memory only and is cleared on page reload.

## 5. Put it into your GitHub repository

### If you still have your local repository folder

Copy the extracted project files into that folder, replacing old project files but **do not delete its `.git` folder**. Then run:

```powershell
git status
git add .
git commit -m "Add VoiceGuard safety audit dashboard"
git push
```

### If you deleted your local repository folder but the GitHub repository still exists

Clone it first:

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
```

Copy the extracted project files into the cloned folder, preserving the clone's `.git` directory. Then run the same `git add`, `git commit`, and `git push` commands above.

If you are creating a brand-new GitHub repository, create it without a README/license template, then initialize the extracted folder with `git init`, add the remote, commit, and push.

## 6. Deploy to Render

1. Push the verified project to GitHub.
2. In Render, create a new Blueprint or web service from the repository.
3. Use the included `render.yaml`.
4. Wait for deployment to complete.
5. Open the deployed root URL. It should show the dashboard, not JSON.
6. Verify `/health` and `/docs`.
7. Run the sample suite against the deployed dashboard.

Free-tier services may sleep and have cold-start delays. Do not describe this as a guaranteed always-on production service.

## 7. Freeze the submission

Before the challenge cutoff:
1. Fill the candidate details, repository URL, and commit hash in `SUBMISSION.md`.
2. Update the AI assistance audit log truthfully with every tool you used and what you personally reviewed.
3. Run the tests one last time.
4. Push the final commit before the deadline.
5. Copy the exact commit SHA:

```powershell
git rev-parse HEAD
```

Submit that SHA to the coordinator. Do not push a new commit to the submitted branch after the cutoff.
