# luki-hat-adhs

## Claude Skills: Trial Reels System

In `.claude/skills/` liegen zwei Skills:

- **trial-reels**: Varianten von Reels machen, als Instagram Trial Reels posten, Auswertung, Gewinner überall posten
- **reel-edit-rules**: Schnittregeln für kurze Reels und "Review my edit"

### Auf dem Mac installieren (für alle Projekte)

Im Terminal:

```bash
git clone https://github.com/samuelseyummm-code/luki-hat-adhs.git /tmp/luki-skills \
  && mkdir -p ~/.claude/skills \
  && cp -R /tmp/luki-skills/.claude/skills/* ~/.claude/skills/ \
  && rm -rf /tmp/luki-skills
```

Danach in Claude (Code-Tab): `Set up my trial reels system. My phone is an Android.` (bzw. iPhone)
