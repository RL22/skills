# Publishing to RL22/skills

This vault holds two git repos over the same folder:

- `.git`: the private vault (all skills, third-party included). Never pushed.
- `~/.agents/skills-public.git`: the public repo https://github.com/RL22/skills. Its worktree is this
  folder, and `~/.agents/skills-public.git/info/exclude` is an allowlist: only the skills re-included
  there (plus README.md, LICENSE, CLAUDE.md, .github/, connectors/) are ever seen by it.

```bash
export GIT_DIR=~/.agents/skills-public.git   # every git command below now targets the public repo
git status && git add -A . && git commit -m "..." && git push
unset GIT_DIR
```

To publish a new self-authored skill: add `!/<name>/` to the allowlist, add its row to README.md, scan it
for personal paths and secrets, then commit and push as above. Third-party skills are never published.
