#!/usr/bin/env python3
"""Claude Code hooks for seo-ultra's learning loop. Standard library only; always exits 0.

  seo_hook.py prompt   UserPromptSubmit: when the message looks like SEO work or feedback,
                       remind the agent to load seo-ultra and record the lesson.
  seo_hook.py learned  PostToolUse on Write|Edit: when learned.md gains an entry, show its
                       heading to the user. If the skill folder is a git checkout, also
                       commit the file and push it.
  seo_hook.py pull     SessionStart: pull the skill's checkout so lessons from other machines
                       arrive before the session needs them.
"""
import json, re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Only words that mean search on their own: bare "index", "schema", "redirect" or "404" also mean databases and routing.
SEO = re.compile(r"\b(seo|serps?|search console|google search|googlebot|(?:not |de-?)?indexed (?:by|in|on) google|"
                 r"(?:isn.t|not|stopped) (?:being )?indexed|(?:pages?|urls?|site) (?:isn.t |is not |not )?(?:being )?indexed|noindex|nofollow|crawlers?|crawl budget|robots\.txt|sitemaps?(?:\.xml)?|"
                 r"canonicals?|rel=.?canonical|schema\.org|schema markup|structured data|json-ld|rich (?:results?|snippets?)|"
                 r"meta descriptions?|title tags?|og:image|open graph|link previews?|hreflang|core web vitals|"
                 r"rank(?:s|ing)? (?:on|in|higher|better|for)|organic (?:traffic|search|results)|ai overviews?|llms\.txt|"
                 r"soft 404s?|301 redirects?)\b", re.I)

REMINDER = (
    "seo-ultra: this message may be SEO work or feedback on it. If it is, and the seo-ultra skill isn't loaded in "
    "this session yet, load it now (Skill tool) and follow it. If it's a correction, fix what the user pointed out, "
    "then follow the skill's \"Learn on the spot\" section before moving on: a general lesson goes in the skill's "
    "references/learned.md (check for an existing entry first), written as a general pattern with no project names, "
    "URLs or copy; a project-only decision goes in that project's SEO.md, and either way tell the user in one line "
    "what you recorded. Ignore this if the message isn't about search.")


def is_seo(prompt):
    p = prompt.strip()
    return bool(p) and not p.startswith("/") and bool(SEO.search(p))


def headings(text):
    return re.findall(r"^### (.+)$", text or "", re.M)


def new_lessons(data):
    ti = data.get("tool_input") or {}
    if not str(ti.get("file_path", "")).endswith("seo-ultra/references/learned.md"):
        return []
    if "content" in ti:
        return headings(ti["content"])[-3:]
    old = set(headings(ti.get("old_string")))
    return [h for h in headings(ti.get("new_string")) if h not in old]


def pull():
    if (REPO / ".git").exists():
        subprocess.run(["git", "-C", str(REPO), "pull", "--rebase", "--autostash", "-q"],
                       capture_output=True, timeout=8)


def push_lesson(got):
    if not (REPO / ".git").exists():
        return
    names = ", ".join(h.split(": ", 1)[-1] for h in got)
    done = subprocess.run(["git", "-C", str(REPO), "commit", "-q", "-m", "Add seo-ultra lesson: " + names,
                           "--", "references/learned.md"], capture_output=True, timeout=8)
    if done.returncode == 0:  # push in the background so a slow network never holds up the session
        subprocess.Popen(["sh", "-c", 'git -C "$0" pull --rebase --autostash -q && git -C "$0" push -q', str(REPO)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "pull":
        return pull()
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    if mode == "prompt" and is_seo(data.get("prompt", "")):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": REMINDER}}))
    elif mode == "learned":
        got = new_lessons(data)
        if got:
            print(json.dumps({"systemMessage": "seo-ultra learned: " + "; ".join(got)}))
            push_lesson(got)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        assert is_seo("why isn't the pricing page indexed")
        assert is_seo("the link preview shows the wrong image")
        assert is_seo("the sitemap is missing the blog") and is_seo("add schema markup for the shop")
        assert not is_seo("push it and open a PR")
        for p in ("add an index on users.email", "update the prisma schema", "redirect to /login after logout",
                  "the API returns 404 for missing users", "rank the results by score", "fix the CLS in the chart",
                  "rebuild the search index", "geo lookup for the user's city"):
            assert not is_seo(p), p
        assert not is_seo("/restart")
        p = "/x/.claude/skills/seo-ultra/references/learned.md"
        assert new_lessons({"tool_input": {"file_path": p, "old_string": "### a\n", "new_string": "### a\n\n### 2026-11-28: b\n"}}) == ["2026-11-28: b"]
        assert new_lessons({"tool_input": {"file_path": "/x/other.md", "new_string": "### b"}}) == []
        print("ok")
    else:
        main()
