"""Idempotently seed approved, public Zotiak demo passages for the pilot."""

from pilot.kbot_pilot import create_app


def main() -> None:
    # Startup and manual seeding share the same reviewed, atomic index rebuild.
    site = create_app().config["SITE"]
    print(f"Seeded {site['count']} approved demo passages for {site['id']}.")


if __name__ == "__main__":
    main()
