import argparse
import json

from citation_service import ResearchRequest, from_environment


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect and archive fintech citations")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--domain", action="append", default=[])
    args = parser.parse_args()
    collector = from_environment()
    archive_key = None
    try:
        collector.prepare(1536)
        result = collector.collect(ResearchRequest(args.topic, args.domain))
        archive_key = result.archive_key
        print(json.dumps({"citations": result.citations, "notifications": result.notifications, "archive_key": result.archive_key}, indent=2))
    finally:
        collector.cleanup(archive_key)


if __name__ == "__main__":
    main()
