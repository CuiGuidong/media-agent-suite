# Quality Gates

## Required for Python changes

```bash
python -m compileall apps packages tests
pytest -q
```

## Required for frontend changes

```bash
cd apps/dashboard
npm install
npm run build
```

## Browser boundary check

```bash
grep -R "playwright\|selenium\|pyppeteer\|chromedp" -n apps packages || true
```

## Database boundary check

```bash
grep -R "sqlite" -n apps packages docs .env.example || true
```

SQLite should not be used as the business database.
