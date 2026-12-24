import json
import os
import pathlib
import urllib.request

HERE = pathlib.Path(__file__).parent
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": os.environ["PROFILE_USER"]}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(payload["errors"])
    user = payload["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [[d["date"], d["weekday"], d["contributionCount"]] for w in calendar["weeks"] for d in w["contributionDays"]]
    return {
        "contributions": calendar["totalContributions"],
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(n["stargazerCount"] for n in user["repositories"]["nodes"]),
        "followers": user["followers"]["totalCount"],
        "pulls": user["pullRequests"]["totalCount"],
        "days": days,
    }


if __name__ == "__main__":
    (HERE / "stats.json").write_text(json.dumps(fetch(), separators=(",", ":")))
