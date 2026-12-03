"""Runnable example for a creator's stuck verification message."""

import argparse

from creator_verification import CreatorVerification, InfraiClient, resend_and_surface


def main() -> None:
    parser = argparse.ArgumentParser(description="Resend a creator verification code")
    parser.add_argument("message_id")
    parser.add_argument(
        "--recipient",
        required=True,
        help="Explicitly identify the recipient of the existing message before resending",
    )
    parser.add_argument("asset_id")
    args = parser.parse_args()
    result = resend_and_surface(
        InfraiClient(),
        CreatorVerification(args.recipient, args.message_id, args.asset_id),
    )
    print(result)


if __name__ == "__main__":
    main()
