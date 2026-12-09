import sys

from gicirt.sensor import HELPER_FLAG, run_helper


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == HELPER_FLAG:
        sys.exit(run_helper(sys.argv[2]))
    from gicirt.app import run

    run()


if __name__ == "__main__":
    main()
