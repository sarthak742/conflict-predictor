

import os
import requests

def list_open_prs(repo, token):
    headers = {"Authorization": f"Bearer {token}"}
    page = 1
    all_prs = [] 
    while True:

        url = f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100&page={page}"
        response = requests.get(url, headers=headers)
        prs = response.json()          # this one page's PRs
        if prs == []:                  # did this page come back empty?
            break
        all_prs.extend(prs)               # add this page's PRs to the big list
        page = page + 1
    slim_prs = []
    for pr in all_prs:                                    # step 4: one PR at a time
        number = pr["number"]
        title = pr["title"]
        author = pr["user"]["login"]                  # dict inside a dict
        base = pr["base"]["ref"]
        slim_prs.append({"number": number, "base": base, "title": title, "author": author})
    return slim_prs  
if __name__ == "__main__":
    from dotenv import load_dotenv
    import os
    load_dotenv()
    token = os.getenv("GITHUB_TOKEN")
    print(list_open_prs("sarthak742/cp-practice", token))