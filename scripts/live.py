import base64
import json
import os
import pathlib
import re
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


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def badges():
    page = download(f"https://github.com/{os.environ['PROFILE_USER']}?tab=achievements").decode()
    found = {}
    for part in page.split("<img")[1:]:
        tag = part.split(">", 1)[0]
        name = re.search(r'alt="Achievement: ([^"]+)"', tag)
        image = re.search(r'src="(https://github\.githubassets\.com/assets/[^"]+\.png)"', tag)
        if name and image and name[1] not in found:
            tier = re.search(r">\s*(x\d+)\s*<", part[:900])
            found[name[1]] = {"name": name[1], "tier": tier[1] if tier else "", "url": image[1]}
    for badge in found.values():
        badge["image"] = "data:image/png;base64," + base64.b64encode(download(badge["url"])).decode()
    return list(found.values())


if __name__ == "__main__":
    target = HERE / "stats.json"
    earlier = json.loads(target.read_text()) if target.exists() else {}
    fresh = fetch()
    try:
        fresh["badges"] = badges() or earlier.get("badges", [])
    except OSError as error:
        print(error)
        fresh["badges"] = earlier.get("badges", [])
    print([(b["name"], b["tier"], b["url"], len(b["image"])) for b in fresh["badges"]])
    target.write_text(json.dumps(fresh, separators=(",", ":")))
