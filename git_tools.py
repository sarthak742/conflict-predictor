
import subprocess


def run_git(args, cwd=None):
    result = subprocess.run(["git"] + args, capture_output=True, text=True,cwd=cwd)
    if result.returncode != 0:
        raise RuntimeError(f"Git {args} failed: {result.stderr}")
    return result.stdout
outputP = run_git(["--version"],cwd=None)
print(outputP)
outputC = run_git(["log", "--oneline"], cwd="C:/Users/Omin/projects/cp-practice")
print(outputC)
outputF = run_git(["blahblah"],cwd=None)
print(outputF)