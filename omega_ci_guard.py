import subprocess
import sys

def run_ci_check():
    try:
        result = subprocess.run(
            ["python3", "-m", "compileall", "."],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print("CI GUARD FAILED: compilation error")
            sys.exit(1)

        print("CI GUARD PASSED")

    except Exception as e:
        print("CI ERROR:", str(e))
        sys.exit(1)

if __name__ == "__main__":
    run_ci_check()
