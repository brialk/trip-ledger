# Pushing TripLedger to GitHub, step by step

The history is already split into small commits (`git log --oneline`). Each one leaves the tests passing.

## 1. Make an empty repo on GitHub
github.com -> **New repository** -> name it `tripledger` -> do **not** tick "Add a README" -> Create.

## 2. Connect and push what exists
```bash
cd "path/to/tripledger"
git branch --show-current          # should say main (if it says master, use master below)
git remote add origin https://github.com/YOUR-USERNAME/tripledger.git
git push -u origin main            # type "git push" ONCE
```
Never commit `.env`, `.venv`, `node_modules` or `*.db`. The `.gitignore` already blocks them. Check with `git status` before every commit.

## 3. Your daily habit: small commits
```bash
git switch -c feature/short-name   # a branch per feature
# ...make ONE small change...
cd server && pytest && cd ..       # tests green?
git add -A
git status                         # look at what you are about to commit
git commit -m "Add packing list model"
git push -u origin feature/short-name
```
Open a Pull Request on GitHub, read the diff, merge, then:
```bash
git switch main && git pull
```
Good commit messages start with a verb: "Add...", "Fix...", "Rename...".

## 4. Version 2 was built as one commit per feature
Run `git log --oneline` to see them: date re-check, login rate limiting, CSRF protection, currency
conversion, share link, itinerary reordering, README. Copy that habit for your own Version 3
features (see the README's ideas list): one branch, a few small commits, tests green, then a pull request.
