import os
import subprocess
import git_tools
def make_records(repo_folder,base_rev,patch_a,patch_b):
    subprocess.run(["git", "update-ref", "refs/remotes/origin/evalbase", base_rev], cwd=repo_folder, check=True)
    records = []
    for number,patch in [1,patch_a],[2,patch_b]:
        branch = f"patch_{number}"
        subprocess.run(["git", "checkout", "-q", "-f", "-B", branch, base_rev], cwd=repo_folder, check=True)
        subprocess.run(["git","clean", "-fdq"], cwd=repo_folder, check=True)
        subprocess.run(["git", "apply",os.path.abspath(patch)], cwd=repo_folder, check=True)
        subprocess.run(["git", "add", "-A"], cwd=repo_folder, check=True)
        subprocess.run(["git","commit", "-q", "-m", "eval pr " + str(number)], cwd=repo_folder, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/pr/" + str(number), branch], cwd=repo_folder, check=True)
        records.append(git_tools.build_record(repo_folder, {"number": number, "base": "evalbase"}))
    return records[0], records[1]
