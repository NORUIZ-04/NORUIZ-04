# Setup (about 10 minutes)

## 1. Create the profile repository
1. On GitHub, create a **public** repository named exactly **`NORUIZ-04`** (same as your username).
2. Upload everything from this folder into it, keeping the folders as they are:
   ```
   README.md
   SETUP.md
   assets/            (all .svg files + fonts/)
   scripts/generate.py
   .github/workflows/update-profile.yml
   ```
   Tip: the `.github` folder is hidden on some computers. If drag-and-drop skips it, create the file
   `.github/workflows/update-profile.yml` from GitHub's "Add file → Create new file" and paste the contents.

Your profile already shows the design at this point, using sample numbers.

## 2. Make the numbers real (including private work)
1. Go to **GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token**.
   - Note: `profile-readme`
   - Expiration: 1 year (set a reminder to renew)
   - Scopes: tick **`repo`** and **`read:user`**
2. Copy the token.
3. In the `NORUIZ-04` repo: **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `PROFILE_TOKEN`
   - Value: paste the token
4. Go to the **Actions** tab → **Update profile tiles** → **Run workflow**.

After about a minute the tiles show your real contributions, streaks, commits, pull requests and languages.
The workflow then runs every morning at 06:07 IST.

## 3. Show private contributions on the green graph
Go to your profile page, open the **Contribution settings** dropdown above the contribution graph,
and turn on **Private contributions**.
Visitors see the count for each day, but never which repo it came from.

## Changing things later
- All the text (chat answers, stack, quotes, tagline) is in the `CFG` block at the top of `scripts/generate.py`.
  Edit it on GitHub and commit. The workflow regenerates everything automatically.
- To hide a language (for example `Jupyter Notebook`), add it to `exclude_langs` in the same block.
- Portfolio and Resume links: replace the two `https://example.com/...` links in `README.md`.

## Privacy note
The token is stored as an encrypted secret and is only used inside your own GitHub Action.
The script writes counts and language percentages only. It never writes repository names, commit messages or file names.
