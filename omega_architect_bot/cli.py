from report_engine import generate_report
import json

def run():
    report = generate_report()
    print("\n=== OMEGA ARCHITECT REPORT ===\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
