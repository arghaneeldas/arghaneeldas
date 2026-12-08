import os, json, urllib.request, html, datetime
from collections import Counter
from pathlib import Path

user = os.environ["GITHUB_REPOSITORY_OWNER"]
def api(path):
    req = urllib.request.Request("https://api.github.com"+path, headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Accept":"application/vnd.github+json","User-Agent":"profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

profile=api("/users/"+user)
repos=[]
page=1
while True:
    batch=api(f"/users/{user}/repos?per_page=100&page={page}&type=owner")
    repos.extend(r for r in batch if not r["fork"])
    if len(batch)<100: break
    page+=1
langs=Counter()
for r in repos:
    langs.update(api("/repos/"+r["full_name"]+"/languages"))
def card(title, rows):
    h=65+len(rows)*32
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="440" height="{h}" viewBox="0 0 440 {h}"><rect width="439" height="{h-1}" x=".5" y=".5" rx="12" fill="#1a1b26" stroke="#414868"/><g font-family="Verdana, sans-serif"><text x="22" y="30" font-size="17" font-weight="bold" fill="#7aa2f7">{html.escape(title)}</text>']
    for i,(label,value) in enumerate(rows):
        y=61+i*32
        parts.append(f'<text x="22" y="{y}" font-size="13" fill="#a9b1d6">{html.escape(str(label))}</text><text x="418" y="{y}" text-anchor="end" font-size="13" fill="#9ece6a">{html.escape(str(value))}</text>')
    parts.append('</g></svg>')
    return ''.join(parts)
total=sum(langs.values())
out=Path("assets");out.mkdir(exist_ok=True)
(out/"github-stats.svg").write_text(card("GitHub overview",[("Public repositories",profile["public_repos"]),("Stars on owned non-fork repos",sum(r["stargazers_count"] for r in repos)),("Followers",profile["followers"]),("Following",profile["following"]),("Updated (UTC)",datetime.date.today().isoformat())]))
(out/"top-languages.svg").write_text(card("Languages by public code bytes",[(k,f"{v/total:.1%}") for k,v in langs.most_common(5)] if total else [("No language data","—")]))

def graphql(query, variables):
    req=urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query":query,"variables":variables}).encode(), headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Content-Type":"application/json","User-Agent":"profile-stats"})
    with urllib.request.urlopen(req,timeout=30) as response:
        result=json.load(response)
    if result.get("errors"): raise RuntimeError(str(result["errors"]))
    return result["data"]

data=graphql("""query($login:String!){user(login:$login){pullRequests{totalCount} merged:pullRequests(states:MERGED){totalCount} open:pullRequests(states:OPEN){totalCount} closed:pullRequests(states:CLOSED){totalCount} issues{totalCount} contributionsCollection{totalCommitContributions totalPullRequestContributions totalPullRequestReviewContributions totalIssueContributions totalRepositoriesWithContributedCommits contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",{"login":user})["user"]
c=data["contributionsCollection"]
(out/"github-stats.svg").write_text(card("GitHub overview", [("Public repositories",profile["public_repos"]),("Repository stars",sum(r["stargazers_count"] for r in repos)),("Followers",profile["followers"]),("Pull requests (all time)",data["pullRequests"]["totalCount"]),("Merged pull requests",data["merged"]["totalCount"]),("Open pull requests",data["open"]["totalCount"]),("Closed without merge",data["closed"]["totalCount"]),("Issues opened (all time)",data["issues"]["totalCount"])]))
(out/"contributions.svg").write_text(card("Contributions | last 12 months",[("Total calendar contributions",c["contributionCalendar"]["totalContributions"]),("Commit contributions",c["totalCommitContributions"]),("Pull request contributions",c["totalPullRequestContributions"]),("Pull request reviews",c["totalPullRequestReviewContributions"]),("Issue contributions",c["totalIssueContributions"]),("Repositories with commits",c["totalRepositoriesWithContributedCommits"]),("Updated (UTC)",datetime.date.today().isoformat())]))

weeks=c["contributionCalendar"]["weeks"]
days=sorted((d for w in weeks for d in w["contributionDays"]),key=lambda d:d["date"])
longest=run=0
for d in days:
    run=run+1 if d["contributionCount"] else 0
    longest=max(longest,run)
current=0
for d in reversed(days[:-1] if days and not days[-1]["contributionCount"] else days):
    if not d["contributionCount"]: break
    current+=1
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260"><rect x="1" y="1" width="898" height="258" rx="14" fill="#1a1b26" stroke="#414868"/><g font-family="Verdana,sans-serif">']
for x,label,value in [(150,"Contributions",c["contributionCalendar"]["totalContributions"]),(450,"Current streak (days)",current),(750,"Longest streak (days)",longest)]:
    parts.append(f'<text x="{x}" y="44" text-anchor="middle" font-size="26" font-weight="bold" fill="#7aa2f7">{value}</text><text x="{x}" y="66" text-anchor="middle" font-size="13" fill="#a9b1d6">{label}</text>')
parts.append('<text x="26" y="98" fill="#a9b1d6" font-size="12">Contribution calendar | last 12 months</text>')
colors=["#292e42","#244d40","#34785a","#56a66d","#9ece6a"]
for i,w in enumerate(weeks):
    for d in w["contributionDays"]:
        day=(datetime.date.fromisoformat(d["date"]).weekday()+1)%7
        n=d["contributionCount"]
        level=0 if n==0 else 1 if n<=2 else 2 if n<=5 else 3 if n<=9 else 4
        parts.append(f'<rect x="{26+i*16}" y="{111+day*16}" width="12" height="12" rx="2" fill="{colors[level]}"><title>{d["date"]}: {n} contributions</title></rect>')
parts.append('<text x="26" y="244" font-size="11" fill="#a9b1d6">Daily activity · refreshed automatically</text></g></svg>')
(out/"activity.svg").write_text("".join(parts))
