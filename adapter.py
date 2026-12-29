import os
import subprocess
import git_tools
def make_records(repo_folder,base_a,base_b,patch_a,patch_b):
    records = []
    for number,base_rev,patch in [1,base_a,patch_a],[2,base_b,patch_b]:
        branch = f"patch_{number}"
        subprocess.run(["git", "update-ref", "refs/remotes/origin/evalbase", base_rev], cwd=repo_folder, check=True)
        subprocess.run(["git", "checkout", "-q", "-f", "-B", branch, base_rev], cwd=repo_folder, check=True)
        subprocess.run(["git","clean", "-fdq"], cwd=repo_folder, check=True)
        for patch_file in patch:
            result = subprocess.run(["git", "apply",os.path.abspath(patch_file)], cwd=repo_folder, capture_output=True)
            if result.returncode != 0:
                                subprocess.run(["git", "apply", "--3way", os.path.abspath(patch_file)], cwd=repo_folder, check=True, capture_output=True)
        subprocess.run(["git", "add", "-A"], cwd=repo_folder, check=True)
        subprocess.run(["git","commit", "-q", "-m", "eval pr " + str(number)], cwd=repo_folder, check=True)
        subprocess.run(["git", "update-ref", "refs/remotes/origin/pr/" + str(number), branch], cwd=repo_folder, check=True)
        records.append(git_tools.build_record(repo_folder, {"number": number, "base": "evalbase"}))
    return records[0], records[1]
