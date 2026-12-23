
import json
import os
import urllib.request
import urllib.parse
import xml.sax.saxutils as xml_utils
from pathlib import Path

USERNAME = os.environ["GH_USERNAME"]
TOKEN = os.environ["GH_TOKEN"]

API_URL = "https://api.github.com"
OUTPUT = Path("assets/top-languages.svg")

# Configuration
MAX_LANGUAGES = 8
EXCLUDE_FORKS = True
EXCLUDED_REPOS = set()

COLORS = {
    "Python": "#3572A5",
    "PHP": "#777BB4",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Vue": "#41B883",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Dart": "#00B4AB",
    "Java": "#B07219",
    "C++": "#F34B7D",
    "C": "#555555",
    "Jupyter Notebook": "#DA5B0B",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Shell": "#89E051",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Ruby": "#701516",
}

BACKGROUND = "#0d0a14"
TEXT = "#e9d5ff"
ACCENT = "#c084fc"
MUTED = "#a78bfa"


def github_get(endpoint):
    url = API_URL + endpoint

    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "GitHub-Profile-Language-Stats"
        }
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def get_repositories():
    """Retrieve all repositories owned by the authenticated user."""

    repositories = []
    page = 1

    while True:
        query = urllib.parse.urlencode({
            "visibility": "all",
            "affiliation": "owner",
            "per_page": 100,
            "page": page,
            "sort": "pushed",
            "direction": "desc"
        })

        batch = github_get(f"/user/repos?{query}")

        if not batch:
            break

        repositories.extend(batch)

        if len(batch) < 100:
            break

        page += 1

    # Keep repositories belonging to the specified account.
    repositories = [
        repo for repo in repositories
        if repo["owner"]["login"].lower() == USERNAME.lower()
        and repo["full_name"] not in EXCLUDED_REPOS
        and not (EXCLUDE_FORKS and repo["fork"])
    ]

    return repositories


def collect_languages(repositories):
    totals = {}
    included_repos = 0

    for repo in repositories:
        name = repo["full_name"]

        try:
            languages = github_get(f"/repos/{name}/languages")
        except Exception as error:
            print(f"Failed to retrieve {name}: {error}")
            raise

        if not languages:
            continue

        included_repos += 1

        for language, byte_count in languages.items():
            totals[language] = totals.get(language, 0) + byte_count

    return totals, included_repos


def generate_svg(totals, repository_count):
    if not totals:
        raise RuntimeError("No language data was returned.")

    ranked = sorted(
        totals.items(),
        key=lambda item: item[1],
        reverse=True
    )[:MAX_LANGUAGES]

    total_bytes = sum(totals.values())

    width = 520
    row_height = 48
    height = 105 + len(ranked) * row_height

    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="100%" height="100%" rx="12" fill="{BACKGROUND}"/>',
        f'<text x="24" y="34" fill="{ACCENT}" '
        f'font-size="19" font-weight="bold" '
        f'font-family="Arial">Top Languages</text>',
        f'<text x="24" y="56" fill="{MUTED}" '
        f'font-size="10" font-family="Arial">'
        f'{repository_count} repositories analyzed</text>'
    ]

    for index, (language, byte_count) in enumerate(ranked):
        percentage = byte_count / total_bytes * 100
        y = 91 + index * row_height

        color = COLORS.get(language, "#a855f7")
        safe_language = xml_utils.escape(language)

        elements.extend([
            f'<text x="24" y="{y}" fill="{TEXT}" '
            f'font-size="13" font-family="Arial">'
            f'{safe_language}</text>',

            f'<text x="496" y="{y}" fill="{TEXT}" '
            f'font-size="12" text-anchor="end" '
            f'font-family="Arial">{percentage:.1f}%</text>',

            f'<rect x="24" y="{y + 10}" width="472" height="8" '
            f'rx="4" fill="#251b35"/>',

            f'<rect x="24" y="{y + 10}" '
            f'width="{472 * percentage / 100:.2f}" height="8" '
            f'rx="4" fill="{color}"/>'
        ])

    elements.append("</svg>")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(elements), encoding="utf-8")

    print(f"Generated {OUTPUT}")
    print(f"Repositories analyzed: {repository_count}")

    for language, byte_count in ranked:
        percentage = byte_count / total_bytes * 100
        print(f"{language}: {percentage:.2f}%")


def main():
    repositories = get_repositories()

    print(f"Found {len(repositories)} owned repositories.")

    if not repositories:
        raise RuntimeError("No repositories found. Check token access.")

    totals, included = collect_languages(repositories)

    generate_svg(totals, included)


if __name__ == "__main__":
    main()
