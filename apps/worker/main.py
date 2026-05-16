from apps.worker.scheduler import create_scheduler


def main() -> None:
    scheduler = create_scheduler()
    scheduler.start()
    try:
        import time
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        scheduler.shutdown()


if __name__ == "__main__":
    main()
