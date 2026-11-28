# Daily Learning Log

Short notes on how a technology actually works, or on a system design idea Sumanth is turning over. The log is meant to be readable later, and useful to someone else who has the same question.

The notes are plain Markdown. GitHub Pages and an S3 static website are two views of the same files.

## Layout

```
posts/                  one Markdown file per day
templates/post.md       copy this when starting a note
assets/style.css        the only stylesheet
scripts/build.py        Markdown to static HTML in site/
scripts/publish-s3.sh   build, then sync site/ to S3
.github/workflows/      builds the same site onto GitHub Pages
```

`site/` is generated. It is not committed. A later custom site can keep reading `posts/` and ignore the publisher.

## Add a note

1. Copy `templates/post.md` to `posts/YYYY-MM-DD-short-slug.md`.
2. Fill in the front matter. All four fields are required.

```yaml
---
title: How a B-tree keeps a database index shallow
date: 2026-11-28
tag: databases
summary: One or two sentences for the homepage.
---
```

3. Write the body in Markdown. Headings, lists, links, and fenced code blocks are supported.
4. Commit and push to `main`. GitHub Pages rebuilds from that push.

Preview locally:

```bash
python3 scripts/build.py
python3 -m http.server -d site 8080
```

## Two outputs, one source

| | GitHub Pages | S3 |
| --- | --- | --- |
| Source | `posts/*.md` | `posts/*.md` |
| Build | GitHub Actions runs `scripts/build.py` | `scripts/publish-s3.sh` runs the same script |
| Address | `https://sumanth2423.github.io/daily-learning-log/` | `http://sumanth2423-daily-learning-log.s3-website-us-east-1.amazonaws.com` |

Push when the note should update GitHub Pages. Run the S3 script when the note should update the bucket. Neither publish step edits the Markdown.

## Publish to S3

The bucket is static website hosting only. The script does not create CloudFront, Route 53, or Lambda. A site of a few HTML files stays inside the S3 free storage allowance, and the first 100 GB of data transfer out each month is free.

```bash
./scripts/publish-s3.sh
```

The script uses the default AWS profile, creates `sumanth2423-daily-learning-log` in `us-east-1` if needed, allows public `GetObject`, turns on website hosting, and syncs `site/`. The website endpoint is HTTP. HTTPS on a custom domain would need CloudFront, which this setup leaves out.

Override the bucket or region if you ever need to:

```bash
LEARNING_LOG_BUCKET=sumanth2423-daily-learning-log AWS_REGION=us-east-1 ./scripts/publish-s3.sh
```
