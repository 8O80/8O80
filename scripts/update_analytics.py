import os, json, urllib.request, urllib.parse, datetime, html, collections
from pathlib import Path

USER = "8O80"
TOKEN = os.environ["GH_TOKEN"]
def request(path, payload=None):
    req = urllib.request.Request("https://api.github.com" + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
                 "User-Agent": "8O80-profile-analytics", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)

repos = []
page = 1
while True:
    batch = request(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
    repos.extend(r for r in batch if not r["private"])
    if len(batch) < 100:
        break
    page += 1
prs = request("/search/issues?q=" + urllib.parse.quote(f"author:{USER} is:pr is:public"))["total_count"]
langs = collections.Counter()
for r in repos:
    if not r["fork"]:
        langs.update(request(r["languages_url"].removeprefix("https://api.github.com")))
query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount weekday}}}}}}"""
cal = None
try:
    result = request("/graphql", {"query":query,"variables":{"login":USER}})
    cal = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
except Exception as e:
    print("Calendar unavailable:", type(e).__name__)

s = ['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="420" viewBox="0 0 840 420" role="img" aria-label="Public GitHub analytics">','<rect x=".5" y=".5" width="839" height="419" rx="14" fill="#0b1526" stroke="#29435c"/>','<g font-family="Arial,sans-serif">']
def text(x,y,value,size=14,color="#a4b5cb",extra=""):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{html.escape(str(value))}</text>')
def rect(x,y,w,h,color):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{color}"/>')
text(24,34,"GITHUB / PUBLIC ACTIVITY",18,"#67e8f9",'font-weight="bold"')
text(24,55,"Updated "+datetime.date.today().isoformat()+" · Public data",12)
for x,v,label in [(140,len(repos),"Public repositories"),(420,prs,"Public pull requests"),(700,sum(r["stargazers_count"] for r in repos),"Repository stars")]:
    text(x,108,v,36,"#e2e8f0",'text-anchor="middle" font-weight="bold"')
    text(x,130,label,13,extra='text-anchor="middle"')
text(24,164,"TOP LANGUAGES · OWN NON-FORK PUBLIC REPOSITORIES",12,"#67e8f9")
total = sum(langs.values())
colors = ["#22d3ee","#60a5fa","#818cf8","#34d399","#fbbf24","#64748b"]
if total:
    top = langs.most_common(5)
    groups = top + ([("Other",total-sum(v for _,v in top))] if total>sum(v for _,v in top) else [])
    x=24
    for i,(name,n) in enumerate(groups):
        w=792*n/total
        rect(round(x,2),176,round(w,2),12,colors[i]); x+=w
        col=i%3; row=i//3
        rect(24+col*265,202+row*23,10,10,colors[i])
        text(40+col*265,212+row*23,f"{name}  {100*n/total:.1f}%",12)
else:
    text(24,190,"No language data available",13)
text(24,267,"CONTRIBUTION CALENDAR · LAST YEAR",12,"#67e8f9")
if cal:
    weeks=cal["weeks"]
    step=min(14,792/max(len(weeks),1))
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            count=d["contributionCount"]
            color=["#17253a","#164e63","#0e7490","#0891b2","#22d3ee"][min(count,4)]
            rect(round(24+i*step,2),280+d["weekday"]*14,11,11,color)
    text(24,397,f'{cal["totalContributions"]} contributions visible to the workflow token',12)
else:
    text(24,294,"Calendar unavailable to this workflow. View the native GitHub profile for activity.",13)
s.append("</g></svg>")
Path("assets/github-analytics.svg").write_text("".join(s),encoding="utf-8")
