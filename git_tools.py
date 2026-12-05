import subprocess
import os

def run_git(args, cwd=None):
    result = subprocess.run(["git"] + args, capture_output=True, text=True,cwd=cwd)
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
outputP = run_git(["--version"],cwd=None)
print(outputP)
outputC = run_git(["log", "--oneline"], cwd="C:/Users/Omin/projects/cp-practice")
print(outputC)
folderC = clone_repo("sarthak742/cp-practice")
print(folderC)
outputF = run_git(["blahblah"],cwd=None)
print(outputF)


