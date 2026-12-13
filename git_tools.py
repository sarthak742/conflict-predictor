import subprocess
import os

def run_git(args, cwd=None):
    result = subprocess.run(["git"] + args, capture_output=True, text=True,cwd=cwd,encoding="utf-8")
    if result.returncode != 0:
        raise RuntimeError(f"Git {args} failed: {result.stderr}")
    return result.stdout
def clone_repo(repo):
    url=f"https://github.com/{repo}.git"
    parts=repo.split("/")
    repo_name=parts[-1]
    folder=f"work/{repo_name}"
    if os.path.exists(folder):
        run_git(["fetch"], cwd=folder)
        run_git(["fetch", "origin" ,"+refs/pull/*/head:refs/remotes/origin/pr/*"],cwd=folder)
    else:
        run_git(["clone", url, folder])
        run_git(["fetch", "origin" ,"+refs/pull/*/head:refs/remotes/origin/pr/*"],cwd=folder)
    return folder
def get_diff(folder,pr_number,base_branch):
    name=f"origin/pr/{pr_number}"
    base_ref=f"origin/{base_branch}"
    merge_base=run_git(["merge-base", name, base_ref], cwd=folder).strip()
    diff=run_git(["diff","-U0", merge_base, name], cwd=folder)
    return diff

def merge_check(folder, pr_a, pr_b):
    name_a = f"origin/pr/{pr_a}"                
    name_b = f"origin/pr/{pr_b}"
    result = subprocess.run(["git", "merge-tree", "--write-tree", name_a, name_b],capture_output=True, text=True, encoding="utf-8", cwd=folder)                                             
    if result.returncode == 0:                   
        return False
    elif result.returncode == 1 and "CONFLICT" in result.stdout:   
        return True
    else:                                        # anything else = git error (bad ref etc.)
        raise RuntimeError(f"merge-tree {name_a} {name_b} failed: {result.stderr}")

# build_record("work/cp-practice", {"number": 1, "base": "main"})
# → {"id": 1, "base_rev": "12e91a4...", "diff": "diff --git ...", "head": "0255b3f..."}
def build_record(folder,pr):
    name="origin/pr/"+str(pr["number"])
    base_ref="origin/"+pr["base"]
    merge_base=run_git(["merge-base", name, base_ref], cwd=folder).strip()
    diff=run_git(["diff","-U0", merge_base, name], cwd=folder)
    head=run_git(["rev-parse", name], cwd=folder).strip()
    return{"id": pr["number"], "base_rev": merge_base, "diff": diff, "head": head}
# file_at("work/cp-practice", "12e91a4", "shop/utils.py")
# → 'def format_money(amount):\n    x = f"₹{amount:.2f}"\n    return x\n'
def file_at(folder, rev, path):
    text = run_git(["show", rev + ":" + path], cwd=folder)
    return text

if __name__ == "__main__":

    outputP = run_git(["--version"],cwd=None)
    print(outputP)
    outputC = run_git(["log", "--oneline"], cwd="C:/Users/Omin/projects/cp-practice")
    print(outputC)
    folderC = clone_repo("sarthak742/cp-practice")
    print(folderC)

    print(get_diff(folderC, 1, "main"))
    print(get_diff(folderC, 2, "main"))
    outputF = run_git(["blahblah"],cwd=None)
    print(outputF)


