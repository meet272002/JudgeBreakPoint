"""Read-only execution checkpoint status. Does not initialize an API client."""
import argparse
import json
from .scheduling import status


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoint',required=True)
    print(json.dumps(status(p.parse_args().checkpoint),indent=2))


if __name__=='__main__':main()
