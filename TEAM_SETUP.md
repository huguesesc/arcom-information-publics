# Team setup — start here

Repository: **https://github.com/huguesesc/arcom-information-publics**

## 1. Access and clone

Send Hugues your **GitHub username**. He invites you through the private repository's **Settings → Collaborators → Add people**. Accept the invitation, install GitHub Desktop and sign in to the same account. Choose **File → Clone repository**, select the repository, and choose a local folder you can find again. Do not clone inside another repository or a synchronised shared folder.

GitHub stores our common code and history. Everyone gets the same version, can review changes before merging, and can recover an earlier version. It does not automatically run the dashboard or synchronise the survey data.

## 2. Install and get data (once)

Install **Python 3.12** from python.org, with the Python launcher. In GitHub Desktop choose **Repository → Show in Explorer**, then double-click **`setup_windows.cmd`**. It creates a private `.venv`, installs the pinned packages, and downloads the four official ARCOM files listed in `data_sources.json` into the locations expected by the code. Each download is checked against the original SHA256 hash. No account or API key is needed for the data.

Allow several minutes and Internet access. If a hash fails, stop and send the error to the team: do not edit the hash or replace an existing file. Manual download links, exact names and destinations are in [DATA_SETUP.md](DATA_SETUP.md).

## 3. Launch

Double-click **`launch_dashboard.cmd`**. Keep its terminal window open and visit **http://127.0.0.1:8501**. To stop, press Ctrl+C in that window. Each computer has its own dashboard; Hugues's localhost address does not run on yours. If port 8501 is occupied, stop your earlier dashboard first.

## 4. Get the latest work

In GitHub Desktop select **main**, click **Fetch origin**, then **Pull origin** if offered. If requirements changed, rerun setup. Never discard unsaved changes to make a pull work; commit them on your own branch first or ask a teammate. Existing verified data are reused, not downloaded on every start.

## 5. Change something and request review

1. Pull the latest main. Choose **Current branch → New branch**, e.g. `fix/statement-help` or `docs/onboarding`.
2. Tell the team which files/task you are editing. Keep one task per branch.
3. Edit, run the dashboard, and run the relevant checks from the root README.
4. Review **Changes** in GitHub Desktop. Commit only the intended files with a short message, then **Publish branch** / **Push origin**.
5. Click **Create Pull Request**. Explain what changed, why, how you tested it, and whether research approval is needed. Request another teammate's review.
6. A reviewer checks the change. Hugues initially merges accepted PRs into main; another teammate can merge if the team designates them and grants appropriate access. Do not merge your own unreviewed analytical change. After merge, switch to main and pull.

## Avoid conflicts

Agree who edits each task/file; pull before starting; use small branches and PRs. Do not edit the same paragraph or graph simultaneously. Git does not merge Excel/Word/PDF edits reliably: assign one editor, and retain the editable source. If Desktop reports a conflict, ask the teammate who owns the other edit before choosing a version. Never force-push main.

The branch/PR rule is our team workflow. GitHub rejected protection on this private repository with the current plan (HTTP 403, Pro required). **Main is not server-protected.** Keep it stable by agreement: work on branches, request another teammate to review, and let Hugues merge initially. No paid upgrade or public access was enabled.

`PROJECT_SCOPE_DECISION.md` remains a discussion document. Setting up GitHub approves no research question, graph selection or recommendation. AI-assisted edits receive the same checks and human review as other edits.
