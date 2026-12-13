# Review checklist

Read this file from `main` before merge. James (`@JRoon-e`) holds the merge button. Leave auto-merge off.

- [ ] One job per pull request. There is no line-count cap. Keep auth, schema/migrations, dependency changes, and CI/workflow edits in their own pull requests, apart from feature code.
- [ ] No secrets, keys, tokens, or `.env` files are committed.
- [ ] Auth and authorization are audited.
- [ ] Destructive or unsafe calls are audited.
- [ ] Rate limits and timeouts are audited.
- [ ] New dependencies and licenses are audited.
- [ ] Legal and terms-of-service compliance are audited.
- [ ] The pull request includes concrete test or runtime proof.
- [ ] Any pull request that touches `.github/workflows/`, `.github/CODEOWNERS`, or `REVIEW.md` is flagged for James (`@JRoon-e`).
