# Research website

Static React/Vite presentation layer for the regime-aware portfolio project.
It is intentionally separate from the Python research engine:

- Python generates `public/research-data.json`.
- The monthly workflow copies the verified snapshot to
  `src/research-data.json`.
- Vite builds a serverless static site.
- GitHub Actions deploys `dist/` to GitHub Pages.

## Local preview

```bash
npm ci
npm run dev
```

## Production build

```bash
npm run build
```

The post-build step creates `dist/report/index.html` so the long-form report
works as a direct GitHub Pages route.
