"""Shared data for the four optional GraphQL charts, which include collaborators and exclude forks."""
from html import escape
from math import cos, sin, radians
from pathlib import Path
import os
from update_profile import api, write_files, USERNAME

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    repositories(first: 100, after: $after, ownerAffiliations: [OWNER, COLLABORATOR, ORGANIZATION_MEMBER], isFork: false) {
      pageInfo { hasNextPage endCursor }
      totalCount
      nodes {
        stargazerCount forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
    contributionsCollection { totalCommitContributions restrictedContributionsCount }
  }
}
"""


def collect():
    login = os.getenv("GITHUB_PROFILE_USER") or os.getenv("USERNAME") or USERNAME
    repos, langs, cursor = [], {}, None
    while True:
        result = api("/graphql", payload={"query": QUERY, "variables": {"login": login, "after": cursor}})
        if result.get("errors"):
            raise ValueError("Incomplete GitHub GraphQL response")
        user = result["data"]["user"]
        page = user["repositories"]
        repos.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
        if not cursor or not page["nodes"] or len(repos) >= page["totalCount"]:
            raise ValueError("Invalid repository pagination")
    if len(repos) != page["totalCount"]:
        raise ValueError("Repository count changed while collecting chart data")
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            lang = edge["node"]
            if edge["size"] > 0:
                row = langs.setdefault(escape(lang["name"]), {"size": 0, "color": lang["color"] or "#858585"})
                row["size"] += edge["size"]
    cc = user["contributionsCollection"]
    return dict(stars=sum(r["stargazerCount"] for r in repos), forks=sum(r["forkCount"] for r in repos),
                repos=len(repos), commits=cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
                followers=user["followers"]["totalCount"], prs=user["pullRequests"]["totalCount"],
                issues=user["issues"]["totalCount"], contributed=user["repositoriesContributedTo"]["totalCount"],
                languages=sorted(langs.items(), key=lambda item: -item[1]["size"]))


def save(filename, svg):
    write_files(Path("."), {str(filename): svg})
    print(f"Generated {filename}")


def wedges(languages, x, y, outer, inner):
    """Trace both rims. A full circle needs two arcs per rim, since its endpoints coincide."""
    total = sum(v["size"] for _, v in languages)
    angle = -90
    for index, (name, values) in enumerate(languages):
        sweep = values["size"] / total * 360
        def point(r, deg):
            return f"{x + r*cos(radians(deg)):.6f},{y + r*sin(radians(deg)):.6f}"
        def arc(r, direction, end):
            if sweep == 360:
                return f"A{r},{r},0,0,{direction},{point(r,90)}A{r},{r},0,0,{direction},{point(r,end)}"
            return f"A{r},{r},0,{int(sweep > 180)},{direction},{point(r,end)}"
        end = angle + sweep
        d = f"M{point(outer,angle)}{arc(outer,1,end)}L{point(inner,end)}{arc(inner,0,angle)}Z"
        yield index, name, values, sweep, d
        angle = end
