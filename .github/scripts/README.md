# GitHub activity dashboard

The Refresh profile activity workflow runs daily at 19:17 UTC (00:47 IST the next day), on pushes to main and on manual dispatch. It reads the repository owner's profile using GitHub GraphQL and the workflow token. It publishes both themes, the contribution snakes, `activity.json` and `history/YYYY-MM-DD.json` to the existing `output` branch in one commit. Repeat runs replace that UTC day's snapshot. Failed runs leave the previous publication intact.

## Reading the dashboard

- The calendar covers 365 UTC dates including today. Orange levels start at 1, 3, 6 and 10 contributions. The outline marks today. Weekday totals run Monday through Sunday.
- GitHub counts more than commits as contributions. Commits and the number of repositories with commits come from the same 365-day query.
- Streaks count consecutive active dates within this window. An empty day today leaves yesterday's streak intact until midnight UTC.
- The consistency grade measures progress toward 52 active days in the window. Change `GOAL_DAYS` in `activity.py` to set a different target. A starts at 90%, B at 75%, C at 50%, D at 25% and E below 25%. This is a personal goal, independent of GitHub rankings.
- Pull requests and issues are all-time authored counts visible to the token. Stars are the current total on owned public repositories excluding forks.
- Language shares use bytes in those same repositories. The collector aggregates each repository's 20 largest languages, shows the top four overall and groups the remaining bytes under Other.

## Local preview

With Python 3.9+ and an authenticated GitHub CLI, run from the repository root.

```sh
python3 -B .github/scripts/activity.py 0xprasanth /tmp/profile-preview
```

Open `activity-dark.svg` or `activity-light.svg` in the preview directory. A personal token can see different activity than the workflow token. Keep local previews out of the public branch.
