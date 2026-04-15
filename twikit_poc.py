import asyncio
import json

from twikit import Client


# Prepare cookies.json first:
# 1) Authenticate once in your own flow/session (outside this script).
# 2) Export/save your authenticated Twikit cookies to cookies.json in this folder.
# 3) This PoC uses cookies-only auth and does NOT do username/password login.
client: Client


def tweet_to_dict(tweet) -> dict:
    """Convert a Tweet object to a simple serializable dict."""
    return {
        "id": tweet.id,
        "text": tweet.text,
        "user_name": tweet.user.name if tweet.user else None,
        "created_at": tweet.created_at,
    }


async def fetch_timeline():
    # get_timeline() fetches the For You algorithmic timeline.
    # It returns a Result object containing Tweet objects.
    # Tweet attributes can be accessed directly, e.g. tweet.id, tweet.text, tweet.user.name.
    result = await client.get_timeline(count=50)
    return [tweet_to_dict(tweet) for tweet in result]


async def search_keyword(query: str):
    # search_tweet() searches tweets by query text.
    # product='Latest' requests newest matching tweets (reverse-chronological style).
    # The returned Result is iterable and contains Tweet objects.
    result = await client.search_tweet(query, product="Latest", count=30)
    return [tweet_to_dict(tweet) for tweet in result]


async def main():
    global client
    client = Client(language="en-US")
    client.load_cookies("cookies.json")

    timeline = await fetch_timeline()
    print("For You timeline sample:")
    print(json.dumps(timeline[:5], indent=2, ensure_ascii=False))

    python_latest = await search_keyword("python")
    print('\nLatest search sample for "python":')
    print(json.dumps(python_latest[:5], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
