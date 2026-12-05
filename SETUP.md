# Cosmic Engineer — GitHub Profile Setup

## 1. Create Your Special Profile Repository
1. Go to [github.com/new](https://github.com/new).
2. Set **Repository name** to your exact GitHub username (for example, `ANMOLGOLA/ANMOLGOLA`). GitHub will display a confirmation banner noting that it is a special profile repository.
3. Set visibility to **Public** and click **Create repository**.

## 2. Personalise Placeholders
Search `README.md` for `[EDIT ME]` and `EDIT_ME` and replace every placeholder with your actual GitHub username, projects, achievements, and contact links.

## 3. Push Your Files
From this folder (`ANMOLGOLA`), run:

```bash
git init
git branch -M main
git add README.md SETUP.md assets/
git commit -m "Launch Cosmic Engineer profile"
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_USERNAME>.git
git push -u origin main
```

Or upload `README.md` and the `assets/` folder directly via **Add file → Upload files** on GitHub.

## 4. Verify in Both Themes
1. Open `https://github.com/<YOUR_USERNAME>` to view the live profile.
2. Test in both **Dark** and **Light** modes (`Settings → Appearance → Theme mode`) to confirm the adaptive `<picture>` assets (`typing`, `divider`, and skill icons) render cleanly.
3. Verify that all anchor links (`01 About Me` through `06 Connect`) jump smoothly to their headings and that the three GitHub Universe widgets load with your live stats.
